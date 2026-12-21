"""Map explicit calculus, series, matrix, and kinematics questions onto a SolverRequest.

The match has to name one expression, one pair of bounds, or one matrix.
Anything else raises ValueError, and interpret_question turns that into a
clarification. This module does not guess a formula that the question left out.
"""
from __future__ import annotations

import ast
import math
import re

import sympy as sp

from app.inputs.notation import FUNCTION_ALIASES, FUNCTION_ARITY, NotationError, normalize_expression
from app.schemas.models import SolverResponse
from app.solvers.core_math import safe_expr

_ALLOWED_WORDS = frozenset({
    "sin", "cos", "tan", "sec", "csc", "cot", "sinh", "cosh", "tanh",
    "ln", "log", "exp", "sqrt", "abs", "pi", "e",
}) | frozenset(FUNCTION_ARITY) | frozenset(FUNCTION_ALIASES)
_FUNC_POWER = re.compile(
    r"\b(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log|exp|sqrt)\s*\^\s*(\d+)\s*\(([^()]*)\)",
    re.I,
)
_DANGLING_POWER = re.compile(
    r"\b(?:sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log|exp|sqrt)\s*\^",
    re.I,
)
_ASSIGN = re.compile(r"(?<![A-Za-z])([A-Za-z])\(\s*([A-Za-z])\s*\)\s*=\s*")
_ROUND = re.compile(
    r"(?i)(?:(?:round\s+to|correct\s+to|to)\s+(\d+)\s+decimal\s+places|(?<!\d)(\d+)\s*d\.?p\.?(?!\w))"
)
_ALL = re.compile(r"\ball\b")
_EIGEN_ONE = re.compile(
    r"\b(?:larger|largest|biggest|greatest|greater|bigger|higher|highest|maximum|max|dominant|top)\b",
    re.I,
)
_EIGEN_OTHER = re.compile(r"\b(?:smaller|smallest|minimum|least|lowest)\b", re.I)
_OF_TWO = re.compile(r"\bof\s+the\s+two\b", re.I)
_DET = re.compile(r"\bdet\b", re.I)
_OTHER_QUANTITY = re.compile(
    r"\b(?:volume|solid of revolution|revolved|rotated|area between|arc length|"
    r"surface area|average value|work|centroid|moment|centre of mass|center of mass|"
    r"rate at which|related rates?)\b",
    re.I,
)
_HOW_FAST = re.compile(r"\bhow (?:fast|quickly)\b", re.I)
_DECEL_ASK = re.compile(
    r"\b(?:deceleration|decelerate|decelerates|decelerated|decelerating|retardation)\b",
    re.I,
)
_STATED_RATE = re.compile(
    r"(?:\bper\s+(?:second|minute|hour)\b|\b(?:cm|mm|m|km|litres?|liters?)/s\b|"
    r"\b(?:cm|mm|m)/s\b)",
    re.I,
)
_RELATED_SHAPE = re.compile(r"\b(?:volume|area|radius)\b", re.I)
_EXPLICIT_FUNCTION = re.compile(
    r"(?:[A-Za-z]\(\s*[A-Za-z]\s*\)|(?<![A-Za-z])[A-Za-z])\s*=\s*[^=]",
)
_POINT_GIVEN = re.compile(r"\b(?:at|when)\s+[A-Za-z]\s*=\s*", re.I)
_WITH_RESPECT = re.compile(r"\bwith respect to\s+[A-Za-z]\b", re.I)
_PLAIN_FUNCTION = re.compile(
    r"(?:"
    r"[A-Za-z]\(\s*[A-Za-z]\s*\)\s*="
    r"|(?<![A-Za-z])[A-Za-z]\s*="
    r"|\d"
    r"|\^|\*\*"
    r"|\b(?:sin|cos|tan|sec|csc|cot|log|ln|exp|sqrt)\b"
    r")",
    re.I,
)
_ORDER_LABEL = {
    1: "derivative",
    2: "second derivative",
    3: "third derivative",
    4: "fourth derivative",
    5: "fifth derivative",
    6: "sixth derivative",
    7: "seventh derivative",
    8: "eighth derivative",
    9: "ninth derivative",
    10: "tenth derivative",
}
_LEADING_ASSIGN = re.compile(r"^(?:[A-Za-z]\(\s*[A-Za-z]\s*\)|[A-Za-z])\s*=\s*")
_ROW_PHRASE = re.compile(r"(?i)\brows\s+(\[[^\[\]]+\](?:\s*,\s*\[[^\[\]]+\])*)")
_BARE_ROWS = re.compile(r"^\s*(\[[^\[\]]+\](?:\s*,\s*\[[^\[\]]+\])*)\s*$")
_DOUBLE_BRACKET = re.compile(r"\[\[[\s\S]*?\]\]")
_BARE_EQUAL = re.compile(r"(?<![A-Za-z])([A-Za-z])\s*=\s*")
_ORDER_WORD = {
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
}
_ORDER_WORD_RE = re.compile(
    r"\b(second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+derivative\b",
    re.I,
)
_ORDER_NUM_RE = re.compile(r"\b(\d+)(?:st|nd|rd|th)\s+derivative\b", re.I)
_PRIME = re.compile(r"([A-Za-z])'\s*\(\s*([^)]+?)\s*\)")
_AT = re.compile(r"\b(?:at|when|for)\s+([A-Za-z])\s*=\s*([A-Za-z0-9.+*/^()\-]+)", re.I)
_POINT_WORD = re.compile(r"\b(?:at|when|for)\b", re.I)
_DIFF_OF = re.compile(r"d([A-Za-z])/d([A-Za-z])")
_D_OF = re.compile(r"(?<![A-Za-z])d/d([A-Za-z])\s+of\s+", re.I)
_CLAUSE_END = r"(?:[?]|(?:\s+round\b)|\.(?=\s|$)|$)"
_SLOPE_OF = re.compile(
    r"(?i)\b(?:slope|rate\s+of\s+change)\s+of\s+(?:the\s+tangent\s+line\s+to\s+)?([A-Za-z])\s*=\s*"
)


