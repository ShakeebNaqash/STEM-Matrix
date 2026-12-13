"""Recall and MRR for BM25, dense, and hybrid retrieval.

From the repository root, after the index is built:

    python eval/run_retrieval_baseline.py
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stemmatrix-unix" / "backend"))

from app.retrieval.index import search  # noqa: E402

CUTOFFS = (1, 3, 5, 10)
MODES = ("bm25", "dense", "hybrid")


def main() -> int:
    questions_path = ROOT / "eval" / "data" / "retrieval_questions.jsonl"
    out_path = ROOT / "eval" / "results" / "retrieval_baseline.json"
    questions = [json.loads(line) for line in questions_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report: dict[str, object] = {"questions": len(questions), "modes": {}, "hybrid_misses": []}
    hybrid_rows: list[dict[str, object]] = []
    for mode in MODES:
        latencies: list[float] = []
        ranks: list[int | None] = []
        details: list[dict[str, object]] = []
        for question in questions:
            relevant = set(question["relevant_chunk_ids"])
            started = time.perf_counter()
            hits = search(question["question"], mode=mode, k=10, retriever_k=40)
            latencies.append((time.perf_counter() - started) * 1000)
            rank = next((index for index, hit in enumerate(hits, start=1) if hit["chunk_id"] in relevant), None)
            ranks.append(rank)
            retrieved = [
                {
                    "chunk_id": hit["chunk_id"],
                    "section": hit["section"],
                    "section_title": hit["section_title"],
                    "score": hit["score"],
                    "book_id": hit["book_id"],
                }
                for hit in hits[:5]
            ]
            details.append({"question": question["question"], "rank": rank, "retrieved": retrieved})
            if mode == "hybrid":
                hybrid_rows.append(
                    {
                        "question": question["question"],
                        "section": question.get("section"),
                        "hit": rank is not None and rank <= 5,
                        "score": float(hits[0]["score"]) if hits else 0.0,
                        "retrieved": retrieved,
                    }
                )
        recalls = {str(cutoff): _recall(ranks, cutoff) for cutoff in CUTOFFS}
        mode_report = {
            "recall": recalls,
            "mrr": _mrr(ranks),
            "median_latency_ms": statistics.median(latencies) if latencies else None,
            "details": details,
        }
        report["modes"][mode] = mode_report
        print(
            f"{mode:7}  "
            + "  ".join(f"R@{cutoff} {recalls[str(cutoff)]:.3f}" for cutoff in CUTOFFS)
            + f"  MRR {_mrr(ranks):.3f}  median {mode_report['median_latency_ms']:.1f} ms"
        )
    misses = [row for row in hybrid_rows if not row["hit"]]
    report["hybrid_misses"] = misses
    report["hybrid_min_score"] = _calibrate(hybrid_rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Hybrid misses at 5: {len(misses)}")
    print(f"Chosen hybrid low-confidence threshold: {report['hybrid_min_score']}")
    print(f"Wrote {out_path}")
    return 0


def _recall(ranks: list[int | None], cutoff: int) -> float:
    if not ranks:
        return 0.0
    hits = sum(1 for rank in ranks if rank is not None and rank <= cutoff)
    return hits / len(ranks)


def _mrr(ranks: list[int | None]) -> float:
    if not ranks:
        return 0.0
    return sum((1 / rank) if rank else 0.0 for rank in ranks) / len(ranks)


def _calibrate(rows: list[dict[str, object]]) -> float:
    """Pick a fused-score cutoff that flags misses without swallowing hits."""
    scores = sorted({float(row["score"]) for row in rows})
    best_score = scores[0] if scores else 0.0
    best_objective = -10**9
    for threshold in scores:
        flagged_misses = sum(1 for row in rows if not row["hit"] and float(row["score"]) < threshold)
        flagged_hits = sum(1 for row in rows if row["hit"] and float(row["score"]) < threshold)
        objective = flagged_misses - 2 * flagged_hits
        if objective > best_objective:
            best_objective = objective
            best_score = threshold
    return best_score


if __name__ == "__main__":
    sys.exit(main())
