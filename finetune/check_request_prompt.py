"""Compare the shared request prompt with the data-branch training prompt.

This is a script check, not a pytest. It reads data/pieces-format with git show
and does not check that branch out.
"""
from __future__ import annotations

import json
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "finetune") not in sys.path:
    sys.path.insert(0, str(ROOT / "finetune"))

from request_prompt import REQUEST_SYSTEM_PROMPT

DATA = Path("/tmp/stem-pieces-format")


def _load_data_prompts(source: str) -> types.ModuleType:
    module = types.ModuleType("data_branch_prompts")
    exec(compile(source, "data/pieces-format:finetune/prompts.py", "exec"), module.__dict__)
    return module


def _first_row(path: Path, task_type: str) -> dict[str, object]:
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("task_type") == task_type:
            return row
    raise SystemExit(f"no {task_type} row in {path}")


def main() -> int:
    shown = subprocess.check_output(
        ["git", "show", "data/pieces-format:finetune/prompts.py"],
        cwd=ROOT,
        text=True,
    )
    prompts = _load_data_prompts(shown)
    data_prompt = str(prompts.REQUEST_SYSTEM_PROMPT)
    solver_row = _first_row(DATA / "train.jsonl", "solver")
    refuse_row = _first_row(DATA / "train.jsonl", "refusal")
    solver_prompt = str(prompts.system_prompt_for(solver_row))
    refuse_prompt = str(prompts.system_prompt_for(refuse_row))
    matched = (
        data_prompt == REQUEST_SYSTEM_PROMPT
        and solver_prompt == REQUEST_SYSTEM_PROMPT
        and refuse_prompt == REQUEST_SYSTEM_PROMPT
    )
    print(f"match\t{matched}")
    print(f"solver_row_uses_request_prompt\t{solver_prompt == REQUEST_SYSTEM_PROMPT}")
    print(f"refuse_row_uses_request_prompt\t{refuse_prompt == REQUEST_SYSTEM_PROMPT}")
    if not matched:
        print("shared prompt and data-branch prompt differ")
        return 1
    print("shared prompt matches the data-branch solver and refuse prompt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
