"""Tokenizer for BM25.

Prose is lowercased. LaTeX commands, numbers, and variable names stay as
their own tokens so a query for ``\\sin`` or ``4.1`` can match the chunk.
"""

from __future__ import annotations

import re

_TOKEN = re.compile(r"\\[A-Za-z]+|\d+(?:\.\d+)?|[A-Za-z]+(?:'[A-Za-z]+)?")


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for match in _TOKEN.finditer(text):
        token = match.group()
        if token.startswith("\\") or token[0].isdigit():
            tokens.append(token)
            continue
        tokens.append(token.lower())
    return tokens
