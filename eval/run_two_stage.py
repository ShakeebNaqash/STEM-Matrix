"""One-stage metrics on both label sets, then the two-stage section experiment.

    python eval/run_two_stage.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stemmatrix-unix" / "backend"))
sys.path.insert(0, str(ROOT / "eval"))

from app.retrieval.index import load_index, search  # noqa: E402
from app.retrieval.tokenize import tokenize  # noqa: E402
from retrieval_metrics import (  # noqa: E402
    answer_gold,
    bootstrap_blocks,
    first_rank,
    median_ms,
    section_gold,
)

RESULTS = ROOT / "eval" / "results" / "retrieval_baseline.json"


def _primary(question: dict[str, object]) -> set[str]:
    primary = question.get("primary_answer_chunk_id")
    if primary:
        return {str(primary)}
    return answer_gold(question)


def _pack(section_ranks: list[int | None], answer_ranks: list[int | None], primary_ranks: list[int | None], latencies: list[float]) -> dict[str, object]:
    section_block, answer_block = bootstrap_blocks(section_ranks, answer_ranks)
    _, primary_block = bootstrap_blocks(section_ranks, primary_ranks)
    return {
        "median_latency_ms": median_ms(latencies),
        "section": section_block,
        "answer": answer_block,
        "answer_primary_only": primary_block,
    }


def _score_hits(questions: list[dict[str, object]], hits_for) -> dict[str, object]:
    section_ranks: list[int | None] = []
    answer_ranks: list[int | None] = []
    primary_ranks: list[int | None] = []
    latencies: list[float] = []
    for question in questions:
        hits, elapsed = hits_for(str(question["question"]))
        latencies.append(elapsed)
        section_ranks.append(first_rank(hits, section_gold(question)))
        answer_ranks.append(first_rank(hits, answer_gold(question)))
        primary_ranks.append(first_rank(hits, _primary(question)))
    return _pack(section_ranks, answer_ranks, primary_ranks, latencies)


def _one_stage(question: str, mode: str) -> tuple[list[dict[str, object]], float]:
    started = time.perf_counter()
    hits = search(question, mode=mode, k=10, retriever_k=40)
    return hits, (time.perf_counter() - started) * 1000.0


def _two_stage(stored, question: str, stage1: str, variant: str) -> tuple[list[dict[str, object]], float]:
    started = time.perf_counter()
    hits = search(question, mode=stage1, k=10, retriever_k=40, index=stored)
    sections: list[tuple[str, str]] = []
    for hit in hits:
        key = (str(hit["book_id"]), str(hit["section"]))
        if key not in sections:
            sections.append(key)
        if len(sections) == 3:
            break
    chosen_sections = set(sections)
    positions = [
        index
        for index, row in enumerate(stored.chunks)
        if (str(row["book_id"]), str(row["section_number"])) in chosen_sections
    ]
    if variant == "bm25":
        if positions:
            model = BM25Okapi([stored.tokens[index] for index in positions])
            scores = model.get_scores(tokenize(question))
            order = sorted(range(len(positions)), key=lambda slot: (-float(scores[slot]), positions[slot]))
            picked = [positions[slot] for slot in order[:5]]
        else:
            picked = []
    elif variant == "document":
        rank = {key: place for place, key in enumerate(sections)}
        ordered = sorted(
            positions,
            key=lambda index: (
                rank[(str(stored.chunks[index]["book_id"]), str(stored.chunks[index]["section_number"]))],
                int(stored.chunks[index]["chunk_index"]),
            ),
        )
        picked = ordered[:5]
    else:
        raise ValueError(variant)
    out = [{"chunk_id": str(stored.chunks[index]["chunk_id"])} for index in picked]
    return out, (time.perf_counter() - started) * 1000.0


def _value(block: dict[str, object], kind: str, name: str) -> tuple[float, list[float]]:
    metric_block = block[kind]
    if not isinstance(metric_block, dict):
        return 0.0, [0.0, 0.0]
    if name == "mrr":
        metric = metric_block["mrr"]
    else:
        recall = metric_block["recall"]
        metric = recall[name] if isinstance(recall, dict) else None
    if not isinstance(metric, dict):
        return 0.0, [0.0, 0.0]
    ci = metric["ci95"]
    if not isinstance(ci, list):
        return float(metric["value"]), [0.0, 0.0]
    return float(metric["value"]), [float(ci[0]), float(ci[1])]


def _clearly_better(candidate: dict[str, object], baseline: dict[str, object]) -> tuple[bool, str]:
    answer_value, answer_ci = _value(candidate, "answer", "5")
    base_value, base_ci = _value(baseline, "answer", "5")
    if answer_value <= base_value:
        return False, f"answer-chunk R@5 {answer_value:.3f} is not above {base_value:.3f}"
    if answer_ci[0] <= base_ci[1]:
        return False, f"answer-chunk R@5 intervals overlap ({answer_ci[0]:.3f} to {base_ci[1]:.3f})"
    for name in ("5", "mrr"):
        candidate_value, _ = _value(candidate, "section", name)
        baseline_value, _ = _value(baseline, "section", name)
        if candidate_value < baseline_value:
            return False, f"section {name} fell from {baseline_value:.3f} to {candidate_value:.3f}"
    return True, "answer-chunk R@5 improved with a separated interval, and section hit did not fall"


def main() -> int:
    questions = [
        json.loads(line)
        for line in (ROOT / "eval" / "data" / "retrieval_questions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip() and not json.loads(line).get("negative")
    ]
    stored = load_index()
    rows: list[dict[str, object]] = []
    for mode in ("bm25", "dense", "hybrid"):
        row = _score_hits(questions, lambda question, mode=mode: _one_stage(question, mode))
        row["name"] = "one-stage"
        row["mode"] = mode
        rows.append(row)
        _print(row)
    baseline = next(row for row in rows if row["mode"] == "hybrid")
    decisions: list[dict[str, object]] = []
    for stage1 in ("dense", "hybrid"):
        for variant in ("bm25", "document"):
            name = f"two-stage {stage1} then {variant}"
            row = _score_hits(questions, lambda question, stage1=stage1, variant=variant: _two_stage(stored, question, stage1, variant))
            row["name"] = name
            row["mode"] = "two-stage"
            ok, reason = _clearly_better(row, baseline)
            row["clearly_better_than_hybrid"] = ok
            row["reason"] = reason
            rows.append(row)
            decisions.append({"name": name, "clearly_better": ok, "reason": reason})
            _print(row)
            print(f"  {name}: {'keep candidate' if ok else 'keep one-stage'} ({reason})")
    report = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.is_file() else {}
    report["label_versions"] = {
        "answer": "any answer_chunk_ids, including glossary and key-concept restatements",
        "answer_primary_only": "the single primary chunk from the previous label set",
    }
    report["two_stage"] = rows
    report["two_stage_decision"] = "one-stage hybrid"
    if any(item["clearly_better"] for item in decisions):
        report["two_stage_decision"] = next(item["name"] for item in decisions if item["clearly_better"])
    report["two_stage_decisions"] = decisions
    RESULTS.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Kept {report['two_stage_decision']}")
    print(f"Wrote {RESULTS}")
    return 0


def _print(row: dict[str, object]) -> None:
    latency = row["median_latency_ms"]
    latency_text = "n/a" if not isinstance(latency, float) else f"{latency:.1f} ms"
    name = str(row["name"])
    mode = str(row["mode"])
    for kind in ("section", "answer", "answer_primary_only"):
        block = row[kind]
        if not isinstance(block, dict):
            continue
        recall = block["recall"]
        mrr = block["mrr"]
        if not isinstance(recall, dict) or not isinstance(mrr, dict):
            continue
        parts = []
        for cutoff in ("3", "5"):
            metric = recall[cutoff]
            if isinstance(metric, dict):
                low, high = metric["ci95"]
                parts.append(f"R@{cutoff} {float(metric['value']):.3f} ({float(low):.3f}-{float(high):.3f})")
        low, high = mrr["ci95"]
        parts.append(f"MRR {float(mrr['value']):.3f} ({float(low):.3f}-{float(high):.3f})")
        print(f"{name:28} {mode:10} {kind:20} " + "  ".join(parts) + f"  {latency_text}")


if __name__ == "__main__":
    sys.exit(main())
