from typing import Any, Dict, List

from agents.tools import ToolRegistry
from ai_engine.ranking.scorer import compute_candidate_features


def run_ranking_agent(
    tools: ToolRegistry,
    actor_role: str,
    query_text: str,
    rrf_candidates: List[Dict[str, Any]],
    candidate_data_by_id: Dict[str, Dict[str, Any]],
    requirements: List[Dict[str, Any]],
    top_n_rerank: int = 50,
) -> Dict[str, Any]:
    """
    Agent 5 — Ranking Agent.
    Applies bounded cross-encoder reranking and deterministic versioned score breakdown.
    """
    rerank_inputs = []
    for c in rrf_candidates[:top_n_rerank]:
        cid = c["candidate_id"]
        cdata = candidate_data_by_id.get(cid, {})
        rerank_inputs.append(
            {
                **c,
                "text": cdata.get("full_text", ""),
            }
        )

    rerank_out = tools.call(
        "cross_encoder_rerank",
        actor_role,
        query=query_text,
        candidates=rerank_inputs,
        top_n=top_n_rerank,
    )

    ranked_results: List[Dict[str, Any]] = []
    for item in rerank_out["results"]:
        cid = item["candidate_id"]
        cdata = candidate_data_by_id.get(cid, {})
        feats = compute_candidate_features(
            requirements=requirements,
            candidate_skills=cdata.get("skills", []),
            evidence_spans=cdata.get("evidence_spans", []),
            rerank_score=item["rerank_score"],
            full_text=cdata.get("full_text", ""),
        )
        score_obj = tools.call(
            "build_score_breakdown",
            actor_role,
            features=feats["features"],
        )
        ranked_results.append(
            {
                "candidate_id": cid,
                "resume_id": item.get("resume_id"),
                "rerank_score": item["rerank_score"],
                "rerank_rank": item["rerank_rank"],
                "rrf_rank": item.get("rank"),
                "overall_score": score_obj["overall_score"],
                "score_version": score_obj["score_version"],
                "subscores": score_obj["subscores"],
                "weights": score_obj["weights"],
                "breakdown": score_obj["breakdown"],
                "matched_skills": feats["matched_skills"],
                "must_have_gaps": feats["must_have_gaps"],
                "evidence_ids": feats["evidence_ids"],
                "claims": feats["claims"],
                "warnings": cdata.get("warnings", []),
            }
        )

    # Sort final shortlist by deterministic overall_score descending
    ranked_results.sort(key=lambda x: (-x["overall_score"], x["candidate_id"]))
    for idx, r in enumerate(ranked_results, start=1):
        r["rank"] = idx

    return {
        "agent": "RankingAgent",
        "results": ranked_results,
        "rerank_model_id": rerank_out["model_id"],
        "rerank_latency_ms": rerank_out["latency_ms"],
        "explanation_model_id": "evidence-explainer-v1",
    }
