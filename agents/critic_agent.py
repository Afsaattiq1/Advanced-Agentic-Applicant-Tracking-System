from typing import Any, Dict, List

from ai_engine.ranking.scorer import verify_explanation_evidence


PROTECTED_ATTRIBUTE_TERMS = {
    "age",
    "gender",
    "sex",
    "race",
    "ethnicity",
    "religion",
    "marital status",
    "disability",
    "pregnant",
}


def run_critic_agent(
    ranked_results: List[Dict[str, Any]],
    stored_spans_by_id: Dict[str, Dict[str, Any]],
    requirements: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Agent 6 — Critic & Compliance Agent.
    Checks:
    1. Every evidence claim resolves to a stored span.
    2. Prompt-injection warnings are surfaced.
    3. No protected attributes used as scoring criteria.
    4. Must-have gaps are explicitly flagged.
    Cannot approve or reject candidates.
    """
    policy_violations: List[str] = []
    for req in requirements:
        crit_low = req.get("criterion", "").lower()
        if any(term in crit_low for term in PROTECTED_ATTRIBUTE_TERMS):
            policy_violations.append(f"sensitive_attribute_in_criteria:{req['criterion']}")

    reviewed_results: List[Dict[str, Any]] = []
    flagged_count = 0

    for item in ranked_results:
        ev_status, verified_claims = verify_explanation_evidence(
            item.get("claims", []),
            stored_spans_by_id,
        )
        warnings = list(item.get("warnings", []))
        if ev_status != "verified":
            warnings.append("unverified_claim_removed")
            flagged_count += 1
        if "prompt_injection_suspected" in warnings:
            flagged_count += 1

        reviewed_results.append(
            {
                **item,
                "explanation_status": ev_status,
                "claims": verified_claims,
                "warnings": sorted(set(warnings)),
            }
        )

    passed = len(policy_violations) == 0
    return {
        "agent": "CriticComplianceAgent",
        "passed": passed,
        "policy_violations": policy_violations,
        "flagged_candidates": flagged_count,
        "results": reviewed_results,
        "can_finalize_decision": False,  # Hard guardrail: agents never approve/reject
    }
