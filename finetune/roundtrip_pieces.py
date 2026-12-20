"""Round-trip solver pieces from train and valid through the backend.

The generator answer is not stored on the row. This script rebuilds the
generator SolverRequest from the copied pieces and the row solver name,
then builds a request from the same pieces with the backend. A row matches
when the two requests agree on solver, normalised expression and numbers,
and when the two dispatch results agree. Training files are read only.
"""
from __future__ import annotations

import ast
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.schemas.models import SolverRequest
from app.solvers.core_math import safe_expr
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.question_map import _bound, _matrix, _parsed_expression
from app.solvers.request_fallback import request_from_pieces
from app.inputs.notation import normalize_expression

DATA = Path("/tmp/stem-pieces-format")
REL_TOL = 1e-8
ABS_TOL = 1e-12
INTEGRAL_SOLVERS = {
    "definite_integral",
    "numerical_integral",
    "trapezoid_integral",
    "simpson_integral",
}
_GLUED_FUNCTION = re.compile(
    r"(?<![A-Za-z])([A-Za-z])(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log|exp|sqrt|abs)\s*\(",
    re.I,
)


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _field(payload: dict[str, Any], name: str) -> str:
    value = payload.get(name)
    if value is None:
        return ""
    return str(value).strip()


def _literal_numbers(text: str) -> list[float]:
    parsed = ast.literal_eval(text)
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("expected a list of numbers")
    numbers: list[float] = []
    for item in parsed:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError("list entries must be numbers")
        numbers.append(float(item))
    return numbers


def _unglue_functions(expression: str) -> str:
    return _GLUED_FUNCTION.sub(r"\1*\2(", expression)


def _constant_piece(expression: str) -> str:
    normalised = normalize_expression(_unglue_functions(expression), [])
    expr = safe_expr(normalised, [])
    if expr.free_symbols:
        raise ValueError("expression needs one variable")
    return sp.sstr(expr)


def _parsed_piece(expression: str, variable: str) -> str:
    cleaned = _unglue_functions(expression)
    if variable:
        expr, _name = _parsed_expression(cleaned, variable)
        return sp.sstr(expr)
    try:
        return _constant_piece(cleaned)
    except (TypeError, ValueError):
        expr, _name = _parsed_expression(cleaned, None)
        return sp.sstr(expr)


def _equation_piece(expression: str, variable: str) -> str:
    if expression.count("=") != 1:
        raise ValueError("equation needs one equals sign")
    left, right = expression.split("=", 1)
    left_text = _parsed_piece(left.strip(), variable)
    if right.strip() in {"0", "0.0"}:
        right_text = "0"
    else:
        right_text = (
            _parsed_piece(right.strip(), variable)
            if re.search(r"[A-Za-z]", right)
            else _constant_piece(right.strip())
        )
    return f"{left_text} = {right_text}"


def _infinity_point(text: str) -> str | float:
    key = text.strip().lower().replace(" ", "")
    if key in {"oo", "+oo", "inf", "+inf", "infinity", "∞", "+∞"}:
        return "oo"
    if key in {"-oo", "-inf", "-infinity", "-∞"}:
        return "-oo"
    return _bound(text)


def _normal_side(question: str, payload: dict[str, Any]) -> str:
    copied = _field(payload, "side").lower()
    if copied in {"less", "greater", "between"}:
        return copied
    lowered = question.lower()
    if _field(payload, "lower") and _field(payload, "upper"):
        return "between"
    if re.search(r"\b(?:below|less than)\b", lowered):
        return "less"
    if re.search(r"\b(?:above|greater than|exceeds)\b", lowered):
        return "greater"
    raise ValueError("normal probability side is missing")