def _how_fast_needs_estimate(question: str) -> bool:
    """True when how fast or how quickly asks for a worded rate, not a plain derivative."""
    if _HOW_FAST.search(question) is None:
        return False
    if _STATED_RATE.search(question) is not None or _RELATED_SHAPE.search(question) is not None:
        return True
    has_function = (
        _EXPLICIT_FUNCTION.search(question) is not None
        or _PLAIN_FUNCTION.search(question) is not None
    )
    if not has_function:
        return True
    if _POINT_GIVEN.search(question) is not None:
        return False
    if _WITH_RESPECT.search(question) is not None:
        return False
    return True


def asks_other_quantity(question: str) -> bool:
    """True when the question asks for a quantity the mapped solver does not return."""
    return _OTHER_QUANTITY.search(question) is not None or _how_fast_needs_estimate(question)


def map_question(question: str) -> dict[str, object] | None:
    body, _reading = _map_parts(question)
    return body


def question_reading(question: str) -> str | None:
    """Sentence for a question the mapper accepts, built from the parsed pieces."""
    try:
        _body, reading = _map_parts(question)
    except (TypeError, ValueError):
        return None
    return reading


def _map_parts(question: str) -> tuple[dict[str, object] | None, str | None]:
    text = question.strip().rstrip("?.").strip()
    if asks_other_quantity(text):
        raise ValueError("question asks for a quantity the solver does not compute")
    named = [
        name
        for name, present in (
            ("derivative", _mentions_derivative(text)),
            ("integral", _mentions_integral(text)),
            ("limit", _mentions_limit(text)),
            ("sum", _mentions_sum(text)),
            ("kinematics", _mentions_kinematics(text)),
        )
        if present
    ]
    if len(named) > 1:
        raise ValueError("question names more than one operation")
    if _mentions_eigenvalue(text):
        return _eigenvalue(text)
    if _mentions_determinant(text):
        return _determinant(text)
    if _mentions_limit(text):
        return _limit(text)
    if _mentions_sum(text):
        return _series(text)
    if _mentions_kinematics(text):
        return _kinematics(text)
    if _mentions_integral(text):
        return _integral(text)
    if _mentions_derivative(text):
        return _derivative(text)
    return None, None


def solver_text(question: str, response: SolverResponse) -> str | None:
    """Number to show for a mapped question, including the question's rounding."""
    if response.status != "success":
        return None
    try:
        number = _selected_number(question, response)
    except (TypeError, ValueError, KeyError):
        return response.exact_result
    if number is None:
        return response.exact_result
    number = _deceleration_display(question, response, number)
    if number is None:
        return None
    digits = _round_digits(question)
    if digits is not None:
        return f"{number:.{digits}f}"
    return _plain(number)


def asks_deceleration(question: str) -> bool:
    return _DECEL_ASK.search(question) is not None


