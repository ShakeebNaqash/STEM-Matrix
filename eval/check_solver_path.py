"""Offline check of the router, the question mapper, and the solver.

No model and no Ollama. A difference from the gold answer is printed and left
as it is. This script does not change the problem file or the mapper.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.orchestrator.router import QuestionRouter  # noqa: E402
from app.orchestrator.self_healing import parse_numeric_answer  # noqa: E402
from app.schemas.models import SolverRequest  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402
from app.solvers.domain_stem import interpret_question  # noqa: E402
from app.solvers.question_map import solver_text  # noqa: E402

DEFAULT_PROBLEMS = ROOT / "eval" / "data" / "problems.jsonl"
TOPICS = ("calculus", "physics", "algebra", "statistics")


def load_problems(path: Path, *, expect_count: int | None = None) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if expect_count is not None and len(rows) != expect_count:
        raise SystemExit(f"expected {expect_count} problems, found {len(rows)}")
    return rows


def classify(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    router = QuestionRouter()
    dispatcher = SolverDispatcher()
    buckets: dict[str, list[dict[str, Any]]] = {
        "rows": [],
        "routed_mapped": [],
        "match": [],
        "differ": [],
        "unmapped": [],
    }
    for row in rows:
        question = str(row["question"])
        report_only = "answer" not in row
        gold = None if report_only else parse_numeric_answer(str(row["answer"]))
        topic = str(row.get("topic") or "")
        route = router.route(question)
        record = {
            "id": row["id"],
            "topic": topic,
            "gold": gold,
            "shown": None,
            "numeric": None,
            "route": route.mode,
            "outcome": "unmapped",
            "error": None,
            "detail": route.reason,
        }
        buckets["rows"].append(record)
        if route.mode != "problem_solving":
            buckets["unmapped"].append(record)
            continue
        mapped = interpret_question(question)
        if mapped.get("status") == "needs_clarification":
            record["outcome"] = "clarification"
            record["detail"] = str(mapped.get("message") or "")
            buckets["unmapped"].append(record)
            continue
        body = {key: value for key, value in mapped.items() if key != "confidence"}
        body["request_id"] = str(row["id"])
        response = dispatcher.dispatch(SolverRequest.model_validate(body))
        shown_text = solver_text(question, response)
        shown = parse_numeric_answer(shown_text)
        record["shown"] = shown
        record["numeric"] = response.numeric_result
        record["outcome"] = response.status
        record["error"] = response.error
        record["detail"] = shown_text
        buckets["routed_mapped"].append(record)
        if report_only:
            continue
        same = (
            gold is not None
            and shown is not None
            and math.isclose(shown, gold, rel_tol=1e-8, abs_tol=1e-12)
        )
        buckets["match" if same else "differ"].append(record)
    return buckets


def _by_topic(items: list[dict[str, Any]]) -> Counter[str]:
    return Counter(str(item["topic"]) for item in items)


def _print_report_only(buckets: dict[str, list[dict[str, Any]]]) -> None:
    print("id\toutcome\troute\tshown\terror\tdetail")
    for item in buckets["rows"]:
        print(
            f"{item['id']}\t{item['outcome']}\troute={item['route']}\t"
            f"shown={item['shown']}\terror={item['error']}\tdetail={item['detail']}"
        )
    print(f"total\tmapped={len(buckets['routed_mapped'])}\tunmapped={len(buckets['unmapped'])}")


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROBLEMS
    expect_count = 89 if len(sys.argv) <= 1 else None
    rows = load_problems(path, expect_count=expect_count)
    buckets = classify(rows)
    if rows and all("answer" not in row for row in rows):
        _print_report_only(buckets)
        return 0
    print("topic\trouted_mapped\tmatch\tdiffer\tunmapped")
    mapped = _by_topic(buckets["routed_mapped"])
    match = _by_topic(buckets["match"])
    differ = _by_topic(buckets["differ"])
    unmapped = _by_topic(buckets["unmapped"])
    topics = list(TOPICS) + sorted((set(mapped) | set(match) | set(differ) | set(unmapped)) - set(TOPICS))
    for topic in topics:
        print(f"{topic}\t{mapped[topic]}\t{match[topic]}\t{differ[topic]}\t{unmapped[topic]}")
    print(
        "total\t"
        f"{len(buckets['routed_mapped'])}\t{len(buckets['match'])}\t"
        f"{len(buckets['differ'])}\t{len(buckets['unmapped'])}"
    )
    print("differences")
    for item in buckets["differ"]:
        print(f"{item['id']}\t{item['topic']}\tgold={item['gold']}\tsolver={item['shown']}\traw={item['numeric']}")
    if not buckets["differ"]:
        print("none")
    print("unmapped")
    for item in buckets["unmapped"]:
        print(f"{item['id']}\t{item['topic']}\tgold={item['gold']}\tsolver={item['shown']}")
    if not buckets["unmapped"]:
        print("none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
