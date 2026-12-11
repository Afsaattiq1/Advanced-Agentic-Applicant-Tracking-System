# Model Card: bge-reranker-v2-m3

- **Model ID:** `bge-reranker-v2-m3`
- **Model Key:** `BAAI/bge-reranker-v2-m3`
- **Task:** Cross-Encoder Reranking (`reranking`)
- **Version / Revision:** `1.0.0-local-fallback`
- **Licence:** `Apache-2.0`
- **Owner:** Retrieval & Ranking Team
- **Cost:** Local CPU/GPU compute ($0 external API)
- **Latency:** Measured per run on bounded top-50 shortlist (fallback p95 ~115ms)
- **Fallback:** `lexical-cross-scorer-v1`

## Intended Use
Second-stage relevance reranking of the bounded RRF shortlist (default top 50).

## Prohibited / Unsupported Use
Full-corpus scanning or automated rejection without human review.

## Training Data Summary
Cross-encoder architecture scoring `(query, resume_chunk)` pairs jointly; local calibrated cross-scorer fallback when offline without GPU.

## Evaluation Numbers
Evaluated as Stage D (Hybrid + Rerank) against BM25, Dense, and Hybrid RRF.

## Known Limits
Computationally expensive; restricted strictly to top-N candidates from RRF.
