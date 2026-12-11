from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from agents.critic_agent import run_critic_agent
from agents.planner import run_planner_agent
from agents.ranking_agent import run_ranking_agent
from agents.resume_extractor import run_resume_extractor_agent
from agents.retrieval_agent import run_retrieval_agent
from agents.state import (
    InvalidTransitionError,
    IterationCapExceededError,
    WorkflowStage,
    WorkflowState,
)
from agents.tools import ToolRegistry, build_default_tool_registry
from backend.app.core.security import redact_pii
from backend.app.models.entities import (
    AgentTrace,
    Candidate,
    CandidateSkill,
    Embedding,
    EvidenceSpan,
    Job,
    RankingResult,
    RankingRun,
    Resume,
    RunCheckpoint,
    ScoreBreakdown,
)
from backend.app.services.audit_service import record_audit


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _persist_checkpoint(db: Session, state: WorkflowState, payload: Dict[str, Any]) -> None:
    db.add(
        RunCheckpoint(
            run_id=state.run_id,
            state=state.current_state.value,
            payload_json=payload,
        )
    )
    run = db.query(RankingRun).filter(RankingRun.id == state.run_id).first()
    if run:
        run.current_state = state.current_state.value
    db.flush()


def _persist_trace(
    db: Session,
    run_id: str,
    agent_name: str,
    state_name: str,
    tool_name: Optional[str],
    input_summary: str,
    output_summary: str,
    model_id: Optional[str] = None,
    status: str = "completed",
    retry_count: int = 0,
) -> None:
    now = _utcnow()
    db.add(
        AgentTrace(
            run_id=run_id,
            agent_name=agent_name,
            state=state_name,
            tool_name=tool_name,
            input_summary=redact_pii(input_summary[:500]),
            output_summary=redact_pii(output_summary[:500]),
            model_id=model_id,
            started_at=now,
            ended_at=now,
            status=status,
            retry_count=retry_count,
        )
    )
    db.flush()


