from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.errors import AppError
from backend.app.core.security import VALID_ROLES, require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import (
    AuditLog,
    Candidate,
    CandidateSkill,
    DeletionRequest,
    Embedding,
    EvidenceSpan,
    Resume,
    ResumeSection,
    ShortlistEntry,
    SystemSetting,
    User,
)
from backend.app.services.audit_service import record_audit

router = APIRouter(tags=["admin_privacy"])


class DeletionCreate(BaseModel):
    candidate_id: str


class RoleUpdate(BaseModel):
    role: Literal["recruiter", "approver", "admin", "evaluator", "operator"]


class RetentionUpdate(BaseModel):
    retention_days: int = Field(..., ge=7, le=3650)
    auto_erase_on_expiry: bool = True
    trigger_event: str = "manual_or_scheduled"


@router.get("/audit-logs")
def get_audit_logs(
    action: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    _: dict = Depends(require_roles("admin", "approver", "evaluator", "operator")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    total = q.count()
    rows = (
        q.order_by(AuditLog.timestamp.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "actor_id": r.actor_id,
                "action": r.action,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "timestamp": r.timestamp,
                "metadata": r.metadata_json or {},
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/deletion-requests", status_code=status.HTTP_201_CREATED)
def create_deletion_request(
    body: DeletionCreate,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    cand = db.query(Candidate).filter(Candidate.id == body.candidate_id).first()
    if not cand:
        raise AppError(code="CANDIDATE_NOT_FOUND", message="Candidate not found.", status_code=404)

    req = DeletionRequest(
        candidate_id=cand.id,
        requested_by=payload["sub"],
        status="processing",
    )
    db.add(req)
    db.flush()

    settings = get_settings()
    resumes = db.query(Resume).filter(Resume.candidate_id == cand.id).all()
    files_removed = 0
    for r in resumes:
        fpath = Path(settings.storage_dir) / r.file_key
        if fpath.exists():
            fpath.unlink()
            files_removed += 1
        db.query(Embedding).filter(Embedding.resume_id == r.id).delete()
        db.query(EvidenceSpan).filter(EvidenceSpan.resume_id == r.id).delete()
        db.query(ResumeSection).filter(ResumeSection.resume_id == r.id).delete()
        r.raw_text = None
        r.original_filename = "[ERASED]"
        r.parse_status = "erased"

    db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cand.id).delete()
    db.query(ShortlistEntry).filter(ShortlistEntry.candidate_id == cand.id).delete()

    cand.display_name = "[ERASED]"
    cand.contact_fields = None
    cand.erased = True

    # End-to-end verification check
    res_ids = [r.id for r in resumes]
    rem_emb = db.query(Embedding).filter(Embedding.resume_id.in_(res_ids)).count() if res_ids else 0
    rem_spans = db.query(EvidenceSpan).filter(EvidenceSpan.resume_id.in_(res_ids)).count() if res_ids else 0
    rem_skills = db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cand.id).count()

    req.status = "completed"
    req.completed_at = datetime.now(timezone.utc)
    req.verification_summary = {
        "files_removed": files_removed,
        "remaining_embeddings": rem_emb,
        "remaining_evidence_spans": rem_spans,
        "remaining_skills": rem_skills,
        "verified_erased": rem_emb == 0 and rem_spans == 0 and rem_skills == 0,
    }

    record_audit(
        db,
        actor_id=payload["sub"],
        action="CANDIDATE_DATA_ERASED",
        target_type="candidate",
        target_id=cand.id,
        metadata={"deletion_request_id": req.id, "verified": req.verification_summary["verified_erased"]},
    )
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "candidate_id": req.candidate_id,
        "status": req.status,
        "verification_summary": req.verification_summary,
        "requested_at": req.requested_at,
        "completed_at": req.completed_at,
    }


@router.get("/deletion-requests")
def list_deletion_requests(
    _: dict = Depends(require_roles("recruiter", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    rows = db.query(DeletionRequest).order_by(DeletionRequest.requested_at.desc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "candidate_id": r.candidate_id,
                "status": r.status,
                "verification_summary": r.verification_summary,
                "requested_at": r.requested_at,
                "completed_at": r.completed_at,
            }
            for r in rows
        ]
    }


@router.get("/deletion-requests/{request_id}")
def get_deletion_request(
    request_id: str,
    _: dict = Depends(require_roles("recruiter", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    req = db.query(DeletionRequest).filter(DeletionRequest.id == request_id).first()
    if not req:
        raise AppError(code="DELETION_REQUEST_NOT_FOUND", message="Deletion request not found.", status_code=404)
    return {
        "id": req.id,
        "candidate_id": req.candidate_id,
        "status": req.status,
        "verification_summary": req.verification_summary,
        "requested_at": req.requested_at,
        "completed_at": req.completed_at,
    }


@router.get("/admin/users")
def list_users(
    _: dict = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {
        "items": [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "role": u.role,
                "status": u.status,
                "created_at": u.created_at,
            }
            for u in users
        ]
    }


@router.patch("/admin/users/{user_id}/role")
def update_user_role(
    user_id: str,
    body: RoleUpdate,
    payload: dict = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if body.role not in VALID_ROLES:
        raise AppError(code="INVALID_ROLE", message="Invalid role.", status_code=400)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError(code="USER_NOT_FOUND", message="User not found.", status_code=404)
    old_role = user.role
    user.role = body.role
    record_audit(
        db,
        actor_id=payload["sub"],
        action="USER_ROLE_CHANGED",
        target_type="user",
        target_id=user.id,
        metadata={"old_role": old_role, "new_role": body.role},
    )
    db.commit()
    return {"id": user.id, "role": user.role}


@router.get("/admin/retention")
def get_retention_settings(
    _: dict = Depends(require_roles("admin", "evaluator", "approver")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == "retention_policy").first()
    if not row:
        return {
            "retention_days": get_settings().DEFAULT_RETENTION_DAYS,
            "auto_erase_on_expiry": True,
            "trigger_event": "job_closed_plus_retention_days",
        }
    return row.value_json


@router.put("/admin/retention")
def update_retention_settings(
    body: RetentionUpdate,
    payload: dict = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == "retention_policy").first()
    val = body.model_dump()
    if not row:
        row = SystemSetting(key="retention_policy", value_json=val)
        db.add(row)
    else:
        row.value_json = val
    record_audit(
        db,
        actor_id=payload["sub"],
        action="RETENTION_POLICY_UPDATED",
        target_type="system_setting",
        target_id="retention_policy",
        metadata=val,
    )
    db.commit()
    return val
