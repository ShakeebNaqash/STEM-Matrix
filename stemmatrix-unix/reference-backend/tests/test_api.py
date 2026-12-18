import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("STEMMATRIX_CHUNKS", None)
os.environ.setdefault("STEMMATRIX_MODEL", "mock")
from fastapi.testclient import TestClient
from app.api.main import app
from app import pipeline

c = TestClient(app)


def events(q, **kw):
    r = c.post("/api/chat", json={"question": q, **kw})
    assert r.status_code == 200
    out = []
    for block in r.text.strip().split("\n\n"):
        ev, data = block.split("\n", 1)
        out.append((ev[7:], json.loads(data[6:])))
    return out


def names(evs): return [e for e, _ in evs]


def test_health():
    h = c.get("/api/health").json()
    assert h["status"] == "ok" and "definite_integral" in h["solvers"]


def test_integral_verified_with_citation():
    evs = events("Integrate x^2 from 0 to 3")
    assert evs[0][1]["mode"] == "problem_solving"
    assert any(e == "segment" and d["source_type"] == "textbook" and d["citations"] for e, d in evs)
    # The main thread must show both the model's answer and the solver's answer,
    # not just a retrieved passage.
    assert any(e == "segment" and d["source_type"] == "model" for e, d in evs)
    assert any(e == "segment" and d["source_type"] == "solver" for e, d in evs)
    res = [d for e, d in evs if e == "solver_result"][0]
    assert res["status"] == "verified" and res["solver_result"]["numeric_result"] == 9.0
    assert names(evs)[-1] == "done"


def test_self_healing_loop(monkeypatch):
    monkeypatch.setenv("STEMMATRIX_MOCK_ERRORS", "1")
    evs = events("Integrate x^2 from 0 to 3")
    att = [d for e, d in evs if e == "attempt"]
    assert [a["matched"] for a in att] == [False, True]
    assert [d for e, d in evs if e == "solver_result"][0]["status"] == "verified"


def test_unmatched_after_attempts(monkeypatch):
    class Bad:
        mode, note, configured = "mock", "x", True
        def answer(self, *a): return "$1000$"
    monkeypatch.setattr(pipeline, "model", Bad())
    evs = events("Integrate x^3 from 0 to 2")
    assert len([1 for e, _ in evs if e == "attempt"]) == pipeline.MAX_ATTEMPTS
    res = [d for e, d in evs if e == "solver_result"][0]
    assert res["status"] == "solver_result_unmatched" and res["solver_result"]["numeric_result"] == 4.0


def test_singular_matrix_failed():
    res = [d for e, d in events("Inverse of [[1,2],[2,4]]") if e == "solver_result"][0]
    assert res["status"] == "failed" and res["solver_result"]["error"] == "Singular matrix"


def test_complex_eigenvalues_and_force():
    r = [d for e, d in events("Eigenvalues of [[0,-1],[1,0]]") if e == "solver_result"][0]["solver_result"]["result"]
    assert {"real": 0.0, "imaginary": 1.0} in r
    f = [d for e, d in events("Force on a 500 g mass accelerating at 2 m/s^2") if e == "solver_result"][0]["solver_result"]
    assert f["numeric_result"] == 1.0 and f["details"]["unit"] == "N"


def test_clarification():
    evs = events("How fast is a car")
    assert "clarification" in names(evs)


def test_definition_question_routes_to_textbook():
    evs = events("What is a derivative?")
    assert evs[0][1]["mode"] == "textbook_qa"
    assert any(e == "segment" and d["source_type"] == "textbook" for e, d in evs)


def test_textbook_qa_cites_real_passage():
    evs = events("What is Lenz's law?")
    seg = [d for e, d in evs if e == "segment"][0]
    assert seg["source_type"] == "textbook" and seg["citations"][0]["chunk_id"] == "phys2-lenz"
    src = c.get(f"/api/sources/{seg['citations'][0]['chunk_id']}").json()
    assert "opposes" in src["text"]