def deceleration_unverified(question: str, response: SolverResponse) -> bool:
    """A deceleration ask is unverified unless the solver acceleration is negative."""
    if not asks_deceleration(question) or response.solver != "physics_kinematics":
        return False
    if response.numeric_result is None:
        return False
    quantity = response.result.get("quantity") if isinstance(response.result, dict) else None
    if quantity not in {None, "acceleration"}:
        return False
    return float(response.numeric_result) >= 0


def _deceleration_display(question: str, response: SolverResponse, number: float) -> float | None:
    if not asks_deceleration(question) or response.solver != "physics_kinematics":
        return number
    quantity = response.result.get("quantity") if isinstance(response.result, dict) else None
    if quantity not in {None, "acceleration"}:
        return number
    if number < 0:
        return abs(number)
    return None


def _mentions_eigenvalue(text: str) -> bool:
    return "eigenvalue" in text.lower()


def _mentions_determinant(text: str) -> bool:
    lowered = text.lower()
    return "determinant" in lowered or _DET.search(lowered) is not None


def _mentions_integral(text: str) -> bool:
    lowered = text.lower()
    return (
        "integral" in lowered
        or "integrate" in lowered
        or "area under" in lowered
        or "antiderivative" in lowered
    )


def _mentions_limit(text: str) -> bool:
    lowered = text.lower()
    return "limit" in lowered or re.search(r"\blim\b", lowered) is not None


def _mentions_sum(text: str) -> bool:
    lowered = text.lower()
    return bool(re.search(r"\b(?:sum|series)\b", lowered))


def _mentions_kinematics(text: str) -> bool:
    lowered = text.lower()
    groups = (
        "initial velocity" in lowered or "initial speed" in lowered or "from rest" in lowered or "starts at" in lowered or "starts from" in lowered,
        "final velocity" in lowered or "final speed" in lowered,
        "accelerat" in lowered or "decelerat" in lowered or "retardation" in lowered,
        "displacement" in lowered,
        re.search(r"\btime\b", lowered) is not None,
    )
    motion = groups[0] or groups[1] or groups[3] or "velocity" in lowered or "speed" in lowered
    return sum(1 for item in groups if item) >= 2 and motion


def _mentions_derivative(text: str) -> bool:
    lowered = text.lower().replace("antiderivative", " ")
    if any(phrase in lowered for phrase in (
        "derivative", "differentiate", "its velocity", "changing at", "rate of change", "slope",
    )):
        return True
    return _PRIME.search(text) is not None or _DIFF_OF.search(text) is not None or _D_OF.search(text) is not None


def _eigenvalue(text: str) -> tuple[dict[str, object], str]:
    matrix = _named_matrix(text, "eigenvalue question needs one matrix")
    lowered = text.lower()
    plural = "eigenvalues" in lowered
    of_two = _OF_TWO.search(lowered) is not None
    superlative = _EIGEN_ONE.search(lowered) is not None
    if _EIGEN_OTHER.search(lowered) is not None:
        raise ValueError("eigenvalue question does not say which one")
    wants_largest = superlative or (plural and of_two)
    wants_all = (plural or _ALL.search(lowered) is not None) and not wants_largest
    if not wants_largest and not wants_all:
        raise ValueError("eigenvalue question does not say which one")
    body: dict[str, object] = {
        "solver": "matrix_eigenvalues",
        "matrix": matrix,
        "confidence": "template",
    }
    shown = _matrix_text(matrix)
    if wants_largest:
        body["extra_params"] = {"select": "largest"}
        return body, f"largest eigenvalue of {shown}"
    return body, f"eigenvalues of {shown}"


def _determinant(text: str) -> tuple[dict[str, object], str]:
    matrix = _named_matrix(text, "determinant question needs one matrix")
    body = {
        "solver": "matrix_determinant",
        "matrix": matrix,
        "confidence": "template",
    }
    return body, f"determinant of {_matrix_text(matrix)}"


def _named_matrix(text: str, missing: str) -> list[list[float]]:
    try:
        return _matrix(text)
    except ValueError as exc:
        if str(exc) in {"matrix is missing", "more than one matrix"}:
            raise ValueError(missing) from exc
        raise


