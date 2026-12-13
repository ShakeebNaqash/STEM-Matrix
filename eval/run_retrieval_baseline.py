"""Section-hit and answer-chunk-hit metrics for BM25, dense, and hybrid search.

A section hit is any relevant or acceptable chunk. An answer-chunk hit is one of
the labeled formula or definition chunks. Negative questions stay out of both.

    python eval/run_retrieval_baseline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stemmatrix-unix" / "backend"))
sys.path.insert(0, str(ROOT / "eval"))

from app.retrieval.index import index_nbytes, search  # noqa: E402
from retrieval_metrics import (  # noqa: E402
    answer_gold,
    bootstrap_blocks,
    first_rank,
    median_ms,
    section_gold,
    timed_search,
)

MODES = ("bm25", "dense", "hybrid")
RESULTS = ROOT / "eval" / "results" / "retrieval_baseline.json"


def evaluate_mode(
    positives: list[dict[str, object]],
    *,
    mode: str,
    directory: Path | None = None,
    dense_weight: float = 1.0,
    rerank: bool = False,
) -> dict[str, object]:
    section_ranks: list[int | None] = []
    answer_ranks: list[int | None] = []
    latencies: list[float] = []
    misses: list[dict[str, object]] = []
    for question in positives:
        hits, elapsed = timed_search(
            search,
            str(question["question"]),
            mode=mode,
            k=10,
            retriever_k=40,
            directory=directory,
            dense_weight=dense_weight,
            rerank=rerank,
        )
        latencies.append(elapsed)
        section_rank = first_rank(hits, section_gold(question))
        answer_rank = first_rank(hits, answer_gold(question))
        section_ranks.append(section_rank)
        answer_ranks.append(answer_rank)
        if mode == "hybrid" and (section_rank is None or section_rank > 5):
            misses.append(
                {
                    "question": question["question"],
                    "section": question.get("section"),
                    "section_rank": section_rank,
                    "answer_rank": answer_rank,
                    "top": [
                        {
                            "chunk_id": hit["chunk_id"],
                            "section": hit.get("section"),
                            "section_title": hit.get("section_title"),
                            "score": hit.get("score"),
                            "dense_score": hit.get("dense_score"),
                        }
                        for hit in hits[:5]
                    ],
                }
            )
    section_block, answer_block = bootstrap_blocks(section_ranks, answer_ranks)
    return {
        "mode": mode,
        "median_latency_ms": median_ms(latencies),
        "section": section_block,
        "answer": answer_block,
        "section_ranks": section_ranks,
        "answer_ranks": answer_ranks,
        "hybrid_misses_at_5": misses,
    }


def format_ci(block: dict[str, object], key: str) -> str:
    if key == "mrr":
        metric = block["mrr"]
    else:
        recall = block["recall"]
        if not isinstance(recall, dict):
            return ""
        metric = recall[key]
    if not isinstance(metric, dict):
        return ""
    low, high = metric["ci95"]
    return f"{float(metric['value']):.3f} ({float(low):.3f}-{float(high):.3f})"


def print_row(name: str, row: dict[str, object]) -> None:
    latency = row["median_latency_ms"]
    latency_text = "n/a" if latency is None else f"{float(latency):.1f} ms"
    for kind in ("section", "answer"):
        block = row[kind]
        if not isinstance(block, dict):
            continue
        print(
            f"{name:22} {row['mode']:7} {kind:8} "
            + "  ".join(f"R@{cutoff} {format_ci(block, str(cutoff))}" for cutoff in (1, 3, 5, 10))
            + f"  MRR {format_ci(block, 'mrr')}  {latency_text}"
        )


def section_inventory() -> dict[str, object]:
    chunks_path = ROOT / "corpus" / "processed" / "chunks.jsonl"
    held_path = ROOT / "eval" / "data" / "heldout_sections.json"
    sections: dict[str, set[str]] = {}
    indexed: dict[str, set[str]] = {}
    for line in chunks_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        book_id = str(row["book_id"])
        number = str(row["section_number"])
        sections.setdefault(book_id, set()).add(number)
        if row.get("in_retrieval_index") is True:
            indexed.setdefault(book_id, set()).add(number)
    held_payload = json.loads(held_path.read_text(encoding="utf-8"))
    held_raw = held_payload.get("generation_eval")
    if held_raw is None:
        held_raw = held_payload.get("sections", [])
    held = {(str(item["book_id"]), str(item["section_number"])) for item in held_raw}
    books: list[dict[str, object]] = []
    total = 0
    total_held = 0
    missing_from_index: list[str] = []
    for book_id in sorted(sections):
        numbers = sections[book_id]
        held_count = sum(1 for number in numbers if (book_id, number) in held)
        indexed_numbers = indexed.get(book_id, set())
        for number in numbers:
            if number not in indexed_numbers:
                missing_from_index.append(f"{book_id} {number}")
        for book, number in held:
            if book == book_id and number not in indexed_numbers:
                missing_from_index.append(f"heldout {book} {number}")
        books.append(
            {
                "book_id": book_id,
                "sections": len(numbers),
                "indexed_sections": len(indexed_numbers),
                "heldout_sections": held_count,
                "available_for_finetune": len(numbers) - held_count,
            }
        )
        total += len(numbers)
        total_held += held_count
    available = total - total_held
    return {
        "books": books,
        "sections": total,
        "heldout_sections": total_held,
        "available_for_finetune": available,
        "available_share": available / total if total else 0.0,
        "heldout_missing_from_index": missing_from_index,
    }


def main() -> int:
    questions_path = ROOT / "eval" / "data" / "retrieval_questions.jsonl"
    questions = [json.loads(line) for line in questions_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    positives = [question for question in questions if not question.get("negative")]
    negatives = [question for question in questions if question.get("negative")]
    unsure = sum(1 for question in positives if question.get("answer_confidence") == "unsure")
    rows: list[dict[str, object]] = []
    misses: list[dict[str, object]] = []
    for mode in MODES:
        row = evaluate_mode(positives, mode=mode)
        row["name"] = "baseline"
        misses = list(row["hybrid_misses_at_5"]) if mode == "hybrid" else misses
        print_row("baseline", row)
        rows.append(row)
    inventory = section_inventory()
    report = {
        "positive_questions": len(positives),
        "negative_questions": len(negatives),
        "answer_chunks_unsure": unsure,
        "bootstrap": {"samples": 1000, "seed": 23, "interval": "percentile 2.5 and 97.5"},
        "section_hit": "relevant_chunk_ids union acceptable_chunk_ids",
        "answer_hit": "answer_chunk_ids",
        "rows": rows,
        "hybrid_misses_at_5": misses,
        "index_bytes": index_nbytes(),
        "sections": inventory,
    }
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Hybrid section misses at 5: {len(misses)}")
    print(
        f"Sections {inventory['sections']}, held out {inventory['heldout_sections']}, "
        f"available {inventory['available_for_finetune']} ({float(inventory['available_share']):.3f})"
    )
    print(f"Held-out sections missing from the index: {len(inventory['heldout_missing_from_index'])}")
    print(f"Index bytes: {report['index_bytes']}")
    print(f"Wrote {RESULTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
