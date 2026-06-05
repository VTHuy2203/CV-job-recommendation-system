"""Ranking metrics for offline job recommendation evaluation."""

from __future__ import annotations

import math


def _as_set(items):
    return set(items or [])


def precision_at_k(predicted, relevant, k=5):
    predicted_k = list(predicted or [])[:k]
    if not predicted_k:
        return 0.0
    relevant_set = _as_set(relevant)
    hits = sum(1 for item in predicted_k if item in relevant_set)
    return hits / len(predicted_k)


def recall_at_k(predicted, relevant, k=5):
    relevant_set = _as_set(relevant)
    if not relevant_set:
        return 0.0
    predicted_k = list(predicted or [])[:k]
    hits = sum(1 for item in predicted_k if item in relevant_set)
    return hits / len(relevant_set)


def reciprocal_rank(predicted, relevant):
    relevant_set = _as_set(relevant)
    for idx, item in enumerate(predicted or [], start=1):
        if item in relevant_set:
            return 1.0 / idx
    return 0.0


def dcg_at_k(predicted, relevant, k=5):
    relevant_set = _as_set(relevant)
    score = 0.0
    for idx, item in enumerate(list(predicted or [])[:k], start=1):
        rel = 1.0 if item in relevant_set else 0.0
        score += rel / math.log2(idx + 1)
    return score


def ndcg_at_k(predicted, relevant, k=5):
    relevant_count = len(_as_set(relevant))
    if relevant_count == 0:
        return 0.0
    ideal_hits = [1] * min(k, relevant_count)
    ideal = sum(rel / math.log2(idx + 1) for idx, rel in enumerate(ideal_hits, start=1))
    if ideal == 0:
        return 0.0
    return dcg_at_k(predicted, relevant, k) / ideal


def summarize_rankings(cases, k_values=(3, 5, 10)):
    """Compute aggregate metrics.

    cases format:
    [
      {"case_id": "CV_DA_001", "predicted": ["Data Analyst"], "relevant": ["Data Analyst"]}
    ]
    """
    cases = list(cases or [])
    if not cases:
        return {"cases": 0}

    summary = {"cases": len(cases)}
    for k in k_values:
        summary[f"precision@{k}"] = round(
            sum(precision_at_k(c["predicted"], c["relevant"], k) for c in cases) / len(cases),
            4,
        )
        summary[f"recall@{k}"] = round(
            sum(recall_at_k(c["predicted"], c["relevant"], k) for c in cases) / len(cases),
            4,
        )
        summary[f"ndcg@{k}"] = round(
            sum(ndcg_at_k(c["predicted"], c["relevant"], k) for c in cases) / len(cases),
            4,
        )
    summary["mrr"] = round(
        sum(reciprocal_rank(c["predicted"], c["relevant"]) for c in cases) / len(cases),
        4,
    )
    return summary
