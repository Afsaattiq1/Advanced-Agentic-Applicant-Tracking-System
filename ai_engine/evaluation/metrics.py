import math
import random
from typing import Dict, List, Tuple


def recall_at_k(ranked_ids: List[str], relevant_ids: set[str], k: int = 50) -> float:
    if not relevant_ids:
        return 0.0
    hits = sum(1 for doc_id in ranked_ids[:k] if doc_id in relevant_ids)
    return hits / len(relevant_ids)


def mrr_at_k(ranked_ids: List[str], relevant_ids: set[str], k: int = 50) -> float:
    for idx, doc_id in enumerate(ranked_ids[:k], start=1):
        if doc_id in relevant_ids:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(ranked_ids: List[str], relevance_grades: Dict[str, int], k: int = 10) -> float:
    def dcg(ids: List[str]) -> float:
        val = 0.0
        for idx, doc_id in enumerate(ids[:k], start=1):
            rel = relevance_grades.get(doc_id, 0)
            if rel > 0:
                val += (2**rel - 1) / math.log2(idx + 1)
        return val

    actual = dcg(ranked_ids)
    ideal_ids = sorted(relevance_grades.keys(), key=lambda d: relevance_grades[d], reverse=True)
    ideal = dcg(ideal_ids)
    return actual / ideal if ideal > 0 else 0.0


def cohens_kappa(labels_a: List[int], labels_b: List[int]) -> float:
    if not labels_a or len(labels_a) != len(labels_b):
        return 0.0
    n = len(labels_a)
    po = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n
    cats = set(labels_a) | set(labels_b)
    pe = sum((labels_a.count(c) / n) * (labels_b.count(c) / n) for c in cats)
    if pe >= 1.0:
        return 1.0
    return (po - pe) / (1.0 - pe)


def paired_bootstrap_ci(
    scores: List[float],
    n_resamples: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """Returns (mean, lower_ci, upper_ci)."""
    if not scores:
        return 0.0, 0.0, 0.0
    rng = random.Random(seed)
    n = len(scores)
    mean_val = sum(scores) / n
    means = []
    for _ in range(n_resamples):
        sample = [scores[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo_idx = max(0, int((alpha / 2.0) * n_resamples))
    hi_idx = min(n_resamples - 1, int((1.0 - alpha / 2.0) * n_resamples))
    return round(mean_val, 4), round(means[lo_idx], 4), round(means[hi_idx], 4)


def paired_permutation_test(
    baseline: List[float],
    treatment: List[float],
    n_permutations: int = 2000,
    seed: int = 42,
) -> Dict[str, float]:
    """Two-sided paired randomization test over per-query metric values."""
    if not baseline or len(baseline) != len(treatment):
        return {"diff": 0.0, "p_value": 1.0}
    rng = random.Random(seed)
    diffs = [t - b for b, t in zip(baseline, treatment)]
    obs_diff = sum(diffs) / len(diffs)
    extreme = 0
    for _ in range(n_permutations):
        perm = [d if rng.random() < 0.5 else -d for d in diffs]
        if abs(sum(perm) / len(perm)) >= abs(obs_diff):
            extreme += 1
    p_val = (extreme + 1) / (n_permutations + 1)
    return {"diff": round(obs_diff, 4), "p_value": round(p_val, 4)}
