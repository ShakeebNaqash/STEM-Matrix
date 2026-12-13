"""Convert OpenStax MathML into LaTeX.

The CNXML sources do not include TeX annotations, so this walks the MathML
tree. It covers the elements that appear in the calculus and university
physics bundles.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

MATHML = "http://www.w3.org/1998/Math/MathML"

GREEK = {
    "Α": "\\Alpha",
    "Β": "\\Beta",
    "Γ": "\\Gamma",
    "Δ": "\\Delta",
    "Ε": "\\Epsilon",
    "Ζ": "\\Zeta",
    "Η": "\\Eta",
    "Θ": "\\Theta",
    "Ι": "\\Iota",
    "Κ": "\\Kappa",
    "Λ": "\\Lambda",
    "Μ": "\\Mu",
    "Ν": "\\Nu",
    "Ξ": "\\Xi",
    "Ο": "\\Omicron",
    "Π": "\\Pi",
    "Ρ": "\\Rho",
    "Σ": "\\Sigma",
    "Τ": "\\Tau",
    "Υ": "\\Upsilon",
    "Φ": "\\Phi",
    "Χ": "\\Chi",
    "Ψ": "\\Psi",
    "Ω": "\\Omega",
    "α": "\\alpha",
    "β": "\\beta",
    "γ": "\\gamma",
    "δ": "\\delta",
    "ε": "\\epsilon",
    "ϵ": "\\epsilon",
    "ζ": "\\zeta",
    "η": "\\eta",
    "θ": "\\theta",
    "ι": "\\iota",
    "κ": "\\kappa",
    "λ": "\\lambda",
    "μ": "\\mu",
    "µ": "\\mu",
    "ν": "\\nu",
    "ξ": "\\xi",
    "π": "\\pi",
    "ρ": "\\rho",
    "σ": "\\sigma",
    "τ": "\\tau",
    "υ": "\\upsilon",
    "φ": "\\phi",
    "ϕ": "\\phi",
    "χ": "\\chi",
    "ψ": "\\psi",
    "ω": "\\omega",
}

OPERATORS = {
    "−": "-",
    "–": "-",
    "—": "-",
    "±": "\\pm ",
    "∓": "\\mp ",
    "×": "\\times ",
    "÷": "\\div ",
    "·": "\\cdot ",
    "⋅": "\\cdot ",
    "∘": "\\circ ",
    "∙": "\\cdot ",
    "≤": "\\le ",
    "≥": "\\ge ",
    "≠": "\\ne ",
    "≈": "\\approx ",
    "≃": "\\simeq ",
    "≅": "\\cong ",
    "≡": "\\equiv ",
    "∼": "\\sim ",
    "∝": "\\propto ",
    "∞": "\\infty ",
    "∂": "\\partial ",
    "∇": "\\nabla ",
    "∑": "\\sum ",
    "∫": "\\int ",
    "∬": "\\iint ",
    "∭": "\\iiint ",
    "∮": "\\oint ",
    "∯": "\\oiint ",
    "√": "\\sqrt ",
    "∈": "\\in ",
    "∉": "\\notin ",
    "⊂": "\\subset ",
    "⊆": "\\subseteq ",
    "∪": "\\cup ",
    "∩": "\\cap ",
    "∅": "\\emptyset ",
    "→": "\\to ",
    "↛": "\\nrightarrow ",
    "⇒": "\\Rightarrow ",
    "↔": "\\leftrightarrow ",
    "↦": "\\mapsto ",
    "∴": "\\therefore ",
    "…": "\\ldots ",
    "⋯": "\\cdots ",
    "⋮": "\\vdots ",
    "′": "'",
    "″": "''",
    "ℝ": "\\mathbb{R}",
    "ℓ": "\\ell ",
    "°": "^{\\circ}",
    "º": "^{\\circ}",
    "‖": "\\parallel ",
    "⌊": "\\lfloor ",
    "⌋": "\\rfloor ",
    "⌈": "\\lceil ",
    "⌉": "\\rceil ",
    "⟨": "\\langle ",
    "⟩": "\\rangle ",
    "〈": "\\langle ",
    "〉": "\\rangle ",
    "〈": "\\langle ",
    "〉": "\\rangle ",
    "\u2061": "",
    "\u2062": "",
    "\u2063": "",
    "\u2064": "",
    "\xa0": " ",
    "¯": "\\overline",
    "˜": "\\tilde",
    "ˆ": "\\hat",
    "⃗": "\\vec",
}

FUNCTIONS = {
    "sin": "\\sin",
    "cos": "\\cos",
    "tan": "\\tan",
    "sec": "\\sec",
    "csc": "\\csc",
    "cot": "\\cot",
    "sinh": "\\sinh",
    "cosh": "\\cosh",
    "tanh": "\\tanh",
    "arcsin": "\\arcsin",
    "arccos": "\\arccos",
    "arctan": "\\arctan",
    "log": "\\log",
    "ln": "\\ln",
    "exp": "\\exp",
    "lim": "\\lim",
    "max": "\\max",
    "min": "\\min",
    "sup": "\\sup",
    "inf": "\\inf",
    "det": "\\det",
    "dim": "\\dim",
    "ker": "\\ker",
    "gcd": "\\gcd",
    "deg": "\\deg",
    "Pr": "\\Pr",
}

LIMIT_OPS = {"\\sum", "\\int", "\\iint", "\\iiint", "\\oint", "\\oiint", "\\prod", "\\lim"}

ACCENTS = {
    "^": "\\hat",
    "¯": "\\bar",
    "˜": "\\tilde",
    "→": "\\vec",
    "ˆ": "\\hat",
    "⃗": "\\vec",
    "˙": "\\dot",
    "¨": "\\ddot",
    "–": "\\overline",
    "—": "\\overline",
    "¯": "\\bar",
}


def local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


def is_math(element: ET.Element) -> bool:
    return element.tag.startswith("{" + MATHML + "}")


def math_to_latex(element: ET.Element) -> str:
    """Render one MathML element, usually ``<m:math>``, as LaTeX."""
    latex = _render(element, table="aligned").strip()
    latex = re.sub(r"(?<!\\)\$", "", latex)
    return _clean_latex(latex)


def _children(element: ET.Element) -> list[ET.Element]:
    return [child for child in element if is_math(child)]


def _render(element: ET.Element, table: str) -> str:
    name = local_name(element.tag)
    if name in {"annotation", "annotation-xml"}:
        return ""
    if name == "math":
        return _render_sequence(_children(element), table)
    if name in {"mrow", "mstyle", "mpadded", "mphantom", "semantics"}:
        return _render_sequence(_children(element), table)
    if name == "mi":
        return _identifier(element)
    if name == "mn":
        return _text(element)
    if name == "mo":
        return _operator(_text(element))
    if name == "mtext":
        return _mtext(element)
    if name == "mspace":
        return "\\,"
    if name == "mfrac":
        parts = _children(element)
        num = _render(parts[0], "matrix") if parts else ""
        den = _render(parts[1], "matrix") if len(parts) > 1 else ""
        return f"\\frac{{{num}}}{{{den}}}"
    if name == "msqrt":
        return "\\sqrt{" + _join(_children(element), "matrix") + "}"
    if name == "mroot":
        parts = _children(element)
        base = _render(parts[0], "matrix") if parts else ""
        index = _render(parts[1], "matrix") if len(parts) > 1 else ""
        return f"\\sqrt[{index}]{{{base}}}"
    if name == "msup":
        return _script(element, "sup", table)
    if name == "msub":
        return _script(element, "sub", table)
    if name == "msubsup":
        return _script(element, "both", table)
    if name == "mfenced":
        return _fenced(element, table)
    if name == "mtable":
        return _table(element, table)
    if name in {"mtr", "mtd"}:
        return _join(_children(element), "matrix")
    if name == "mover":
        return _over(element, table)
    if name == "munder":
        return _under(element, table)
    if name == "munderover":
        return _under_over(element, table)
    if name == "menclose":
        children = _children(element)
        if len(children) == 1 and local_name(children[0].tag) == "mtable":
            return _table(children[0], "cases")
        body = _render_sequence(children, "matrix")
        if element.attrib.get("notation") == "left":
            return "\\left\\{" + body + "\\right."
        return body
    return _render_sequence(_children(element), table)


def _render_sequence(elements: list[ET.Element], table: str) -> str:
    """A left brace in front of an mtable is a cases block, not a literal '{'."""
    parts: list[str] = []
    index = 0
    while index < len(elements):
        element = elements[index]
        if local_name(element.tag) == "mo" and _text(element).strip() == "{" and index + 1 < len(elements):
            table = _unwrap_table(elements[index + 1])
            if table is not None:
                parts.append(_table(table, "cases"))
                index += 2
                continue
        parts.append(_render(element, table))
        index += 1
    return "".join(parts)


def _join(elements: list[ET.Element], table: str) -> str:
    return "".join(_render(element, table) for element in elements)


def _text(element: ET.Element) -> str:
    raw = "".join(element.itertext())
    for char in ("\u2061", "\u2062", "\u2063", "\u2064"):
        raw = raw.replace(char, "")
    return raw.replace("\u2212", "-").replace("\u2013", "-").replace("\xa0", " ")


def _identifier(element: ET.Element) -> str:
    raw = _text(element).strip()
    if not raw:
        return ""
    cleaned = raw.replace("−", "-").replace("–", "-")
    if cleaned in FUNCTIONS:
        return FUNCTIONS[cleaned] + " "
    if cleaned[0] in "-+" and cleaned[1:] in FUNCTIONS:
        return cleaned[0] + FUNCTIONS[cleaned[1:]] + " "
    return _symbols(cleaned)


def _symbols(raw: str) -> str:
    pieces: list[str] = []
    letters: list[str] = []

    def flush_letters() -> None:
        if letters:
            word = "".join(letters)
            if word in FUNCTIONS:
                pieces.append(FUNCTIONS[word] + " ")
            else:
                pieces.append(word)
            letters.clear()

    for char in raw:
        if char in GREEK or char in OPERATORS or char in {"ℝ", "ℓ", "∂", "∞"}:
            flush_letters()
            pieces.append(_one_symbol(char))
        else:
            letters.append(char)
    flush_letters()
    return "".join(pieces)


def _one_symbol(char: str) -> str:
    if char in GREEK:
        return GREEK[char] + " "
    if char in OPERATORS:
        return OPERATORS[char]
    return char


def _operator(raw: str) -> str:
    raw = raw.replace("\xa0", " ")
    if raw.strip() == "{":
        return "\\{"
    if raw.strip() == "}":
        return "\\}"
    if raw in OPERATORS:
        return OPERATORS[raw]
    if raw.strip() in OPERATORS:
        return OPERATORS[raw.strip()]
    mapped = "".join(_one_symbol(char) if char in GREEK or char in OPERATORS else char for char in raw)
    return mapped


def _mtext(element: ET.Element) -> str:
    raw = _text(element)
    stripped = raw.strip()
    if not stripped:
        return ""
    if stripped in {"{", "}"}:
        return "\\" + stripped
    if stripped in {",…", "…", "...", ",...", "…,"}:
        return "\\ldots "
    if _symbolic_text(stripped):
        return _symbols(stripped)
    if stripped in FUNCTIONS:
        return FUNCTIONS[stripped] + " "
    if len(stripped) <= 3 and all(char in GREEK or char in OPERATORS or char in "ℝℓ" for char in stripped):
        return _symbols(stripped)
    escaped = "".join("\\" + char if char in "\\{}$%&_#" else char for char in raw)
    return "\\text{" + escaped + "}"


def _script(element: ET.Element, which: str, table: str) -> str:
    parts = _children(element)
    base = _brace(_render(parts[0], "matrix")) if parts else "{}"
    if which == "sup":
        exp = _render(parts[1], "matrix") if len(parts) > 1 else ""
        if exp.strip() in {"'", "''"}:
            return base + exp.strip()
        return base + "^{" + exp + "}"
    if which == "sub":
        sub = _render(parts[1], "matrix") if len(parts) > 1 else ""
        return base + "_{" + sub + "}"
    sub = _render(parts[1], "matrix") if len(parts) > 1 else ""
    exp = _render(parts[2], "matrix") if len(parts) > 2 else ""
    return base + "_{" + sub + "}^{" + exp + "}"


def _brace(body: str) -> str:
    body = body.strip()
    if not body:
        return "{}"
    if body[0] in "[({" and body[-1] in "])}":
        return body
    if body.startswith("\\") and body[1:].isalpha():
        return body + " "
    if len(body) == 1 or (body.startswith("\\") and " " not in body and "{" not in body):
        return body
    return "{" + body + "}"


def _fenced(element: ET.Element, table: str) -> str:
    open_delim = element.attrib.get("open", "(")
    close_delim = element.attrib.get("close", ")")
    body = _join(_children(element), "matrix")
    return _fence_char(open_delim, left=True) + body + _fence_char(close_delim, left=False)


def _fence_char(delim: str, left: bool) -> str:
    side = "left" if left else "right"
    mapping = {
        "(": "\\left(",
        ")": "\\right)",
        "[": "\\left[",
        "]": "\\right]",
        "{": "\\left\\{",
        "}": "\\right\\}",
        "|": f"\\{side}|",
        "‖": f"\\{side}\\|",
        "⟨": "\\left\\langle",
        "⟩": "\\right\\rangle",
        "": "\\left." if left else "\\right.",
    }
    return mapping.get(delim, "\\left(" if left else "\\right)")


def _table(element: ET.Element, table: str) -> str:
    rows: list[str] = []
    for row in element:
        if local_name(row.tag) != "mtr":
            continue
        cells = []
        for cell in row:
            if local_name(cell.tag) != "mtd":
                continue
            cells.append(_render(cell, "matrix").strip())
        if any(cells):
            rows.append(" & ".join(cells))
    if not rows:
        return ""
    body = " \\\\ ".join(rows)
    if table == "cases" or _is_piecewise(body):
        environment = "cases"
    elif table == "matrix":
        environment = "matrix"
    else:
        environment = "aligned"
    return "\\begin{" + environment + "}" + body + "\\end{" + environment + "}"


def _unwrap_table(element: ET.Element) -> ET.Element | None:
    if local_name(element.tag) == "mtable":
        return element
    if local_name(element.tag) not in {"mrow", "mstyle", "mpadded", "semantics", "menclose"}:
        return None
    kids = [
        child
        for child in _children(element)
        if not (local_name(child.tag) == "mo" and _text(child).strip() in {"", ".", ","})
    ]
    if len(kids) == 1:
        return _unwrap_table(kids[0])
    return None


def _symbolic_text(stripped: str) -> bool:
    allowed = set(OPERATORS) | set(GREEK) | set("-+=0123456789., ")
    return bool(stripped) and all(char in allowed for char in stripped)


def _is_piecewise(body: str) -> bool:
    return "\\text{if}" in body or re.search(r"(^|[^A-Za-z])if([^A-Za-z]|$)", body) is not None


_FUNCTION_COMMA = re.compile(
    r"\\(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|arcsin|arccos|arctan|ln|log|lim|exp)\s*,\s*"
)


def _clean_latex(latex: str) -> str:
    for char in ("\u2061", "\u2062", "\u2063", "\u2064"):
        latex = latex.replace(char, "")
    latex = latex.replace("\u2212", "-")
    latex = _FUNCTION_COMMA.sub(r"\\\1 ", latex)
    latex = re.sub(r"\\text\{if\}\s*,\s*", r"\\text{if}\\,", latex)
    # A real comma after a word in math is punctuation, not an invisible operator.
    latex = re.sub(r"(\\text\{[^{}]*\})\s*,\s*", r"\1{},", latex)
    latex = re.sub(r"\\text\{,…\}", r"\\ldots ", latex)
    return " ".join(latex.split())


def _over(element: ET.Element, table: str) -> str:
    parts = _children(element)
    if len(parts) < 2:
        return _join(parts, table)
    base = _render(parts[0], "matrix")
    accent = _plain(parts[1])
    command = ACCENTS.get(accent.strip())
    if command:
        return command + "{" + base + "}"
    return "\\overset{" + _render(parts[1], "matrix") + "}{" + base + "}"


def _under(element: ET.Element, table: str) -> str:
    parts = _children(element)
    if len(parts) < 2:
        return _join(parts, table)
    base = _render(parts[0], "matrix").strip()
    under = _render(parts[1], "matrix")
    if base in LIMIT_OPS:
        return base + "_{" + under + "}"
    accent = _plain(parts[1]).strip()
    if accent in {"⏟", "︸"}:
        return "\\underbrace{" + base + "}"
    if set(accent) <= set("_¯—–"):
        return "\\underline{" + base + "}"
    return "\\underset{" + _render(parts[1], "matrix") + "}{" + base + "}"


def _under_over(element: ET.Element, table: str) -> str:
    parts = _children(element)
    if len(parts) < 3:
        return _join(parts, table)
    base = _render(parts[0], "matrix").strip()
    under = _render(parts[1], "matrix")
    over = _render(parts[2], "matrix")
    command = base.split()[0] if base else ""
    if command in LIMIT_OPS:
        return command + "_{" + under + "}^{" + over + "}"
    return "\\underset{" + under + "}{\\overset{" + over + "}{" + base + "}}"


def _plain(element: ET.Element) -> str:
    return "".join(element.itertext())