def _matrix(text: str) -> list[list[float]]:
    literal = _matrix_literal(text)
    try:
        parsed = ast.literal_eval(literal)
    except (SyntaxError, ValueError) as exc:
        raise ValueError("matrix could not be parsed") from exc
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("matrix could not be parsed")
    rows: list[list[float]] = []
    width: int | None = None
    for row in parsed:
        if not isinstance(row, list) or not row:
            raise ValueError("matrix could not be parsed")
        if width is None:
            width = len(row)
        if len(row) != width:
            raise ValueError("matrix rows differ")
        numbers: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("matrix entries must be numbers")
            if not math.isfinite(float(value)):
                raise ValueError("matrix entries must be finite")
            numbers.append(float(value))
        rows.append(numbers)
    if width != len(rows):
        raise ValueError("matrix must be square")
    return rows


def _matrix_literal(text: str) -> str:
    doubles = [match.group(0) for match in _DOUBLE_BRACKET.finditer(text)]
    phrases = [match.group(1) for match in _ROW_PHRASE.finditer(text)]
    if len(doubles) == 1 and not phrases:
        return doubles[0]
    if len(phrases) == 1 and not doubles:
        return f"[{phrases[0]}]"
    bare = _BARE_ROWS.fullmatch(text.strip())
    if bare is not None and not doubles and not phrases:
        return f"[{bare.group(1)}]"
    if not doubles and not phrases and bare is None:
        raise ValueError("matrix is missing")
    raise ValueError("more than one matrix")


def _matrix_text(rows: list[list[float]]) -> str:
    rendered = ", ".join("[" + ", ".join(_plain(value) for value in row) + "]" for row in rows)
    return f"[{rendered}]"


def _integral(text: str) -> tuple[dict[str, object], str]:
    lowered = text.lower()
    if asks_other_quantity(text):
        raise ValueError("question asks for a quantity the integral does not return")
    if lowered.count(" from ") > 1 or len(re.findall(r"over\s+(?:the\s+interval\s+)?\[", lowered)) > 1:
        raise ValueError("more than one interval")
    if "indefinite" in lowered or "antiderivative" in lowered:
        return _indefinite(text)
    match = _integral_match(text)
    if match is None:
        if re.search(r"(?i)(?:integral\s+of|integrate)\s+", text) and " from " not in lowered and " over " not in lowered:
            return _indefinite(text)
        raise ValueError("integral wording was not recognised")
    expr_text, lower_text, upper_text = match
    expr, variable = _parsed_expression(expr_text)
    lower_inf = _infinity_token(lower_text)
    upper_inf = _infinity_token(upper_text)
    if lower_inf is None and upper_inf is None:
        lower = _bound(lower_text)
        upper = _bound(upper_text)
        body = {
            "solver": "definite_integral",
            "expression": sp.sstr(expr),
            "variable": variable,
            "lower_bound": lower,
            "upper_bound": upper,
            "confidence": "template",
        }
        return body, f"integral of {sp.sstr(expr)} from {_plain(lower)} to {_plain(upper)}"
    extra: dict[str, object] = {}
    body = {
        "solver": "definite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
        "confidence": "template",
        "extra_params": extra,
    }
    shown_lower = lower_inf if lower_inf is not None else _plain(_bound(lower_text))
    shown_upper = upper_inf if upper_inf is not None else _plain(_bound(upper_text))
    if lower_inf is None:
        body["lower_bound"] = _bound(lower_text)
    else:
        extra["lower"] = lower_inf
    if upper_inf is None:
        body["upper_bound"] = _bound(upper_text)
    else:
        extra["upper"] = upper_inf
    return body, f"integral of {sp.sstr(expr)} from {shown_lower} to {shown_upper}"


def _indefinite(text: str) -> tuple[dict[str, object], str]:
    match = re.search(
        r"(?i)(?:indefinite\s+integral|antiderivative|integral)\s+of\s+(.+?)(?:\s+d[a-z])?\s*$",
        text,
    )
    if match is None:
        match = re.search(r"(?i)integrate\s+(.+?)(?:\s+d[a-z])?\s*$", text)
    if match is None:
        raise ValueError("integral wording was not recognised")
    expr, variable = _parsed_expression(match.group(1))
    body = {
        "solver": "indefinite_integral",
        "expression": sp.sstr(expr),
        "variable": variable,
        "confidence": "template",
    }
    return body, f"indefinite integral of {sp.sstr(expr)}"


def _infinity_token(text: str) -> str | None:
    cleaned = text.strip().rstrip(".").strip()
    cleaned = re.sub(r"^[A-Za-z]\s*=\s*", "", cleaned)
    cleaned = re.sub(r"\s*d[a-z]$", "", cleaned, flags=re.I).strip()
    key = cleaned.lower().replace(" ", "")
    if key in {"oo", "+oo", "inf", "+inf", "infinity", "∞", "+∞"}:
        return "oo"
    if key in {"-oo", "-inf", "-infinity", "-∞"}:
        return "-oo"
    return None


