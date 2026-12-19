"""Ask a small model to copy one calculation, then keep only a checked request.

Chat calls this after the regex mapper returns nothing. The model may only
copy pieces that already appear in the question. A copied piece still has to
survive the expression parser, the SolverRequest schema, and a finite solver
number before anything is shown.
"""
from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx
import sympy as sp

from app.orchestrator.self_healing import parse_numeric_answer
from app.schemas.models import SolverRequest
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.question_map import _ORDER_LABEL
from app.solvers.question_map import _bound
from app.solvers.question_map import _derivative_order
from app.solvers.question_map import _matrix
from app.solvers.question_map import _matrix_text
from app.solvers.question_map import _parsed_expression
from app.solvers.question_map import _plain
from app.solvers.question_map import asks_other_quantity
from app.solvers.question_map import question_reading
from app.solvers.question_map import solver_text

HOST = "http://127.0.0.1:11434"
DEFAULT_REQUEST_MODEL = "qwen2.5:1.5b"
_SELECT = frozenset({
    "larger", "largest", "biggest", "greatest", "greater", "bigger", "higher",
    "top", "maximum", "max", "dominant", "of the two",
})
_OPERATIONS = frozenset({
    "derivative",
    "integral",
    "indefinite_integral",
    "limit",
    "sum",
    "kinematics",
    "determinant",
    "eigenvalue",
    "refuse",
})
_PIECE_FIELDS = (
    "expression",
    "lower",
    "upper",
    "point",
    "matrix",
    "rounding",
    "select",
    "start",
    "stop",
    "target",
    "initial_velocity",
    "final_velocity",
    "acceleration",
    "time",
    "displacement",
    "direction",
)
_KIN_TARGETS = {
    "initial_velocity": "initial_velocity",
    "initial velocity": "initial_velocity",
    "initial speed": "initial_velocity",
    "final_velocity": "final_velocity",
    "final velocity": "final_velocity",
    "final speed": "final_velocity",
    "acceleration": "acceleration",
    "time": "time",
    "displacement": "displacement",
}
_FALLBACK_MARK = re.compile(r"\d|=|[\[\](){}]")
_FAMILY_CUE = re.compile(
    r"(?:"
    r"\b(?:limits?|lim|derivatives?|differentiate[sd]?|slope|steep(?:ness)?|"
    r"rate of change|changing at|rate at which|"
    r"integrals?|integrate[sd]?|antiderivatives?|area under|"
    r"series|sums?|summation|"
    r"determinants?|det|"
    r"eigenvalues?|"
    r"kinematics|velocity|acceleration|displacement|speed|"
    r"how far|how steep|from rest)\b"
    r"|d[a-z]/d[a-z]|d/d[a-z]|[A-Za-z]'\s*\("
    r")",
    re.I,
)
RequestSource = Literal["regex", "model"]

