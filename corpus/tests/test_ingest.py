"""Tests for section-aware OpenStax chunks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from corpus.chunking import Piece, dollars_balanced, pack_pieces, strip_boilerplate
from corpus.cnxml_book import read_module
from corpus.ingest import chunk_id, ingest_book
from corpus.mathml_latex import math_to_latex

ROOT = Path(__file__).resolve().parents[2]
CHUNKS = ROOT / "corpus" / "processed" / "chunks.jsonl"
MANIFEST = ROOT / "corpus" / "metadata" / "books.json"

CHAIN_URL = "https://openstax.org/books/calculus-volume-1/pages/3-6-the-chain-rule"
LENZ_URL = "https://openstax.org/books/university-physics-volume-2/pages/13-2-lenzs-law"

FIXTURE = """<?xml version="1.0"?>
<document xmlns="http://cnx.rice.edu/cnxml" xmlns:m="http://www.w3.org/1998/Math/MathML">
<title>Tiny section</title>
<content>
<para>The slope is the rate.</para>
<equation><m:math>
  <m:mfrac><m:mrow><m:mi>d</m:mi><m:mi>y</m:mi></m:mrow><m:mrow><m:mi>d</m:mi><m:mi>x</m:mi></m:mrow></m:mfrac>
  <m:mo>=</m:mo><m:mn>2</m:mn><m:mi>x</m:mi>
</m:math></equation>
<para>This is the power rule.</para>
<example>
  <exercise>
    <problem><title>Worked case</title><para>Find the derivative of the power.</para></problem>
    <solution><para>The result is two x.</para></solution>
  </exercise>