def _limit(text: str) -> tuple[dict[str, object], str]:
    match = re.search(
        r"(?i)(?:limit|lim)\s+(?:of\s+)?(.+?)\s+as\s+([A-Za-z])\s+"
        r"(?:approaches|goes\s+to|tends\s+to)\s+(.+?)"
        r"(?:\s+from\s+the\s+(left|right))?\s*$",
        text,
    )
    if match is None:
        raise ValueError("limit wording was not recognised")
    expr, variable = _parsed_expression(match.group(1), match.group(2))
    point_text = match.group(3).strip()
    infinity = _infinity_token(point_text)
    point: object = infinity if infinity is not None else _bound(point_text)
    direction = "+-"
    side = match.group(4)
    if side is not None:
        direction = "-" if side.lower() == "left" else "+"
    body = {
        "solver": "limit",
        "expression": sp.sstr(expr),
        "variable": variable,
        "extra_params": {"point": point, "direction": direction},
        "confidence": "template",
    }
    shown_point = infinity if infinity is not None else _plain(float(point))
    return body, f"limit of {sp.sstr(expr)} as {variable} approaches {shown_point}"


def _series(text: str) -> tuple[dict[str, object], str]:
    patterns = (
        re.compile(
            r"(?i)(?:sum|series)\s+of\s+(.+?)\s+(?:for|as)\s+([A-Za-z])\s+"
            r"(?:from|goes\s+from)\s+(.+?)\s+to\s+(.+?)\s*$"
        ),
        re.compile(
            r"(?i)(?:sum|series)\s+of\s+(.+?)\s+from\s+([A-Za-z])\s*=\s*(.+?)\s+to\s+(?:\2\s*=\s*)?(.+?)\s*$"
        ),
        re.compile(
            r"(?i)(?:sum|series)\s+of\s+(.+?)\s+for\s+([A-Za-z])\s*=\s*(.+?)\s+to\s+(.+?)\s*$"
        ),
    )
    match = None
    expr_text = variable = start_text = stop_text = ""
    for pattern in patterns:
        found = pattern.search(text)
        if found is None:
            continue
        match = found
        expr_text, variable, start_text, stop_text = (found.group(i).strip() for i in range(1, 5))
        break
    if match is None:
        raise ValueError("sum wording was not recognised")
    expr, parsed_variable = _parsed_expression(expr_text, variable)
    start = _whole_bound(start_text)
    stop = _whole_bound(stop_text)
    body = {
        "solver": "sequence_sum",
        "expression": sp.sstr(expr),
        "variable": parsed_variable,
        "extra_params": {"start": start, "stop": stop},
        "confidence": "template",
    }
    return body, f"sum of {sp.sstr(expr)} from {parsed_variable} = {start} to {stop}"


def _whole_bound(text: str) -> int:
    value = _bound(text)
    if not float(value).is_integer():
        raise ValueError("sum bounds must be whole numbers")
    return int(value)


_KIN_FIELDS = (
    "initial_velocity",
    "final_velocity",
    "acceleration",
    "time",
    "displacement",
)
_KIN_LABEL = {
    "initial_velocity": re.compile(
        r"(?i)(?:initial\s+(?:velocity|speed)|starts?\s+(?:at|from)|from\s+rest)"
    ),
    "final_velocity": re.compile(r"(?i)final\s+(?:velocity|speed)"),
    "acceleration": re.compile(r"(?i)accelerat(?:es|ion|ing)(?:\s+at)?"),
    "time": re.compile(r"(?i)(?:for|in|after|time(?:\s+of)?)\s+"),
    "displacement": re.compile(r"(?i)(?:displacement|distance)(?:\s+of)?"),
}
_KIN_ASK = {
    "final_velocity": re.compile(r"(?i)final\s+(?:velocity|speed)|how\s+fast"),
    "initial_velocity": re.compile(r"(?i)initial\s+(?:velocity|speed)"),
    "acceleration": re.compile(
        r"(?i)(?:what|find|compute|evaluate|calculate).{0,40}(?:acceleration|deceleration|retardation)"
        r"|deceleration|retardation"
    ),
    "time": re.compile(r"(?i)how\s+long|(?:what|find|compute).{0,20}time"),
    "displacement": re.compile(r"(?i)how\s+far|displacement|distance"),
}


