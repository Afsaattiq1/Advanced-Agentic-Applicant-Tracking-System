from typing import Any, Dict, List

from agents.tools import ToolRegistry


def run_retrieval_agent(
    tools: ToolRegistry,
    actor_role: str,
    query_text: str,
    documents: List[Dict[str, Any]],
    chunk_records: List[Dict[str, Any]],
    top_k: int = 50,
    rrf_k: int = 60,
) -> Dict[str, Any]:
    """
    Agent 4 — Retrieval Agent.
    Calls deterministic BM25, dense search, and RRF tools.
    Logs retriever versions, params, and RRF configuration.
    """
    bm25_out = tools.call(
        "bm25_search",
        actor_role,
        query=query_text,
        documents=documents,
        top_k=top_k,
    )
    dense_out = tools.call(
        "dense_search",
        actor_role,
        query=query_text,
        chunk_records=chunk_records,
        top_k=top_k,
    )
    rrf_out = tools.call(
        "rrf_merge",
        actor_role,
        ranked_lists={
            "bm25": bm25_out["results"],
            "dense": dense_out["results"],
        },
        k=rrf_k,
        top_n=top_k,
    )
    return {
        "agent": "RetrievalAgent",
        "bm25": bm25_out,
        "dense": dense_out,
        "rrf": rrf_out,
        "model_ids": [dense_out["model_id"]],
    }
