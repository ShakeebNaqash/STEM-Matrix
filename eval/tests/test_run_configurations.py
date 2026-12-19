import json
from pathlib import Path

import pytest

from run_configurations import (
    CONFIGURATIONS,
    load_checkpoint,
    load_problems,
    main,
    markdown_table,
    model_listed,
    readiness,
    score_rows,
    take_rows,
)


def test_missing_dataset_says_not_run(tmp_path: Path, capsys, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OLLAMA_TIMEOUT", raising=False)
    monkeypatch.delenv("OLLAMA_NUM_PREDICT", raising=False)
    missing = tmp_path / "problems.jsonl"
    code = main(["--problems", str(missing), "--out-dir", str(tmp_path / "out")])
    captured = capsys.readouterr()
    assert code == 2
    lines = captured.out.splitlines()
    assert lines[0].startswith("settings ")
    assert "timeout_s=180" in lines[0]
    assert "num_predict=512" in lines[0]
    assert "request_fallback=on" in lines[0]
    assert "not run" in lines
    assert "missing" in captured.out
    assert not (tmp_path / "out" / "configurations.json").exists()
    code = main(["--problems", str(missing), "--out-dir", str(tmp_path / "out"), "--no-request-fallback"])
    captured = capsys.readouterr()
    assert code == 2
    assert "request_fallback=off" in captured.out.splitlines()[0]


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
    assert by_name["finetuned_retrieval"]["wrong"] == 0
    assert by_name["finetuned_retrieval"]["no_answer"] == 2
    assert by_name["stemmatrix"]["correct"] == 2
    assert by_name["stemmatrix"]["mean_repair_attempts"] == 1
    assert by_name["base"]["mean_repair_attempts"] is None
    assert report["rows"]["base"][0]["prediction"] == "8"
    assert report["rows"]["base"][1]["prediction"] == "9"
    base_topics = {row["topic"]: row for row in report["by_topic"] if row["name"] == "base"}
    assert base_topics["calculus"] == {
        "name": "base",
        "topic": "calculus",
        "correct": 0,
        "lenient": 0,
        "wrong": 1,
        "no_answer": 0,
        "timeouts": 0,
        "errors": 0,
        "questions": 1,
    }
    assert base_topics["algebra"] == {
        "name": "base",
        "topic": "algebra",
        "correct": 1,
        "lenient": 1,
        "wrong": 0,
        "no_answer": 0,
        "timeouts": 0,
        "errors": 0,
        "questions": 1,
    }
    assert by_name["base"]["timeouts"] == 0
    assert by_name["base"]["errors"] == 0
    assert by_name["base"]["wrong"] == 1
    assert by_name["base"]["no_answer"] == 0
    table = markdown_table(report)
    assert "| strict | lenient | wrong | no answer | timeouts | errors | questions |" in table
    assert "| configuration | topic | strict | lenient | wrong | no answer | timeouts | errors | questions |" in table
    report["request_fallback"] = True
    assert markdown_table(report).startswith("request fallback: on")
    report["request_fallback"] = False
    assert markdown_table(report).startswith("request fallback: off")


def test_numeric_answer_and_topic_are_kept(tmp_path: Path) -> None:
    path = _write(tmp_path, [{"id": "p001", "topic": "calculus", "question": "Velocity at t = 3?", "answer": -5.0}])
    assert load_problems(path) == [
        {"id": "p001", "topic": "calculus", "question": "Velocity at t = 3?", "answer": "-5.0"}
    ]


def test_timeout_is_incorrect_and_the_next_question_still_runs() -> None:
    rows = [
        {"id": "a", "topic": "calculus", "question": "first", "answer": "9"},
        {"id": "b", "topic": "calculus", "question": "second", "answer": "9"},
    ]
    seen: list[str] = []

    def base(question: str) -> tuple[str, int | None]:
        seen.append(question)
        if question == "first":
            raise RuntimeError("Ollama request failed: ReadTimeout")
        return "9", None

    report = score_rows(rows, _runners(base), base_model="qwen2.5:1.5b", tuned_model="stemmatrix", configs=("base",))
    first, second = report["rows"]["base"]
    assert seen == ["first", "second"]
    assert first["status"] == "timeout"
    assert first["correct"] is False
    assert first["lenient"] is False
    assert second["status"] == "ok"
    assert second["correct"] is True
    summary = report["configurations"][0]
    assert summary["correct"] == 1
    assert summary["wrong"] == 0
    assert summary["no_answer"] == 0
    assert summary["timeouts"] == 1
    assert summary["errors"] == 0


def test_lenient_score_reads_the_last_number() -> None:
    rows = [
        {"id": "a", "topic": "calculus", "question": "one", "answer": "9"},
        {"id": "b", "topic": "calculus", "question": "two", "answer": "9"},
    ]
    runners = _runners(lambda question: ("the answer is 9" if question == "one" else "Final answer: 4", None))
    report = score_rows(rows, runners, base_model="base", tuned_model="tuned", configs=("base",))
    first, second = report["rows"]["base"]
    assert first["correct"] is False
    assert first["lenient"] is True
    assert second["correct"] is False
    assert second["lenient"] is False
    summary = report["configurations"][0]
    assert summary["correct"] == 0
    assert summary["lenient"] == 1
    assert summary["wrong"] == 2
    assert summary["no_answer"] == 0
    assert summary["timeouts"] == 0
    assert summary["errors"] == 0


def test_connection_failure_is_an_error_and_does_not_stop_the_run() -> None:
    rows = [
        {"id": "a", "topic": "physics", "question": "first", "answer": "9"},
        {"id": "b", "topic": "physics", "question": "second", "answer": "9"},
    ]

    def base(question: str) -> tuple[str, int | None]:
        if question == "first":
            raise RuntimeError("Ollama request failed: ConnectError")
        return "8", None

    report = score_rows(rows, _runners(base), base_model="base", tuned_model="tuned", configs=("base",))
    assert report["rows"]["base"][0]["status"] == "error"
    assert report["rows"]["base"][1]["status"] == "ok"
    assert report["configurations"][0]["errors"] == 1
    assert report["configurations"][0]["wrong"] == 1
    assert report["configurations"][0]["no_answer"] == 0
    assert report["by_topic"][0]["errors"] == 1


def test_resume_skips_a_finished_pair(tmp_path: Path) -> None:
    rows = [
        {"id": "a", "topic": "algebra", "question": "first", "answer": "9"},
        {"id": "b", "topic": "algebra", "question": "second", "answer": "9"},
    ]
    checkpoint = tmp_path / "configurations.partial.jsonl"
    finished = {
        "configuration": "base",
        "id": "a",
        "topic": "algebra",
        "question": "first",
        "answer": "9",
        "prediction": "9",
        "status": "ok",
        "correct": True,
        "latency_ms": 12.0,
        "repair_attempts": None,
    }
    checkpoint.write_text(json.dumps(finished) + "\n", encoding="utf-8")
    seen: list[str] = []

    def base(question: str) -> tuple[str, int | None]:
        seen.append(question)
        return "8", None

    report = score_rows(
        rows,
        _runners(base),
        base_model="base",
        tuned_model="tuned",
        configs=("base",),
        checkpoint=checkpoint,
        prior=load_checkpoint(checkpoint),
    )
    assert seen == ["second"]
    assert report["rows"]["base"][0]["prediction"] == "9"
    assert report["rows"]["base"][1]["prediction"] == "8"
    lines = [json.loads(line) for line in checkpoint.read_text(encoding="utf-8").splitlines()]
    assert [line["id"] for line in lines] == ["a", "b"]


def test_limit_keeps_the_first_problems() -> None:
    rows = [{"id": str(number), "question": "q", "answer": "1"} for number in range(4)]
    assert [row["id"] for row in take_rows(rows, 2)] == ["0", "1"]
    assert take_rows(rows, None) == rows
    assert CONFIGURATIONS[0] == "base"


def _runners(base):
    def idle(question: str) -> tuple[str, int | None]:
        del question
        return "0", None

    runners = {name: idle for name in CONFIGURATIONS}
    runners["base"] = base
    return runners


def _write(directory: Path, rows: list[dict[str, str]]) -> Path:
    path = directory / "problems.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path
