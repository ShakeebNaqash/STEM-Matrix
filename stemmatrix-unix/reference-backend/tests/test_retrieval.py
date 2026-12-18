"""Retrieval regressions: heading detection, sentence blocks and definitions."""
import os
from pathlib import Path

import pytest

from app.retrieval import (Corpus, core_terms, defines, heading, sentences,
                           topic_bonus)

ROOT = Path(__file__).resolve().parents[3]
CANDIDATES = [
    ROOT / "corpus" / "processed" / "chunks.jsonl",
    Path(__file__).resolve().parents[2] / "corpus" / "processed" / "chunks.jsonl",
    Path(__file__).resolve().parents[1] / "corpus" / "processed" / "chunks.jsonl",
]


def corpus_path() -> Path | None:
    env = os.getenv("STEMMATRIX_CHUNKS")
    if env and Path(env).exists():
        return Path(env)
    return next((p for p in CANDIDATES if p.exists()), None)


@pytest.fixture(scope="module")
def corpus():
    path = corpus_path()
    if not path:
        pytest.skip("processed corpus is not available")
    old = os.getenv("STEMMATRIX_CHUNKS")
    os.environ["STEMMATRIX_CHUNKS"] = str(path)
    try:
        yield Corpus()
    finally:
        if old is None:
            os.environ.pop("STEMMATRIX_CHUNKS", None)
        else:
            os.environ["STEMMATRIX_CHUNKS"] = old


def test_heading_skips_numbered_exercises():
    text = "at \n 143 . If f is 1-periodic and \n is it true? \n5.3 The Fundamental Theorem of Calculus \nLearning Objectives"
    assert heading(text)[0] == "5.3 The Fundamental Theorem of Calculus"


def test_sentences_split_bullets_and_new_blocks():
    text = ("Learning Objectives \nBy the end of this section you will be able to: \n"
            "• Explain a capacitor \nA capacitor is a device used to store charge.")
    parts = sentences(text)
    assert any(p.startswith("A capacitor is a device") for p in parts)


def test_copula_counts_as_definition():
    assert defines("A capacitor is a device used to store charge.", ["capacitor"])
    assert not defines("Coulomb's law is called the law of charges.", ["newton", "second", "law"], strict=True)


def test_definitional_query_ranks_the_formal_definition(corpus):
    q = "what is limit and explain it with an example"
    hit = corpus.search(q, 1)[0]
    assert "2.2" in hit["section"]
    excerpt = corpus.extract(q, hit, 2)
    assert "definition" in excerpt.lower() or "if and only if" in excerpt.lower()
    assert "\\lim" in excerpt


def test_definition_excerpts_include_equations(corpus):
    for q, marker in [("What is a limit?", "\\lim"),
                      ("What is a derivative?", "f'(a)"),
                      ("What is Ohm's law?", "V=IR"),
                      ("What is electric field?", "\\frac{1}{4\\pi \\epsilon"),
                      ("What is integration?", "\\int")]:
        hit = corpus.search(q, 1)[0]
        excerpt = corpus.extract(q, hit, 2)
        assert "$" in excerpt and marker in excerpt, (q, excerpt)
    for q, phrase in [("What is entropy?", "entropy"),
                      ("state Faraday's law", "faraday")]:
        hit = corpus.search(q, 1)[0]
        excerpt = corpus.extract(q, hit, 2)
        assert phrase in excerpt.lower(), (q, excerpt)


def test_integration_is_not_an_inverse_trig_rule_box(corpus):
    q = "What is integration?"
    hit = corpus.search(q, 1)[0]
    assert "inverse trigonometric" not in hit["text"].lower()
    excerpt = corpus.extract(q, hit, 2)
    assert "integral" in excerpt.lower() and "$$" in excerpt


def test_definition_wins_over_section_opener(corpus):
    q = "What is a capacitor?"
    hit = corpus.search(q, 1)[0]
    assert "8.1" in hit["section"]
    assert "capacitor" in corpus.extract(q, hit, 2).lower()


def test_function_definition_not_derivative_section(corpus):
    q = "What is a function?"
    hit = corpus.search(q, 1)[0]
    assert "1.1" in hit["section"]
    excerpt = corpus.extract(q, hit, 3)
    assert "function" in excerpt.lower()
    assert "derivative" not in excerpt.lower()


def test_missing_topic_is_not_confident(corpus):
    q = "What is Newton's second law?"
    hit = corpus.search(q, 1)[0]
    assert not corpus.confident(hit, query=q)


def test_topic_bonus_prefers_exact_heading():
    passage = {"text": "5.4 Electric Field \nThe electric field is ...", "page": 196}
    core = core_terms("What are electric fields?")
    assert topic_bonus(passage, core, "what are electric fields?") > 0


def test_off_topic_questions_are_out_of_scope(corpus):
    # These match incidental words in word problems and applications tables.
    assert not corpus.in_scope("Who won the 2018 FIFA World Cup?")
    assert not corpus.in_scope("What is photosynthesis?")
    assert not corpus.in_scope("How do I bake bread?")
    assert corpus.in_scope("Explain Lenz's law")
    assert corpus.in_scope("What is a capacitor?")


def test_table_pages_are_not_headings():
    from app.retrieval import table_like
    table = "Photosynthesis \nHuman vision \nUltraviolet \nSterilization \nVitamin D \nOzone depletion \nCancer"
    assert table_like(table)
    prose = ("An electric field is a vector field that associates to each point in space the force per unit "
             "charge that would be experienced by a test charge placed at that point.")
    assert not table_like(prose)
