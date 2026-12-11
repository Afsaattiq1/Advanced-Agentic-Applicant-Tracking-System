import pytest

from ai_engine.ranking.reranker import cross_encoder_rerank
from ai_engine.ranking.scorer import (
    DEFAULT_WEIGHTS,
    build_score_breakdown,
    verify_explanation_evidence,
)
from ai_engine.retrieval.bm25 import bm25_search
from ai_engine.retrieval.dense import dense_search
from ai_engine.retrieval.embeddings import embed_texts
from ai_engine.retrieval.rrf import rrf_merge


def test_bm25_reproducibility():
    docs = [
        {"candidate_id": "c1", "resume_id": "r1", "text": "Python FastAPI PostgreSQL backend engineer"},
        {"candidate_id": "c2", "resume_id": "r2", "text": "React TypeScript frontend developer"},
        {"candidate_id": "c3", "resume_id": "r3", "text": "Python Django SQL developer"},
    ]
    res1 = bm25_search("Python FastAPI", docs, top_k=10)
    res2 = bm25_search("Python FastAPI", docs, top_k=10)
    assert res1["results"] == res2["results"]
    assert res1["results"][0]["candidate_id"] == "c1"


def test_dense_search_metadata_and_ranking():
    texts = [
        "Built distributed microservices in Python and FastAPI",
        "Graphic designer using Photoshop and Illustrator",
    ]
    vecs, model_id = embed_texts(texts)
    assert model_id == "bge-m3"
    assert len(vecs[0]) == 1024

    chunks = [
        {"candidate_id": "c1", "resume_id": "r1", "chunk_id": "k1", "vector": vecs[0]},
        {"candidate_id": "c2", "resume_id": "r2", "chunk_id": "k2", "vector": vecs[1]},
    ]
    out = dense_search("Python FastAPI microservices", chunks, top_k=10)
    assert out["model_id"] == "bge-m3"
    assert out["dimensions"] == 1024
    assert out["results"][0]["candidate_id"] == "c1"


def test_rrf_merge_known_lists_and_ties():
    bm25 = [
        {"candidate_id": "c1", "resume_id": "r1", "rank": 1},
        {"candidate_id": "c2", "resume_id": "r2", "rank": 2},
        {"candidate_id": "c3", "resume_id": "r3", "rank": 3},
    ]
    dense = [
        {"candidate_id": "c2", "resume_id": "r2", "rank": 1},
        {"candidate_id": "c4", "resume_id": "r4", "rank": 2},  # single list only
        {"candidate_id": "c1", "resume_id": "r1", "rank": 3},
    ]
    merged = rrf_merge({"bm25": bm25, "dense": dense}, k=60, top_n=10)
    ids = [r["candidate_id"] for r in merged["results"]]
    # c2: 1/62 + 1/61, c1: 1/61 + 1/63 -> c2 > c1
    assert ids[0] == "c2"
    assert ids[1] == "c1"
    assert "c4" in ids
    assert "c3" in ids


def test_cross_encoder_rerank_bounded():
    cands = [
        {"candidate_id": f"c{i}", "resume_id": f"r{i}", "text": "Python FastAPI", "rrf_score": 0.02}
        for i in range(60)
    ]
    out = cross_encoder_rerank("Python FastAPI", cands, top_n=50)
    assert len(out["results"]) == 50
    assert out["model_id"] == "bge-reranker-v2-m3"


def test_score_breakdown_consistency():
    features = {
        "skill_match": 90.0,
        "experience_relevance": 80.0,
        "education_match": 100.0,
        "semantic_relevance": 85.0,
        "must_have_match": 100.0,
    }
    res = build_score_breakdown(features, DEFAULT_WEIGHTS)
    expected = round(0.35 * 90 + 0.25 * 80 + 0.10 * 100 + 0.20 * 85 + 0.10 * 100, 2)
    assert res["overall_score"] == expected
    assert sum(b["contribution"] for b in res["breakdown"]) == pytest.approx(expected, abs=0.05)


def test_evidence_verification_gate():
    stored = {"ev_1": {"id": "ev_1", "text": "Built REST APIs using FastAPI"}}
    claims = [
        {"criterion": "FastAPI", "status": "evidenced", "evidence_id": "ev_1", "quote": "Built REST APIs using FastAPI"},
        {"criterion": "Kubernetes", "status": "evidenced", "evidence_id": "ev_fake", "quote": "Managed k8s"},
    ]
    status, verified = verify_explanation_evidence(claims, stored)
    assert status == "flagged_unverified"
    assert verified[0]["status"] == "evidenced"
    assert verified[1]["status"] == "unverified_claim_removed"
