"""Content checks against the generated chunks.jsonl."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from corpus.chunking import token_count
from corpus.quality import (
    bad_unicode_in_math,
    dangling_reference,
    duplicated_block,
    invisible_comma,
    math_delimiters_balanced,
    repeated_on_phrase,
    short_line_run,
)

ROOT = Path(__file__).resolve().parents[2]
CHUNKS = ROOT / "corpus" / "processed" / "chunks.jsonl"
FORMULA = r"\sqrt{1+[f'(x)]^{2}}"


def _rows() -> list[dict[str, object]]:
    if not CHUNKS.is_file():
        pytest.skip("chunks.jsonl has not been generated")
    return [json.loads(line) for line in CHUNKS.read_text(encoding="utf-8").splitlines() if line.strip()]


def _percentile(sorted_values: list[int], fraction: float) -> int:
    index = min(len(sorted_values) - 1, max(0, round((len(sorted_values) - 1) * fraction)))
    return sorted_values[index]


def test_no_short_line_runs() -> None:
    for row in _rows():
        assert not short_line_run(str(row["text"])), row["chunk_id"]


def test_no_invisible_operator_commas() -> None:
    for row in _rows():
        assert not invisible_comma(str(row["text"])), row["chunk_id"]


def test_no_dangling_references() -> None:
    for row in _rows():
        assert not dangling_reference(str(row["text"])), row["chunk_id"]


def test_module_links_do_not_repeat_the_title() -> None:
    for row in _rows():
        assert not repeated_on_phrase(str(row["text"])), row["chunk_id"]


def test_numbered_display_equations_are_tagged() -> None:
    rows = [
        row
        for row in _rows()
        if row["book_id"] == "openstax-calculus-volume-1" and row["section_number"] == "4.2"
    ]
    blob = "\n".join(str(row["text"]) for row in rows)
    assert "Equation 4.1" in blob
    assert r"\tag{4.1}" in blob
    physics = "\n".join(
        str(row["text"])
        for row in _rows()
        if row["book_id"] == "openstax-university-physics-volume-2" and row["section_number"] == "16.2"
    )
    assert r"\tag{16.13}" in physics


def test_math_braces_and_environments_balance() -> None:
    for row in _rows():
        assert math_delimiters_balanced(str(row["text"])), row["chunk_id"]


def test_no_invisible_ops_or_unicode_minus_in_math() -> None:
    for row in _rows():
        assert not bad_unicode_in_math(str(row["text"])), row["chunk_id"]


def test_display_math_is_not_emitted_twice_in_a_row() -> None:
    for row in _rows():
        assert not duplicated_block(str(row["text"])), row["chunk_id"]


def test_exercises_are_out_of_the_retrieval_index() -> None:
    for row in _rows():
        if row["in_retrieval_index"] is True:
            assert row["content_type"] != "exercise"
        if row["content_type"] == "exercise":
            assert row["in_retrieval_index"] is False


def test_token_lengths() -> None:
    rows = _rows()
    by_book: dict[str, list[int]] = {}
    for row in rows:
        count = token_count(str(row["text"]))
        by_book.setdefault(str(row["book_id"]), []).append(count)
        if count >= 1500:
            assert row["split"] is True, row["chunk_id"]
    for lengths in by_book.values():
        assert _percentile(sorted(lengths), 0.95) <= 900


def test_local_maximum_keeps_x_equals_zero() -> None:
    blob = "\n".join(
        str(row["text"])
        for row in _rows()
        if row["book_id"] == "openstax-calculus-volume-1" and row["section_number"] == "4.5"
    )
    index = blob.find("local maximum at")
    assert index >= 0
    assert "x=0" in blob[index:]


def test_arc_length_formula_appears_once_per_display() -> None:
    displays: list[str] = []
    for row in _rows():
        if row["book_id"] != "openstax-calculus-volume-1" or row["section_number"] != "6.4":
            continue
        displays.extend(re.findall(r"\$\$[\s\S]*?\$\$", str(row["text"])))
    hits = [block for block in displays if FORMULA in block]
    assert hits
    assert all(block.count(FORMULA) == 1 for block in hits)


def test_plane_wave_references_use_printed_numbers() -> None:
    blob = "\n".join(
        str(row["text"])
        for row in _rows()
        if row["book_id"] == "openstax-university-physics-volume-2" and row["section_number"] == "16.2"
    )
    assert "Equation 16.13 implies" in blob
    assert "Figure 16.6" in blob
    assert "Figure (" not in blob
    assert "Equation implies" not in blob


def test_glossary_terms_are_one_chunk_each() -> None:
    groups: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in _rows():
        if row["content_type"] != "definition":
            continue
        key = (str(row["book_id"]), str(row["section_number"]))
        groups.setdefault(key, []).append(row)
    multi = [items for items in groups.values() if len(items) >= 3]
    assert multi
    for row in multi[0]:
        text = str(row["text"])
        assert text.startswith(str(row["section_title"]) + ". ")
        assert text.count("\n\n") == 0


def test_indexed_chunks_under_40_tokens_are_definitions() -> None:
    for row in _rows():
        if row["in_retrieval_index"] is not True:
            continue
        if token_count(str(row["text"])) < 40:
            assert row["content_type"] == "definition", row["chunk_id"]


def test_continuity_piecewise_keeps_row_breaks() -> None:
    matches = [
        row
        for row in _rows()
        if row["book_id"] == "openstax-calculus-volume-1"
        and row["section_number"] == "2.4"
        and row["content_type"] == "exercise"
        and r"\text{if}" in str(row["text"])
    ]
    assert matches
    assert any("\\begin{cases}" in str(row["text"]) or "\\\\" in str(row["text"]) for row in matches)
