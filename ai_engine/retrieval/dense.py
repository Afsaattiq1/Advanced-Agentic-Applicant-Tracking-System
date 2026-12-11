from typing import Any, Dict, List

from ai_engine.retrieval.embeddings import (
    EMBEDDING_DIMENSIONS,
    INDEX_VERSION,
    cosine_similarity,
    embed_texts,
)


def dense_search(
    query: str,
    chunk_records: List[Dict[str, Any]],
    top_k: int = 50,
    index_version: str = INDEX_VERSION,
) -> Dict[str, Any]:
    """
    Dense vector similarity retrieval over candidate resume chunks.
    Aggregates chunk similarities per candidate using max-sim pooling.
    chunk_records: [{"candidate_id": str, "resume_id": str, "chunk_id": str, "vector": List[float]}]
    """
    if not query.strip() or not chunk_records:
        return {
            "results": [],
            "model_id": "bge-m3",
            "dimensions": EMBEDDING_DIMENSIONS,
            "chunking_method": "word_window_120_overlap_25",
            "index_version": index_version,
        }

    q_vecs, model_id = embed_texts([query])
    q_vec = q_vecs[0]

    best_per_candidate: Dict[str, Dict[str, Any]] = {}
    for rec in chunk_records:
        vec = rec.get("vector")
        if not vec:
            continue
        sim = cosine_similarity(q_vec, vec)
        cid = rec["candidate_id"]
        if cid not in best_per_candidate or sim > best_per_candidate[cid]["score"]:
            best_per_candidate[cid] = {
                "candidate_id": cid,
                "resume_id": rec["resume_id"],
                "score": round(sim, 6),
            }

    ranked = sorted(
        best_per_candidate.values(),
        key=lambda x: (-x["score"], x["candidate_id"]),
    )[:top_k]

    results = [{**item, "rank": idx} for idx, item in enumerate(ranked, start=1)]
    return {
        "results": results,
        "model_id": model_id,
        "dimensions": EMBEDDING_DIMENSIONS,
        "chunking_method": "word_window_120_overlap_25",
        "index_version": index_version,
    }
