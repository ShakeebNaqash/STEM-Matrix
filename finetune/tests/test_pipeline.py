import json

from pipeline import assemble
from pipeline import choose_serving_budget
from pipeline import write_jsonl
from pipeline import write_review_sample

PASSAGE = "A vertical asymptote is the line where the function grows without bound and the limit is infinite."
ANSWER = "A vertical asymptote is the line where the function grows without bound. The limit is infinite [1]."


QUESTIONS = {
    "questions": [
        {"type": "definition", "paraphrase": False, "text": "What is a vertical asymptote?"},
        {"type": "formula", "paraphrase": True, "text": "Which description matches this line?"},
        {"type": "conceptual", "paraphrase": True, "text": "Why does the function grow without bound?"},
        {"type": "procedural", "paraphrase": False, "text": "How do I recognize the line from the limit?"},
        {"type": "definition", "paraphrase": True, "text": "How would you describe that line in your own words?"},
        {"type": "conceptual", "paraphrase": False, "text": "What happens to the function near that line?"},
    ]
}


class ScriptedTeacher:
    def complete(self, prompt: str) -> str:
        if prompt.startswith("Write 6 to 8"):
            return json.dumps(QUESTIONS)
        return ANSWER


def _search(_query: str) -> list[dict[str, str]]:
    return [
        {
            "chunk_id": "c1",
            "book_id": "book",
            "book": "Calculus",
            "section": "1.1",
            "section_title": "Limits",
            "text": PASSAGE,
        },
        {
            "chunk_id": "c2",
            "book_id": "book",
            "book": "Calculus",
            "section": "1.2",
            "section_title": "Heat",
            "text": "Heat moves from hotter objects toward colder objects nearby.",
        },
    ]


def test_assemble_keeps_sections_together_and_builds_abstentions():
    sections = [
        {
            "book_id": "book",
            "section_number": "1.1",
            "section_title": "Limits",
            "book": "Calculus",
            "excerpt": PASSAGE,
            "split": "train",
        },
        {
            "book_id": "book",
            "section_number": "1.2",
            "section_title": "Heat",
            "book": "Calculus",
            "excerpt": "Heat moves from hotter objects toward colder objects nearby.",
            "split": "train",
        },
    ]
    rows, report = assemble(
        sections,
        teacher=ScriptedTeacher(),
        search=_search,
        k=4,
        seed=23,
        negatives=("What is the capital of Portugal?",),
    )
    train_sections = {row.get("section_number") for row in rows if row.get("split") == "train"}
    valid_sections = {row.get("section_number") for row in rows if row.get("split") == "valid"}
    assert train_sections.isdisjoint(valid_sections)
    assert "1.1" in train_sections and "1.2" in train_sections
    assert report["kept"]["textbook_qa"] == 12
    assert 0.15 <= report["abstain_fraction"] <= 0.20
    kinds = {row["task_type"] for row in rows}
    assert kinds <= {"textbook_qa", "refusal"}
    refusal_types = {row.get("refusal_type") for row in rows if row["task_type"] == "refusal"}
    assert "negative" in refusal_types
    assert "removed_gold" in refusal_types
    for row in rows:
        assert row["source_chunk_ids"]
        assert str(row["input"]).strip()
        assert row["instruction"] == row["question"]
        if row["task_type"] == "textbook_qa":
            assert any(item["gold"] for item in row["passages"])
        if row.get("refusal_type") == "removed_gold":
            assert not any(item["gold"] for item in row["passages"])
            assert row["output"] == "The provided books do not cover this."
            assert "[" not in row["output"]


def test_insufficient_answers_stay_as_abstentions():
    class InsufficientOnAsymptote:
        def complete(self, prompt: str) -> str:
            if prompt.startswith("Write 6 to 8"):
                return json.dumps(QUESTIONS)
            return "INSUFFICIENT."

    sections = [
        {
            "book_id": "book",
            "section_number": "1.1",
            "section_title": "Limits",
            "book": "Calculus",
            "excerpt": PASSAGE,
            "split": "train",
        }
    ]
    rows, report = assemble(sections, teacher=InsufficientOnAsymptote(), search=_search, k=4, seed=23)
    assert report["insufficient"] == 6
    assert report["insufficient_rate"] == 1.0
    assert report["kept"]["refusal"] == 6
    for row in rows:
        if row.get("refusal_type") == "insufficient":
            assert row["task_type"] == "refusal"
            assert str(row["input"]).strip()
            assert row["output"] == "The provided books do not cover this."
            assert "[" not in str(row["output"])


def test_serving_budget_prefers_more_passages_that_still_fit():
    table = {
        (5, None): [2000],
        (4, None): [1800],
        (4, 900): [1400],
        (3, None): [1200],
    }
    choice = choose_serving_budget(table, limit=1500)
    assert choice["k"] == 4
    assert choice["chunk_chars"] == 900
    assert choice["fits"] is True


def test_review_sample_includes_eight_abstentions(tmp_path):
    rows = []
    for index in range(32):
        rows.append(
            {
                "instruction": "inst",
                "input": f"question {index}",
                "output": "answer",
                "task_type": "textbook_qa",
                "question_type": "definition",
                "split": "train",
                "book_id": "book",
                "section_number": "1.1",
                "section_title": "Limits",
            }
        )
    for index in range(8):
        rows.append(
            {
                "instruction": "inst",
                "input": f"negative {index}",
                "output": "The provided books do not cover this.",
                "task_type": "refusal",
                "refusal_type": "negative",
                "question_type": None,
                "split": "train",
                "book_id": None,
                "section_number": None,
                "section_title": None,
            }
        )
    path = tmp_path / "review_sample.md"
    write_review_sample(rows, path)
    text = path.read_text(encoding="utf-8")
    assert text.count("## Example ") == 40
    assert text.count("Task: refusal") == 8
    assert text.count("Refusal: negative") == 8
    jsonl = tmp_path / "train.jsonl"
    write_jsonl(jsonl, rows)
    saved = [json.loads(line) for line in jsonl.read_text(encoding="utf-8").splitlines()]
    assert "_passages" not in saved[0]
    assert saved[0]["instruction"] == "inst"
