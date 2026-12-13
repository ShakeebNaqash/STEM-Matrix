"""Recall, MRR, and bootstrap intervals for the retrieval eval."""

from __future__ import annotations

import random
import statistics
import time

CUTOFFS = (1, 3, 5, 10)
BOOTSTRAP_SAMPLES = 1000
BOOTSTRAP_SEED = 23


def section_gold(question: dict[str, object]) -> set[str]:
    relevant = question.get("relevant_chunk_ids") or []
    acceptable = question.get("acceptable_chunk_ids") or []
    if not isinstance(relevant, list) or not isinstance(acceptable, list):
        return set()
    return {str(chunk_id) for chunk_id in [*relevant, *acceptable]}


def answer_gold(question: dict[str, object]) -> set[str]:
    raw = question.get("answer_chunk_ids") or []
    if not isinstance(raw, list):
        return set()
    return {str(chunk_id) for chunk_id in raw}


def first_rank(hits: list[dict[str, object]], gold: set[str]) -> int | None:
    if not gold:
        return None
    for index, hit in enumerate(hits, start=1):
        if str(hit["chunk_id"]) in gold:
            return index
    return None


def recall(ranks: list[int | None], cutoff: int) -> float:
    if not ranks:
        return 0.0
    hits = sum(1 for rank in ranks if rank is not None and rank <= cutoff)
    return hits / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    if not ranks:
        return 0.0
    return sum((1.0 / rank) if rank else 0.0 for rank in ranks) / len(ranks)


def percentile(sorted_values: list[float], fraction: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = (len(sorted_values) - 1) * fraction
    low = int(position)
    high = min(low + 1, len(sorted_values) - 1)
    weight = position - low
    return sorted_values[low] * (1.0 - weight) + sorted_values[high] * weight


def _ci(samples: list[float]) -> list[float]:
    ordered = sorted(samples)
    return [percentile(ordered, 0.025), percentile(ordered, 0.975)]


def metric_block(ranks: list[int | None], samples_by_cutoff: dict[int, list[float]], mrr_samples: list[float]) -> dict[str, object]:
    return {
        "recall": {
            str(cutoff): {"value": recall(ranks, cutoff), "ci95": _ci(samples_by_cutoff[cutoff])}
            for cutoff in CUTOFFS
        },
        "mrr": {"value": mrr(ranks), "ci95": _ci(mrr_samples)},
    }


def bootstrap_blocks(
    section_ranks: list[int | None],
    answer_ranks: list[int | None],
    *,
    samples: int = BOOTSTRAP_SAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[dict[str, object], dict[str, object]]:
    count = len(section_ranks)
    if count != len(answer_ranks):
        raise ValueError("Section and answer rank lists must be the same length")
    rng = random.Random(seed)
    section_by_cutoff = {cutoff: [] for cutoff in CUTOFFS}
    answer_by_cutoff = {cutoff: [] for cutoff in CUTOFFS}
    section_mrr: list[float] = []
    answer_mrr: list[float] = []
    for _ in range(samples):
        draw = [rng.randrange(count) for _ in range(count)] if count else []
        section_draw = [section_ranks[index] for index in draw]
        answer_draw = [answer_ranks[index] for index in draw]
        for cutoff in CUTOFFS:
            section_by_cutoff[cutoff].append(recall(section_draw, cutoff))
            answer_by_cutoff[cutoff].append(recall(answer_draw, cutoff))
        section_mrr.append(mrr(section_draw))
        answer_mrr.append(mrr(answer_draw))
    return (
        metric_block(section_ranks, section_by_cutoff, section_mrr),
        metric_block(answer_ranks, answer_by_cutoff, answer_mrr),
    )


def median_ms(latencies: list[float]) -> float | None:
    if not latencies:
        return None
    return float(statistics.median(latencies))


def timed_search(search, question: str, **kwargs: object) -> tuple[list[dict[str, object]], float]:
    started = time.perf_counter()
    hits = search(question, **kwargs)
    return hits, (time.perf_counter() - started) * 1000.0