</example>
</content>
</document>
"""


def test_display_math_is_latex() -> None:
    import xml.etree.ElementTree as ET

    root = ET.fromstring(
        """<math xmlns="http://www.w3.org/1998/Math/MathML">
        <mfrac><mi>d</mi><mrow><mi>d</mi><mi>x</mi></mrow></mfrac>
        </math>"""
    )
    assert math_to_latex(root) == "\\frac{d}{dx}"


def test_formula_keeps_neighboring_sentences() -> None:
    chunks = pack_pieces(
        [
            Piece("prose", "The derivative follows. The slope is the rate.", False),
            Piece("formula", "$$\n\\frac{dy}{dx}=2x\n$$", False),
            Piece("prose", "This is the power rule. More words follow after it.", False),
        ]
    )
    holders = [chunk for chunk in chunks if "\\frac{dy}{dx}=2x" in chunk.text]
    assert len(holders) == 1
    assert "The slope is the rate." in holders[0].text
    assert "This is the power rule." in holders[0].text
    assert holders[0].kind == "prose"
    assert dollars_balanced(holders[0].text)


def test_example_stays_with_its_solution() -> None:
    example = (
        "Example: Power\n\nFind the derivative of the long function.\n\n"
        "Solution\n\nThe answer is $2x$."
    )
    padding = "This sentence pads the section so the example is not glued to it. " * 40
    chunks = pack_pieces(
        [
            Piece("prose", padding, False),
            Piece("example", example, True),
            Piece("prose", padding, False),
        ]
    )
    holders = [chunk for chunk in chunks if "Find the derivative of the long function." in chunk.text]
    assert len(holders) == 1
    assert "Solution" in holders[0].text
    assert "The answer is $2x$." in holders[0].text
    assert holders[0].text.index("Find the derivative of the long function.") < holders[0].text.index("Solution")


def test_heading_stays_with_the_following_paragraph() -> None:
    padding = "This sentence fills the chunk until the next heading must move. " * 80
    heading = "The transverse nature of electromagnetic waves"
    body = "An electromagnetic wave consists of an electric field and a magnetic field."
    chunks = pack_pieces(
        [
            Piece("prose", padding, False),
            Piece("prose", heading, False, heading=True),
            Piece("prose", body, False),
        ]
    )
    assert chunks
    for chunk in chunks:
        paragraphs = [part.strip() for part in chunk.text.split("\n\n") if part.strip()]
        assert paragraphs[-1] != heading
    joined = "\n\n".join(chunk.text for chunk in chunks)
    assert f"{heading}\n\n{body}" in joined
    assert pack_pieces([Piece("prose", "Only a heading", False, heading=True)]) == []


def test_short_and_boilerplate_chunks_are_removed() -> None:
    assert pack_pieces([Piece("prose", "Too short.", False)]) == []
    cleaned = strip_boilerplate("A real sentence about derivatives stays here.\nAccess for free at openstax.org\n12")
    assert "openstax.org" not in cleaned.lower()
    assert "12" not in cleaned.split()


def test_chunk_ids_are_stable_and_unique() -> None:
    first = [chunk_id("openstax-calculus-volume-1", "3.6", index) for index in range(4)]
    second = [chunk_id("openstax-calculus-volume-1", "3.6", index) for index in range(4)]
    assert first == second
    assert len(set(first)) == len(first)
    assert first[0] != chunk_id("openstax-calculus-volume-1", "3.7", 0)


def test_fixture_module_is_deterministic(tmp_path: Path) -> None:
    path = tmp_path / "index.cnxml"
    path.write_text(FIXTURE, encoding="utf-8")
    first = pack_pieces(read_module(path))
    second = pack_pieces(read_module(path))
    assert [chunk.text for chunk in first] == [chunk.text for chunk in second]
    blob = "\n".join(chunk.text for chunk in first)
    assert "\\frac{dy}{dx}" in blob
    assert "Worked case" in blob
    assert "The result is two x." in blob
    example = next(chunk for chunk in first if "Worked case" in chunk.text)
    assert "Solution" in example.text
    for chunk in first:
        assert dollars_balanced(chunk.text)
        assert len(chunk.text) >= 50


def _rows() -> list[dict[str, object]]:
    if not CHUNKS.is_file():
        pytest.skip("chunks.jsonl has not been generated")
    return [json.loads(line) for line in CHUNKS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_generated_chunks_are_clean() -> None:
    rows = _rows()
    assert rows
    ids = [row["chunk_id"] for row in rows]
    assert len(ids) == len(set(ids))
    for row in rows:
        text = str(row["text"])
        assert text.strip()
        if row["content_type"] != "definition":
            assert len(text) >= 50
        assert "access for free at openstax.org" not in text.lower()
        assert row["chapter_number"] not in (None, "")
        assert str(row["section_number"]).strip()
        assert str(row["section_title"]).strip()
        assert row["content_type"] in {"prose", "definition", "theorem", "example", "formula", "exercise"}
        assert row["has_math"] is ("$" in text)
        assert dollars_balanced(text)
        assert row["license_url"] == "https://creativecommons.org/licenses/by-nc-sa/4.0/"
        for field in ("chunk_id", "book_id", "title", "short_title", "page", "chunk_index", "author", "edition"):
            assert field in row


def test_chain_rule_and_lenz_are_intact() -> None:
    rows = _rows()
    chain = [row for row in rows if row["section_title"] == "The Chain Rule"]
    assert chain
    assert chain[0]["section_number"] == "3.6"
    assert chain[0]["chapter_number"] == 3
    assert chain[0]["anchor_url"] == CHAIN_URL
    chain_text = "\n".join(str(row["text"]) for row in chain)
    assert "\\frac" in chain_text
    example = next(row for row in chain if "Using the Chain and Power Rules" in str(row["text"]))
    assert "Solution" in str(example["text"])
    assert "\\frac" in str(example["text"])

    lenz = [row for row in rows if row["section_title"] == "Lenz's Law"]
    assert lenz
    assert lenz[0]["section_number"] == "13.2"
    assert lenz[0]["chapter_title"] == "Electromagnetic Induction"
    assert lenz[0]["anchor_url"] == LENZ_URL
    lenz_text = "\n".join(str(row["text"]) for row in lenz)
    assert "Lenz" in lenz_text
    assert "\\Phi" in lenz_text or "\\phi" in lenz_text or "B" in lenz_text


def test_reingesting_a_book_keeps_ids() -> None:
    books = json.loads(MANIFEST.read_text(encoding="utf-8"))
    calculus = next(book for book in books if book["id"] == "openstax-calculus-volume-1")
    first, _dropped = ingest_book(calculus)
    second, _dropped_again = ingest_book(calculus)
    assert [row["chunk_id"] for row in first] == [row["chunk_id"] for row in second]
    assert [row["text"] for row in first] == [row["text"] for row in second]