def generator_request(row: dict[str, Any], payload: dict[str, Any]) -> SolverRequest:
    solver = str(row.get("solver") or "")
    question = str(row.get("instruction") or "")
    body: dict[str, Any] = {"request_id": "generator", "solver": solver}
    expression = _field(payload, "expression")
    variable = _field(payload, "variable")
    extra: dict[str, Any] = {}

    if solver == "solve_equation":
        if not expression or not variable:
            raise ValueError("equation pieces are missing")
        body["expression"] = _equation_piece(expression, variable)
        body["variable"] = variable
    elif expression and solver not in {
        "mean",
        "median",
        "variance",
        "standard_deviation",
        "percentile",
        "vector_dot",
        "vector_cross",
        "vector_norm",
    }:
        body["expression"] = _parsed_piece(expression, variable)
        if variable:
            body["variable"] = variable

    if _field(payload, "matrix"):
        body["matrix"] = _matrix(_field(payload, "matrix"))
    if _field(payload, "data"):
        body["data"] = _literal_numbers(_field(payload, "data"))
    if _field(payload, "vector"):
        body["values"] = _literal_numbers(_field(payload, "vector"))
    if _field(payload, "degree"):
        body["degree"] = int(float(_field(payload, "degree")))
    if solver in INTEGRAL_SOLVERS:
        lower = _field(payload, "lower")
        upper = _field(payload, "upper")
        if lower:
            body["lower_bound"] = _bound(lower)
        if upper:
            body["upper_bound"] = _bound(upper)
        if _field(payload, "n"):
            extra["n"] = int(float(_field(payload, "n")))
    if solver == "sequence_sum":
        extra["start"] = int(_bound(_field(payload, "lower") or _field(payload, "start")))
        extra["stop"] = int(_bound(_field(payload, "upper") or _field(payload, "stop")))
    if solver == "limit":
        extra["point"] = _infinity_point(_field(payload, "point"))
        extra["direction"] = "+-"
    if solver == "differentiate" and _field(payload, "point"):
        extra["point"] = _bound(_field(payload, "point"))
    if solver == "taylor_series":
        extra["point"] = _bound(_field(payload, "point") or "0")
    if solver == "matrix_eigenvalues" and _field(payload, "select"):
        extra["select"] = "largest"
    if solver == "matrix_multiply":
        extra["matrix_b"] = _matrix(_field(payload, "matrix_b"))
    if solver in {"vector_dot", "vector_cross"}:
        extra["vector_b"] = _literal_numbers(_field(payload, "vector_b"))
    if solver == "solve_linear_system":
        body["vector"] = _literal_numbers(_field(payload, "rhs"))
    if solver == "percentile":
        extra["percentile"] = float(_field(payload, "percentile"))
    if solver == "normal_probability":
        extra["mean"] = float(_field(payload, "mean"))
        extra["standard_deviation"] = float(_field(payload, "standard_deviation"))
        extra["side"] = _normal_side(question, payload)
        if extra["side"] == "between":
            extra["lower"] = float(_field(payload, "lower"))
            extra["upper"] = float(_field(payload, "upper"))
        else:
            extra["x"] = float(_field(payload, "x"))
    if solver == "binomial_probability":
        extra["n"] = int(float(_field(payload, "n")))
        extra["k"] = int(float(_field(payload, "k")))
        extra["p"] = float(_field(payload, "p"))
    if solver == "z_score":
        extra["value"] = float(_field(payload, "value"))
        extra["mean"] = float(_field(payload, "mean"))
        extra["standard_deviation"] = float(_field(payload, "standard_deviation"))
    if solver == "unit_convert":
        extra["value"] = float(_field(payload, "value"))
        extra["from_unit"] = _field(payload, "from_unit")
        extra["to_unit"] = _field(payload, "to_unit")
    if solver == "chemistry_molar_mass":
        extra["formula"] = _field(payload, "formula")
    if solver == "physics_kinematics":
        for name in ("initial_velocity", "final_velocity", "acceleration", "time", "displacement"):
            piece = _field(payload, name)
            if piece:
                extra[name] = float(piece)
        target = _field(payload, "target")
        if not target:
            lowered = question.lower()
            if "final velocity" in lowered:
                target = "final_velocity"
            elif "distance" in lowered or "displacement" in lowered:
                target = "displacement"
            elif "acceleration" in lowered:
                target = "acceleration"
        extra["target"] = target
    physics_fields = {
        "physics_force": ("mass", "acceleration"),
        "physics_kinetic_energy": ("mass", "velocity"),
        "physics_momentum": ("mass", "velocity"),
        "physics_potential_energy": ("mass", "height"),
        "physics_pressure": ("force", "area"),
        "physics_density": ("mass", "volume"),
        "physics_wave_speed": ("frequency", "wavelength"),
        "physics_heat_energy": ("mass", "specific_heat", "temperature_change"),
        "physics_ideal_gas": ("pressure", "volume", "moles", "temperature"),
        "physics_work": ("force", "displacement", "angle_degrees"),
    }
    if solver in physics_fields:
        for name in physics_fields[solver]:
            extra[name] = float(_field(payload, name))
        if solver == "physics_force":
            mass_piece = _field(payload, "mass")
            if re.search(rf"{re.escape(mass_piece)}\s*g\b", question):
                extra["mass"] = extra["mass"] / 1000.0
    if solver == "physics_ohms_law":
        for name in ("voltage", "current", "resistance"):
            piece = _field(payload, name)
            if piece:
                extra[name] = float(piece)
    if solver == "physics_electrical_power":
        for name in ("voltage", "current", "resistance"):
            piece = _field(payload, name)
            if piece:
                extra[name] = float(piece)
    if extra:
        body["extra_params"] = extra
    return SolverRequest.model_validate(body)


