from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ai_engine.ingestion.validator import safe_storage_path, validate_upload_bytes
from backend.app.core.config import get_settings
from backend.app.core.errors import AppError
from backend.app.core.security import require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import Candidate, EvidenceSpan, Job, Resume, ResumeSection
from backend.app.services.audit_service import record_audit
from backend.app.services.idempotency import get_idempotent_response, save_idempotent_response
from backend.app.services.resume_service import process_resume_pipeline

router = APIRouter(tags=["resumes"])


def _serialize_resume(r: Resume) -> dict:
    return {
        "id": r.id,
        "candidate_id": r.candidate_id,
        "job_id": r.job_id,
        "original_filename": r.original_filename,
        "file_type": r.file_type,
        "checksum": r.checksum,
        "parse_status": r.parse_status,
        "parser_version": r.parser_version,
        "ocr_used": r.ocr_used,
        "parse_confidence": r.parse_confidence,
        "warnings": r.warnings or [],
        "page_count": r.page_count,
        "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None,
    }


def _check_resume_access(resume: Resume, payload: dict, db: Session) -> None:
    role = payload["role"]
    if role == "operator":
        raise AppError(code="FORBIDDEN", message="Operators cannot access resume content.", status_code=403)
    if role == "recruiter":
        if resume.uploaded_by == payload["sub"]:
            return
        if resume.job_id:
            job = db.query(Job).filter(Job.id == resume.job_id).first()
            if job and job.recruiter_id == payload["sub"]:
                return
        raise AppError(code="FORBIDDEN", message="You do not have access to this resume.", status_code=403)


