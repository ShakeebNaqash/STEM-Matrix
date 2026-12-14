"""Deprecated weak-supervision generator.

This script copied each chunk verbatim into the training target, which teaches
the model to echo passages instead of answering. Use the supervised generators
instead:

    python finetune/generate_solver_data.py --per-op 150
    python finetune/generate_textbook_data.py --limit 3000
    python finetune/prepare_data.py

It is kept as a stub so older commands fail loudly rather than silently
producing copy-target data.
"""
from __future__ import annotations


def main() -> None:
    raise SystemExit(
        "generate_data.py is deprecated: it produced copy-target rows.\n"
        "Run generate_solver_data.py and generate_textbook_data.py, then "
        "prepare_data.py. See finetune/README.md."
    )


if __name__ == "__main__":
    main()
