"""Run the four answer configurations on a held-out problem set.

The set is JSONL with question and answer on each row. answer is the gold
final value, such as 9 or -63.4. The training JSONL files are not a substitute.

    stemmatrix-unix/backend/.venv/bin/python eval/run_configurations.py

The script prints "not run" and exits when the problem set, Ollama, the base
model, the fine-tuned model, or the retrieval index is missing. It does not
write scores in that case.

A finished run writes eval/results/configurations.json and
eval/results/configurations.md. Strict accuracy counts a prediction only when
parse_numeric_answer reads both the gold value and the model text. Lenient
accuracy uses the last number in the reply. Timeouts and errors stay separate.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
FINETUNE = ROOT / "finetune"
for path in (BACKEND, FINETUNE):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)

from app.orchestrator.chat import ChatPipeline  # noqa: E402
from app.orchestrator.estimate import OllamaEstimateModel  # noqa: E402
from app.orchestrator.model_client import OllamaModelClient  # noqa: E402
from app.orchestrator.router import QuestionRouter  # noqa: E402
from app.orchestrator.self_healing import SelfHealingSolver, parse_numeric_answer  # noqa: E402
from app.retrieval.index import load_index, search  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402
from app.solvers.request_fallback import OllamaRequestModel  # noqa: E402
from prompts import estimate_tokens, fit_passages, passage_input  # noqa: E402

CONFIGURATIONS = ("base", "base_retrieval", "finetuned_retrieval", "stemmatrix")
DEFAULT_PROBLEMS = ROOT / "eval" / "data" / "problems.jsonl"
DEFAULT_RESULTS = ROOT / "eval" / "results"
DEFAULT_TIMEOUT_S = 180.0
DEFAULT_NUM_PREDICT = 512
PARTIAL_NAME = "configurations.partial.jsonl"
AnswerFn = Callable[[str], tuple[str, int | None]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare the four StemMatrix answer configurations.")
    parser.add_argument("--problems", type=Path, default=DEFAULT_PROBLEMS)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--base-model", default=os.environ.get("STEMMATRIX_BASE_MODEL", "qwen2.5:1.5b"))
    parser.add_argument("--tuned-model", default=os.environ.get("OLLAMA_MODEL", "stemmatrix"))
    parser.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"))
    parser.add_argument("--limit", type=_positive_int, default=None)
    parser.add_argument("--config", choices=CONFIGURATIONS, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--no-request-fallback",
        action="store_true",
        help="Leave the copy-model request fallback off. Chat keeps it on.",
    )
    args = parser.parse_args(argv)

    timeout_s = _env_float("OLLAMA_TIMEOUT", DEFAULT_TIMEOUT_S)
    num_predict = _env_int("OLLAMA_NUM_PREDICT", DEFAULT_NUM_PREDICT)
    temperature = _env_float("OLLAMA_TEMPERATURE", 0.2)
    configs = (args.config,) if args.config else CONFIGURATIONS
    request_fallback = not args.no_request_fallback
    print(
        "settings "
        f"timeout_s={timeout_s:g} num_predict={num_predict} temperature={temperature:g} "
        f"base_model={args.base_model} tuned_model={args.tuned_model} "
        f"limit={args.limit if args.limit is not None else 'all'} "
        f"configurations={','.join(configs)} "
        f"request_fallback={'on' if request_fallback else 'off'}"
    )

    reason = readiness(
        problems=args.problems,
        host=args.host,
        base_model=args.base_model,
        tuned_model=args.tuned_model,
    )
    if reason is not None:
        print("not run")
        print(reason)
        return 2

    rows = take_rows(load_problems(args.problems), args.limit)
    partial = args.out_dir / PARTIAL_NAME
    if args.resume:
        try:
            prior = load_checkpoint(partial)
        except ValueError as exc:
            print("not run")
            print(str(exc))
            return 2
    else:
        prior = {}
        if partial.is_file():
            partial.unlink()
    report = run_configurations(
        rows,
        host=args.host.rstrip("/"),
        base_model=args.base_model,
        tuned_model=args.tuned_model,
        timeout_s=timeout_s,
        num_predict=num_predict,
        temperature=temperature,
        configs=configs,
        checkpoint=partial,
        prior=prior,
        request_fallback=request_fallback,
    )
    report["request_fallback"] = request_fallback
    write_report(report, args.out_dir)
    print(markdown_table(report), end="")
    print(f"Wrote {args.out_dir / 'configurations.json'}")
    print(f"Wrote {args.out_dir / 'configurations.md'}")
    print(f"Wrote {partial}")
    return 0


def readiness(*, problems: Path, host: str, base_model: str, tuned_model: str) -> str | None:
    if not problems.is_file():
        return f"Dataset is missing: {problems}"
    try:
        rows = load_problems(problems)
    except ValueError as exc:
        return str(exc)
    if not rows:
        return f"Dataset is empty: {problems}"
    host = host.rstrip("/")
    try:
        response = httpx.get(f"{host}/api/tags", timeout=2.0)
    except httpx.HTTPError:
        return f"Ollama did not answer at {host}."
    if response.status_code != 200:
        return f"Ollama did not answer at {host}."
    names = model_names(response.json())
    if not model_listed(names, base_model):
        return f"Base model is missing: {base_model}"
    if not model_listed(names, tuned_model):
        return f"Fine-tuned model is missing: {tuned_model}"
    try:
        load_index()
    except FileNotFoundError as exc:
        return str(exc)
    return None


def load_problems(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Dataset row {line_number} is not JSON.") from exc
        if not isinstance(raw, dict):
            raise ValueError(f"Dataset row {line_number} is not an object.")
        question = raw.get("question")
        answer = _answer_text(raw.get("answer"))
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Dataset row {line_number} needs a question.")
        if answer is None:
            raise ValueError(f"Dataset row {line_number} needs an answer.")
        if parse_numeric_answer(answer) is None:
            raise ValueError(f"Dataset row {line_number} answer is not a numeric value.")
        item = {"question": question.strip(), "answer": answer}
        if isinstance(raw.get("id"), str) and raw["id"].strip():
            item["id"] = raw["id"].strip()
        topic = raw.get("topic")
        if isinstance(topic, str) and topic.strip():
            item["topic"] = topic.strip()
        rows.append(item)
    return rows


def model_names(payload: object) -> list[str]:
    if not isinstance(payload, dict):
        return []
    models = payload.get("models")
    if not isinstance(models, list):
        return []
    names: list[str] = []
    for item in models:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
    return names


def model_listed(names: list[str], wanted: str) -> bool:
    wanted = wanted.strip()
    accepted = {wanted, f"{wanted}:latest"}
    return any(name in accepted for name in names)


def take_rows(rows: list[dict[str, str]], limit: int | None) -> list[dict[str, str]]:
    if limit is None:
        return rows
    return rows[:limit]


def run_configurations(
    rows: list[dict[str, str]],
    *,
    host: str,
    base_model: str,
    tuned_model: str,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    num_predict: int = DEFAULT_NUM_PREDICT,
    temperature: float = 0.2,
    configs: tuple[str, ...] = CONFIGURATIONS,
    checkpoint: Path | None = None,
    prior: dict[tuple[str, str], dict[str, Any]] | None = None,
    request_fallback: bool = True,
) -> dict[str, Any]:
    base = OllamaModelClient(
        host=host,
        model=base_model,
        timeout=timeout_s,
        temperature=temperature,
        num_predict=num_predict,
    )
    tuned = OllamaModelClient(
        host=host,
        model=tuned_model,
        timeout=timeout_s,
        temperature=temperature,
        num_predict=num_predict,
    )
    pipeline = ChatPipeline(
        QuestionRouter(),
        search,
        tuned,
        SelfHealingSolver(SolverDispatcher(), model_client=tuned, max_attempts=2),
        request_model=OllamaRequestModel.from_env() if request_fallback else None,
        estimate_model=OllamaEstimateModel.from_env().resolved(),
    )
    runners: dict[str, AnswerFn] = {
        "base": lambda question: (base.complete(question, context=""), None),
        "base_retrieval": lambda question: (base.complete(question, context=retrieved_context(question)), None),
        "finetuned_retrieval": lambda question: (tuned.complete(question, context=retrieved_context(question)), None),
        "stemmatrix": lambda question: stemmatrix_answer(pipeline, question),
    }
    return score_rows(
        rows,
        runners,
        base_model=base_model,
        tuned_model=tuned_model,
        configs=configs,
        checkpoint=checkpoint,
        prior=prior,
    )


def score_rows(
    rows: list[dict[str, str]],
    runners: dict[str, AnswerFn],
    *,
    base_model: str,
    tuned_model: str,
    configs: tuple[str, ...] = CONFIGURATIONS,
    checkpoint: Path | None = None,
    prior: dict[tuple[str, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    saved = prior or {}
    per_config: dict[str, list[dict[str, Any]]] = {name: [] for name in configs}
    for row in rows:
        gold = parse_numeric_answer(row["answer"])
        question_id = row.get("id", "")
        for name in configs:
            cached = saved.get((name, question_id))
            if cached is not None:
                per_config[name].append(cached)
                continue
            started = time.perf_counter()
            status = "ok"
            failure = ""
            try:
                prediction, repairs = runners[name](row["question"])
            except Exception as exc:
                prediction, repairs = "", None
                status = "timeout" if _is_timeout(exc) else "error"
                failure = str(exc)
            elapsed_ms = (time.perf_counter() - started) * 1000
            predicted = parse_numeric_answer(prediction) if status == "ok" else None
            lenient_value = last_number(prediction) if status == "ok" else None
            correct = _close(status, gold, predicted)
            lenient = _close(status, gold, lenient_value)
            record = {
                "configuration": name,
                "id": question_id,
                "topic": row.get("topic", ""),
                "question": row["question"],
                "answer": row["answer"],
                "prediction": prediction,
                "status": status,
                "correct": correct,
                "lenient": lenient,
                "latency_ms": elapsed_ms,
                "repair_attempts": repairs,
            }
            if failure:
                record["error"] = failure
            per_config[name].append(record)
            if checkpoint is not None:
                append_checkpoint(checkpoint, record)
            print(f"{name} {question_id} {status} {elapsed_ms / 1000:.1f}s", flush=True)
    return {
        "configurations": [_summary(name, per_config[name], base_model, tuned_model) for name in configs],
        "by_topic": topic_scores(per_config),
        "rows": per_config,
    }


def retrieved_context(question: str) -> str:
    hits = search(question, mode="hybrid", k=5, rerank=False)
    passages = [
        {
            "book": str(hit.get("book") or hit.get("book_id") or ""),
            "section": str(hit.get("section") or ""),
            "section_title": str(hit.get("section_title") or ""),
            "text": str(hit.get("text") or ""),
        }
        for hit in hits
    ]
    return passage_input(fit_passages(question, passages, estimate_tokens))


def stemmatrix_answer(pipeline: ChatPipeline, question: str) -> tuple[str, int | None]:
    events = list(pipeline.events(question))
    attempts = [payload for name, payload in events if name == "attempt"]
    segments = [payload for name, payload in events if name == "segment"]
    repairs = max(len(attempts) - 1, 0) if attempts else None
    for segment in segments:
        if segment.get("source_type") == "solver":
            return str(segment.get("text") or ""), repairs
    text = "\n".join(str(segment.get("text") or "") for segment in segments).strip()
    return text, repairs


def write_report(report: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "configurations.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "configurations.md").write_text(markdown_table(report), encoding="utf-8")


def topic_scores(per_config: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    topics = sorted({str(item.get("topic") or "") for items in per_config.values() for item in items})
    rows: list[dict[str, Any]] = []
    for name, items in per_config.items():
        for topic in topics:
            group = [item for item in items if str(item.get("topic") or "") == topic]
            if not group:
                continue
            correct, wrong, no_answer, timeouts, errors = _outcome_counts(group)
            rows.append(
                {
                    "name": name,
                    "topic": topic,
                    "correct": correct,
                    "lenient": _lenient_count(group),
                    "wrong": wrong,
                    "no_answer": no_answer,
                    "timeouts": timeouts,
                    "errors": errors,
                    "questions": len(group),
                }
            )
    return rows


def markdown_table(report: dict[str, Any]) -> str:
    lines: list[str] = []
    fallback = report.get("request_fallback")
    if isinstance(fallback, bool):
        lines.append(f"request fallback: {'on' if fallback else 'off'}")
        lines.append("")
    lines.extend([
        "| configuration | strict | lenient | wrong | no answer | timeouts | errors | questions | avg seconds | median latency ms | mean repair attempts |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for row in report["configurations"]:
        latency = row["median_latency_ms"]
        repairs = row["mean_repair_attempts"]
        latency_text = "" if latency is None else f"{float(latency):.1f}"
        repair_text = "" if repairs is None else f"{float(repairs):.2f}"
        lines.append(
            "| {name} | {strict} | {lenient} | {wrong} | {no_answer} | {timeouts} | {errors} | {questions} | {avg:.1f} | {latency} | {repairs} |".format(
                name=row["name"],
                strict=row["correct"],
                lenient=row["lenient"],
                wrong=row["wrong"],
                no_answer=row["no_answer"],
                timeouts=row["timeouts"],
                errors=row["errors"],
                questions=row["questions"],
                avg=float(row["avg_seconds"]),
                latency=latency_text,
                repairs=repair_text,
            )
        )
    lines.append("")
    lines.append("| configuration | topic | strict | lenient | wrong | no answer | timeouts | errors | questions |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in report["by_topic"]:
        topic = row["topic"] if row["topic"] else "unspecified"
        lines.append(
            f"| {row['name']} | {topic} | {row['correct']} | {row['lenient']} | {row['wrong']} | {row['no_answer']} | {row['timeouts']} | {row['errors']} | {row['questions']} |"
        )
    lines.append("")
    return "\n".join(lines)


def load_checkpoint(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    if not path.is_file():
        return {}
    found: dict[tuple[str, str], dict[str, Any]] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Checkpoint line {line_number} is not JSON.") from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("configuration"), str):
            raise ValueError(f"Checkpoint line {line_number} is missing a configuration.")
        found[(raw["configuration"], str(raw.get("id", "")))] = raw
    return found


def append_checkpoint(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()


def _summary(name: str, items: list[dict[str, Any]], base_model: str, tuned_model: str) -> dict[str, Any]:
    correct, wrong, no_answer, timeouts, errors = _outcome_counts(items)
    repairs = [item["repair_attempts"] for item in items if isinstance(item.get("repair_attempts"), int)]
    latencies = [float(item["latency_ms"]) for item in items if isinstance(item.get("latency_ms"), (int, float))]
    return {
        "name": name,
        "model": tuned_model if name in {"finetuned_retrieval", "stemmatrix"} else base_model,
        "correct": correct,
        "lenient": _lenient_count(items),
        "wrong": wrong,
        "no_answer": no_answer,
        "timeouts": timeouts,
        "errors": errors,
        "questions": len(items),
        "avg_seconds": (statistics.fmean(latencies) / 1000) if latencies else 0.0,
        "median_latency_ms": statistics.median(latencies) if latencies else None,
        "mean_repair_attempts": statistics.fmean(repairs) if repairs else None,
    }


def last_number(text: str) -> float | None:
    """The last number in a reply. Strict scoring still requires the final-answer line."""
    if not text:
        return None
    found = list(re.finditer(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", text.replace("−", "-")))
    if not found:
        return None
    try:
        number = float(found[-1].group())
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return number


def _close(status: str, gold: float | None, value: float | None) -> bool:
    return (
        status == "ok"
        and gold is not None
        and value is not None
        and math.isclose(value, gold, rel_tol=1e-8, abs_tol=1e-12)
    )


def _lenient_count(items: list[dict[str, Any]]) -> int:
    return sum(1 for item in items if item.get("lenient") is True)


def _outcome_counts(items: list[dict[str, Any]]) -> tuple[int, int, int, int, int]:
    timeouts = sum(1 for item in items if item.get("status") == "timeout")
    errors = sum(1 for item in items if item.get("status") == "error")
    correct = sum(1 for item in items if item.get("correct") is True)
    no_answer = sum(1 for item in items if _no_number(item))
    wrong = len(items) - correct - no_answer - timeouts - errors
    return correct, wrong, no_answer, timeouts, errors


def _no_number(item: dict[str, Any]) -> bool:
    if item.get("status") != "ok":
        return False
    return last_number(str(item.get("prediction") or "")) is None


def _is_timeout(exc: BaseException) -> bool:
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, TimeoutError):
            return True
        if "timeout" in type(current).__name__.lower() or "timeout" in str(current).lower():
            return True
        current = current.__cause__
    return False


def _answer_text(answer: object) -> str | None:
    if isinstance(answer, bool):
        return None
    if isinstance(answer, int):
        return str(answer)
    if isinstance(answer, float):
        if not math.isfinite(answer):
            return None
        return str(answer)
    if isinstance(answer, str) and answer.strip():
        return answer.strip()
    return None


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("limit must be at least 1")
    return number


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    number = int(raw)
    if number < 1:
        raise ValueError(f"{name} must be at least 1")
    return number


if __name__ == "__main__":
    raise SystemExit(main())
