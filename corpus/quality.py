"""Checks for the CNXML math and text bugs.

The ingest tests and ``python -m corpus.scan_quality`` both use these, so a
pattern cannot pass the suite while the scan still finds it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from corpus.chunking import _next_delim, token_count

INVISIBLE_COMMA = re.compile(
    r"\\(?:sin|cos|tan|ln|log|lim|exp)\s*,|\\text\{[^}]*\}\s*,\s*[a-z]"
)
_XREF = r"(?:Figure|Equation|Table|Section|Example)"
# "Equation of" and "Table of" are ordinary titles, not a missing number.
DANGLING_REF = re.compile(
    r"\b(?:in|see|shown in|refer to)\s*[.,;]"
    rf"|\b{_XREF}\s+(?!of\b)(?:[a-z]|\()"
    rf"|\b{_XREF}[.,;:!?]"
    r"|Figure \("
)
BAD_UNICODE = ("\u2061", "\u2062", "\u2063", "\u2064", "\u2212")
_BEGIN = re.compile(r"\\begin\{([A-Za-z*]+)\}")
_END = re.compile(r"\\end\{([A-Za-z*]+)\}")


def short_line_run(text: str) -> bool:
    """Five or more consecutive lines whose text is one or two characters."""
    run = 0
    for line in text.splitlines():
        stripped = line.strip()
        if 1 <= len(stripped) <= 2:
            run += 1
            if run >= 5:
                return True
            continue
        if stripped:
            run = 0
    return False


def invisible_comma(text: str) -> bool:
    return INVISIBLE_COMMA.search(text) is not None


def dangling_reference(text: str) -> bool:
    return DANGLING_REF.search(text) is not None


def _phrase_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower().replace("-", " "))


def repeated_on_phrase(text: str) -> bool:
    """A title repeated as 'Title on title', the slug OpenStax appends to a module link."""
    for match in re.finditer(r"\s+on\s+", text, re.IGNORECASE):
        if text[: match.start()].count("$") % 2:
            continue
        before = text[max(0, match.start() - 240) : match.start()]
        after = text[match.end() :]
        left_match = re.search(
            r"([A-Za-z][A-Za-z']*(?:[-\s]+[A-Za-z][A-Za-z']*){0,7})\s*$",
            before,
        )
        if left_match is None:
            continue
        raw_tokens = re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*", left_match.group(1))
        left_words = _phrase_words(left_match.group(1))
        right_words: list[str] = []
        position = 0
        while len(right_words) < 8:
            found = re.match(r"[a-z]+(?:-[a-z]+)*", after[position:])
            if found is None:
                break
            right_words.extend(_phrase_words(found.group()))
            position += found.end()
            gap = re.match(r"[-\s]+", after[position:])
            if gap is None:
                break
            position += gap.end()
        for size in range(min(len(left_words), len(right_words)), 0, -1):
            if left_words[-size:] != right_words[:size] or len(" ".join(left_words[-size:])) < 4:
                continue
            covered: list[str] = []
            chosen: list[str] = []
            for token in reversed(raw_tokens):
                chosen.append(token)
                covered = _phrase_words(token) + covered
                if len(covered) >= size:
                    break
            if covered == left_words[-size:] and any(char.isupper() for token in chosen for char in token):
                return True
    return False


def math_bodies(text: str) -> list[str]:
    """Return the insides of $...$ and $$...$$, skipping ``\\$``."""
    bodies: list[str] = []
    index = 0
    while index < len(text):
        if text.startswith("\\$", index):
            index += 2
            continue
        if text.startswith("$$", index):
            close = _next_delim(text, "$$", index + 2)
            if close < 0:
                bodies.append(text[index + 2 :])
                break
            bodies.append(text[index + 2 : close])
            index = close + 2
            continue
        if text[index] == "$":
            close = _next_delim(text, "$", index + 1)
            if close < 0:
                bodies.append(text[index + 1 :])
                break
            bodies.append(text[index + 1 : close])
            index = close + 1
            continue
        index += 1
    return bodies


def _braces_balanced(body: str) -> bool:
    depth = 0
    index = 0
    while index < len(body):
        if body.startswith("\\{", index) or body.startswith("\\}", index):
            index += 2
            continue
        char = body[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                return False
        index += 1
    return depth == 0


def _environments_balanced(body: str) -> bool:
    stack: list[str] = []
    index = 0
    while index < len(body):
        begin = _BEGIN.match(body, index)
        end = _END.match(body, index)
        if begin and (end is None or begin.start() <= end.start()):
            stack.append(begin.group(1))
            index = begin.end()
            continue
        if end:
            if not stack or stack[-1] != end.group(1):
                return False
            stack.pop()
            index = end.end()
            continue
        index += 1
    return not stack


def math_delimiters_balanced(text: str) -> bool:
    for body in math_bodies(text):
        if not _braces_balanced(body) or not _environments_balanced(body):
            return False
    return True


def bad_unicode_in_math(text: str) -> bool:
    for body in math_bodies(text):
        if any(char in body for char in BAD_UNICODE):
            return True
    return False


def duplicated_block(text: str) -> bool:
    """The same display equation emitted twice in a row.

    A later step that restates an equation is not a double emission.
    """
    displays = [
        re.sub(r"\s+", " ", body).strip() for body in re.findall(r"\$\$([\s\S]*?)\$\$", text)
    ]
    previous = ""
    for body in displays:
        if len(body) > 40 and body == previous:
            return True
        if len(body) > 40:
            previous = body
    return False


def indexed_exercise(row: dict[str, object]) -> bool:
    return row.get("in_retrieval_index") is True and row.get("content_type") == "exercise"


def oversize_unmarked(row: dict[str, object]) -> bool:
    text = str(row.get("text", ""))
    if token_count(text) < 1500:
        return False
    return row.get("split") is not True


def pattern_hits(rows: Iterable[dict[str, object]]) -> dict[str, list[str]]:
    checks = {
        "short_lines": lambda row: short_line_run(str(row["text"])),
        "invisible_comma": lambda row: invisible_comma(str(row["text"])),
        "dangling_reference": lambda row: dangling_reference(str(row["text"])),
        "repeated_on_phrase": lambda row: repeated_on_phrase(str(row["text"])),
        "unbalanced_math": lambda row: not math_delimiters_balanced(str(row["text"])),
        "bad_unicode_in_math": lambda row: bad_unicode_in_math(str(row["text"])),
        "duplicated_block": lambda row: duplicated_block(str(row["text"])),
        "indexed_exercise": indexed_exercise,
        "oversize_unmarked": oversize_unmarked,
    }
    hits = {name: [] for name in checks}
    for row in rows:
        chunk_id = str(row.get("chunk_id", ""))
        for name, check in checks.items():
            if check(row):
                hits[name].append(chunk_id)
    return hits
