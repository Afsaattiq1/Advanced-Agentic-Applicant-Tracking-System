from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.app.models.entities import ModelCard, ModelRegistry

DEFAULT_MODELS: List[Dict[str, Any]] = [
    {
        "id": "bge-m3",
        "model_key": "BAAI/bge-m3",
        "version": "1.0.0-local-fallback",
        "task": "embedding",
        "licence": "MIT",
        "cost": "Local CPU/GPU compute ($0 external API)",
        "latency": "Measured per run in evaluation harness",
        "p95_latency_ms": 42.0,
        "dimensions": 1024,
        "fallback": "tfidf-hash-1024-v1",
        "owner": "Retrieval & Ranking Team",
        "active": True,
        "card": {
            "training_summary": "BAAI BGE-M3 multilingual dense/sparse/multi-vector retriever trained on large-scale multilingual pairs; local deterministic 1024-d hashed-projection fallback when offline.",
            "evaluation": "Evaluated on local synthetic ATS qrels (Recall@50, nDCG@10, MRR). See Evaluation Dashboard for measured run outputs.",
            "limitations": "Long resumes (>8192 tokens or multi-column layouts) require chunking; domain-specific acronyms benefit from BM25 fusion.",
            "intended_use": "First-stage semantic dense retrieval of resume chunks against structured job queries.",
            "prohibited_use": "Never use as sole hiring decision maker or to infer protected attributes.",
            "dataset_info": "Synthetic ATS corpus (120 resumes, 12 job descriptions)",
            "hardware_info": "Local CPU / Docker container",
            "preprocessing": "UTF-8 normalization, section-aware chunking (max 300 tokens, 50 overlap)",
            "change_history": "v1.0.0: Initial registration with 1024-d pgvector alignment.",
        },
    },
    {
        "id": "bge-reranker-v2-m3",
        "model_key": "BAAI/bge-reranker-v2-m3",
        "version": "1.0.0-local-fallback",
        "task": "reranking",
        "licence": "Apache-2.0",
        "cost": "Local CPU/GPU compute ($0 external API)",
        "latency": "Measured per run on bounded top-50 shortlist",
        "p95_latency_ms": 115.0,
        "dimensions": None,
        "fallback": "lexical-cross-scorer-v1",
        "owner": "Retrieval & Ranking Team",
        "active": True,
        "card": {
            "training_summary": "Cross-encoder architecture scoring (query, resume_chunk) pairs jointly; local calibrated cross-scorer fallback when offline without GPU.",
            "evaluation": "Evaluated as Stage D (Hybrid + Rerank) against BM25, Dense, and Hybrid RRF.",
            "limitations": "Computationally expensive; restricted strictly to top-N (default 50) candidates from RRF.",
            "intended_use": "Second-stage relevance reranking of RRF shortlist.",
            "prohibited_use": "Full-corpus scanning or automated rejection without human review.",
            "dataset_info": "Bounded top-50 candidate shortlist per job query",
            "hardware_info": "Local CPU / Docker container",
            "preprocessing": "Pairwise concatenation of structured job requirements and top candidate evidence chunks",
            "change_history": "v1.0.0: Initial registration.",
        },
    },
    {
        "id": "tesseract-ocr",
        "model_key": "tesseract-ocr/tesseract",
        "version": "5.x",
        "task": "ocr",
        "licence": "Apache-2.0",
        "cost": "Local CPU ($0)",
        "latency": "Depends on page DPI and scan count",
        "p95_latency_ms": 380.0,
        "dimensions": None,
        "fallback": "pymupdf-image-flag",
        "owner": "Ingestion & NLP Team",
        "active": True,
        "card": {
            "training_summary": "LSTM-based OCR engine (Tesseract 5) invoked only when PDF text layer is absent or below quality threshold.",
            "evaluation": "Measured on scanned subset of the 50-resume parsing golden set.",
            "limitations": "Degrades on skewed scans, low DPI (<150), or decorative fonts; low-confidence outputs are flagged.",
            "intended_use": "OCR fallback for scanned PDF resumes with page-level provenance.",
            "prohibited_use": "Silent replacement of digital text or unflagged low-confidence claims.",
            "dataset_info": "Scanned PDF subset of 50-resume golden set",
            "hardware_info": "Local CPU",
            "preprocessing": "PyMuPDF page rasterization at 200 DPI",
            "change_history": "v1.0.0: Initial registration.",
        },
    },
    {
        "id": "spacy-rule-ner-v1",
        "model_key": "ats/spacy-rule-ner",
        "version": "1.0.0",
        "task": "ner",
        "licence": "MIT",
        "cost": "Local CPU ($0)",
        "latency": "< 15ms per resume",
        "p95_latency_ms": 14.0,
        "dimensions": None,
        "fallback": None,
        "owner": "Ingestion & NLP Team",
        "active": True,
        "card": {
            "training_summary": "Deterministic section detector, entity extractor, and ESCO/custom skill normalizer preserving exact character offsets.",
            "evaluation": "Measured on 50-resume golden set (field P/R/F1, provenance coverage, skill normalization accuracy).",
            "limitations": "Unrecognized emerging skill phrases remain explicitly marked unresolved rather than guessed.",
            "intended_use": "Structured field & skill extraction with character-offset provenance.",
            "prohibited_use": "Inferring unlisted skills, dates, or protected attributes.",
            "dataset_info": "50-resume parsing golden set + ESCO/custom skills vocabulary",
            "hardware_info": "Local CPU",
            "preprocessing": "Section segmentation + regex/phrase-matcher span alignment",
            "change_history": "v1.0.0: Initial registration.",
        },
    },
    {
        "id": "job-analyzer-rule-v1",
        "model_key": "ats/job-analyzer",
        "version": "1.0.0",
        "task": "rubric_judge",
        "licence": "MIT",
        "cost": "Local CPU ($0)",
        "latency": "< 10ms per JD",
        "p95_latency_ms": 9.0,
        "dimensions": None,
        "fallback": None,
        "owner": "Agents & Compliance Team",
        "active": True,
        "card": {
            "training_summary": "Rule-based structured job requirement extractor separating must-have vs preferred criteria with source snippets.",
            "evaluation": "Validated via schema checks and recruiter confirmation gate.",
            "limitations": "Requires human recruiter review and confirmation before any ranking run.",
            "intended_use": "Drafting structured job requirements from JD text/documents.",
            "prohibited_use": "Bypassing recruiter confirmation or generating discriminatory criteria.",
            "dataset_info": "Sample job descriptions",
            "hardware_info": "Local CPU",
            "preprocessing": "Sentence splitting and requirement-section detection",
            "change_history": "v1.0.0: Initial registration.",
        },
    },
    {
        "id": "evidence-explainer-v1",
        "model_key": "ats/evidence-explainer",
        "version": "1.0.0",
        "task": "explanation",
        "licence": "MIT",
        "cost": "Local CPU ($0)",
        "latency": "< 8ms per candidate",
        "p95_latency_ms": 7.5,
        "dimensions": None,
        "fallback": None,
        "owner": "Agents & Compliance Team",
        "active": True,
        "card": {
            "training_summary": "Deterministic span-grounded explanation builder gated by evidence resolution verification.",
            "evaluation": "100% evidence span resolution check in integration and acceptance tests (AT-11).",
            "limitations": "Cannot paraphrase beyond stored evidence spans; missing criteria remain explicit gaps.",
            "intended_use": "Generating inspectable criterion-by-criterion candidate explanations.",
            "prohibited_use": "Generating ungrounded claims or automated rejection rationales.",
            "dataset_info": "Stored evidence spans",
            "hardware_info": "Local CPU",
            "preprocessing": "Span lookup and quote verification",
            "change_history": "v1.0.0: Initial registration.",
        },
    },
]


