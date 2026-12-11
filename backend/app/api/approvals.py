from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.errors import AppError
from backend.app.core.security import require_roles, verify_password
from backend.app.database.session import get_db
from backend.app.models.entities import (
    Approval,
    Candidate,
    Job,
    RankingResult,
    RankingRun,
    User,
)
from backend.app.services.audit_service import record_audit
from backend.app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(tags=["approvals"])


class ApprovalCreate(BaseModel):
    ranking_result_id: str
    decision: Literal["approved", "declined", "needs_review"]
    action_type: Literal["shortlist_review", "reject", "offer"] = "shortlist_review"
    reason: str = Field(..., min_length=5, max_length=1000)
    confirm_password: Optional[str] = None


@router.post("/approvals", status_code=status.HTTP_201_CREATED)
def submit_approval(
    body: ApprovalCreate,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    payload: dict = Depends(require_roles("approver", "admin")),
    db: Session = Depends(get_db),
):
    """
    Human-in-the-loop approval endpoint.
    Only authenticated approver/admin roles may finalize consequential decisions.
    Corrections create a new record with supersedes_id rather than overwriting.
    """
    cached = get_idempotent_response(db, idempotency_key, payload["sub"], "POST:/approvals")
    if cached:
        return cached.response_body

    result = db.query(RankingResult).filter(RankingResult.id == body.ranking_result_id).first()
    if not result:
        raise AppError(code="RESULT_NOT_FOUND", message="Ranking result not found.", status_code=404)

    actor = db.query(User).filter(User.id == payload["sub"]).first()
    if not actor:
        raise AppError(code="USER_NOT_FOUND", message="Actor not found.", status_code=404)

    # Require password re-verification for adverse decisions (declined / reject)
    if body.decision == "declined" or body.action_type == "reject":
        if not body.confirm_password or not verify_password(body.confirm_password, actor.password_hash):
            raise AppError(
                code="REAUTH_REQUIRED",
                message="Password confirmation is required for adverse/decline decisions.",
                status_code=403,
            )

    prev = (
        db.query(Approval)
        .filter(Approval.result_id == result.id)
        .order_by(Approval.timestamp.desc())
        .first()
    )

    approval = Approval(
        result_id=result.id,
        recruiter_id=actor.id,
        decision=body.decision,
        action_type=body.action_type,
        reason=body.reason.strip(),
        role_at_time=payload["role"],
        supersedes_id=prev.id if prev else None,
    )
    db.add(approval)
    db.flush()

    result.decision_status = body.decision
    record_audit(
        db,
        actor_id=actor.id,
        action="HUMAN_APPROVAL_RECORDED",
        target_type="ranking_result",
        target_id=result.id,
        metadata={
            "decision": body.decision,
            "action_type": body.action_type,
            "role_at_time": payload["role"],
            "supersedes_id": approval.supersedes_id,
        },
    )
    resp = {
        "approval_id": approval.id,
        "status": "recorded",
        "actor_id": actor.id,
        "actor_name": actor.name,
        "role_at_time": approval.role_at_time,
        "decision": approval.decision,
        "supersedes_id": approval.supersedes_id,
        "timestamp": approval.timestamp.isoformat() if approval.timestamp else None,
    }
    save_idempotent_response(db, idempotency_key, payload["sub"], "POST:/approvals", resp, 201)
    db.commit()
    return resp


@router.get("/approvals")
def list_approvals(
    result_id: Optional[str] = Query(default=None),
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    pending_q = (
        db.query(RankingResult)
        .filter(RankingResult.decision_status.in_(["pending", "needs_review"]))
        .order_by(RankingResult.rank.asc())
        .limit(50)
        .all()
    )

    cands = {c.id: c for c in db.query(Candidate).all()}
    runs = {r.id: r for r in db.query(RankingRun).all()}
    jobs = {j.id: j for j in db.query(Job).all()}
    users = {u.id: u for u in db.query(User).all()}

    pending_items = []
    for res in pending_q:
        run = runs.get(res.run_id)
        job = jobs.get(run.job_id) if run else None
        cand = cands.get(res.candidate_id)
        if cand and cand.erased:
            continue
        pending_items.append(
            {
                "result_id": res.id,
                "run_id": res.run_id,
                "job_id": run.job_id if run else None,
                "job_title": job.title if job else "Job",
                "candidate_id": res.candidate_id,
                "candidate_label": cand.privacy_alias if cand else res.candidate_id,
                "rank": res.rank,
                "overall_score": res.overall_score,
                "must_have_gaps": res.must_have_gaps or [],
                "evidence_ids": res.evidence_ids or [],
                "model_ids": res.model_ids or [],
                "decision_status": res.decision_status,
                "claims": (res.explanation_json or {}).get("claims", []),
            }
        )

    hist_q = db.query(Approval)
    if result_id:
        hist_q = hist_q.filter(Approval.result_id == result_id)
    history_rows = hist_q.order_by(Approval.timestamp.desc()).limit(100).all()

    history = [
        {
            "approval_id": a.id,
            "result_id": a.result_id,
            "actor_id": a.recruiter_id,
            "actor_name": users[a.recruiter_id].name if a.recruiter_id in users else a.recruiter_id,
            "role_at_time": a.role_at_time,
            "decision": a.decision,
            "action_type": a.action_type,
            "reason": a.reason,
            "supersedes_id": a.supersedes_id,
            "timestamp": a.timestamp,
        }
        for a in history_rows
    ]

    return {
        "pending": pending_items,
        "history": history,
        "can_approve": payload["role"] in ("approver", "admin"),
    }
