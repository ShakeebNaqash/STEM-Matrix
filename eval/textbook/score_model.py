"""Run Salik's 50 textbook questions through the live chat pipeline and score them.

Usage:
    python eval/textbook/score_model.py --model stemmatrix

The run uses the same router, retrieval, model client, request fallback and
estimate fallback as the backend /api/chat route. Raw events are saved so the
result can be inspected after retraining. The results CSV keeps the columns
expected by score_results.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
FINETUNE = ROOT / "finetune"
for path in (BACKEND, FINETUNE):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)

from app.orchestrator.chat import ChatPipeline  # noqa: E402
from app.orchestrator.estimate import OllamaEstimateModel  # noqa: E402
from app.orchestrator.model_client import build_model_client  # noqa: E402
from app.orchestrator.router import QuestionRouter  # noqa: E402
from app.orchestrator.self_healing import SelfHealingSolver  # noqa: E402
from app.retrieval.index import load_index, search  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402
from app.solvers.request_fallback import OllamaRequestModel  # noqa: E402
from validate import grounded_problems  # noqa: E402

QUESTIONS = ROOT / "eval" / "textbook" / "questions.csv"
RESULTS_CSV = ROOT / "eval" / "textbook" / "results.csv"
DEFAULT_OUT = ROOT / "eval" / "results" / "textbook_before_retrain.json"
DEFAULT_PARTIAL = ROOT / "eval" / "results" / "textbook_before_retrain.partial.jsonl"
BOOK_IDS = {
    "OpenStax Calculus Volume 1": "openstax-calculus-volume-1",
    "OpenStax University Physics Volume 2": "openstax-university-physics-volume-2",
}
SECTION_NUMBER = re.compile(r"^\s*(\d+\.\d+)\b")


def load_questions(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(path.open(encoding="utf-8")))


def expected_section_numbers(expected_section: str) -> set[str]:
    numbers: set[str] = set()
    for part in expected_section.split("/"):
        match = SECTION_NUMBER.match(part)
        if match:
            numbers.add(match.group(1))
    return numbers


def build_pipeline(env: dict[str, str]) -> tuple[ChatPipeline, str]:
    mode, model, note = build_model_client(env)
    healer = SelfHealingSolver(SolverDispatcher(), model_client=model, max_attempts=2)
    pipeline = ChatPipeline(
        QuestionRouter(),
        search,
        model,
        healer,
        request_model=OllamaRequestModel.from_env(),
        estimate_model=OllamaEstimateModel.from_env().resolved(),
    )
    return pipeline, f"{mode}: {note}"


def run_question(pipeline: ChatPipeline, question: str) -> dict[str, Any]:
    started = time.perf_counter()
    events = list(pipeline.events(question))
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    meta = next((payload for name, payload in events if name == "meta"), {})
    segments = [payload for name, payload in events if name == "segment"]
    clarification = next((payload for name, payload in events if name == "clarification"), None)
    solver_result = next((payload for name, payload in events if name == "solver_result"), None)
    answer = "\n".join(str(segment.get("text") or "") for segment in segments).strip()
    citations = [citation for segment in segments for citation in (segment.get("citations") or [])]
    return {
        "mode": str(meta.get("mode") or ""),
        "retrieval_note": meta.get("retrieval_note"),
        "answer": answer,
        "source_types": [str(segment.get("source_type") or "") for segment in segments],
        "segments": segments,
        "citations": citations,
        "clarification": clarification,
        "solver_result": solver_result,
        "latency_ms": elapsed_ms,
    }


def score_row(
    question_row: dict[str, str],
    result: dict[str, Any],
    chunks_by_id: dict[str, dict[str, object]],
) -> dict[str, Any]:
    qid = question_row["id"]
    category = question_row["category"]
    expected_book_id = BOOK_IDS.get(question_row.get("expected_book", ""), "")
    expected_numbers = expected_section_numbers(question_row.get("expected_section", ""))
    citations = result.get("citations") or []
    cited_details: list[dict[str, object]] = []
    right_cited = False
    for citation in citations:
        chunk_id = str(citation.get("chunk_id") or "")
        chunk = chunks_by_id.get(chunk_id, {})
        book_id = str(chunk.get("book_id") or "")
        section = str(chunk.get("section_number") or chunk.get("section") or citation.get("section") or "")
        section_title = str(chunk.get("section_title") or "")
        book = str(citation.get("book") or chunk.get("book") or chunk.get("title") or "")
        detail = {
            "chunk_id": chunk_id,
            "book_id": book_id,
            "book": book,
            "section": section,
            "section_title": section_title,
        }
        cited_details.append(detail)
        if category != "off_topic" and book_id == expected_book_id and section in expected_numbers:
            right_cited = True

    source_types = result.get("source_types") or []
    mode = str(result.get("mode") or "")
    if category == "off_topic":
        refused = mode == "out_of_scope" or not any(kind == "textbook" for kind in source_types)
        right_value = "N/A"
        refused_value = "Yes" if refused else "No"
        supported_value = "N/A"
    else:
        right_value = "Yes" if right_cited else "No"
        refused_value = "N/A"
        # Automated grounding proxy for the manual support column. The raw
        # answer and cited passages stay in the JSON result for review.
        cited_passages = [
            {
                "text": str(chunks_by_id.get(str(citation.get("chunk_id") or ""), {}).get("text") or ""),
                "chunk_id": str(citation.get("chunk_id") or ""),
            }
            for citation in citations
        ]
        problems = grounded_problems(str(result.get("answer") or ""), cited_passages) if citations else ["no_citation"]
        unsupported = [p for p in problems if p in {"no_citation", "bad_marker", "number_unsupported", "formula_unsupported", "term_unsupported"}]
        supported_value = "Yes" if citations and not unsupported and any(kind == "textbook" for kind in source_types) else "No"
        detail_problems = problems

    if category == "off_topic":
        detail_problems = []
    cited_section = "; ".join(
        f"{detail['book']} §{detail['section']}" if detail.get("section") else str(detail.get("book") or "")
        for detail in cited_details
    )
    notes = f"mode={mode}"
    if result.get("clarification"):
        notes += f"; clarification={result['clarification'].get('message', '')}"
    if category != "off_topic" and detail_problems:
        notes += f"; grounding={','.join(detail_problems)}"
    return {
        "id": qid,
        "category": category,
        "question": question_row["question"],
        "expected_book": question_row.get("expected_book", ""),
        "expected_section": question_row.get("expected_section", ""),
        "app_mode": mode,
        "cited_section": cited_section,
        "right_passage_cited": right_value,
        "answer_supported": supported_value,
        "off_topic_refused": refused_value,
        "notes": notes,
        "answer": result.get("answer", ""),
        "source_types": source_types,
        "citations": cited_details,
        "latency_ms": result.get("latency_ms", 0.0),
        "grounding_problems": detail_problems if category != "off_topic" else [],
    }


def write_results_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "id",
        "category",
        "question",
        "expected_book",
        "expected_section",
        "app_mode",
        "cited_section",
        "right_passage_cited",
        "answer_supported",
        "off_topic_refused",
        "notes",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def counts(subset: list[dict[str, Any]], column: str) -> dict[str, int]:
        values = Counter(str(row.get(column) or "") for row in subset)
        return {"yes": values.get("Yes", 0), "no": values.get("No", 0), "total": values.get("Yes", 0) + values.get("No", 0)}

    in_corpus = [row for row in rows if row["category"] != "off_topic"]
    off_topic = [row for row in rows if row["category"] == "off_topic"]
    return {
        "total": len(rows),
        "in_corpus": len(in_corpus),
        "off_topic": len(off_topic),
        "right_passage_cited": counts(in_corpus, "right_passage_cited"),
        "answer_supported": counts(in_corpus, "answer_supported"),
        "off_topic_refused": counts(off_topic, "off_topic_refused"),
        "modes": dict(Counter(row.get("app_mode", "") for row in rows)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score the current model on eval/textbook/questions.csv.")
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "stemmatrix"))
    parser.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"))
    parser.add_argument("--timeout", type=float, default=float(os.environ.get("OLLAMA_TIMEOUT", "180")))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--partial", type=Path, default=DEFAULT_PARTIAL)
    parser.add_argument("--csv-out", type=Path, default=RESULTS_CSV)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    env = dict(os.environ)
    env["STEMMATRIX_MODEL"] = "ollama"
    env["OLLAMA_MODEL"] = args.model
    env["OLLAMA_HOST"] = args.host
    env["OLLAMA_TIMEOUT"] = str(args.timeout)
    os.environ.update(env)
    pipeline, model_note = build_pipeline(env)

    questions = load_questions(args.questions)
    prior: dict[str, dict[str, Any]] = {}
    if args.resume and args.partial.is_file():
        for line in args.partial.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                prior[str(item["id"])] = item
    else:
        args.partial.parent.mkdir(parents=True, exist_ok=True)
        args.partial.write_text("", encoding="utf-8")

    stored = load_index()
    chunks_by_id = {str(chunk.get("chunk_id")): chunk for chunk in stored.chunks}
    raw_rows: list[dict[str, Any]] = []
    scored_rows: list[dict[str, Any]] = []
    for question_row in questions:
        qid = question_row["id"]
        if qid in prior:
            result = prior[qid]["result"]
        else:
            try:
                result = run_question(pipeline, question_row["question"])
            except Exception as exc:
                result = {
                    "mode": "error",
                    "answer": "",
                    "source_types": [],
                    "citations": [],
                    "clarification": None,
                    "solver_result": None,
                    "latency_ms": 0.0,
                    "error": str(exc),
                }
            with args.partial.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"id": qid, "result": result}, ensure_ascii=False) + "\n")
            print(f"{qid} {result.get('mode')} {result.get('latency_ms', 0) / 1000:.1f}s", flush=True)
        raw_rows.append({"id": qid, "result": result})
        scored_rows.append(score_row(question_row, result, chunks_by_id))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "host": args.host,
        "model_note": model_note,
        "questions": str(args.questions),
        "summary": summarize(scored_rows),
        "rows": scored_rows,
        "raw": raw_rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_results_csv(args.csv_out, scored_rows)
    print(json.dumps(report["summary"], indent=2))
    print(f"Wrote {args.out}")
    print(f"Wrote {args.csv_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
