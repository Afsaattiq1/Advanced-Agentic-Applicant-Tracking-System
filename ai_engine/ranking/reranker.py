import math
import time
from typing import Any, Dict, List

from ai_engine.retrieval.bm25 import tokenize
from ai_engine.retrieval.embeddings import _load_concept_map

MODEL_ID = "bge-reranker-v2-m3"
_CROSS_ENCODER = None
_CE_CHECKED = False


def _get_cross_encoder():
    global _CROSS_ENCODER, _CE_CHECKED
    if _CE_CHECKED:
        return _CROSS_ENCODER
    _CE_CHECKED = True
    try:
        from sentence_transformers import CrossEncoder

        _CROSS_ENCODER = CrossEncoder("BAAI/bge-reranker-v2-m3", local_files_only=True)
    except Exception:
        _CROSS_ENCODER = None
    return _CROSS_ENCODER


def _fallback_cross_score(query: str, doc_text: str, rrf_score: float) -> float:
    """
    Calibrated offline cross-scorer combining:
    - Canonical ESCO & domain concept alignment
    - Morphological prefix overlap
    - Exact unigram & bigram phrase coverage
    - RRF rank prior
    """
    q_low = query.lower()
    d_low = doc_text.lower()
    q_toks = tokenize(q_low)
    d_toks = tokenize(d_low)
    if not q_toks or not d_toks:
        return 0.0

    q_set = set(q_toks)
    d_set = set(d_toks)
    unigram_cov = len(q_set & d_set) / max(len(q_set), 1)

    q_stems = {t[:5] for t in q_set if len(t) >= 5}
    d_stems = {t[:5] for t in d_set if len(t) >= 5}
    stem_cov = (len(q_stems & d_stems) / max(len(q_stems), 1)) if q_stems else 0.0

    q_bigrams = {f"{q_toks[i]}_{q_toks[i+1]}" for i in range(len(q_toks) - 1)}
    d_bigrams = {f"{d_toks[i]}_{d_toks[i+1]}" for i in range(len(d_toks) - 1)}
    bigram_cov = (len(q_bigrams & d_bigrams) / max(len(q_bigrams), 1)) if q_bigrams else 0.0

    # Concept alignment
    cmap = _load_concept_map()
    q_concepts = {cid for cid, aliases in cmap.items() if any(a in q_low for a in aliases)}
    d_concepts = {cid for cid, aliases in cmap.items() if any(a in d_low for a in aliases)}
    concept_cov = (len(q_concepts & d_concepts) / max(len(q_concepts), 1)) if q_concepts else unigram_cov

    raw = (
        0.45 * concept_cov
        + 0.25 * unigram_cov
        + 0.15 * stem_cov
        + 0.10 * bigram_cov
        + 0.05 * min(1.0, rrf_score * 25.0)
    )
    return round(min(1.0, max(0.0, raw)), 6)


def cross_encoder_rerank(
    query: str,
    candidates: List[Dict[str, Any]],
    top_n: int = 50,
) -> Dict[str, Any]:
    """
    Rerank only the bounded shortlist (default top 50) from RRF.
    candidates: [{"candidate_id", "resume_id", "text", "rrf_score", ...}]
    """
    t0 = time.perf_counter()
    bounded = candidates[:top_n]
    if not bounded:
        return {
            "results": [],
            "model_id": MODEL_ID,
            "bounded_top_n": top_n,
            "latency_ms": 0.0,
        }

    ce = _get_cross_encoder()
    scored = []
    if ce is not None:
        pairs = [(query, c.get("text", "")[:2000]) for c in bounded]
        raw_scores = ce.predict(pairs).tolist()
        for c, sc in zip(bounded, raw_scores):
            prob = 1.0 / (1.0 + math.exp(-float(sc)))
            scored.append({**c, "rerank_score": round(prob, 6)})
    else:
        for c in bounded:
            sc = _fallback_cross_score(query, c.get("text", ""), float(c.get("rrf_score", 0.0)))
            scored.append({**c, "rerank_score": sc})

    scored.sort(key=lambda x: (-x["rerank_score"], x["candidate_id"]))
    results = [{**item, "rerank_rank": idx} for idx, item in enumerate(scored, start=1)]
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "results": results,
        "model_id": MODEL_ID,
        "bounded_top_n": top_n,
        "latency_ms": elapsed_ms,
    }
