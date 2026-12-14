from validate import abstain_problems
from validate import copies_too_much
from validate import grounded_problems

PASSAGE = {
    "text": "A vertical asymptote is the line where the function grows without bound and the limit is infinite. The formula is $y'=ky$."
}
ANSWER = "A vertical asymptote is the line where the function grows without bound. The limit is infinite [1]."


def test_grounded_answer_passes():
    assert grounded_problems(ANSWER, [PASSAGE]) == []


def test_bad_marker_number_formula_and_copy():
    assert "bad_marker" in grounded_problems(ANSWER.replace("[1]", "[4]"), [PASSAGE])
    assert "no_citation" in grounded_problems(ANSWER.replace(" [1]", ""), [PASSAGE])
    numbered = "The value is 9 in the first sentence. The limit is infinite [1]."
    assert "number_unsupported" in grounded_problems(numbered, [PASSAGE])
    formula = "The formula is $e^{x}$ in this sentence. The limit is infinite [1]."
    assert "formula_unsupported" in grounded_problems(formula, [PASSAGE])
    copied = (
        "A vertical asymptote is the line where the function grows without bound and the limit is infinite. "
        "The formula is stated [1]."
    )
    assert "verbatim_copy" in grounded_problems(copied, [PASSAGE])


def test_twelve_words_are_allowed_and_thirteen_are_not():
    context = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    twelve = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    thirteen = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu"
    assert copies_too_much(twelve, context) is False
    assert copies_too_much(thirteen, context + " nu") is True


def test_abstain_rejects_citations_and_accepts_the_fixed_sentence():
    assert abstain_problems("The provided books do not cover this.", [PASSAGE]) == []
    assert "abstain_citation" in abstain_problems("The provided books do not cover this [1].", [PASSAGE])
    assert "abstain_phrase" in abstain_problems("I am not sure.", [PASSAGE])
