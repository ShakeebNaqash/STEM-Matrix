import random

from prepare_data import apply_mix
from prepare_data import parse_mix
from prepare_data import row_key
from prepare_data import split_rows


def _row(task: str, group: str, index: int) -> dict[str, object]:
    return {
        "instruction": f"{task} {group} {index}",
        "input": "",
        "output": "answer",
        "task_type": task,
        "source_chunk_ids": [group],
    }


def test_mix_downsamples_larger_tasks_and_keeps_groups_whole():
    rows = []
    for index in range(100):
        rows.append(_row("solver", f"s{index}", index))
    for index in range(40):
        rows.append(_row("textbook_qa", f"t{index}", index))
        rows.append(_row("textbook_qa", f"t{index}", index + 100))
    for index in range(15):
        rows.append(_row("refusal", f"r{index}", index))
    mixed = apply_mix(rows, parse_mix("solver=0.5,textbook=0.35,refusal=0.15"), random.Random(42))
    counts = {}
    for row in mixed:
        counts[row["task_type"]] = counts.get(row["task_type"], 0) + 1
    total = sum(counts.values())
    assert counts["refusal"] == 15
    assert abs(counts["solver"] / total - 0.5) < 0.08
    assert abs(counts["textbook_qa"] / total - 0.35) < 0.08
    sizes: dict[str, int] = {}
    for row in mixed:
        if row["task_type"] != "textbook_qa":
            continue
        key = str(row_key(row)[1])
        sizes[key] = sizes.get(key, 0) + 1
    assert sizes
    assert set(sizes.values()) == {2}
    train, valid = split_rows(mixed, 0.1, random.Random(42))
    assert {row_key(row)[1] for row in train}.isdisjoint({row_key(row)[1] for row in valid})