def execute_ranking_workflow(
    db: Session,
    run: RankingRun,
    top_k_retrieval: int = 50,
    rrf_k: int = 60,
    tools: Optional[ToolRegistry] = None,
) -> RankingRun:
    """
    Execute the explicit 6-agent state machine for a ranking run.
    Persists checkpoints, sanitized agent traces, and final ranking results.
    """
    registry = tools or build_default_tool_registry()
    job = db.query(Job).filter(Job.id == run.job_id).first()
    if not job:
        run.status = "failed"
        run.current_state = WorkflowStage.FAILED_PROCESSING.value
        run.error_message = "Job not found."
        db.commit()
        return run

    state = WorkflowState(
        job_id=job.id,
        run_id=run.id,
        actor_id=run.requested_by,
        actor_role="system_worker",
    )
    run.status = "running"
    run.started_at = _utcnow()
    db.flush()

    try:
        # 1. REQUEST_RECEIVED
        state.transition(WorkflowStage.REQUEST_RECEIVED)
        _persist_checkpoint(db, state, {"job_id": job.id})

        # Load indexed resumes for this job (or all eligible indexed resumes if job has none)
        resumes = (
            db.query(Resume)
            .filter(Resume.job_id == job.id, Resume.parse_status == "indexed")
            .all()
        )
        if not resumes:
            resumes = db.query(Resume).filter(Resume.parse_status == "indexed").all()

        # Exclude erased candidates
        active_resumes: List[Resume] = []
        for r in resumes:
            cand = db.query(Candidate).filter(Candidate.id == r.candidate_id).first()
            if cand and not cand.erased:
                active_resumes.append(r)

        state.resume_ids = [r.id for r in active_resumes]

        # 2. PLAN_CREATED (Planner Agent)
        plan = run_planner_agent(
            job_id=job.id,
            requirements_confirmed=job.requirements_confirmed,
            resume_count=len(active_resumes),
            top_k_retrieval=top_k_retrieval,
        )
        state.plan = plan
        state.transition(WorkflowStage.PLAN_CREATED)
        _persist_trace(
            db,
            run.id,
            "PlannerAgent",
            state.current_state.value,
            None,
            f"job={job.id}, resumes={len(active_resumes)}",
            f"stages={len(plan['permitted_stages'])}, top_k={plan['top_k_retrieval']}",
        )
        _persist_checkpoint(db, state, {"plan": plan})

        # 3. JOB_REQUIREMENTS_REVIEWED
        reqs_dicts = [
            {
                "id": r.id,
                "criterion": r.criterion,
                "normalized_value": r.normalized_value,
                "type": r.type,
                "importance": r.importance,
                "source_span": r.source_span,
            }
            for r in job.requirements
        ]
        state.requirements = reqs_dicts
        state.add_model("job-analyzer-rule-v1")
        state.transition(WorkflowStage.JOB_REQUIREMENTS_REVIEWED)
        _persist_trace(
            db,
            run.id,
            "JobAnalyzerAgent",
            state.current_state.value,
            None,
            f"job={job.id}",
            f"confirmed_requirements={len(reqs_dicts)}",
            model_id="job-analyzer-rule-v1",
        )

        # 4. INDEX_READY (Resume Extractor Agent verifies profiles & spans)
        ext_report = run_resume_extractor_agent(
            [
                {
                    "resume_id": r.id,
                    "parse_status": r.parse_status,
                    "ocr_used": r.ocr_used,
                    "warnings": r.warnings or [],
                }
                for r in active_resumes
            ]
        )
        for m in ext_report["models_used"]:
            state.add_model(m)
        state.transition(WorkflowStage.INDEX_READY)
        _persist_trace(
            db,
            run.id,
            "ResumeExtractorAgent",
            state.current_state.value,
            "parse_resume",
            f"resumes={len(active_resumes)}",
            f"verified={len(ext_report['verified_resume_ids'])}",
            model_id="spacy-rule-ner-v1",
        )
        _persist_checkpoint(db, state, {"verified_resumes": len(ext_report["verified_resume_ids"])})

        # Prepare retrieval corpus & candidate maps
        query_text = f"{job.title}. " + " ".join(r["criterion"] for r in reqs_dicts) + f" {job.description[:600]}"
        documents = []
        chunk_records = []
        candidate_data_by_id: Dict[str, Dict[str, Any]] = {}
        stored_spans_by_id: Dict[str, Dict[str, Any]] = {}

        for r in active_resumes:
            cid = r.candidate_id
            documents.append({"candidate_id": cid, "resume_id": r.id, "text": r.raw_text or ""})
            embs = db.query(Embedding).filter(Embedding.resume_id == r.id).all()
            for e in embs:
                if e.vector:
                    chunk_records.append(
                        {
                            "candidate_id": cid,
                            "resume_id": r.id,
                            "chunk_id": e.chunk_id,
                            "vector": e.vector,
                        }
                    )

            spans = db.query(EvidenceSpan).filter(EvidenceSpan.resume_id == r.id).all()
            span_dicts = []
            for sp in spans:
                sd = {
                    "id": sp.id,
                    "resume_id": sp.resume_id,
                    "page": sp.page,
                    "section": sp.section,
                    "text": sp.text,
                    "start_offset": sp.start_offset,
                    "end_offset": sp.end_offset,
                    "confidence": sp.confidence,
                    "extraction_method": sp.extraction_method,
                }
                span_dicts.append(sd)
                stored_spans_by_id[sp.id] = sd

            skills = db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cid).all()
            skill_dicts = [
                {
                    "original_phrase": sk.original_phrase,
                    "canonical_skill_id": sk.canonical_skill_id,
                    "canonical_name": sk.canonical_name,
                    "confidence": sk.confidence,
                    "resolved": sk.resolved,
                    "evidence_id": sk.evidence_id,
                }
                for sk in skills
            ]
            candidate_data_by_id[cid] = {
                "resume_id": r.id,
                "full_text": r.raw_text or "",
                "evidence_spans": span_dicts,
                "skills": skill_dicts,
                "warnings": list(r.warnings or []),
            }

        # 5. RETRIEVAL_BM25_AND_DENSE & RRF_MERGED (Retrieval Agent)
        ret_out = run_retrieval_agent(
            tools=registry,
            actor_role=state.actor_role,
            query_text=query_text,
            documents=documents,
            chunk_records=chunk_records,
            top_k=plan["top_k_retrieval"],
            rrf_k=rrf_k,
        )
        state.bm25_list = ret_out["bm25"]["results"]
        state.dense_list = ret_out["dense"]["results"]
        state.rrf_list = ret_out["rrf"]["results"]
        for mid in ret_out["model_ids"]:
            state.add_model(mid)

        state.transition(WorkflowStage.RETRIEVAL_BM25_AND_DENSE)
        _persist_trace(
            db,
            run.id,
            "RetrievalAgent",
            state.current_state.value,
            "bm25_search+dense_search",
            f"query_len={len(query_text)}, docs={len(documents)}",
            f"bm25={len(state.bm25_list)}, dense={len(state.dense_list)}",
            model_id=ret_out["dense"]["model_id"],
        )

        state.transition(WorkflowStage.RRF_MERGED)
        _persist_trace(
            db,
            run.id,
            "RetrievalAgent",
            state.current_state.value,
            "rrf_merge",
            f"k={rrf_k}",
            f"merged={len(state.rrf_list)}",
        )
        _persist_checkpoint(db, state, {"rrf_count": len(state.rrf_list)})

        # 6. RERANKING (Ranking Agent)
        rank_out = run_ranking_agent(
            tools=registry,
            actor_role=state.actor_role,
            query_text=query_text,
            rrf_candidates=state.rrf_list,
            candidate_data_by_id=candidate_data_by_id,
            requirements=reqs_dicts,
            top_n_rerank=min(50, plan["top_k_retrieval"]),
        )
        state.reranked_list = rank_out["results"]
        state.add_model(rank_out["rerank_model_id"])
        state.add_model(rank_out["explanation_model_id"])
        state.transition(WorkflowStage.RERANKING)
        _persist_trace(
            db,
            run.id,
            "RankingAgent",
            state.current_state.value,
            "cross_encoder_rerank+build_score_breakdown",
            f"shortlist={len(state.rrf_list)}",
            f"reranked={len(state.reranked_list)}, latency_ms={rank_out['rerank_latency_ms']}",
            model_id=rank_out["rerank_model_id"],
        )
        _persist_checkpoint(db, state, {"reranked_count": len(state.reranked_list)})

        # 7. CRITIC_VALIDATION (Critic & Compliance Agent)
        state.transition(WorkflowStage.CRITIC_VALIDATION)
        critic_out = run_critic_agent(
            ranked_results=state.reranked_list,
            stored_spans_by_id=stored_spans_by_id,
            requirements=reqs_dicts,
        )
        state.critic_report = critic_out
        _persist_trace(
            db,
            run.id,
            "CriticComplianceAgent",
            state.current_state.value,
            "resolve_evidence",
            f"candidates={len(state.reranked_list)}",
            f"passed={critic_out['passed']}, flagged={critic_out['flagged_candidates']}",
        )

        if not critic_out["passed"]:
            state.transition(WorkflowStage.VALIDATION_FAILED)
            state.transition(WorkflowStage.FAILED_VALIDATION)
            run.status = "failed"
            run.current_state = state.current_state.value
            run.error_message = "; ".join(critic_out["policy_violations"])
            run.completed_at = _utcnow()
            db.commit()
            return run

        state.transition(WorkflowStage.VALIDATION_PASSED)

        # 8. EXPLANATION_BUILD & RESULTS_READY
        state.transition(WorkflowStage.EXPLANATION_BUILD)
        _persist_trace(
            db,
            run.id,
            "RankingAgent",
            state.current_state.value,
            "resolve_evidence",
            f"verified_results={len(critic_out['results'])}",
            f"models={','.join(state.model_ids)}",
            model_id="evidence-explainer-v1",
        )

        # Persist RankingResult & ScoreBreakdown rows
        for item in critic_out["results"]:
            rr = RankingResult(
                run_id=run.id,
                candidate_id=item["candidate_id"],
                rank=item["rank"],
                overall_score=item["overall_score"],
                score_version=item["score_version"],
                weights_json=item["weights"],
                must_have_gaps=item["must_have_gaps"],
                evidence_ids=item["evidence_ids"],
                model_ids=list(state.model_ids),
                explanation_status=item["explanation_status"],
                explanation_json={
                    "claims": item["claims"],
                    "matched_skills": item["matched_skills"],
                    "rerank_score": item["rerank_score"],
                    "rerank_rank": item["rerank_rank"],
                    "rrf_rank": item["rrf_rank"],
                    "recommendation_notice": "Recommendation only — not a hiring decision.",
                },
                warnings=item["warnings"],
                decision_status="pending",
            )
            db.add(rr)
            db.flush()

            for b in item["breakdown"]:
                db.add(
                    ScoreBreakdown(
                        result_id=rr.id,
                        criterion=b["criterion"],
                        score=b["score"],
                        weight=b["weight"],
                        contribution=b["contribution"],
                        calculation_version=b["calculation_version"],
                    )
                )

        run.retrieval_snapshot = {
            "bm25": state.bm25_list[:50],
            "dense": state.dense_list[:50],
            "rrf": state.rrf_list[:50],
            "reranked": [
                {
                    "candidate_id": r["candidate_id"],
                    "rerank_rank": r["rerank_rank"],
                    "rrf_rank": r["rrf_rank"],
                    "rerank_score": r["rerank_score"],
                    "overall_score": r["overall_score"],
                    "final_rank": r["rank"],
                }
                for r in critic_out["results"][:50]
            ],
            "rrf_k": rrf_k,
            "rerank_latency_ms": rank_out["rerank_latency_ms"],
            "model_ids": list(state.model_ids),
        }

        state.transition(WorkflowStage.RESULTS_READY)
        state.transition(WorkflowStage.AUDIT_RECORDED)
        record_audit(
            db,
            actor_id=run.requested_by,
            action="RANKING_RUN_COMPLETED",
            target_type="ranking_run",
            target_id=run.id,
            metadata={"result_count": len(critic_out["results"]), "models": state.model_ids},
        )
        state.transition(WorkflowStage.COMPLETED)
        _persist_checkpoint(db, state, {"completed": True, "result_count": len(critic_out["results"])})

        run.status = "completed"
        run.current_state = state.current_state.value
        run.completed_at = _utcnow()
        db.commit()
        db.refresh(run)
        return run

    except (InvalidTransitionError, IterationCapExceededError, ValueError) as exc:
        run.status = "failed"
        run.current_state = WorkflowStage.FAILED_PROCESSING.value
        run.error_message = str(exc)
        run.completed_at = _utcnow()
        _persist_trace(
            db,
            run.id,
            "Orchestrator",
            run.current_state,
            None,
            "workflow_execution",
            str(exc),
            status="failed",
        )
        db.commit()
        return run
