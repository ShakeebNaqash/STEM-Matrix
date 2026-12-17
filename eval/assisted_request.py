"""Prototype: ask the base model to copy a calculation, then parse it ourselves.

Not used by chat. The model picks an operation and copies expression text, bounds,
a point, a matrix, and a rounding phrase exactly as written. This script rejects
anything it did not copy, anything SolverRequest refuses, and anything that does
not come back as a finite solver number.
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import sympy as sp  # noqa: E402

from app.orchestrator.self_healing import parse_numeric_answer  # noqa: E402
from app.schemas.models import SolverRequest  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402
from app.solvers.domain_stem import interpret_question  # noqa: E402
from app.solvers.question_map import _bound  # noqa: E402
from app.solvers.question_map import _derivative_order  # noqa: E402
from app.solvers.question_map import _matrix  # noqa: E402
from app.solvers.question_map import _parsed_expression  # noqa: E402
from app.solvers.question_map import solver_text  # noqa: E402

HOST = "http://127.0.0.1:11434"
MODEL = "qwen2.5:1.5b"
DATA = ROOT / "eval" / "data"
FILES = (
    DATA / "heldout.jsonl",
    DATA / "heldout2.jsonl",
    DATA / "heldout_refuse.jsonl",
    DATA / "heldout2_refuse.jsonl",
)
_SELECT = frozenset({"larger", "largest", "biggest", "greatest", "maximum", "dominant", "of the two"})
_OPERATIONS = frozenset({"derivative", "integral", "determinant", "eigenvalue", "refuse"})

SYSTEM = (
    "You extract one calculation from a question. Reply with one JSON object.\n"
    "Copy expression, lower, upper, point, matrix, rounding, and select exactly as they "
    "appear in the question. Do not rewrite symbols, do not simplify, and do not compute.\n"
    "operation is derivative, integral, determinant, eigenvalue, or refuse.\n"
    "Use refuse when a piece is missing, more than one calculation is asked, or you are unsure.\n"
    "variable is the single letter of the unknown, copied from the question, or an empty string.\n"
    "Unused strings are empty."
)

EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "What is the derivative of p**2 at p = 3?",
        '{"operation":"derivative","expression":"p**2","variable":"p","lower":"","upper":"","point":"3","matrix":"","rounding":"","select":""}',
    ),
    (
        "Find the derivative of m**3 when m = 4.",
        '{"operation":"derivative","expression":"m**3","variable":"m","lower":"","upper":"","point":"4","matrix":"","rounding":"","select":""}',
    ),
    (
        "Integrate 4*q from 1 to 5.",
        '{"operation":"integral","expression":"4*q","variable":"q","lower":"1","upper":"5","point":"","matrix":"","rounding":"","select":""}',
    ),
    (
        "What is the integral of r from 0 to 2? Round to 2 decimal places.",
        '{"operation":"integral","expression":"r","variable":"r","lower":"0","upper":"2","point":"","matrix":"","rounding":"Round to 2 decimal places","select":""}',
    ),
    (
        "Compute det of [[8, 1], [0, 2]].",
        '{"operation":"determinant","expression":"","variable":"","lower":"","upper":"","point":"","matrix":"[[8, 1], [0, 2]]","rounding":"","select":""}',
    ),
    (
        "What is the largest eigenvalue of [[9, 0], [0, 4]]?",
        '{"operation":"eigenvalue","expression":"","variable":"","lower":"","upper":"","point":"","matrix":"[[9, 0], [0, 4]]","rounding":"","select":"largest"}',
    ),
    (
        "Differentiate this at z = 1.",
        '{"operation":"refuse","expression":"","variable":"","lower":"","upper":"","point":"","matrix":"","rounding":"","select":""}',
    ),
    (
        "Differentiate k**2 and also integrate it from 0 to 1.",
        '{"operation":"refuse","expression":"","variable":"","lower":"","upper":"","point":"","matrix":"","rounding":"","select":""}',
    ),
)


def _without_point(question: str, variable: str, point: str) -> str:
    """Drop the point clause so a letter copied from 'at x = 2' is not an expression."""
    if not variable or not point:
        return question
    pattern = re.compile(
        rf"\b(?:at|when|for)\s+{re.escape(variable)}\s*=\s*{re.escape(point)}\b",
        re.I,
    )
    return pattern.sub(" ", question)


def _field(payload: dict[str, Any], name: str) -> str:
    value = payload.get(name)
    if value is None:
        return ""
    return str(value).strip()


def pieces_are_copied(question: str, payload: dict[str, Any]) -> bool:
    """Every raw piece the model returned is a verbatim substring of the question."""
    operation = _field(payload, "operation")
    if operation not in _OPERATIONS or operation == "refuse":
        return False
    variable = _field(payload, "variable")
    if variable and variable not in question:
        return False
    for name in ("expression", "lower", "upper", "point", "matrix", "rounding", "select"):
        piece = _field(payload, name)
        if piece and piece not in question:
            return False
    return True


def request_from_pieces(question: str, payload: dict[str, Any]) -> SolverRequest | None:
    if not pieces_are_copied(question, payload):
        return None
    operation = _field(payload, "operation")
    try:
        if operation == "derivative":
            body = _derivative_body(question, payload)
        elif operation == "integral":
            body = _integral_body(payload)
        elif operation == "determinant":
            body = _matrix_body("matrix_determinant", payload, select=False)
        elif operation == "eigenvalue":
            body = _matrix_body("matrix_eigenvalues", payload, select=True)
        else:
            return None
    except (TypeError, ValueError, KeyError):
        return None
    if body is None:
        return None
    try:
        return SolverRequest.model_validate(body)
    except ValueError:
        return None


def _derivative_body(question: str, payload: dict[str, Any]) -> dict[str, object] | None:
    expression = _field(payload, "expression")
    point = _field(payload, "point")
    if not expression or not point:
        return None
    order = _derivative_order(question.lower())
    named = _field(payload, "variable") or None
    if expression not in _without_point(question, named or "", point):
        return None
    expr, variable = _parsed_expression(expression, named)
    if named and named != variable:
        return None
    deriv = sp.diff(expr, sp.Symbol(variable), order)
    return {
        "request_id": "assisted",
        "solver": "evaluate",
        "expression": sp.sstr(deriv),
        "variable": variable,
        "extra_params": {"substitutions": {variable: _bound(point)}},
    }


def _integral_body(payload: dict[str, Any]) -> dict[str, object] | None:
    expression = _field(payload, "expression")
    lower = _field(payload, "lower")
    upper = _field(payload, "upper")
    if not expression or not lower or not upper:
        return None
    named = _field(payload, "variable") or None
    expr, variable = _parsed_expression(expression, named)
    if named and named != variable:
        return None
    return {
        "request_id": "assisted",
        "solver": "definite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
        "lower_bound": _bound(lower),
        "upper_bound": _bound(upper),
    }


def _matrix_body(solver: str, payload: dict[str, Any], *, select: bool) -> dict[str, object] | None:
    matrix = _field(payload, "matrix")
    if not matrix:
        return None
    body: dict[str, object] = {
        "request_id": "assisted",
        "solver": solver,
        "matrix": _matrix(matrix),
    }
    if not select:
        return body
    chosen = _field(payload, "select").lower()
    if chosen not in _SELECT:
        return None
    body["extra_params"] = {"select": "largest"}
    return body


def displayed_number(question: str, response: Any) -> float | None:
    if response.status != "success" or response.numeric_result is None:
        return None
    number = float(response.numeric_result)
    if not math.isfinite(number):
        return None
    if response.verification is not None and not response.verification.passed:
        return None
    try:
        text = solver_text(question, response)
    except (TypeError, ValueError):
        return None
    if text is None:
        return None
    return parse_numeric_answer(text)


def regex_answer(question: str) -> float | None:
    mapped = interpret_question(question)
    if mapped.get("status") == "needs_clarification":
        return None
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "regex"
    try:
        request = SolverRequest.model_validate(body)
    except ValueError:
        return None
    response = SolverDispatcher().dispatch(request)
    return displayed_number(question, response)


def model_answer(question: str, client: httpx.Client) -> float | None:
    payload = _ask(question, client)
    if payload is None:
        return None
    request = request_from_pieces(question, payload)
    if request is None:
        return None
    response = SolverDispatcher().dispatch(request)
    return displayed_number(question, response)


def _ask(question: str, client: httpx.Client) -> dict[str, Any] | None:
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM}]
    for sample, reply in EXAMPLES:
        messages.append({"role": "user", "content": sample})
        messages.append({"role": "assistant", "content": reply})
    messages.append({"role": "user", "content": question})
    body = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_predict": 300},
    }
    try:
        response = client.post(f"{HOST}/api/chat", json=body)
        response.raise_for_status()
        body_json = response.json()
    except (httpx.HTTPError, json.JSONDecodeError):
        return None
    message = body_json.get("message") if isinstance(body_json, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        return None
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_file(path: Path, client: httpx.Client) -> dict[str, Any]:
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
            number = model_answer(question, client)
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
    with httpx.Client(timeout=60.0) as client:
        try:
            tags = client.get(f"{HOST}/api/tags")
            tags.raise_for_status()
        except httpx.HTTPError as exc:
            print(f"Ollama is not available: {exc.__class__.__name__}")
            return 1
        names = [item.get("name", "") for item in tags.json().get("models", [])]
        if not any(name == MODEL or name.startswith(MODEL + ":") for name in names):
            print(f"{MODEL} is not loaded")
            return 1
        for path in paths:
            report = run_file(path, client)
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
