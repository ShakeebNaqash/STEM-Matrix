"""Send five fixed prompts to the local Ollama model and print the raw replies.

Usage, from the repository root:

    stemmatrix-unix/backend/.venv/bin/python scripts/smoke_model.py

The script exits 0 with a message when Ollama is not reachable. It does not
invent a model reply. The GGUF weights are not in this repo.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.orchestrator.model_client import OllamaModelClient
from app.orchestrator.model_client import completion_flags

# Two solver prompts are the first rows of finetune/data/solver.jsonl.
# Two textbook contexts are shortened sentences from corpus/processed/chunks.jsonl.
PROMPTS = (
    {
        "label": "solver",
        "question": "Evaluate the definite integral of -7 x^4 + 4 x^3 - 3 x^2 - 4 x - 4 from -2 to -1.",
        "context": "",
    },
    {
        "label": "solver",
        "question": "Evaluate the definite integral of -6 x^2 + 2 x - 1 + cos(x) from -3 to -2.",
        "context": "",
    },
    {
        "label": "textbook",
        "question": "What does the textbook say about the vertical asymptote of a logarithmic function?",
        "context": (
            "For the following exercises, sketch the graph of the logarithmic function. "
            "Determine the domain, range, and vertical asymptote."
        ),
    },
    {
        "label": "textbook",
        "question": "What does the textbook say about the domain of f(x)=ln(x-1)?",
        "context": "Domain: (1, infinity), range: (-infinity, infinity), x=1",
    },
    {
        "label": "off_topic",
        "question": "Who is the author of Pride and Prejudice?",
        "context": "",
    },
)


def main() -> int:
    client = OllamaModelClient.from_env()
    if not client.reachable():
        print(
            f"No model is available. Ollama did not answer at {client.host} "
            f"for model {client.model}. The GGUF file is not in this repo."
        )
        return 0
    for index, prompt in enumerate(PROMPTS, start=1):
        started = time.perf_counter()
        try:
            text = client.complete(prompt["question"], context=prompt["context"])
        except RuntimeError as exc:
            print(f"{index} {prompt['label']} failed: {exc}")
            return 1
        elapsed_ms = (time.perf_counter() - started) * 1000
        solver_json, citation = completion_flags(text)
        print(
            f"{index} {prompt['label']} latency_ms={elapsed_ms:.1f} "
            f"solver_json={solver_json} citation={citation}"
        )
        print(text)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
