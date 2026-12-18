#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
(cd "$root/backend" && .venv/bin/python -m pytest -v)
if [ -x "$root/reference-backend/.venv/bin/python" ]; then
  (cd "$root/reference-backend" && .venv/bin/python -m pytest -q)
fi