SYSTEM = (
    "You extract one calculation from a question. Reply with one JSON object.\n"
    "Copy expression, lower, upper, point, matrix, rounding, and select exactly as they "
    "appear in the question. Do not rewrite symbols, do not simplify, and do not compute.\n"
    "When the question writes a function with '=', copy only the text after the '='. "
    "Never copy the name in front of it, such as v(t) or y.\n"
    "Never rewrite a power or a multiplication. Copy x^2 as x^2 and 2x as 2x.\n"
    "operation is derivative, integral, determinant, eigenvalue, or refuse.\n"
    "Also allowed: limit, sum, indefinite_integral, kinematics.\n"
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
        "Given h(w) = w^2 + 1, what is the derivative when w = 3?",
        '{"operation":"derivative","expression":"w^2 + 1","variable":"w","lower":"","upper":"","point":"3","matrix":"","rounding":"","select":""}',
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

FAMILY_SYSTEM = (
    "You extract one calculation from a question. Reply with one JSON object.\n"
    "Copy expression, lower, upper, point, matrix, rounding, select, start, stop, "
    "initial_velocity, final_velocity, acceleration, time, and displacement exactly as they "
    "appear in the question. Do not rewrite symbols, do not simplify, and do not compute.\n"
    "When the question writes a function with '=', copy only the text after the '='. "
    "Never copy the name in front of it, such as v(t) or y.\n"
    "Never rewrite a power or a multiplication. Copy x^2 as x^2 and 2x as 2x.\n"
    "operation is one of these names:\n"
    "derivative: differentiate an expression, and copy the point when a value is asked.\n"
    "integral: integrate an expression from a lower bound to an upper bound, including infinity.\n"
    "indefinite_integral: write the antiderivative of an expression.\n"
    "limit: take the limit of an expression as the variable approaches a point.\n"
    "sum: add an expression from an integer start to an integer stop.\n"
    "kinematics: solve one missing quantity from initial velocity, final velocity, acceleration, time, and displacement.\n"
    "determinant: compute the determinant of one square matrix.\n"
    "eigenvalue: pick the largest eigenvalue of one square matrix.\n"
    "refuse: a piece is missing, more than one calculation is asked, or you are unsure.\n"
    "variable is the single letter of the unknown, copied from the question, or an empty string.\n"
    "target is the missing kinematics quantity name, or an empty string.\n"
    "Unused strings are empty."
)

FAMILY_EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "What is the limit of sin(4*w)/w as w approaches 0?",
        '{"operation":"limit","expression":"sin(4*w)/w","variable":"w","lower":"","upper":"","point":"0","matrix":"","rounding":"","select":"","start":"","stop":"","target":"","initial_velocity":"","final_velocity":"","acceleration":"","time":"","displacement":"","direction":""}',
    ),
    (
        "Find the sum of 2*n + 1 for n from 1 to 5.",
        '{"operation":"sum","expression":"2*n + 1","variable":"n","lower":"","upper":"","point":"","matrix":"","rounding":"","select":"","start":"1","stop":"5","target":"","initial_velocity":"","final_velocity":"","acceleration":"","time":"","displacement":"","direction":""}',
    ),
    (
        "What is the indefinite integral of 6*u?",
        '{"operation":"indefinite_integral","expression":"6*u","variable":"u","lower":"","upper":"","point":"","matrix":"","rounding":"","select":"","start":"","stop":"","target":"","initial_velocity":"","final_velocity":"","acceleration":"","time":"","displacement":"","direction":""}',
    ),
    (
        "Find the integral of exp(-t) from 0 to infinity.",
        '{"operation":"integral","expression":"exp(-t)","variable":"t","lower":"0","upper":"infinity","point":"","matrix":"","rounding":"","select":"","start":"","stop":"","target":"","initial_velocity":"","final_velocity":"","acceleration":"","time":"","displacement":"","direction":""}',
    ),
    (
        "A cart starts at 2 m/s and accelerates at 3 m/s**2 for 4 s. What is the final velocity?",
        '{"operation":"kinematics","expression":"","variable":"","lower":"","upper":"","point":"","matrix":"","rounding":"","select":"","start":"","stop":"","target":"final velocity","initial_velocity":"2","final_velocity":"","acceleration":"3","time":"4","displacement":"","direction":""}',
    ),
)


@dataclass(frozen=True)
class PreparedCalculation:
    request: SolverRequest
    reading: str
    source: RequestSource


class RequestModel(Protocol):
    def ask(self, question: str) -> dict[str, Any] | None:
        """Return the model's JSON object, or None when the call fails."""


class OllamaRequestModel:
    """JSON extraction against the local Ollama server. This is not the chat model."""

    def __init__(self, model: str, host: str = HOST) -> None:
        self.model = model
        self.host = host

    @classmethod
    def from_env(cls) -> OllamaRequestModel:
        return cls(os.environ.get("STEMMATRIX_REQUEST_MODEL", DEFAULT_REQUEST_MODEL))

    def ask(self, question: str) -> dict[str, Any] | None:
        with httpx.Client(timeout=60.0) as client:
            return _ask(question, client, self.model, self.host)