def _norm_expr(text: str | None, variable: str) -> str | None:
    if not text:
        return None
    if text.count("=") == 1:
        left, right = text.split("=", 1)
        return f"{_norm_expr(left.strip(), variable)} = {_norm_expr(right.strip(), variable)}"
    try:
        expr = safe_expr(text, [variable] if variable else [])
        return sp.sstr(expr)
    except (TypeError, ValueError):
        return " ".join(text.split())


def _values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(float(left), float(right), rel_tol=REL_TOL, abs_tol=ABS_TOL)
    if isinstance(left, dict) and isinstance(right, dict):
        if set(left) != set(right):
            return False
        return all(_values_equal(left[key], right[key]) for key in left)
    if isinstance(left, (list, tuple)) and isinstance(right, (list, tuple)):
        if len(left) != len(right):
            return False
        return all(_values_equal(a, b) for a, b in zip(left, right))
    if left is None or right is None:
        return left is right
    return str(left) == str(right)


def _canonical_request(request: SolverRequest) -> dict[str, Any]:
    extra = dict(request.extra_params)
    if request.solver == "limit" and "direction" not in extra:
        extra["direction"] = "+-"
    return {
        "solver": request.solver,
        "expression": _norm_expr(request.expression, request.variable),
        "variable": request.variable,
        "lower_bound": request.lower_bound,
        "upper_bound": request.upper_bound,
        "matrix": request.matrix,
        "vector": request.vector,
        "values": request.values,
        "data": request.data,
        "degree": request.degree,
        "extra_params": extra,
    }


def requests_match(gold: SolverRequest, backend: SolverRequest, payload: dict[str, Any]) -> tuple[bool, str]:
    if gold.solver == "differentiate" and _field(payload, "point"):
        if backend.solver != "evaluate":
            return False, f"request solver differs gold=differentiate backend={backend.solver}"
        variable = gold.variable
        point = _bound(_field(payload, "point"))
        expr = safe_expr(gold.expression or "", [variable])
        expected = sp.sstr(sp.diff(expr, sp.Symbol(variable)))
        shown = _norm_expr(backend.expression, backend.variable)
        if shown != expected:
            return False, f"request expression differs gold={expected} backend={shown}"
        substitutions = backend.extra_params.get("substitutions")
        if not isinstance(substitutions, dict) or not _values_equal(substitutions.get(variable), point):
            return False, "request point differs"
        return True, ""
    left = _canonical_request(gold)
    right = _canonical_request(backend)
    if left["solver"] != right["solver"]:
        return False, f"request solver differs gold={left['solver']} backend={right['solver']}"
    for key in ("expression", "variable", "degree"):
        if left[key] != right[key]:
            return False, f"request {key} differs gold={left[key]} backend={right[key]}"
    for key in ("lower_bound", "upper_bound", "matrix", "vector", "values", "data", "extra_params"):
        if not _values_equal(left[key], right[key]):
            return False, f"request {key} differs gold={left[key]} backend={right[key]}"
    return True, ""