@router.post("/resumes/upload", status_code=status.HTTP_201_CREATED)
async def upload_resumes(
    files: List[UploadFile] = File(...),
    job_id: Optional[str] = Form(default=None),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    cached = get_idempotent_response(db, idempotency_key, payload["sub"], "POST:/resumes/upload")
    if cached:
        return cached.response_body

    settings = get_settings()
    if job_id:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise AppError(code="JOB_NOT_FOUND", message="Target job not found.", status_code=404)
        if payload["role"] == "recruiter" and job.recruiter_id != payload["sub"]:
            raise AppError(code="FORBIDDEN", message="You do not own this job.", status_code=403)

    results = []
    for f in files:
        raw = await f.read()
        fname = f.filename or "resume.pdf"
        try:
            detected_type, checksum = validate_upload_bytes(raw, fname, max_mb=settings.MAX_UPLOAD_MB)
        except ValueError as exc:
            results.append(
                {
                    "original_filename": fname,
                    "status": "rejected",
                    "error": str(exc),
                }
            )
            continue

        dup = db.query(Resume).filter(Resume.checksum == checksum, Resume.job_id == job_id).first()
        dest = safe_storage_path(settings.storage_dir, checksum, detected_type)
        dest.write_bytes(raw)

        cand = Candidate(
            display_name="Pending Extraction",
            privacy_alias=f"CAND-{checksum[:8].upper()}",
            contact_fields=None,
        )
        db.add(cand)
        db.flush()

        resume = Resume(
            candidate_id=cand.id,
            job_id=job_id,
            uploaded_by=payload["sub"],
            original_filename=fname,
            file_key=str(dest.name),
            file_type=detected_type,
            checksum=checksum,
            parse_status="queued",
            warnings=["duplicate_checksum"] if dup else [],
        )
        db.add(resume)
        db.flush()

        process_resume_pipeline(db, resume, dest)
        record_audit(
            db,
            actor_id=payload["sub"],
            action="RESUME_UPLOADED",
            target_type="resume",
            target_id=resume.id,
            metadata={"file_type": resume.file_type, "parse_status": resume.parse_status},
        )
        db.commit()
        results.append(
            {
                **_serialize_resume(resume),
                "duplicate_warning": bool(dup),
                "status": resume.parse_status,
            }
        )

    body = {"uploaded": results}
    save_idempotent_response(db, idempotency_key, payload["sub"], "POST:/resumes/upload", body, 201)
    db.commit()
    return body


@router.get("/jobs/{job_id}/resumes")
def list_job_resumes(
    job_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(code="JOB_NOT_FOUND", message="Job not found.", status_code=404)
    if payload["role"] == "recruiter" and job.recruiter_id != payload["sub"]:
        raise AppError(code="FORBIDDEN", message="You do not own this job.", status_code=403)

    resumes = (
        db.query(Resume)
        .filter(Resume.job_id == job_id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return {"items": [_serialize_resume(r) for r in resumes], "total": len(resumes)}


@router.get("/resumes/{resume_id}")
def get_resume(
    resume_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise AppError(code="RESUME_NOT_FOUND", message="Resume not found.", status_code=404)
    _check_resume_access(resume, payload, db)
    return _serialize_resume(resume)


@router.get("/resumes/{resume_id}/evidence")
def get_resume_evidence(
    resume_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise AppError(code="RESUME_NOT_FOUND", message="Resume not found.", status_code=404)
    _check_resume_access(resume, payload, db)

    spans = (
        db.query(EvidenceSpan)
        .filter(EvidenceSpan.resume_id == resume_id)
        .order_by(EvidenceSpan.page, EvidenceSpan.start_offset)
        .all()
    )
    return {
        "resume_id": resume_id,
        "evidence": [
            {
                "evidence_id": s.id,
                "resume_id": s.resume_id,
                "page": s.page,
                "section": s.section,
                "text": s.text,
                "start_offset": s.start_offset,
                "end_offset": s.end_offset,
                "bbox": s.bbox,
                "confidence": s.confidence,
                "extraction_method": s.extraction_method,
            }
            for s in spans
        ],
    }


@router.get("/resumes/{resume_id}/pages/{page_num}")
def get_resume_page(
    resume_id: str,
    page_num: int,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise AppError(code="RESUME_NOT_FOUND", message="Resume not found.", status_code=404)
    _check_resume_access(resume, payload, db)

    spans = (
        db.query(EvidenceSpan)
        .filter(EvidenceSpan.resume_id == resume_id, EvidenceSpan.page == page_num)
        .order_by(EvidenceSpan.start_offset)
        .all()
    )
    sections = (
        db.query(ResumeSection)
        .filter(
            ResumeSection.resume_id == resume_id,
            ResumeSection.page_start <= page_num,
            ResumeSection.page_end >= page_num,
        )
        .all()
    )
    return {
        "resume_id": resume_id,
        "page": page_num,
        "page_count": resume.page_count,
        "ocr_used": resume.ocr_used,
        "parse_confidence": resume.parse_confidence,
        "text": "\n\n".join(s.text for s in sections) if sections else (resume.raw_text or ""),
        "spans": [
            {
                "id": sp.id,
                "section": sp.section,
                "text": sp.text,
                "start_offset": sp.start_offset,
                "end_offset": sp.end_offset,
                "confidence": sp.confidence,
                "extraction_method": sp.extraction_method,
            }
            for sp in spans
        ],
    }


@router.post("/resumes/{resume_id}/retry")
def retry_resume(
    resume_id: str,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise AppError(code="RESUME_NOT_FOUND", message="Resume not found.", status_code=404)
    _check_resume_access(resume, payload, db)
    settings = get_settings()
    file_path = Path(settings.storage_dir) / resume.file_key
    if not file_path.exists():
        raise AppError(code="FILE_NOT_FOUND", message="Stored resume file not found.", status_code=404)
    process_resume_pipeline(db, resume, file_path)
    return _serialize_resume(resume)


@router.get("/resumes/{resume_id}/file")
def get_resume_file(
    resume_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise AppError(code="RESUME_NOT_FOUND", message="Resume not found.", status_code=404)
    _check_resume_access(resume, payload, db)
    if not resume.file_key or resume.file_key == "erased":
        raise AppError(code="FILE_NOT_FOUND", message="Stored resume file not found.", status_code=404)
    settings = get_settings()
    storage_root = Path(settings.storage_dir).resolve()
    file_path = (storage_root / resume.file_key).resolve()
    if not str(file_path).startswith(str(storage_root)) or not file_path.exists():
        raise AppError(code="FILE_NOT_FOUND", message="Stored resume file not found.", status_code=404)

    media_type = (
        "application/pdf"
        if resume.file_type in ("pdf", "scanned_pdf") or resume.original_filename.lower().endswith(".pdf")
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=resume.original_filename or f"resume-{resume.id}.{resume.file_type}",
        content_disposition_type="inline",
    )