def _kinematics(text: str) -> tuple[dict[str, object], str]:
    values: dict[str, float] = {}
    if re.search(r"(?i)from\s+rest", text):
        values["initial_velocity"] = 0.0
    for name, label in _KIN_LABEL.items():
        found = label.search(text)
        if found is None:
            continue
        if name == "initial_velocity" and re.search(r"(?i)from\s+rest", found.group(0)):
            values[name] = 0.0
            continue
        number = re.search(r"[+-]?\d+(?:\.\d+)?", text[found.end(): found.end() + 24])
        if number is None:
            continue
        values[name] = float(number.group())
    ask_match = re.search(
        r"(?i)(?:what is|find|compute|evaluate|calculate|how far|how long|how fast)\b.*$",
        text,
    )
    ask_text = ask_match.group(0) if ask_match is not None else text
    asked = [name for name, pattern in _KIN_ASK.items() if pattern.search(ask_text)]
    missing = [name for name in _KIN_FIELDS if name not in values]
    target = None
    if len(asked) == 1 and asked[0] in missing:
        target = asked[0]
    elif len(missing) == 1:
        target = missing[0]
    if target is None or len(values) < 3:
        raise ValueError("kinematics question does not name one missing quantity")
    extra = {name: values[name] for name in values}
    extra["target"] = target
    body = {
        "solver": "physics_kinematics",
        "extra_params": extra,
        "confidence": "template",
    }
    shown = ", ".join(f"{name.replace('_', ' ')} {values[name]:g}" for name in _KIN_FIELDS if name in values)
    return body, f"kinematics {target.replace('_', ' ')} from {shown}"


def _integral_match(text: str) -> tuple[str, str, str] | None:
    numbered = (
        (re.compile(r"(?i)integral\s+of\s+(.+?)\s+between\s+([A-Za-z])\s*=\s*(.+?)\s+and\s+\2\s*=\s*(.+?)" + _CLAUSE_END), (1, 3, 4)),
        (re.compile(r"(?i)area\s+under\s+(?:the\s+curve\s+)?y\s*=\s*(.+?)\s+between\s+([A-Za-z])\s*=\s*(.+?)\s+and\s+\2\s*=\s*(.+?)" + _CLAUSE_END), (1, 3, 4)),
        (re.compile(r"(?i)area\s+under\s+(?:the\s+curve\s+)?y\s*=\s*(.+?)\s+from\s+([A-Za-z])\s*=\s*(.+?)\s+to\s+\2\s*=\s*(.+?)" + _CLAUSE_END), (1, 3, 4)),
        (re.compile(r"(?i)integral\s+of\s+(.+?)\s+from\s+(.+?)\s+to\s+(.+?)(?:\s+d[a-z])?\s*" + _CLAUSE_END), (1, 2, 3)),
        (re.compile(r"(?i)integrate\s+(.+?)\s+from\s+(.+?)\s+to\s+(.+?)(?:\s+d[a-z])?\s*" + _CLAUSE_END), (1, 2, 3)),
        (re.compile(r"(?i)integral\s+from\s+(.+?)\s+to\s+(.+?)\s+of\s+(.+?)(?:\s+d[a-z])?\s*" + _CLAUSE_END), (3, 1, 2)),
        (re.compile(r"(?i)integrate\s+(.+?)\s+over\s+(?:the\s+interval\s+)?\[([^,\]]+)\s*,\s*([^\]]+)\]"), (1, 2, 3)),
    )
    for pattern, indexes in numbered:
        found = pattern.search(text)
        if found is None:
            continue
        return tuple(found.group(index).strip() for index in indexes)
    return None


def _derivative(text: str) -> tuple[dict[str, object], str]:
    lowered = text.lower()
    if "partial derivative" in lowered:
        raise ValueError("unsupported derivative")
    order = _derivative_order(lowered)
    found = _assignments(text)
    if len(found) != 1:
        raise ValueError("derivative question needs one function")
    function_name, variable, expr_text = found[0]
    if not expr_text.strip():
        raise ValueError("missing expression")
    point = _point_text(text, variable, function_name)
    if point is None and _POINT_WORD.search(lowered):
        raise ValueError("derivative question needs a point")
    expr, parsed_variable = _parsed_expression(expr_text, variable)
    if parsed_variable != variable:
        raise ValueError("expression variable does not match")
    symbol = sp.Symbol(variable)
    deriv = sp.diff(expr, symbol, order)
    shown = sp.sstr(expr)
    if point is None:
        # The differentiate solver has no order argument. It always returns the first derivative.
        if order != 1:
            raise ValueError("unsupported derivative")
        body = {
            "solver": "differentiate",
            "expression": shown,
            "variable": variable,
            "confidence": "template",
        }
        return body, f"derivative of {shown}"
    point_value = _bound(point)
    body = {
        "solver": "evaluate",
        "expression": sp.sstr(deriv),
        "variable": variable,
        "extra_params": {"substitutions": {variable: point_value}},
        "confidence": "template",
    }
    return body, f"{_ORDER_LABEL[order]} of {shown} at {variable} = {_plain(point_value)}"