def sync_model_registry(db: Session) -> None:
    """Ensure all system models and model cards exist in the database."""
    for item in DEFAULT_MODELS:
        existing = db.query(ModelRegistry).filter(ModelRegistry.id == item["id"]).first()
        if not existing:
            existing = ModelRegistry(
                id=item["id"],
                model_key=item["model_key"],
                version=item["version"],
                task=item["task"],
                licence=item["licence"],
                cost=item["cost"],
                latency=item["latency"],
                p95_latency_ms=item["p95_latency_ms"],
                dimensions=item["dimensions"],
                fallback=item["fallback"],
                owner=item["owner"],
                active=item["active"],
            )
            db.add(existing)
            db.flush()

        card_data = item["card"]
        existing_card = db.query(ModelCard).filter(ModelCard.model_id == item["id"]).first()
        if not existing_card:
            db.add(
                ModelCard(
                    model_id=item["id"],
                    training_summary=card_data["training_summary"],
                    evaluation=card_data["evaluation"],
                    limitations=card_data["limitations"],
                    intended_use=card_data["intended_use"],
                    prohibited_use=card_data["prohibited_use"],
                    dataset_info=card_data["dataset_info"],
                    hardware_info=card_data["hardware_info"],
                    preprocessing=card_data["preprocessing"],
                    change_history=card_data["change_history"],
                    updated_at=datetime.now(timezone.utc),
                )
            )
    db.commit()


def registered_model_ids(db: Session) -> set[str]:
    return {m.id for m in db.query(ModelRegistry.id).all()}
