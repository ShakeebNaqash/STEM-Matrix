import json
from pathlib import Path

from run_configurations import load_problems, main, model_listed, readiness, score_rows


def test_missing_dataset_says_not_run(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "problems.jsonl"
    code = main(["--problems", str(missing), "--out-dir", str(tmp_path / "out")])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out.splitlines()[0] == "not run"
    assert "missing" in captured.out
    assert not (tmp_path / "out" / "configurations.json").exists()


def test_empty_dataset_says_not_run(tmp_path: Path) -> None:
    path = tmp_path / "problems.jsonl"
    path.write_text("\n", encoding="utf-8")
    reason = readiness(problems=path, host="http://127.0.0.1:9", base_model="qwen2.5:1.5b", tuned_model="stemmatrix")
    assert reason is not None
    assert "empty" in reason


def test_non_numeric_answer_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "problems.jsonl"
    path.write_text(json.dumps({"question": "What is 2+2?", "answer": "four"}) + "\n", encoding="utf-8")
    reason = readiness(problems=path, host="http://127.0.0.1:9", base_model="base", tuned_model="tuned")
    assert reason is not None
    assert "numeric" in reason


def test_model_tag_matches_latest_and_not_a_different_model() -> None:
    assert model_listed(["stemmatrix:latest"], "stemmatrix")
    assert model_listed(["qwen2.5:1.5b"], "qwen2.5:1.5b")
    assert not model_listed(["qwen2.5:7b"], "qwen2.5:1.5b")


def test_scores_come_from_the_scripted_answers(tmp_path: Path) -> None:
    rows = [
        {"id": "a", "topic": "calculus", "question": "Integrate x**2 from 0 to 3", "answer": "9"},
        {"id": "b", "topic": "algebra", "question": "Same integral again", "answer": "9"},
    ]
    assert load_problems(_write(tmp_path, rows)) == rows
    runners = {
        "base": lambda question: ("9" if "again" in question else "8", None),
        "base_retrieval": lambda question: ("Final answer: 9", None),
        "finetuned_retrieval": lambda question: ("no number here", None),
        "stemmatrix": lambda question: ("9", 1),
    }
    report = score_rows(rows, runners, base_model="qwen2.5:1.5b", tuned_model="stemmatrix")
    by_name = {row["name"]: row for row in report["configurations"]}
    assert by_name["base"]["correct"] == 1
    assert by_name["base"]["questions"] == 2
    assert by_name["base_retrieval"]["correct"] == 2
    assert by_name["finetuned_retrieval"]["correct"] == 0
    assert by_name["stemmatrix"]["correct"] == 2
    assert by_name["stemmatrix"]["mean_repair_attempts"] == 1
    assert by_name["base"]["mean_repair_attempts"] is None
    assert report["rows"]["base"][0]["prediction"] == "8"
    assert report["rows"]["base"][1]["prediction"] == "9"
    base_topics = {row["topic"]: row for row in report["by_topic"] if row["name"] == "base"}
    assert base_topics["calculus"] == {"name": "base", "topic": "calculus", "correct": 0, "questions": 1}
    assert base_topics["algebra"] == {"name": "base", "topic": "algebra", "correct": 1, "questions": 1}


def test_numeric_answer_and_topic_are_kept(tmp_path: Path) -> None:
    path = _write(tmp_path, [{"id": "p001", "topic": "calculus", "question": "Velocity at t = 3?", "answer": -5.0}])
    assert load_problems(path) == [
        {"id": "p001", "topic": "calculus", "question": "Velocity at t = 3?", "answer": "-5.0"}
    ]


def _write(directory: Path, rows: list[dict[str, str]]) -> Path:
    path = directory / "problems.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path
