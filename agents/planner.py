from typing import Any, Dict


def run_planner_agent(
    job_id: str,
    requirements_confirmed: bool,
    resume_count: int,
    top_k_retrieval: int = 50,
) -> Dict[str, Any]:
    """
    Agent 1 — Planner Agent.
    Selects a permitted workflow plan. Cannot alter permissions or make hiring decisions.
    """
    if not requirements_confirmed:
        raise ValueError("Job requirements must be confirmed by a recruiter before ranking.")
    if resume_count <= 0:
        raise ValueError("No indexed resumes available for this job.")

    return {
        "agent": "PlannerAgent",
        "job_id": job_id,
        "permitted_stages": [
            "RETRIEVAL_BM25_AND_DENSE",
            "RRF_MERGED",
            "RERANKING",
            "CRITIC_VALIDATION",
            "EXPLANATION_BUILD",
            "RESULTS_READY",
        ],
        "tools": ["bm25_search", "dense_search", "rrf_merge", "cross_encoder_rerank", "build_score_breakdown", "resolve_evidence"],
        "top_k_retrieval": min(max(1, top_k_retrieval), 100),
        "human_gate_required": True,
    }