def results_match(gold: Any, backend: Any, gold_request: SolverRequest, payload: dict[str, Any]) -> tuple[bool, str]:
    if gold.status != "success" or backend.status != "success":
        return False, f"dispatch status gold={gold.status} backend={backend.status} gold_error={gold.error} backend_error={backend.error}"
    if gold_request.solver == "differentiate" and _field(payload, "point"):
        variable = gold_request.variable
        point = _bound(_field(payload, "point"))
        expr = safe_expr(gold_request.expression or "", [variable])
        expected = float(sp.N(sp.diff(expr, sp.Symbol(variable)).subs(sp.Symbol(variable), point)))
        shown = backend.numeric_result
        if shown is None or not math.isclose(float(shown), expected, rel_tol=REL_TOL, abs_tol=ABS_TOL):
            return False, f"dispatch number differs gold={expected} backend={shown}"
        return True, ""
    if not _values_equal(gold.result, backend.result):
        return False, f"dispatch result differs gold={gold.result} backend={backend.result}"
    if gold.numeric_result is None and backend.numeric_result is None:
        if (gold.exact_result or "") != (backend.exact_result or ""):
            if not _values_equal(gold.exact_result, backend.exact_result):
                return False, f"dispatch text differs gold={gold.exact_result} backend={backend.exact_result}"
        return True, ""
    if not _values_equal(gold.numeric_result, backend.numeric_result):
        return False, f"dispatch number differs gold={gold.numeric_result} backend={backend.numeric_result}"
    return True, ""


def main() -> int:
    data = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    dispatcher = SolverDispatcher()
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    failures: list[str] = []
    rows = load_rows(data / "train.jsonl") + load_rows(data / "valid.jsonl")
    solver_rows = [row for row in rows if row.get("task_type") == "solver"]
    for index, row in enumerate(solver_rows):
        question = str(row.get("instruction") or "")
        payload = json.loads(str(row.get("output") or "{}"))
        operation = str(payload.get("operation") or "")
        totals[operation][1] += 1
        try:
            gold_request = generator_request(row, payload)
            gold_response = dispatcher.dispatch(gold_request)
        except (TypeError, ValueError, KeyError, SyntaxError) as exc:
            failures.append(f"{index}\t{operation}\tgold rebuild failed: {exc}\t{question}")
            continue
        request = request_from_pieces(question, payload)
        if request is None:
            failures.append(f"{index}\t{operation}\tbackend did not build a request\t{question}")
            continue
        response = dispatcher.dispatch(request)
        same_request, request_reason = requests_match(gold_request, request, payload)
        if not same_request:
            failures.append(f"{index}\t{operation}\t{request_reason}\t{question}")
            continue
        same_result, result_reason = results_match(gold_response, response, gold_request, payload)
        if not same_result:
            failures.append(f"{index}\t{operation}\t{result_reason}\t{question}")
            continue
        totals[operation][0] += 1
    matched = sum(item[0] for item in totals.values())
    total = sum(item[1] for item in totals.values())
    print(f"overall\t{matched}\t{total}\t{(matched / total) if total else 0:.4f}")
    print("operation\tmatched\ttotal\trate")
    for operation in sorted(totals):
        hit, count = totals[operation]
        print(f"{operation}\t{hit}\t{count}\t{(hit / count) if count else 0:.4f}")
    print(f"failures\t{len(failures)}")
    for line in failures:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
