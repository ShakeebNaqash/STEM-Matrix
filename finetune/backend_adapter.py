"""Thin bridge from fine-tuning tooling to the real StemMatrix solver stack.

The generator imports the solver package directly, but this module is useful
when a training script receives an untrusted JSON candidate and needs the same
validation and dispatch path as the API.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.schemas.models import SolverRequest, SolverResponse  # noqa: E402
from app.solvers.dispatcher import SolverDispatcher  # noqa: E402

_DISPATCHER = SolverDispatcher()


def parse_solver_request(candidate: dict[str, Any] | str) -> SolverRequest:
    """Validate a solver request using the backend Pydantic schema."""
    if isinstance(candidate, str):
        return SolverRequest.model_validate_json(candidate)
    return SolverRequest.model_validate(candidate)


def dispatch_solver_request(request: SolverRequest) -> SolverResponse:
    """Run a validated request through the deterministic solver registry."""
    return _DISPATCHER.dispatch(request)
