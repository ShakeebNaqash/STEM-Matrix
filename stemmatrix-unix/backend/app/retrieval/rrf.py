"""Reciprocal Rank Fusion.

A document at 1-based rank ``r`` in a retriever adds ``1 / (k + r)``.
A retriever that did not return the document adds nothing.
"""

from __future__ import annotations


def reciprocal_rank_fusion(
    rankings: dict[str, list[str]],
    *,
    k: int = 60,
    weights: dict[str, float] | None = None,
) -> list[tuple[str, float, dict[str, int]]]:
    if k < 1:
        raise ValueError("RRF k must be at least 1")
    scores: dict[str, float] = {}
    ranks: dict[str, dict[str, int]] = {}
    for name, ranking in rankings.items():
        weight = 1.0 if weights is None else float(weights.get(name, 1.0))
        seen: set[str] = set()
        for position, doc_id in enumerate(ranking, start=1):
            if doc_id in seen:
                continue
            seen.add(doc_id)
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + position)
            ranks.setdefault(doc_id, {})[name] = position
    ordered = sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))
    return [(doc_id, scores[doc_id], ranks[doc_id]) for doc_id in ordered]
