from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.security import get_bearer_payload
from backend.app.database.session import get_db
from backend.app.models.entities import (
    AuditLog,
    Job,
    RankingResult,
    RankingRun,
    Resume,
)

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def get_dashboard(
    payload: dict = Depends(get_bearer_payload),
    db: Session = Depends(get_db),
):
    user_id = payload["sub"]
    role = payload["role"]

    job_query = db.query(Job)
    if role == "recruiter":
        job_query = job_query.filter(Job.recruiter_id == user_id)

    jobs = job_query.all()
    job_ids = [j.id for j in jobs]
    open_vacancies = sum(1 for j in jobs if j.status == "active")

    if role == "operator":
        # Operators do not receive candidate PII or job-level candidate details
        return {
            "kpis": {
                "open_vacancies": 0,
                "resumes_processed": db.query(func.count(Resume.id)).scalar() or 0,
                "ranking_runs_count": db.query(func.count(RankingRun.id)).scalar() or 0,
                "pending_approvals": 0,
            },
            "recent_runs": [],
            "job_shortlists": [],
            "alerts": [],
            "recent_activity": [],
        }

    resume_q = db.query(Resume)
    if role == "recruiter" and job_ids:
        resume_q = resume_q.filter(Resume.job_id.in_(job_ids))
    elif role == "recruiter":
        resume_q = resume_q.filter(Resume.uploaded_by == user_id)

    resumes = resume_q.all()
    resumes_processed = sum(1 for r in resumes if r.parse_status in ("parsed", "indexed"))
    alerts = [
        {
            "resume_id": r.id,
            "job_id": r.job_id,
            "filename": r.original_filename,
            "parse_status": r.parse_status,
            "warnings": r.warnings or [],
        }
        for r in resumes
        if r.parse_status == "failed" or (r.warnings and len(r.warnings) > 0)
    ][:10]

    run_q = db.query(RankingRun)
    if role == "recruiter" and job_ids:
        run_q = run_q.filter(RankingRun.job_id.in_(job_ids))
    elif role == "recruiter":
        run_q = run_q.filter(RankingRun.requested_by == user_id)
    runs = run_q.order_by(RankingRun.created_at.desc()).limit(10).all()

    job_map = {j.id: j.title for j in jobs}
    recent_runs = []
    for run in runs:
        res_count = db.query(func.count(RankingResult.id)).filter(RankingResult.run_id == run.id).scalar() or 0
        dur_ms = None
        if run.started_at and run.completed_at:
            dur_ms = int((run.completed_at - run.started_at).total_seconds() * 1000)
        recent_runs.append(
            {
                "run_id": run.id,
                "job_id": run.job_id,
                "job_title": job_map.get(run.job_id, "Job"),
                "status": run.status,
                "current_state": run.current_state,
                "result_count": res_count,
                "duration_ms": dur_ms,
                "created_at": run.created_at,
            }
        )

    pending_approvals = (
        db.query(func.count(RankingResult.id))
        .filter(RankingResult.decision_status == "pending")
        .scalar()
        or 0
    )

    job_shortlists = []
    for j in jobs[:6]:
        j_resumes = sum(1 for r in resumes if r.job_id == j.id)
        job_shortlists.append(
            {
                "job_id": j.id,
                "title": j.title,
                "status": j.status,
                "resume_count": j_resumes,
                "requirements_confirmed": j.requirements_confirmed,
            }
        )

    audit_q = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(10).all()
    recent_activity = [
        {
            "id": a.id,
            "action": a.action,
            "target_type": a.target_type,
            "target_id": a.target_id,
            "timestamp": a.timestamp,
        }
        for a in audit_q
    ]

    return {
        "kpis": {
            "open_vacancies": open_vacancies,
            "resumes_processed": resumes_processed,
            "ranking_runs_count": len(runs),
            "pending_approvals": pending_approvals,
        },
        "recent_runs": recent_runs,
        "job_shortlists": job_shortlists,
        "alerts": alerts,
        "recent_activity": recent_activity,
    }