def _assignments(text: str) -> list[tuple[str, str, str]]:
    slopes = list(_SLOPE_OF.finditer(text))
    diffs = list(_D_OF.finditer(text))
    if len(slopes) + len(diffs) > 1:
        raise ValueError("derivative question needs one function")
    if slopes:
        point_names = {name for name, _ in _numeric_points(text)}
        if len(point_names) != 1:
            raise ValueError("derivative question needs a point")
        variable = next(iter(point_names))
        name = slopes[0].group(1)
        return [(name, variable, _cut_expression(text[slopes[0].end():], variable))]
    if diffs:
        variable = diffs[0].group(1)
        return [(variable, variable, _cut_expression(text[diffs[0].end():], variable))]
    found: list[tuple[str, str, str]] = []
    for match in _ASSIGN.finditer(text):
        name, variable = match.group(1), match.group(2)
        found.append((name, variable, _cut_expression(text[match.end():], variable)))
    if found:
        return found
    plain = re.search(r"(?i)(?:derivative\s+of|differentiate)\s+y\s*=\s*", text)
    if plain is not None:
        rhs = text[plain.end():]
        variable = _point_variable(text, rhs)
        return [("y", variable, _cut_expression(rhs, variable))]
    of_expr = re.search(
        r"(?i)(?:second\s+)?derivative\s+of\s+(.+?)(?:\s+(?:at|when|for)\s+[A-Za-z]\s*=\s*([^.,]+))?(?:\.|$)",
        text,
    )
    if of_expr is not None and not _named_function_call(of_expr.group(1)):
        variable = _point_variable(text, of_expr.group(1))
        return [("y", variable, _cut_expression(of_expr.group(1), variable))]
    bare = _bare_assignments(text)
    if bare:
        return bare
    return found


def _bare_assignments(text: str) -> list[tuple[str, str, str]]:
    """A single `y = expr` that is not the evaluation point."""
    spans = _point_spans(text)
    found: list[tuple[str, str, str]] = []
    for match in _BARE_EQUAL.finditer(text):
        if any(start <= match.start() < end for start, end in spans):
            continue
        rhs = text[match.end():]
        variable = _point_variable(text, rhs)
        expr = _cut_expression(rhs, variable)
        if not expr.strip():
            continue
        found.append((match.group(1), variable, expr))
    return found


def _point_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for match in _AT.finditer(text):
        try:
            _bound(match.group(2))
        except ValueError:
            continue
        spans.append((match.start(), match.end()))
    return spans


def _numeric_points(text: str) -> list[tuple[str, str]]:
    return [(match.group(1), match.group(2).strip().rstrip(".")) for match in _AT.finditer(text) if _is_bound(match.group(2))]


def _is_bound(text: str) -> bool:
    try:
        _bound(text)
    except ValueError:
        return False
    return True


def _derivative_order(lowered: str) -> int:
    words = [item.lower() for item in _ORDER_WORD_RE.findall(lowered)]
    numbers = [int(item) for item in _ORDER_NUM_RE.findall(lowered)]
    orders = [_ORDER_WORD[word] for word in words] + numbers
    if any(order < 1 or order > 10 for order in orders):
        raise ValueError("unsupported derivative")
    unique = set(orders)
    if len(unique) > 1:
        raise ValueError("unsupported derivative")
    if not unique:
        return 1
    return next(iter(unique))


def _point_variable(text: str, expression: str) -> str:
    names = {name.lower() for name, _ in _numeric_points(text)}
    if len(names) > 1:
        raise ValueError("more than one evaluation point")
    if len(names) == 1:
        return next(iter(names))
    letters = _variable_letters(expression)
    if len(letters) == 1:
        return next(iter(letters))
    return "x"


def _cut_expression(text: str, variable: str) -> str:
    allowed = _ALLOWED_WORDS | {variable.lower()}
    for match in re.finditer(r"[A-Za-z]+", text):
        if match.group().lower() not in allowed:
            return text[:match.start()].rstrip(" ,.;?")
    return text.strip().rstrip(" ,.;?")


