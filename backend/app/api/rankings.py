from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from agents.graph import execute_ranking_workflow
from backend.app.core.errors import AppError
from backend.app.core.security import require_roles
from backend.app.database.session import SessionLocal, get_db
from backend.app.models.entities import (
    AgentTrace,
    Candidate,
    Job,
    RankingResult,
    RankingRun,
    RunCheckpoint,
)
from backend.app.services.audit_service import record_audit
from backend.app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(tags=["rankings"])


class RankingRunCreate(BaseModel):
    job_id: str
    candidate_scope: str = "all_eligible"
    top_k_retrieval: int = Field(default=50, ge=1, le=200)
    rrf_k: int = Field(default=60, ge=1, le=200)


def _bg_run_workflow(run_id: str, top_k: int, rrf_k: int) -> None:
    db = SessionLocal()
    try:
        run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
        if run and run.status != "cancelled":
            execute_ranking_workflow(db, run, top_k_retrieval=top_k, rrf_k=rrf_k)
    finally:
        db.close()


def _check_run_access(run: RankingRun, payload: dict, db: Session) -> None:
    if payload["role"] == "operator":
        raise AppError(code="FORBIDDEN", message="Operators cannot view candidate rankings.", status_code=403)
    if payload["role"] == "recruiter":
        job = db.query(Job).filter(Job.id == run.job_id).first()
        if job and job.recruiter_id != payload["sub"]:
            raise AppError(code="FORBIDDEN", message="You do not own this ranking run.", status_code=403)


