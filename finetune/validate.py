"""Checks for grounded answers and abstentions."""

from __future__ import annotations

import re

from prompts import ABSTAIN_TEXT
from prompts import Passage

_FORMULA = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$|\\\[(.+?)\\\]|\\\((.+?)\\\)", re.DOTALL)
_MARKER = re.compile(r"\[(\d+)\]")
_WORD = re.compile(r"[a-z0-9]+")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_STOP = frozenset(
    """
    a an the of to for and or how what is does do you when with from by that its their
    this these those it be as at on in into if then than so such not no nor can may
    each every both we they them his her our your which who whom whose where why there
    here also only just over under between about after before during without within
    using use used given same other another more most some any all per via let say says
    said called means mean above below once one two three four five first second
    """.split()
)
MIN_CHARS = 40
MAX_CHARS = 1200
COPY_LIMIT = 12


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [part for part in parts if part.strip()]


def _formulas(text: str) -> list[str]:
    found: list[str] = []
    for match in _FORMULA.finditer(text):
        body = next(group for group in match.groups() if group)
        found.append(body)
    return found


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text.lower())


def _prose(text: str) -> str:
    without_math = _FORMULA.sub(" ", text)
    return _MARKER.sub(" ", without_math)


def _terms(text: str) -> list[str]:
    return [word for word in _WORD.findall(text.lower()) if len(word) >= 4 and word not in _STOP]


def _words(text: str) -> list[str]:
    return _WORD.findall(_FORMULA.sub(" ", text.lower()))


def copies_too_much(answer: str, context: str, limit: int = COPY_LIMIT) -> bool:
    answer_words = _words(answer)
    context_words = _words(context)
    span = limit + 1
    if len(answer_words) < span or len(context_words) < span:
        return False
    grams = {tuple(context_words[index : index + span]) for index in range(len(context_words) - span + 1)}
    return any(tuple(answer_words[index : index + span]) in grams for index in range(len(answer_words) - span + 1))


def _unique(reasons: list[str]) -> list[str]:
    ordered: list[str] = []
    for reason in reasons:
        if reason not in ordered:
            ordered.append(reason)
    return ordered


def grounded_problems(answer: str, passages: list[Passage]) -> list[str]:
    text = answer.strip()
    if text == ABSTAIN_TEXT:
        return ["teacher_abstained"]
    reasons: list[str] = []
    sentences = split_sentences(text)
    if len(sentences) < 2 or len(sentences) > 5:
        reasons.append("sentence_count")
    if len(text) < MIN_CHARS or len(text) > MAX_CHARS:
        reasons.append("char_length")
    markers = [int(value) for value in _MARKER.findall(text)]
    if not markers:
        reasons.append("no_citation")
    elif any(marker < 1 or marker > len(passages) for marker in markers):
        reasons.append("bad_marker")
    cited = [str(passages[marker - 1].get("text", "")) for marker in markers if 1 <= marker <= len(passages)]
    cited_text = "\n".join(cited).lower()
    cited_compact = _compact(cited_text)
    prose = _prose(text)
    for number in _NUMBER.findall(prose):
        if number not in cited_text and number not in cited_compact:
            reasons.append("number_unsupported")
            break
    for formula in _formulas(text):
        if _compact(formula) not in cited_compact:
            reasons.append("formula_unsupported")
            break
    for term in _terms(prose):
        if term not in cited_text:
            reasons.append("term_unsupported")
            break
    context = "\n".join(str(passage.get("text", "")) for passage in passages)
    if copies_too_much(text, context):
        reasons.append("verbatim_copy")
    return _unique(reasons)


def abstain_problems(answer: str, passages: list[Passage]) -> list[str]:
    text = answer.strip()
    reasons: list[str] = []
    if text != ABSTAIN_TEXT:
        reasons.append("abstain_phrase")
    if _MARKER.search(text):
        reasons.append("abstain_citation")
    if _formulas(text):
        reasons.append("abstain_formula")
    if len(split_sentences(text)) > 2 or len(text) > 200:
        reasons.append("abstain_length")
    context = "\n".join(str(passage.get("text", "")) for passage in passages)
    if copies_too_much(text, context):
        reasons.append("verbatim_copy")
    return _unique(reasons)