def _point_text(text: str, variable: str, function_name: str) -> str | None:
    points: list[str] = []
    for name, inside in _PRIME.findall(text):
        if name.lower() not in {function_name.lower(), variable.lower()}:
            raise ValueError("derivative name does not match the function")
        points.append(inside.strip())
    for name, inside in _numeric_points(text):
        if name.lower() != variable.lower():
            raise ValueError("point uses a different variable")
        points.append(inside)
    diff = _DIFF_OF.search(text)
    if diff is not None and diff.group(2).lower() != variable.lower():
        raise ValueError("derivative variable does not match")
    unique = list(dict.fromkeys(points))
    if len(unique) > 1:
        raise ValueError("more than one evaluation point")
    if not unique:
        return None
    return unique[0]


def _expression_text(text: str) -> str:
    """Drop a copied `y =` or `f(x) =`, and a trailing question mark or full stop."""
    cleaned = text.strip().rstrip("?.")
    cleaned = _LEADING_ASSIGN.sub("", cleaned, count=1).strip()
    return cleaned.rstrip("?.")


def _parsed_expression(expr_text: str, variable: str | None = None):
    rewritten = _rewrite_function_powers(_expression_text(expr_text))
    if not rewritten:
        raise ValueError("missing expression")
    if variable is None:
        letters = _variable_letters(rewritten)
        if len(letters) != 1:
            raise ValueError("expression needs one variable")
        variable = next(iter(letters))
    declared = [variable]
    try:
        normalised = normalize_expression(rewritten, declared)
        expr = safe_expr(normalised, declared)
    except (NotationError, ValueError) as exc:
        raise ValueError("expression could not be parsed") from exc
    symbols = list(expr.free_symbols)
    if variable is None:
        if len(symbols) != 1:
            raise ValueError("expression needs one variable")
        variable = str(symbols[0])
    elif symbols and any(str(symbol) != variable for symbol in symbols):
        raise ValueError("unexpected variable")
    return expr, variable


def _named_function_call(text: str) -> bool:
    """True for f(x), false for ln(x) or sin(x) cos(x)."""
    match = re.match(r"\s*([A-Za-z]+)\s*\(", text)
    if match is None:
        return False
    return match.group(1).lower() not in _ALLOWED_WORDS


def _variable_letters(text: str) -> set[str]:
    """Letters that name a variable, including a letter written against a number."""
    masked = text
    for word in sorted(_ALLOWED_WORDS, key=len, reverse=True):
        masked = re.sub(rf"\b{word}\b", " ", masked, flags=re.I)
    return {letter.lower() for letter in re.findall(r"[A-Za-z]", masked) if letter.lower() != "e"}


def _rewrite_function_powers(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        return f"({match.group(1)}({match.group(3)}))**{match.group(2)}"

    rewritten = _FUNC_POWER.sub(replace, text)
    if _DANGLING_POWER.search(rewritten):
        raise ValueError("function power could not be parsed")
    return rewritten


def _bound(text: str) -> float:
    cleaned = text.strip().rstrip(".").strip()
    cleaned = re.sub(r"^[A-Za-z]\s*=\s*", "", cleaned)
    cleaned = re.sub(r"\s*dx$", "", cleaned, flags=re.I).strip()
    if not cleaned:
        raise ValueError("missing bound")
    try:
        value = safe_expr(normalize_expression(cleaned, []), [])
    except (NotationError, ValueError) as exc:
        raise ValueError("bound could not be parsed") from exc
    if value.free_symbols:
        raise ValueError("bound is not a number")
    number = float(sp.N(value))
    if not math.isfinite(number):
        raise ValueError("bound is not finite")
    return number


def _selected_number(question: str, response: SolverResponse) -> float | None:
    if response.numeric_result is None:
        return None
    number = float(response.numeric_result)
    if not math.isfinite(number):
        return None
    return number


def _round_digits(question: str) -> int | None:
    found = [int(match.group(1) or match.group(2)) for match in _ROUND.finditer(question)]
    if not found:
        return None
    if any(item != found[0] for item in found):
        raise ValueError("rounding requests disagree")
    digits = found[0]
    if digits > 12:
        raise ValueError("rounding request is too fine")
    return digits


def _plain(number: float) -> str:
    """At most 12 significant digits, with no trailing zeros."""
    text = format(number, ".12g")
    if text in {"-0", "-0.0"}:
        return "0"
    return text
