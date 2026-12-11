# Model Card: bge-m3

- **Model ID:** `bge-m3`
- **Model Key:** `BAAI/bge-m3`
- **Task:** Dense Embedding (`embedding`)
- **Version / Revision:** `1.0.0-local-fallback`
- **Dimensions:** `1024`
- **Licence:** `MIT`
- **Owner:** Retrieval & Ranking Team
- **Cost:** Local CPU/GPU compute ($0 external API)
- **Latency:** Measured per run in evaluation harness (fallback p95 ~42ms)
- **Fallback:** `tfidf-hash-1024-v1`

## Intended Use
First-stage semantic dense retrieval of resume chunks against structured job queries.

## Prohibited / Unsupported Use
Never use as sole hiring decision maker or to infer protected attributes.

## Training Data Summary
BAAI BGE-M3 multilingual dense/sparse/multi-vector retriever trained on large-scale multilingual pairs; local deterministic 1024-d hashed-projection fallback when offline.

## Evaluation Numbers
Evaluated on local synthetic ATS qrels (Recall@50, nDCG@10, MRR). See `docs/evaluation.md` and `GET /api/v1/evaluation/summary` for measured run outputs.

## Known Limits
Long resumes (>8192 tokens or multi-column layouts) require chunking; domain-specific acronyms benefit from BM25 fusion.