def question_has_family_cue(question: str) -> bool:
    """True when the question names an operation the solver can do."""
    return _FAMILY_CUE.search(question) is not None


def question_can_fallback(question: str) -> bool:
    """True when the copy model may run. A digit alone is not enough."""
    return _FALLBACK_MARK.search(question) is not None and question_has_family_cue(question)


def prepare_regex(question: str) -> PreparedCalculation | None:
    mapped = interpret_question(question)
    if mapped.get("status") == "needs_clarification":
        return None
    body = {key: value for key, value in mapped.items() if key != "confidence"}
    body["request_id"] = "regex"
    try:
        request = SolverRequest.model_validate(body)
    except ValueError:
        return None
    reading = question_reading(question) or describe_solver(request)
    return PreparedCalculation(request, reading, "regex")


def prepare_model(question: str, payload: dict[str, Any]) -> PreparedCalculation | None:
    request = request_from_pieces(question, payload)
    if request is None:
        return None
    return PreparedCalculation(request, model_reading(question, payload, request), "model")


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
    for name in _PIECE_FIELDS:
        piece = _field(payload, name)
        if piece and piece not in question:
            return False
    return True


def request_from_pieces(question: str, payload: dict[str, Any]) -> SolverRequest | None:
    if not pieces_are_copied(question, payload):
        return None
    if asks_other_quantity(question):
        return None
    operation = _field(payload, "operation")
    try:
        if operation == "derivative":
            body = _derivative_body(question, payload)
        elif operation == "integral":
            body = _integral_body(payload)
        elif operation == "indefinite_integral":
            body = _indefinite_body(payload)
        elif operation == "limit":
            body = _limit_body(payload)
        elif operation == "sum":
            body = _sum_body(payload)
        elif operation == "kinematics":
            body = _kinematics_body(payload)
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
    if not expression:
        return None
    if not point:
        named = _field(payload, "variable") or None
        expr, variable = _parsed_expression(expression, named)
        if named and named != variable:
            return None
        return {
            "request_id": "assisted",
            "solver": "differentiate",
            "expression": sp.sstr(expr),
            "variable": variable,
        }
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
    lower_inf = _infinity_piece(lower)
    upper_inf = _infinity_piece(upper)
    body: dict[str, object] = {
        "request_id": "assisted",
        "solver": "definite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
    }
    extra: dict[str, object] = {}
    if lower_inf is None:
        body["lower_bound"] = _bound(lower)
    else:
        extra["lower"] = lower_inf
    if upper_inf is None:
        body["upper_bound"] = _bound(upper)
    else:
        extra["upper"] = upper_inf
    if extra:
        body["extra_params"] = extra
    return body


def _infinity_piece(text: str) -> str | None:
    key = text.strip().lower().replace(" ", "")
    if key in {"oo", "+oo", "inf", "+inf", "infinity", "∞", "+∞"}:
        return "oo"
    if key in {"-oo", "-inf", "-infinity", "-∞"}:
        return "-oo"
    return None


def _indefinite_body(payload: dict[str, Any]) -> dict[str, object] | None:
    expression = _field(payload, "expression")
    if not expression:
        return None
    named = _field(payload, "variable") or None
    expr, variable = _parsed_expression(expression, named)
    if named and named != variable:
        return None
    return {
        "request_id": "assisted",
        "solver": "indefinite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
    }


