from app.orchestrator.chat import REQUEST_MODEL_STATS, ChatPipeline, _print_request_model_stats
from app.orchestrator.router import QuestionRouter
from app.orchestrator.self_healing import SelfHealingSolver
from app.solvers.dispatcher import SolverDispatcher


class FixedRequestModel:
    def __init__(self, payload: dict[str, str] | None) -> None:
        self.payload = payload

    def ask(self, question: str) -> dict[str, str] | None:
        return None if self.payload is None else dict(self.payload)


def test_request_model_counter_records_accept_and_reject(monkeypatch, capsys) -> None:
    REQUEST_MODEL_STATS["asked"] = 0
    REQUEST_MODEL_STATS["accepted"] = 0
    REQUEST_MODEL_STATS["rejected"] = 0
    question = "How steep is the curve y = 5*z**2 at z = 2?"
    accepted = {
        "operation": "derivative",
        "expression": "5*z**2",
        "variable": "z",
        "lower": "",
        "upper": "",
        "point": "2",
        "matrix": "",
        "rounding": "",
        "select": "",
    }
    healer = SelfHealingSolver(SolverDispatcher(), model_client=None, max_attempts=0)
    list(ChatPipeline(
        QuestionRouter(),
        lambda *_args, **_kwargs: [],
        None,
        healer,
        request_model=FixedRequestModel(accepted),
    ).events(question))
    list(ChatPipeline(
        QuestionRouter(),
        lambda *_args, **_kwargs: [],
        None,
        healer,
        request_model=FixedRequestModel(None),
    ).events(question))
    assert REQUEST_MODEL_STATS == {"asked": 2, "accepted": 1, "rejected": 1}
    monkeypatch.delenv("STEMMATRIX_REQUEST_STATS", raising=False)
    _print_request_model_stats()
    assert capsys.readouterr().err == ""
    monkeypatch.setenv("STEMMATRIX_REQUEST_STATS", "1")
    _print_request_model_stats()
    assert "asked=2 accepted=1 rejected=1" in capsys.readouterr().err
