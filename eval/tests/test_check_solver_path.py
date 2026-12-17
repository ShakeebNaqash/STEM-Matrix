import math
import sys

from check_solver_path import classify, load_problems, main, DEFAULT_PROBLEMS


def test_solver_path_check_partitions_all_89_problems() -> None:
    buckets = classify(load_problems(DEFAULT_PROBLEMS))
    mapped = buckets["routed_mapped"]
    assert len(mapped) + len(buckets["unmapped"]) == 89
    assert len(buckets["match"]) + len(buckets["differ"]) == len(mapped)
    assert {item["id"] for item in buckets["match"]} | {item["id"] for item in buckets["differ"]} == {
        item["id"] for item in mapped
    }


def test_a_file_without_answers_is_not_scored(tmp_path, monkeypatch, capsys) -> None:
    path = tmp_path / "plain.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"id": "n1", "question": "Find the derivative at t = 4."}',
                '{"id": "n2", "question": "What is the integral of t**2 from 0 to 2?"}',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    buckets = classify(load_problems(path))
    assert buckets["match"] == []
    assert buckets["differ"] == []
    by_id = {item["id"]: item for item in buckets["rows"]}
    assert by_id["n1"]["outcome"] == "clarification"
    assert by_id["n1"]["shown"] is None
    assert by_id["n2"]["outcome"] == "success"
    assert by_id["n2"]["shown"] is not None
    assert math.isclose(by_id["n2"]["shown"], 8 / 3, rel_tol=1e-8, abs_tol=1e-12)
    monkeypatch.setattr(sys, "argv", ["check_solver_path.py", str(path)])
    assert main() == 0
    printed = capsys.readouterr().out
    assert "n1" in printed
    assert "n2" in printed
    assert "differences" not in printed