def _limit_body(payload: dict[str, Any]) -> dict[str, object] | None:
    expression = _field(payload, "expression")
    point = _field(payload, "point")
    if not expression or not point:
        return None
    named = _field(payload, "variable") or None
    expr, variable = _parsed_expression(expression, named)
    if named and named != variable:
        return None
    infinity = _infinity_piece(point)
    direction = _field(payload, "direction") or "+-"
    if direction not in {"+", "-", "+-"}:
        return None
    return {
        "request_id": "assisted",
        "solver": "limit",
        "expression": sp.sstr(expr),
        "variable": variable,
        "extra_params": {
            "point": infinity if infinity is not None else _bound(point),
            "direction": direction,
        },
    }


def _sum_body(payload: dict[str, Any]) -> dict[str, object] | None:
    expression = _field(payload, "expression")
    start = _field(payload, "start") or _field(payload, "lower")
    stop = _field(payload, "stop") or _field(payload, "upper")
    if not expression or not start or not stop:
        return None
    named = _field(payload, "variable") or None
    expr, variable = _parsed_expression(expression, named)
    if named and named != variable:
        return None
    start_value = _bound(start)
    stop_value = _bound(stop)
    if not float(start_value).is_integer() or not float(stop_value).is_integer():
        return None
    return {
        "request_id": "assisted",
        "solver": "sequence_sum",
        "expression": sp.sstr(expr),
        "variable": variable,
        "extra_params": {"start": int(start_value), "stop": int(stop_value)},
    }


def _copied_number(piece: str) -> float:
    match = re.search(r"[+-]?\d+(?:\.\d+)?", piece)
    if match is None:
        raise ValueError("missing number")
    number = float(match.group())
    if not math.isfinite(number):
        raise ValueError("number is not finite")
    return number


