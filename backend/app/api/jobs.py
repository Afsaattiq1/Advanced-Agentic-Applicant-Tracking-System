from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from agents.job_analyzer import analyze_job_description
from backend.app.core.errors import AppError
from backend.app.core.security import require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import Job, JobRequirement, RankingRun, Resume
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.jobs import (
    ConfirmRequirementsRequest,
    JobCreate,
    JobOut,
    JobRequirementOut,
    JobUpdate,
)
from backend.app.services.audit_service import record_audit

router = APIRouter(tags=["jobs"])


def _get_job_or_404(db: Session, job_id: str) -> Job:
    job = (
        db.query(Job)
        .options(joinedload(Job.requirements))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise AppError(code="JOB_NOT_FOUND", message="Job not found.", status_code=404)
    return job


def _check_job_access(job: Job, payload: dict) -> None:
    role = payload["role"]
    if role == "recruiter" and job.recruiter_id != payload["sub"]:
        raise AppError(code="FORBIDDEN", message="You do not own this job.", status_code=403)
    if role == "operator":
        raise AppError(code="FORBIDDEN", message="Operators cannot access job records.", status_code=403)


def _enrich_job(db: Session, job: Job) -> JobOut:
    res_count = db.query(func.count(Resume.id)).filter(Resume.job_id == job.id).scalar() or 0
    last_run = (
        db.query(RankingRun.id)
        .filter(RankingRun.job_id == job.id)
        .order_by(RankingRun.created_at.desc())
        .first()
    )
    out = JobOut.model_validate(job)
    out.resume_count = res_count
    out.last_run_id = last_run[0] if last_run else None
    return out


@router.post("/jobs", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreate,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    job = Job(
        recruiter_id=payload["sub"],
        title=body.title.strip(),
        description=body.description.strip(),
        status=body.status,
        version=1,
        requirements_confirmed=False,
    )
    db.add(job)
    db.flush()
    record_audit(
        db,
        actor_id=payload["sub"],
        action="JOB_CREATED",
        target_type="job",
        target_id=job.id,
        metadata={"status": job.status},
    )
    db.commit()
    db.refresh(job)
    return _enrich_job(db, job)


@router.post("/jobs/upload-jd", response_model=JobOut, status_code=status.HTTP_201_CREATED)
async def create_job_from_file(
    title: str = Form(...),
    file: UploadFile = File(...),
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    if not raw or len(raw) > 5 * 1024 * 1024:
        raise AppError(code="INVALID_JD_FILE", message="Job description file is empty or exceeds 5MB.", status_code=400)
    filename = (file.filename or "").lower()
    text = ""
    if filename.endswith(".txt") or filename.endswith(".md"):
        text = raw.decode("utf-8", errors="replace")
    elif filename.endswith(".docx"):
        import io
        from docx import Document

        doc = Document(io.BytesIO(raw))
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    elif filename.endswith(".pdf"):
        try:
            import fitz

            pdf = fitz.open(stream=raw, filetype="pdf")
            text = "\n".join(page.get_text("text") for page in pdf)
        except Exception as exc:
            raise AppError(code="JD_PARSE_FAILED", message="Could not extract text from PDF.", status_code=400) from exc
    else:
        raise AppError(code="UNSUPPORTED_FILE_TYPE", message="Supported JD formats: .txt, .md, .pdf, .docx", status_code=400)

    if len(text.strip()) < 10:
        raise AppError(code="JD_TOO_SHORT", message="Extracted job description text is too short.", status_code=400)

    job = Job(
        recruiter_id=payload["sub"],
        title=title.strip(),
        description=text.strip(),
        status="draft",
        version=1,
        requirements_confirmed=False,
    )
    db.add(job)
    db.flush()
    record_audit(db, actor_id=payload["sub"], action="JOB_CREATED_FROM_FILE", target_type="job", target_id=job.id)
    db.commit()
    db.refresh(job)
    return _enrich_job(db, job)


@router.get("/jobs", response_model=PaginatedResponse[JobOut])
def list_jobs(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    query = db.query(Job).options(joinedload(Job.requirements))
    if payload["role"] == "recruiter":
        query = query.filter(Job.recruiter_id == payload["sub"])
    if status_filter:
        query = query.filter(Job.status == status_filter)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(Job.title.ilike(like))

    total = query.count()
    items = (
        query.order_by(Job.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(
        items=[_enrich_job(db, j) for j in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    job = _get_job_or_404(db, job_id)
    _check_job_access(job, payload)
    return _enrich_job(db, job)


@router.patch("/jobs/{job_id}", response_model=JobOut)
def update_job(
    job_id: str,
    body: JobUpdate,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    job = _get_job_or_404(db, job_id)
    _check_job_access(job, payload)

    changed = False
    if body.title is not None and body.title.strip() != job.title:
        job.title = body.title.strip()
        changed = True
    if body.description is not None and body.description.strip() != job.description:
        job.description = body.description.strip()
        job.requirements_confirmed = False
        changed = True
    if body.status is not None:
        job.status = body.status

    if changed:
        job.version += 1

    record_audit(
        db,
        actor_id=payload["sub"],
        action="JOB_UPDATED",
        target_type="job",
        target_id=job.id,
        metadata={"version": job.version, "status": job.status},
    )
    db.commit()
    db.refresh(job)
    return _enrich_job(db, job)


@router.post("/jobs/{job_id}/analyze")
def analyze_job(
    job_id: str,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    job = _get_job_or_404(db, job_id)
    _check_job_access(job, payload)

    analysis = analyze_job_description(job.title, job.description)

    # Replace unconfirmed draft requirements with freshly analyzed ones
    db.query(JobRequirement).filter(JobRequirement.job_id == job.id).delete()
    created_reqs = []
    for req in analysis["requirements"]:
        row = JobRequirement(
            job_id=job.id,
            criterion=req["criterion"],
            normalized_value=req.get("normalized_value"),
            type=req["type"],
            importance=req["importance"],
            source_span=req.get("source_span"),
        )
        db.add(row)
        db.flush()
        created_reqs.append(JobRequirementOut.model_validate(row))

    job.requirements_confirmed = False
    record_audit(
        db,
        actor_id=payload["sub"],
        action="JOB_ANALYZED",
        target_type="job",
        target_id=job.id,
        metadata={"model_id": analysis["model_id"], "count": len(created_reqs)},
    )
    db.commit()
    return {
        "job_id": job.id,
        "model_id": analysis["model_id"],
        "requirements": created_reqs,
    }


@router.post("/jobs/{job_id}/requirements/confirm", response_model=JobOut)
def confirm_requirements(
    job_id: str,
    body: ConfirmRequirementsRequest,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    job = _get_job_or_404(db, job_id)
    _check_job_access(job, payload)

    now = datetime.now(timezone.utc)
    db.query(JobRequirement).filter(JobRequirement.job_id == job.id).delete()
    for req in body.requirements:
        db.add(
            JobRequirement(
                job_id=job.id,
                criterion=req.criterion.strip(),
                normalized_value=req.normalized_value,
                type=req.type,
                importance=req.importance,
                source_span=req.source_span,
                confirmed_by=payload["sub"],
                confirmed_at=now,
            )
        )

    job.requirements_confirmed = True
    if job.status == "draft":
        job.status = "active"

    record_audit(
        db,
        actor_id=payload["sub"],
        action="JOB_REQUIREMENTS_CONFIRMED",
        target_type="job",
        target_id=job.id,
        metadata={"count": len(body.requirements)},
    )
    db.commit()
    db.refresh(job)
    return _enrich_job(db, job)
