import math
import re
from collections import Counter
from typing import Any, Dict, List


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9_+#.]+", text.lower())


def bm25_search(
    query: str,
    documents: List[Dict[str, Any]],
    top_k: int = 50,
    k1: float = 1.5,
    b: float = 0.75,
    corpus_version: str = "resume-index-v1",
) -> Dict[str, Any]:
    """
    Sparse Okapi BM25 retrieval over candidate resume texts.
    documents: [{"candidate_id": str, "resume_id": str, "text": str}]
    """
    q_tokens = tokenize(query)
    if not documents or not q_tokens:
        return {
            "results": [],
            "tokenizer": "alnum_plus_v1",
            "params": {"k1": k1, "b": b},
            "corpus_version": corpus_version,
        }

    doc_tokens = [tokenize(d.get("text", "")) for d in documents]
    N = len(doc_tokens)
    avgdl = sum(len(dt) for dt in doc_tokens) / max(N, 1)

    df: Counter[str] = Counter()
    tfs: List[Counter[str]] = []
    for dt in doc_tokens:
        c = Counter(dt)
        tfs.append(c)
        for term in c.keys():
            df[term] += 1

    scored = []
    for idx, doc in enumerate(documents):
        dl = len(doc_tokens[idx])
        tf_map = tfs[idx]
        score = 0.0
        for term in q_tokens:
            n_q = df.get(term, 0)
            if n_q == 0:
                continue
            idf = math.log((N - n_q + 0.5) / (n_q + 0.5) + 1.0)
            f = tf_map.get(term, 0)
            if f > 0:
                denom = f + k1 * (1.0 - b + b * (dl / max(avgdl, 1e-9)))
                score += idf * ((f * (k1 + 1.0)) / max(denom, 1e-9))

        scored.append(
            {
                "candidate_id": doc["candidate_id"],
                "resume_id": doc["resume_id"],
                "score": round(score, 6),
            }
        )

    scored.sort(key=lambda x: (-x["score"], x["candidate_id"]))
    results = []
    for rank_idx, item in enumerate(scored[:top_k], start=1):
        results.append({**item, "rank": rank_idx})

    return {
        "results": results,
        "tokenizer": "alnum_plus_v1",
        "params": {"k1": k1, "b": b},
        "corpus_version": corpus_version,
    }
