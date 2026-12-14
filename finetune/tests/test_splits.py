import json
from pathlib import Path

from pipeline import NEGATIVE_QUESTIONS
from splits import eligible_sections
from splits import load_generation_eval
from splits import load_retrieval_eval
from splits import load_sections
from splits import section_key
from splits import split_sections

ROOT = Path(__file__).resolve().parents[2]


def _questions(path: Path) -> set[str]:
    found: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("negative"):
            found.add(row["question"])
    return found


def test_split_has_no_overlap_and_excludes_generation_eval():
    heldout_path = ROOT / "eval" / "data" / "heldout_sections.json"
    heldout = load_generation_eval(heldout_path)
    retrieval = load_retrieval_eval(heldout_path)
    sections = load_sections(ROOT / "corpus" / "processed" / "chunks.jsonl")
    eligible = eligible_sections(sections, heldout)
    train, valid = split_sections(eligible, seed=23)
    train_keys = {section_key(row) for row in train}
    valid_keys = {section_key(row) for row in valid}
    assert train_keys.isdisjoint(valid_keys)
    assert train_keys.isdisjoint(heldout)
    assert valid_keys.isdisjoint(heldout)
    assert train_keys | valid_keys == {section_key(row) for row in eligible}
    assert len(valid) == len(eligible) // 10
    assert (retrieval - heldout) & (train_keys | valid_keys)


def test_negative_pool_does_not_reuse_eval_negatives():
    used = _questions(ROOT / "eval" / "data" / "retrieval_questions.jsonl")
    used |= _questions(ROOT / "eval" / "data" / "confidence_questions.jsonl")
    assert used.isdisjoint(NEGATIVE_QUESTIONS)
