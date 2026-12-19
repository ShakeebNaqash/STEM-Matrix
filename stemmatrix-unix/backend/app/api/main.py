from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from app.retrieval.index import get_chunk, list_books, load_index, search
from app.schemas.models import (
    BookSummary, BooksResponse, ChatRequest, PracticeGenerateRequest, PracticeGradeRequest,
    PracticeGradeResponse, PracticeSet, RetrieveRequest, RetrieveResponse, RetrievalHit,
    RouteRequest, RouteResponse, SolveRequest, SolveResponse,
    SolverRequest, SolverResponse, SourcePassage,
)
from app.orchestrator.chat import ChatPipeline, encode_sse
from app.orchestrator.estimate import OllamaEstimateModel
from app.orchestrator.router import QuestionRouter
from app.orchestrator.self_healing import SelfHealingSolver
from app.orchestrator.model_client import build_model_client
from app.orchestrator.model_client import model_is_configured
from app.practice.service import PracticeService
from app.solvers.dispatcher import SolverDispatcher
from app.solvers.domain_stem import interpret_question
from app.solvers.request_fallback import OllamaRequestModel

app = FastAPI(title="StemMatrix Person B API", version="0.4.0")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """422 with JSON-safe details (the default handler echoes the raw input, which crashes on NaN/Infinity)."""
    errors = [{"loc": list(e.get("loc", ())), "msg": str(e.get("msg", "")), "type": str(e.get("type", ""))} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


router = QuestionRouter()
dispatcher = SolverDispatcher()

# Default is no model. mock is the scripted demo client. ollama is the local
# GGUF. If that server does not answer, the client is NoModelConfigured.
model_mode, model_client, model_note = build_model_client()

healing_solver = SelfHealingSolver(dispatcher=dispatcher, model_client=model_client, max_attempts=2)
chat_pipeline = ChatPipeline(
    router=router,
    search=search,
    model=model_client,
    healer=healing_solver,
    request_model=OllamaRequestModel.from_env(),
    estimate_model=OllamaEstimateModel.from_env().resolved(),
)
practice_service = PracticeService(dispatcher)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model_configured": model_is_configured(model_client),
        "model_mode": model_mode,
        "model_note": model_note,
        "solvers": dispatcher.registry.names(),
    }


@app.post("/api/route", response_model=RouteResponse)
def route_question(request: RouteRequest):
    return router.route(request.question)


@app.post("/api/solvers/dispatch", response_model=SolverResponse)
def dispatch_solver(request: SolverRequest):
    return dispatcher.dispatch(request)


@app.post("/api/interpret")
def interpret_natural_language(request: RouteRequest):
    """Map supported natural-language STEM prompts to a deterministic solver request.

    Returns a clarification response when the question is ambiguous or unsupported.
    """
    import uuid
    parsed = interpret_question(request.question)
    if parsed.get("status") == "needs_clarification":
        return parsed
    payload = {"request_id": "nl-" + uuid.uuid4().hex[:12], **parsed}
    payload.pop("confidence", None)
    try:
        solver_request = SolverRequest(**payload)
    except Exception as exc:
        return {"status": "needs_clarification", "message": f"Could not form a valid solver request: {exc}", "interpretation": parsed}
    response = dispatcher.dispatch(solver_request)
    return {"interpretation": parsed, "solver_response": response.model_dump()}


@app.post("/api/solve", response_model=SolveResponse)
def solve(request: SolveRequest):
    return healing_solver.solve(request.solver_request, initial_model_answer=request.model_answer, question=request.question)


@app.post("/api/practice", response_model=PracticeSet)
def generate_practice(request: PracticeGenerateRequest):
    return practice_service.generate(request)


@app.post("/api/practice/grade", response_model=PracticeGradeResponse)
def grade_practice(request: PracticeGradeRequest):
    try:
        return practice_service.grade(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/books", response_model=BooksResponse)
def books():
    try:
        return BooksResponse(books=[BookSummary(**row) for row in list_books()])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/sources/{chunk_id}", response_model=SourcePassage)
def source(chunk_id: str):
    try:
        row = get_chunk(chunk_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if row is None:
        raise HTTPException(status_code=404, detail=f"No indexed chunk {chunk_id}")
    return SourcePassage(**row)


@app.post("/api/retrieve", response_model=RetrieveResponse)
def retrieve(request: RetrieveRequest):
    try:
        hits = search(
            request.query,
            mode=request.mode,
            k=request.k,
            book_id=request.book_id,
            subject=request.subject,
            retriever_k=request.retriever_k,
            min_score=request.min_score,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    stored = load_index()
    configured = stored.config.get("low_confidence", {})
    gate = str(configured.get("gate") or "dense_cosine") if isinstance(configured, dict) else "dense_cosine"
    configured_threshold = configured.get(gate) if isinstance(configured, dict) else None
    threshold = request.min_score if request.min_score is not None else configured_threshold
    return RetrieveResponse(
        query=request.query,
        mode=request.mode,
        k=request.k,
        low_confidence_threshold=None if threshold is None else float(threshold),
        hits=[RetrievalHit.model_validate(hit) for hit in hits],
    )


@app.post("/api/chat")
def chat(body: ChatRequest):
    book_id = body.book_id.strip() if body.book_id else None
    if book_id == "":
        book_id = None
    if book_id is not None:
        try:
            known = {str(row["book_id"]) for row in list_books()}
        except FileNotFoundError as exc:
            return _chat_error(str(exc))
        if book_id not in known:
            return _chat_error(f"Unknown book id: {book_id}.")

    def generate():
        for event, payload in chat_pipeline.events(
            body.question,
            book_id=book_id,
            subject=body.subject,
        ):
            yield encode_sse(event, payload)

    return StreamingResponse(generate(), media_type="text/event-stream")


def _chat_error(message: str) -> StreamingResponse:
    return StreamingResponse(iter([encode_sse("error", {"message": message})]), media_type="text/event-stream")
