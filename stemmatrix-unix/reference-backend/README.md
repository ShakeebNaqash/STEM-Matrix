# StemMatrix reference backend

Implements every route in `frontend/API_CONTRACT.md`: health, chat (SSE), books, sources, flashcards, practice (+capabilities, grade), feedback.

This is the full backend used by `node scripts/start.mjs --full`. The default solver backend lives in the sibling `stemmatrix-unix/backend/` folder.

## Run

From this folder (`stemmatrix-unix/reference-backend/`):

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn app.api.main:app --port 8000
```

Or from the repository root:

```bash
node scripts/start.mjs --full
# with the frontend: BACKEND_URL=http://127.0.0.1:8000 BACKEND_LIVE_ROUTES='*' (frontend/.env)
```

## Model modes (env STEMMATRIX_MODEL)
- `none` (default): solver answers directly, textbook answers are extractive passages. Fully offline.
- `mock`: scripted stand-in; add `STEMMATRIX_MOCK_ERRORS=1` to see the self-healing loop (wrong first draft, repaired).
- `ollama`: calls `OLLAMA_URL` (default http://127.0.0.1:11434), model `OLLAMA_MODEL` (default `stemmatrix`).

## Corpus
Default is a small seed corpus of ORIGINAL summaries (placeholder page numbers). For real books, run from the repository root:

```bash
python corpus/ingest.py          # writes corpus/processed/chunks.jsonl
STEMMATRIX_CHUNKS=corpus/processed/chunks.jsonl \
  stemmatrix-unix/reference-backend/.venv/bin/python -m uvicorn app.api.main:app
```

## Layout
app/solvers.py (SymPy solvers) · parser.py (question -> solver spec) · retrieval.py (BM25 + TF-IDF + RRF) ·
pipeline.py (router, textbook QA, repair loop) · model.py · practice.py · api/main.py
