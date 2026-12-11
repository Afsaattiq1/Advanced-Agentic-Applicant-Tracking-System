from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from backend.app.core.errors import AppError
from backend.app.core.security import require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import (
    Candidate,
    EvidenceSpan,
    Job,
    Resume,
    ShortlistEntry,
)
from backend.app.services.audit_service import record_audit

router = APIRouter(tags=["candidates"])


class ShortlistUpdate(BaseModel):
    candidate_id: str
    result_id: Optional[str] = None
    stage: str = "shortlisted"  # recommended | in_review | shortlisted | decision_pending
    notes: Optional[str] = None


@router.get("/candidates")
def search_candidates(
    q: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Candidate)
        .options(joinedload(Candidate.resumes), joinedload(Candidate.skills))
        .filter(Candidate.erased == False)  # noqa: E712
    )
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Candidate.privacy_alias.ilike(like)) | (Candidate.display_name.ilike(like))
        )

    cands = query.order_by(Candidate.created_at.desc()).all()
    if skill:
        sl = skill.strip().lower()
        cands = [
            c
            for c in cands
            if any(
                sl in (s.canonical_name or s.original_phrase).lower()
                for s in c.skills
            )
        ]

    total = len(cands)
    sliced = cands[(page - 1) * page_size : page * page_size]

    items = []
    for c in sliced:
        latest_res = c.resumes[0] if c.resumes else None
        items.append(
            {
                "id": c.id,
                "privacy_alias": c.privacy_alias,
                "file_type": latest_res.file_type if latest_res else "unknown",
                "parse_status": latest_res.parse_status if latest_res else "unknown",
                "parse_confidence": latest_res.parse_confidence if latest_res else None,
                "warnings": latest_res.warnings if latest_res else [],
                "skills": [
                    {
                        "original_phrase": s.original_phrase,
                        "canonical_name": s.canonical_name,
                        "resolved": s.resolved,
                        "confidence": s.confidence,
                    }
                    for s in c.skills[:10]
                ],
                "created_at": c.created_at,
            }
        )

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/candidates/{candidate_id}")
def get_candidate_profile(
    candidate_id: str,
    reveal_contact: bool = Query(default=False),
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    cand = (
        db.query(Candidate)
        .options(
            joinedload(Candidate.resumes).joinedload(Resume.sections),
            joinedload(Candidate.skills),
        )
        .filter(Candidate.id == candidate_id)
        .first()
    )
    if not cand or cand.erased:
        raise AppError(code="CANDIDATE_NOT_FOUND", message="Candidate not found.", status_code=404)

    contact = None
    if reveal_contact and payload["role"] in ("recruiter", "approver", "admin"):
        contact = cand.contact_fields
        record_audit(
            db,
            actor_id=payload["sub"],
            action="CANDIDATE_CONTACT_VIEWED",
            target_type="candidate",
            target_id=cand.id,
        )
        db.commit()

    resumes_out = []
    for r in cand.resumes:
        resumes_out.append(
            {
                "id": r.id,
                "original_filename": r.original_filename,
                "file_type": r.file_type,
                "parse_status": r.parse_status,
                "ocr_used": r.ocr_used,
                "parse_confidence": r.parse_confidence,
                "warnings": r.warnings or [],
                "page_count": r.page_count,
                "raw_text": r.raw_text or "",
                "sections": [
                    {
                        "id": s.id,
                        "section_name": s.section_name,
                        "text": s.text,
                        "page_start": s.page_start,
                        "page_end": s.page_end,
                    }
                    for s in r.sections
                ],
            }
        )

    return {
        "id": cand.id,
        "privacy_alias": cand.privacy_alias,
        "display_name": cand.display_name if reveal_contact else cand.privacy_alias,
        "contact_fields": contact,
        "skills": [
            {
                "id": s.id,
                "original_phrase": s.original_phrase,
                "canonical_skill_id": s.canonical_skill_id,
                "canonical_name": s.canonical_name,
                "taxonomy_version": s.taxonomy_version,
                "confidence": s.confidence,
                "resolved": s.resolved,
                "evidence_id": s.evidence_id,
            }
            for s in cand.skills
        ],
        "resumes": resumes_out,
        "created_at": cand.created_at,
    }


@router.get("/candidates/{candidate_id}/evidence")
def get_candidate_evidence(
    candidate_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    cand = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not cand or cand.erased:
        raise AppError(code="CANDIDATE_NOT_FOUND", message="Candidate not found.", status_code=404)

    res_ids = [r.id for r in db.query(Resume.id).filter(Resume.candidate_id == candidate_id).all()]
    spans = (
        db.query(EvidenceSpan)
        .filter(EvidenceSpan.resume_id.in_(res_ids))
        .order_by(EvidenceSpan.page, EvidenceSpan.start_offset)
        .all()
        if res_ids
        else []
    )
    return {
        "candidate_id": candidate_id,
        "evidence": [
            {
                "evidence_id": s.id,
                "resume_id": s.resume_id,
                "page": s.page,
                "section": s.section,
                "text": s.text,
                "start_offset": s.start_offset,
                "end_offset": s.end_offset,
                "confidence": s.confidence,
                "extraction_method": s.extraction_method,
            }
            for s in spans
        ],
    }


@router.get("/jobs/{job_id}/shortlist")
def list_shortlist(
    job_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin")),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(code="JOB_NOT_FOUND", message="Job not found.", status_code=404)
    entries = db.query(ShortlistEntry).filter(ShortlistEntry.job_id == job_id).all()
    cands = {c.id: c for c in db.query(Candidate).all()}
    return {
        "job_id": job_id,
        "items": [
            {
                "id": e.id,
                "candidate_id": e.candidate_id,
                "candidate_label": cands[e.candidate_id].privacy_alias if e.candidate_id in cands else e.candidate_id,
                "result_id": e.result_id,
                "stage": e.stage,
                "notes": e.notes,
                "updated_at": e.updated_at,
            }
            for e in entries
        ],
    }


@router.post("/jobs/{job_id}/shortlist")
def upsert_shortlist(
    job_id: str,
    body: ShortlistUpdate,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    entry = (
        db.query(ShortlistEntry)
        .filter(ShortlistEntry.job_id == job_id, ShortlistEntry.candidate_id == body.candidate_id)
        .first()
    )
    if not entry:
        entry = ShortlistEntry(
            job_id=job_id,
            candidate_id=body.candidate_id,
            result_id=body.result_id,
            stage=body.stage,
            notes=body.notes,
            updated_by=payload["sub"],
        )
        db.add(entry)
    else:
        entry.stage = body.stage
        if body.notes is not None:
            entry.notes = body.notes
        if body.result_id:
            entry.result_id = body.result_id
        entry.updated_by = payload["sub"]

    record_audit(
        db,
        actor_id=payload["sub"],
        action="SHORTLIST_UPDATED",
        target_type="candidate",
        target_id=body.candidate_id,
        metadata={"job_id": job_id, "stage": body.stage},
    )
    db.commit()
    db.refresh(entry)
    return {
        "id": entry.id,
        "job_id": entry.job_id,
        "candidate_id": entry.candidate_id,
        "stage": entry.stage,
        "notes": entry.notes,
    }
