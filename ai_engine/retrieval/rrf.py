from typing import Any, Dict, List


def rrf_merge(
    ranked_lists: Dict[str, List[Dict[str, Any]]],
    k: int = 60,
    top_n: int = 50,
) -> Dict[str, Any]:
    """
    Reciprocal Rank Fusion (RRF):
      RRF_score(d) = sum over retrievers r of 1 / (k + rank_r(d))
    Uses 1-based ranks. Handles candidates in one list, multiple lists, and ties deterministically.
    """
    if k <= 0:
        raise ValueError("RRF smoothing constant k must be positive.")

    scores: Dict[str, float] = {}
    meta: Dict[str, Dict[str, Any]] = {}

    for retriever_name, items in ranked_lists.items():
        for idx, item in enumerate(items, start=1):
            cid = item["candidate_id"]
            rank = int(item.get("rank", idx))
            contrib = 1.0 / (k + rank)
            scores[cid] = scores.get(cid, 0.0) + contrib
            if cid not in meta:
                meta[cid] = {
                    "candidate_id": cid,
                    "resume_id": item.get("resume_id"),
                    "retriever_ranks": {},
                    "retriever_contributions": {},
                }
            meta[cid]["retriever_ranks"][retriever_name] = rank
            meta[cid]["retriever_contributions"][retriever_name] = round(contrib, 6)

    merged = []
    for cid, total_rrf in scores.items():
        entry = meta[cid]
        entry["rrf_score"] = round(total_rrf, 6)
        merged.append(entry)

    merged.sort(key=lambda x: (-x["rrf_score"], x["candidate_id"]))
    results = [{**item, "rank": idx} for idx, item in enumerate(merged[:top_n], start=1)]

    return {
        "results": results,
        "k": k,
        "rank_window": top_n,
        "retrievers": list(ranked_lists.keys()),
    }
