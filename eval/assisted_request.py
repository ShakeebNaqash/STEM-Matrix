"""Run the request fallback over a problem file.

Parsing and validation live in app.solvers.request_fallback. This script only
sends the questions to the local model and counts the finite numbers.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.orchestrator.self_healing import parse_numeric_answer  # noqa: E402
from app.solvers.request_fallback import DEFAULT_REQUEST_MODEL  # noqa: E402
from app.solvers.request_fallback import HOST  # noqa: E402
from app.solvers.request_fallback import OllamaRequestModel  # noqa: E402
from app.solvers.request_fallback import displayed_number  # noqa: E402
from app.solvers.request_fallback import model_answer  # noqa: E402
from app.solvers.request_fallback import pieces_are_copied  # noqa: E402
from app.solvers.request_fallback import regex_answer  # noqa: E402
from app.solvers.request_fallback import request_from_pieces  # noqa: E402

DATA = ROOT / "eval" / "data"
FILES = (
    DATA / "heldout.jsonl",
    DATA / "heldout2.jsonl",
    DATA / "heldout_refuse.jsonl",
    DATA / "heldout2_refuse.jsonl",
)


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_file(path: Path, client: httpx.Client, model: OllamaRequestModel) -> dict[str, Any]:
    rows = load_rows(path)
    regex = 0
    fallback = 0
    correct = 0
    wrong: list[str] = []
    shown_on_refuse: list[str] = []
    elapsed: list[float] = []
    for row in rows:
        question = str(row["question"])
        started = time.perf_counter()
        number = regex_answer(question)
        source = "regex"
        if number is None:
            number = model_answer(question, client, model)
            source = "model"
        elapsed.append(time.perf_counter() - started)
        has_gold = "answer" in row
        if number is None:
            continue
        if source == "regex":
            regex += 1
        else:
            fallback += 1
        if not has_gold:
            shown_on_refuse.append(f"{row['id']}\t{source}\t{number}")
            continue
        gold = parse_numeric_answer(str(row["answer"]))
        if gold is not None and math.isclose(number, gold, rel_tol=1e-8, abs_tol=1e-12):
            correct += 1
        else:
            wrong.append(f"{row['id']}\t{source}\tgold={gold}\tshown={number}")
    return {
        "file": path.name,
        "questions": len(rows),
        "regex": regex,
        "fallback": fallback,
        "correct": correct,
        "wrong": wrong,
        "shown_on_refuse": shown_on_refuse,
        "seconds_per_question": (sum(elapsed) / len(elapsed)) if elapsed else 0.0,
    }


def main() -> int:
    paths = [Path(arg) for arg in sys.argv[1:]] or list(FILES)
    reader = OllamaRequestModel.from_env()
    with httpx.Client(timeout=60.0) as client:
        try:
            tags = client.get(f"{HOST}/api/tags")
            tags.raise_for_status()
        except httpx.HTTPError as exc:
            print(f"Ollama is not available: {exc.__class__.__name__}")
            return 1
        names = [item.get("name", "") for item in tags.json().get("models", [])]
        if not any(name == reader.model or name.startswith(reader.model + ":") for name in names):
            print(f"{reader.model} is not loaded")
            return 1
        for path in paths:
            report = run_file(path, client, reader)
            _print_report(report)
    return 0


def _print_report(report: dict[str, Any]) -> None:
    print(report["file"])
    print(f"questions\t{report['questions']}")
    print(f"regex\t{report['regex']}")
    print(f"fallback\t{report['fallback']}")
    print(f"correct\t{report['correct']}")
    print(f"wrong\t{len(report['wrong'])}")
    for line in report["wrong"]:
        print(f"wrong_row\t{line}")
    print(f"refuse_with_number\t{len(report['shown_on_refuse'])}")
    for line in report["shown_on_refuse"]:
        print(f"refuse_row\t{line}")
    print(f"seconds_per_question\t{report['seconds_per_question']:.2f}")
    print()


if __name__ == "__main__":
    raise SystemExit(main())


# Re-exported so older imports keep a stable name. The default is also the env fallback.
MODEL = DEFAULT_REQUEST_MODEL