def _kinematics_body(payload: dict[str, Any]) -> dict[str, object] | None:
    extra: dict[str, object] = {}
    for name in ("initial_velocity", "final_velocity", "acceleration", "time", "displacement"):
        piece = _field(payload, name)
        if piece:
            extra[name] = _copied_number(piece)
    target = _field(payload, "target")
    if target:
        mapped = _KIN_TARGETS.get(target.lower())
        if mapped is None:
            return None
        extra["target"] = mapped
    if len([name for name in extra if name != "target"]) < 3:
        return None
    return {
        "request_id": "assisted",
        "solver": "physics_kinematics",
        "extra_params": extra,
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


def model_reading(question: str, payload: dict[str, Any], request: SolverRequest) -> str:
    operation = _field(payload, "operation")
    if operation == "derivative":
        expr, variable = _parsed_expression(_field(payload, "expression"), _field(payload, "variable") or None)
        order = _derivative_order(question.lower())
        point_text = _field(payload, "point")
        if not point_text:
            return f"{_ORDER_LABEL[order]} of {sp.sstr(expr)}"
        point = _plain(_bound(point_text))
        return f"{_ORDER_LABEL[order]} of {sp.sstr(expr)} at {variable} = {point}"
    if operation == "integral" and request.expression and request.lower_bound is not None and request.upper_bound is not None:
        return (
            f"integral of {request.expression} from {_plain(float(request.lower_bound))} "
            f"to {_plain(float(request.upper_bound))}"
        )
    if operation == "determinant" and request.matrix is not None:
        return f"determinant of {_matrix_text(request.matrix)}"
    if operation == "eigenvalue" and request.matrix is not None:
        return f"largest eigenvalue of {_matrix_text(request.matrix)}"
    return describe_solver(request)


def describe_solver(request: SolverRequest) -> str:
    if request.solver == "definite_integral" and request.expression and request.lower_bound is not None and request.upper_bound is not None:
        return f"integral of {request.expression} from {_plain(float(request.lower_bound))} to {_plain(float(request.upper_bound))}"
    if request.solver == "differentiate" and request.expression:
        return f"derivative of {request.expression}"
    if request.solver == "matrix_determinant" and request.matrix is not None:
        return f"determinant of {_matrix_text(request.matrix)}"
    if request.solver == "matrix_eigenvalues" and request.matrix is not None:
        shown = _matrix_text(request.matrix)
        if request.extra_params.get("select") == "largest":
            return f"largest eigenvalue of {shown}"
        return f"eigenvalues of {shown}"
    if request.solver == "limit" and request.expression:
        point = request.extra_params.get("point")
        return f"limit of {request.expression} as {request.variable} approaches {point}"
    if request.solver == "sequence_sum" and request.expression:
        start = request.extra_params.get("start")
        stop = request.extra_params.get("stop")
        return f"sum of {request.expression} from {start} to {stop}"
    if request.solver == "indefinite_integral" and request.expression:
        return f"indefinite integral of {request.expression}"
    if request.solver == "physics_kinematics":
        target = request.extra_params.get("target") or "quantity"
        return f"kinematics {str(target).replace('_', ' ')}"
    if request.solver == "evaluate" and request.expression:
        substitutions = request.extra_params.get("substitutions")
        if isinstance(substitutions, dict) and len(substitutions) == 1:
            name, value = next(iter(substitutions.items()))
            return f"value of {request.expression} at {name} = {_plain(float(value))}"
        return f"value of {request.expression}"
    if request.solver == "physics_force":
        mass = request.extra_params.get("mass")
        acceleration = request.extra_params.get("acceleration")
        return f"force from mass {mass} and acceleration {acceleration}"
    return request.solver.replace("_", " ")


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
    prepared = prepare_regex(question)
    if prepared is None:
        return None
    response = SolverDispatcher().dispatch(prepared.request)
    return displayed_number(question, response)


def model_answer(question: str, client: httpx.Client, model: OllamaRequestModel | None = None) -> float | None:
    reader = model or OllamaRequestModel.from_env()
    payload = _ask(question, client, reader.model, reader.host)
    if payload is None:
        return None
    prepared = prepare_model(question, payload)
    if prepared is None:
        return None
    response = SolverDispatcher().dispatch(prepared.request)
    return displayed_number(question, response)


def request_messages(
    question: str,
    system: str = SYSTEM,
    examples: tuple[tuple[str, str], ...] = EXAMPLES,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for sample, reply in examples:
        messages.append({"role": "user", "content": sample})
        messages.append({"role": "assistant", "content": reply})
    messages.append({"role": "user", "content": question})
    return messages


def needs_family_retry(question: str, payload: dict[str, Any] | None) -> bool:
    """Retry with the longer family prompt when the short prompt left a new operation incomplete."""
    if payload is None:
        return question_has_family_cue(question)
    operation = _field(payload, "operation")
    if operation == "limit" and not _field(payload, "point"):
        return True
    if operation == "sum" and not (
        (_field(payload, "start") or _field(payload, "lower"))
        and (_field(payload, "stop") or _field(payload, "upper"))
    ):
        return True
    if operation == "kinematics":
        filled = [
            name
            for name in ("initial_velocity", "final_velocity", "acceleration", "time", "displacement")
            if _field(payload, name)
        ]
        return len(filled) < 3
    if operation in {"", "refuse"} and re.search(
        r"\b(?:limit|sum|series|antiderivative|indefinite|infinity|kinematics|acceleration)\b",
        question,
        re.I,
    ):
        return True
    return False


def _ask(question: str, client: httpx.Client, model: str, host: str) -> dict[str, Any] | None:
    payload = _ask_once(question, client, model, host, SYSTEM, EXAMPLES)
    if needs_family_retry(question, payload):
        retry = _ask_once(question, client, model, host, FAMILY_SYSTEM, FAMILY_EXAMPLES)
        if retry is not None:
            return retry
    return payload


def _ask_once(
    question: str,
    client: httpx.Client,
    model: str,
    host: str,
    system: str,
    examples: tuple[tuple[str, str], ...],
) -> dict[str, Any] | None:
    body = {
        "model": model,
        "messages": request_messages(question, system, examples),
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_predict": 400},
    }
    try:
        response = client.post(f"{host}/api/chat", json=body)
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
