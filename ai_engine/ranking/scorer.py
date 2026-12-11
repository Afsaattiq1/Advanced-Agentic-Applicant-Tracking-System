import re
from typing import Any, Dict, List

SCORE_VERSION = "weights-v1"
DEFAULT_WEIGHTS: Dict[str, float] = {
    "skill_match": 0.35,
    "experience_relevance": 0.25,
    "education_match": 0.10,
    "semantic_relevance": 0.20,
    "must_have_match": 0.10,
}


def build_score_breakdown(
    features: Dict[str, float],
    weights: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    """
    Deterministic versioned score calculation on common 0-100 scale.
    S = 0.35*skill + 0.25*experience + 0.10*education + 0.20*semantic + 0.10*must_have
    """
    w = weights or DEFAULT_WEIGHTS
    weight_sum = sum(w.values())
    if abs(weight_sum - 1.0) > 1e-4:
        raise ValueError(f"Weights must sum to 1.0 (got {weight_sum}).")

    subscores: Dict[str, float] = {}
    breakdown: List[Dict[str, Any]] = []
    total = 0.0

    for criterion, weight in w.items():
        val = max(0.0, min(100.0, float(features.get(criterion, 0.0))))
        contrib = round(val * weight, 2)
        subscores[criterion] = round(val, 2)
        breakdown.append(
            {
                "criterion": criterion,
                "score": round(val, 2),
                "weight": weight,
                "contribution": contrib,
                "calculation_version": SCORE_VERSION,
            }
        )
        total += val * weight

    return {
        "overall_score": round(total, 2),
        "score_version": SCORE_VERSION,
        "subscores": subscores,
        "weights": dict(w),
        "breakdown": breakdown,
    }


def compute_candidate_features(
    requirements: List[Dict[str, Any]],
    candidate_skills: List[Dict[str, Any]],
    evidence_spans: List[Dict[str, Any]],
    rerank_score: float,
    full_text: str,
) -> Dict[str, Any]:
    """
    Compute deterministic 0-100 subscores and resolve real evidence IDs.
    Unknown info is never auto-penalized as 'does not have'; missing must-haves are explicitly flagged.
    """
    cand_canon = {
        (s.get("canonical_name") or s.get("original_phrase", "")).lower(): s
        for s in candidate_skills
    }
    low_text = full_text.lower()

    skill_reqs = [r for r in requirements if r["type"] == "skill"]
    must_reqs = [r for r in requirements if r["importance"] == "must_have"]
    exp_reqs = [r for r in requirements if r["type"] == "experience"]
    edu_reqs = [r for r in requirements if r["type"] == "education"]

    matched_skills: List[str] = []
    must_have_gaps: List[str] = []
    evidence_ids: List[str] = []
    claim_items: List[Dict[str, Any]] = []

    def _find_span_for_term(term: str) -> Dict[str, Any] | None:
        tl = term.lower()
        for sp in evidence_spans:
            if tl in sp["text"].lower():
                return sp
        return None

    for req in requirements:
        crit = req["criterion"]
        crit_low = crit.lower()
        matched = False
        matched_span = None

        if req["type"] == "skill":
            if crit_low in cand_canon:
                matched = True
                ev_id = cand_canon[crit_low].get("evidence_id")
                matched_span = next((s for s in evidence_spans if s["id"] == ev_id), None)
            if not matched_span:
                matched_span = _find_span_for_term(crit)
                if matched_span:
                    matched = True
        else:
            # Experience / education / other: look for evidence span overlap
            tokens = [t for t in re.findall(r"[a-z0-9]+", crit_low) if len(t) > 2]
            for sp in evidence_spans:
                sp_low = sp["text"].lower()
                if tokens and sum(1 for t in tokens if t in sp_low) >= max(1, len(tokens) // 2):
                    matched = True
                    matched_span = sp
                    break

        if matched and matched_span:
            if req["type"] == "skill":
                matched_skills.append(crit)
            if matched_span["id"] not in evidence_ids:
                evidence_ids.append(matched_span["id"])
            claim_items.append(
                {
                    "criterion": crit,
                    "importance": req["importance"],
                    "status": "evidenced",
                    "evidence_id": matched_span["id"],
                    "quote": matched_span["text"],
                    "page": matched_span["page"],
                    "section": matched_span["section"],
                    "confidence": matched_span["confidence"],
                }
            )
        else:
            if req["importance"] == "must_have":
                must_have_gaps.append(f"{crit} evidence not found")
            claim_items.append(
                {
                    "criterion": crit,
                    "importance": req["importance"],
                    "status": "not_evidenced",
                    "evidence_id": None,
                    "quote": None,
                    "page": None,
                    "section": None,
                    "confidence": None,
                }
            )

    skill_score = (
        (sum(1 for r in skill_reqs if r["criterion"] in matched_skills) / len(skill_reqs)) * 100.0
        if skill_reqs
        else 75.0
    )
    exp_hits = sum(
        1
        for c in claim_items
        if c["status"] == "evidenced"
        and any(r["criterion"] == c["criterion"] and r["type"] == "experience" for r in exp_reqs)
    )
    exp_score = (
        (exp_hits / len(exp_reqs)) * 100.0
        if exp_reqs
        else (80.0 if any(sp["section"] == "experience" for sp in evidence_spans) else 50.0)
    )
    edu_hits = sum(
        1
        for c in claim_items
        if c["status"] == "evidenced"
        and any(r["criterion"] == c["criterion"] and r["type"] == "education" for r in edu_reqs)
    )
    # Missing education info = unknown (neutral 50), not automatic 0
    edu_score = (
        (edu_hits / len(edu_reqs)) * 100.0
        if edu_reqs
        else (80.0 if any(sp["section"] == "education" for sp in evidence_spans) else 50.0)
    )
    semantic_score = round(min(100.0, max(0.0, rerank_score * 100.0)), 2)
    must_have_met = len(must_reqs) - len(must_have_gaps)
    must_have_score = (must_have_met / len(must_reqs)) * 100.0 if must_reqs else 100.0

    # Ensure at least one stored span is attached if candidate has spans
    if not evidence_ids and evidence_spans:
        evidence_ids.append(evidence_spans[0]["id"])

    return {
        "features": {
            "skill_match": round(skill_score, 2),
            "experience_relevance": round(exp_score, 2),
            "education_match": round(edu_score, 2),
            "semantic_relevance": semantic_score,
            "must_have_match": round(must_have_score, 2),
        },
        "matched_skills": matched_skills,
        "must_have_gaps": must_have_gaps,
        "evidence_ids": evidence_ids,
        "claims": claim_items,
    }


def verify_explanation_evidence(
    claims: List[Dict[str, Any]],
    stored_spans_by_id: Dict[str, Dict[str, Any]],
) -> tuple[str, List[Dict[str, Any]]]:
    """
    Evidence resolution gate (B6):
    Any claim citing an evidence_id that does not resolve to a stored span,
    or quoting text not in that stored span, is rejected/downgraded.
    """
    verified_claims: List[Dict[str, Any]] = []
    all_valid = True
    for c in claims:
        if c["status"] == "evidenced":
            ev_id = c.get("evidence_id")
            span = stored_spans_by_id.get(ev_id) if ev_id else None
            if not span or (c.get("quote") and c["quote"] not in span["text"]):
                all_valid = False
                verified_claims.append(
                    {
                        **c,
                        "status": "unverified_claim_removed",
                        "evidence_id": None,
                        "quote": None,
                    }
                )
                continue
        verified_claims.append(c)
    return ("verified" if all_valid else "flagged_unverified"), verified_claims