def test_model_text_without_marker_is_labelled_model(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            assert passages and "Lenz" in passages[0]
            return "Lenz's law opposes the change that produced the induced current."
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    segs = [d for e, d in events("What is Lenz's law?") if e == "segment"]
    assert segs[0]["text"] == "Lenz's law opposes the change that produced the induced current."
    assert segs[0]["source_type"] == "model" and not segs[0]["citations"]
    # The retrieved passage is still shown, with its citation.
    assert any(seg["source_type"] == "textbook" and seg["citations"] for seg in segs)


def test_model_text_with_valid_marker_is_labelled_textbook(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            return "Lenz's law opposes the change in magnetic flux [1]."
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    segs = [d for e, d in events("What is Lenz's law?") if e == "segment"]
    assert segs[0]["text"] == "Lenz's law opposes the change in magnetic flux."
    assert segs[0]["source_type"] == "textbook" and segs[0]["citations"]


def test_repeated_passage_is_not_shown_twice(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            # Small models often copy the passage instead of paraphrasing.
            return passages[0]
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    segs = [d for e, d in events("What is Lenz's law?") if e == "segment"]
    assert len(segs) == 1
    assert segs[0]["source_type"] == "textbook" and segs[0]["citations"][0]["chunk_id"] == "phys2-lenz"


def test_reordered_passage_is_not_shown_twice(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            parts = [p.strip() for p in passages[0].split(". ") if p.strip()]
            return ". ".join(reversed(parts)) + "."
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    segs = [d for e, d in events("What is Lenz's law?") if e == "segment"]
    assert len(segs) == 1 and segs[0]["source_type"] == "textbook"


def test_partial_echo_shows_full_textbook_passage(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            # A small model copies only the first sentence and drops the rest.
            return passages[0].split(". ")[0] + "."
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    seen = {}
    orig = pipeline.model.explain
    def capture(question, passages):
        seen["passage"] = passages[0]
        return orig(question, passages)
    monkeypatch.setattr(pipeline.model, "explain", capture)
    segs = [d for e, d in events("What is Lenz's law?") if e == "segment"]
    assert len(segs) == 1 and segs[0]["source_type"] == "textbook"
    assert segs[0]["text"] == " ".join(seen["passage"].split())


def test_model_answers_when_retrieval_is_empty(monkeypatch):
    class Talk:
        mode, note, configured = "mock", "x", True
        def explain(self, question, passages):
            assert passages == []
            return "A function maps each input to exactly one output."
        def answer(self, *args): return None
    monkeypatch.setattr(pipeline, "model", Talk())
    segs = [d for e, d in events("What is a function?", book_id="calc-1") if e == "segment"]
    assert segs[0]["source_type"] == "model"
    assert segs[0]["text"] == "A function maps each input to exactly one output."


def test_out_of_scope_and_unknown_source():
    assert events("Who won the world cup?")[0][1]["mode"] == "out_of_scope"
    assert c.get("/api/sources/nope").status_code == 404


def test_book_filter_applies():
    evs = events("What is Lenz's law?", book_id="calc-1")
    seg = [d for e, d in evs if e == "segment"][0]
    assert seg["source_type"] == "model" and not seg["citations"]


def test_books_flashcards_feedback(tmp_path):
    assert {b["id"] for b in c.get("/api/books").json()} == {"calc-1", "phys-2"}
    cards = c.get("/api/flashcards").json()
    assert cards and all(card["citation"]["chunk_id"] for card in cards)
    assert c.post("/api/feedback", json={"message_id": "m1", "vote": "up"}).json() == {"recorded": True}


def test_practice_and_grade():
    assert c.get("/api/practice/capabilities").json()["types"] == ["mcq", "nat"]
    qs = c.post("/api/practice", json={"topic": "definite_integral", "count": 4}).json()["questions"]
    assert len(qs) == 4
    nat = next(q for q in qs if q["type"] == "nat")
    from app.practice import _store
    right = _store[nat["question_id"]]["answer"]
    assert c.post("/api/practice/grade", json={"question_id": nat["question_id"], "submitted_value": right}).json()["correct"] is True
    assert c.post("/api/practice/grade", json={"question_id": nat["question_id"], "submitted_value": right + 1}).json()["correct"] is False
    mcq = next(q for q in qs if q["type"] == "mcq")
    assert c.post("/api/practice/grade", json={"question_id": mcq["question_id"], "answer": _store[mcq["question_id"]]["answer"]}).json()["correct"]
    assert c.post("/api/practice/grade", json={"question_id": "zzz", "submitted_value": 1}).status_code == 404
    assert c.post("/api/practice", json={"bogus": 1}).status_code == 422