@router.post("/rankings/run", status_code=status.HTTP_202_ACCEPTED)
def start_ranking_run(
    body: RankingRunCreate,
    background_tasks: BackgroundTasks,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    cached = get_idempotent_response(db, idempotency_key, payload["sub"], "POST:/rankings/run")
    if cached:
        return cached.response_body

    job = db.query(Job).filter(Job.id == body.job_id).first()
    if not job:
        raise AppError(code="JOB_NOT_FOUND", message="Job not found.", status_code=404)
    if payload["role"] == "recruiter" and job.recruiter_id != payload["sub"]:
        raise AppError(code="FORBIDDEN", message="You do not own this job.", status_code=403)
    if not job.requirements_confirmed:
        raise AppError(
            code="REQUIREMENTS_NOT_CONFIRMED",
            message="Job requirements must be confirmed by a recruiter before starting a ranking run.",
            status_code=400,
        )

    run = RankingRun(
        job_id=job.id,
        requested_by=payload["sub"],
        status="queued",
        current_state="START",
        job_version=job.version,
        index_version="resume-index-v1",
        config_version="ranking-config-v1",
        params_json={
            "candidate_scope": body.candidate_scope,
            "top_k_retrieval": body.top_k_retrieval,
            "rrf_k": body.rrf_k,
        },
    )
    db.add(run)
    db.flush()
    record_audit(
        db,
        actor_id=payload["sub"],
        action="RANKING_RUN_STARTED",
        target_type="ranking_run",
        target_id=run.id,
        metadata={"job_id": job.id, "top_k": body.top_k_retrieval},
    )
    resp = {
        "run_id": run.id,
        "status": "queued",
        "status_url": f"/api/v1/rankings/{run.id}",
    }
    save_idempotent_response(db, idempotency_key, payload["sub"], "POST:/rankings/run", resp, 202)
    db.commit()

    background_tasks.add_task(_bg_run_workflow, run.id, body.top_k_retrieval, body.rrf_k)
    return resp


@router.get("/rankings/{run_id}")
def get_ranking_run(
    run_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
    if not run:
        raise AppError(code="RUN_NOT_FOUND", message="Ranking run not found.", status_code=404)
    _check_run_access(run, payload, db)

    res_count = db.query(RankingResult).filter(RankingResult.run_id == run.id).count()
    snap = run.retrieval_snapshot or {}
    return {
        "run_id": run.id,
        "job_id": run.job_id,
        "status": run.status,
        "current_state": run.current_state,
        "job_version": run.job_version,
        "index_version": run.index_version,
        "config_version": run.config_version,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "result_count": res_count,
        "error_message": run.error_message,
        "model_ids": snap.get("model_ids", []),
    }


@router.post("/rankings/{run_id}/cancel")
def cancel_ranking_run(
    run_id: str,
    payload: dict = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
    if not run:
        raise AppError(code="RUN_NOT_FOUND", message="Ranking run not found.", status_code=404)
    _check_run_access(run, payload, db)
    if run.status in ("queued", "running"):
        run.status = "cancelled"
        run.current_state = "CANCELLED"
        db.commit()
    return {"run_id": run.id, "status": run.status}


@router.get("/rankings/{run_id}/results")
def get_ranking_results(
    run_id: str,
    min_score: Optional[float] = Query(default=None),
    must_have_met: Optional[bool] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
    if not run:
        raise AppError(code="RUN_NOT_FOUND", message="Ranking run not found.", status_code=404)
    _check_run_access(run, payload, db)

    q = (
        db.query(RankingResult)
        .options(joinedload(RankingResult.breakdowns))
        .filter(RankingResult.run_id == run_id)
        .order_by(RankingResult.rank.asc())
    )
    if min_score is not None:
        q = q.filter(RankingResult.overall_score >= min_score)

    all_rows = q.all()
    if must_have_met is True:
        all_rows = [r for r in all_rows if len(r.must_have_gaps or []) == 0]

    total = len(all_rows)
    sliced = all_rows[(page - 1) * page_size : page * page_size]

    cand_ids = [r.candidate_id for r in sliced]
    cands = (
        {c.id: c for c in db.query(Candidate).filter(Candidate.id.in_(cand_ids)).all()}
        if cand_ids
        else {}
    )

    items = []
    for r in sliced:
        cand = cands.get(r.candidate_id)
        subscores = {b.criterion: b.score for b in r.breakdowns}
        expl = r.explanation_json or {}
        items.append(
            {
                "result_id": r.id,
                "candidate_id": r.candidate_id,
                "candidate_label": cand.privacy_alias if cand else r.candidate_id[:12],
                "rank": r.rank,
                "overall_score": r.overall_score,
                "score_version": r.score_version,
                "subscores": subscores,
                "weights": r.weights_json,
                "must_have_gaps": r.must_have_gaps or [],
                "matched_skills": expl.get("matched_skills", []),
                "evidence_ids": r.evidence_ids or [],
                "model_ids": r.model_ids or [],
                "index_version": run.index_version,
                "ranking_run_id": run.id,
                "warnings": r.warnings or [],
                "decision_status": r.decision_status,
                "explanation_status": r.explanation_status,
                "explanation": expl,
            }
        )

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/rankings/{run_id}/retrieval")
def get_retrieval_inspector(
    run_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
    db: Session = Depends(get_db),
):
    run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
    if not run:
        raise AppError(code="RUN_NOT_FOUND", message="Ranking run not found.", status_code=404)
    _check_run_access(run, payload, db)
    return {
        "run_id": run.id,
        "index_version": run.index_version,
        "snapshot": run.retrieval_snapshot or {},
    }


@router.get("/agents/traces/{run_id}")
def get_agent_traces(
    run_id: str,
    payload: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator", "operator")),
    db: Session = Depends(get_db),
):
    run = db.query(RankingRun).filter(RankingRun.id == run_id).first()
    if not run:
        raise AppError(code="RUN_NOT_FOUND", message="Ranking run not found.", status_code=404)

    traces = (
        db.query(AgentTrace)
        .filter(AgentTrace.run_id == run_id)
        .order_by(AgentTrace.started_at.asc())
        .all()
    )
    checkpoints = (
        db.query(RunCheckpoint)
        .filter(RunCheckpoint.run_id == run_id)
        .order_by(RunCheckpoint.created_at.asc())
        .all()
    )
    return {
        "run_id": run.id,
        "status": run.status,
        "current_state": run.current_state,
        "traces": [
            {
                "id": t.id,
                "agent_name": t.agent_name,
                "state": t.state,
                "tool_name": t.tool_name,
                "input_summary": t.input_summary,
                "output_summary": t.output_summary,
                "model_id": t.model_id,
                "started_at": t.started_at,
                "ended_at": t.ended_at,
                "status": t.status,
                "retry_count": t.retry_count,
            }
            for t in traces
        ],
        "checkpoints": [
            {
                "id": cp.id,
                "state": cp.state,
                "payload": cp.payload_json,
                "created_at": cp.created_at,
            }
            for cp in checkpoints
        ],
    }
