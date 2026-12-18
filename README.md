# StemMatrix: On-Device Neuro-Symbolic SLM

> An offline, zero-cloud-cost learning platform for STEM students. Ask a concept question and get a textbook-grounded answer with the book cited. Ask a numerical problem and get an exact, solver-verified answer. Every part of every answer is labelled with where it came from: **Textbook**, **Solver** or **Model**.

![Status](https://img.shields.io/badge/status-in%20development-orange)
![Frontend](https://img.shields.io/badge/frontend-Next.js-black)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688)
![Model](https://img.shields.io/badge/model-SLM%20%2B%20QLoRA-blue)
![License](https://img.shields.io/badge/license-MIT-green)

B.Tech Major Project, Department of Computer Science & Engineering, Islamic University of Science and Technology (IUST), Awantipora, Jammu & Kashmir, India. 2026.

---

## Table of Contents

- [Why StemMatrix](#why-stemmatrix)
- [Key Features](#key-features)
- [Two Modes, One Pipeline](#two-modes-one-pipeline)
- [Source Labels and Citations](#source-labels-and-citations)
- [Question and Answer Types](#question-and-answer-types)
- [How the Self-Healing Loop Works](#how-the-self-healing-loop-works)
- [Textbook Corpus](#textbook-corpus)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Run the demo](#run-the-demo)
- [API Overview](#api-overview)
- [Evaluation Plan](#evaluation-plan)
- [Roadmap](#roadmap)
- [Team](#team)
- [References](#references)
- [License](#license)

---

## Why StemMatrix

STEM learning needs two different things: **trustworthy explanations** of concepts and formulas, and **exact answers** to numerical problems. Cloud-hosted LLM study tools struggle with both:

- **Cost and connectivity.** They need per-token API payments and a constant internet connection.
- **Privacy.** Student data leaves the device.
- **Unreliable facts.** Models can state formulas and definitions confidently with no source, and students cannot tell what to trust.
- **Unreliable arithmetic.** Autoregressive models predict likely tokens rather than computing, so they make silent errors in numerical work. Asking a model to check itself without external feedback rarely helps.

StemMatrix addresses these by running everything on the device and being explicit about provenance:

1. A **fine-tuned small language model (SLM)** explains and reasons step by step.
2. **Hybrid retrieval** over standard offline textbooks grounds explanations and formula lookups, with the book, chapter and page cited.
3. A **neuro-symbolic layer** of deterministic solvers computes exact numerical answers and verifies the model's output.
4. A **self-healing loop** feeds solver errors back to the model so it can repair its own reasoning.
5. A **source label** on every part of the answer shows whether it came from a textbook, a solver or the model alone.

## Key Features

- **Fully offline.** The model, retrieval index and solvers all run locally.
- **Textbook Q&A with citations.** Ask "What is Lenz's law?" or "How do I integrate sin x?" and get the answer from a standard textbook, with the book, chapter, section and page.
- **Clear source labels.** Each part of an answer is marked as Textbook (RAG), Solver (verified) or Model (LLM, no source). If nothing relevant is found in the books, the app says so rather than guessing silently.
- **Exact answers.** Numerical results come from verified solvers (SymPy, NumPy, SciPy, Pint), not from token prediction.
- **Self-healing reasoning.** When the model's answer disagrees with the solver, the error is sent back and the model retries.
- **Hybrid retrieval.** BM25 and dense embeddings (`bge-small-en-v1.5`), merged with reciprocal rank fusion.
- **Interactive learning.** Follow-up questions, click-through citations that open the source passage, practice questions with several formats, and flashcards for formulas.
- **Transparent UI.** A verification panel shows every solver attempt (model answer, solver answer, mismatch, repair), with math rendered in LaTeX.

## Two Modes, One Pipeline

A router classifies each question and sends it down the right path. Both paths share the same retrieval layer and the same model.

| Mode | Example | What happens |
|---|---|---|
| **Textbook Q&A** | "What are electric fields?", "State Lenz's law", "Formula for integration by parts" | Hybrid retrieval pulls passages from the textbooks; the SLM writes a brief answer grounded in them, with citations |
| **Problem solving** | "Integrate x^2 from 0 to 3", "Find the eigenvalues of this matrix" | The SLM reasons step by step and emits structured parameters; a solver computes the exact answer and verifies the model; mismatches trigger the repair loop |
| **Out of scope** | Anything outside the supported subjects | Polite refusal |

```mermaid
flowchart TD
    Q["Student question"] --> R{"Router"}
    R -->|"Out of scope"| X["Polite refusal"]
    R -->|"Textbook QA"| RET["Hybrid retrieval: BM25 + dense + RRF"]
    R -->|"Problem solving"| CTX["Retrieve formulas for context (optional)"]
    RET --> CONF{"Relevant passages found?"}
    CONF -->|"No"| NOSRC["Answer from model only, labelled Model"]
    CONF -->|"Yes"| GEN["SLM writes grounded answer with citation markers"]
    GEN --> CHECK["Backend validates citations against retrieved passages"]
    CHECK --> OUT["Answer with source labels and book references"]
    CTX --> SLM["SLM reasoning + structured JSON"]
    SLM --> SOL["Deterministic solver"]
    SOL --> V{"Answers match?"}
    V -->|"Yes"| A["Verified answer + steps + sources"]
    V -->|"No, attempts left"| FB["Error feedback to SLM"]
    FB --> SLM
    V -->|"No, attempts exhausted"| FALL["Return solver answer with a note"]
```

## Source Labels and Citations

Every answer is returned as a list of segments, and each segment carries its origin. The frontend renders each origin with a distinct badge.

| Label | Meaning | Shown with |
|---|---|---|
| **Textbook (RAG)** | The statement is supported by a retrieved textbook passage | Book title, chapter, section, page; click to open the passage |
| **Solver (verified)** | The number or result was computed by a deterministic solver | Solver name and the computation trace |
| **Model (LLM)** | Generated by the language model with no supporting source | A visible "not from a source" notice |

**Labels are assigned by the backend, not by the model.** The SLM is prompted to attach citation markers like `[1]` to claims. The backend then checks that each marker points to a passage that was actually retrieved, and labels any sentence without a valid citation as Model. This prevents the model from claiming a source it did not use.

A segment looks roughly like this (final schema may differ):

```json
{
  "text": "The induced emf opposes the change in magnetic flux that produces it.",
  "source_type": "textbook",
  "citations": [
    {
      "book": "University Physics Volume 2",
      "chapter": "Electromagnetic Induction",
      "section": "Lenz's Law",
      "page": 0,
      "chunk_id": "up2-ch13-s04-c02"
    }
  ]
}
```

*(Page and chapter values above are placeholders; real values come from the ingested corpus metadata.)*

**Low-confidence retrieval.** If the best retrieval score is below a threshold, the app says that nothing relevant was found in the textbooks and clearly labels the answer as coming from the model alone.

## Question and Answer Types

The app is interactive and supports multiple question and answer formats.

| Type | Description | Verified by |
|---|---|---|
| **Concept explanation** | Brief explanations ("What is a magnetic field?") | Textbook citations |
| **Formula lookup** | Standard formulas and rules, shown as formula cards ("integral of sin x") | Textbook citations |
| **Worked numerical problem** | Step-by-step solution with an exact final answer | Solver + self-healing loop |
| **Multiple choice (MCQ)** | One correct option; explanation with source | Solver where numeric, textbook otherwise |
| **Multiple select (MSQ)** | One or more correct options | Textbook / solver |
| **Numeric answer (NAT)** | Type in a number and get graded against the solver's exact value | Solver |
| **Short answer / derivation** | Free-text answers with step-by-step reasoning | Textbook citations |
| **Practice mode** | Generate practice questions from a chosen chapter and check your answers | Solver + textbook |
| **Flashcards** | Formulas and definitions pulled from the textbooks | Textbook citations |

**Interactive features**
- Follow-up questions in the same chat ("explain that more simply", "show an example").
- Click a citation to open the source passage in a side panel.
- Filter by subject or by book.
- Thumbs up/down feedback on answers, logged for later fine-tuning and evaluation.
- Chat history.

## How the Self-Healing Loop Works

For numerical problems, the SLM emits structured parameters (for example `{"type": "definite_integral", "expr": "x**2", "lower": 0, "upper": 3}`) alongside its reasoning, rather than relying on parsing free text. The solver computes the exact result from that JSON and compares it with the model's final answer. On a mismatch, the solver's output is sent back to the model as feedback and the model tries again, up to a fixed number of attempts. If it still fails, the solver's answer is returned with a note.

**Self-generated training data.** The same solvers produce training data: random problems with exact answers and step traces, used to fine-tune the SLM with QLoRA.

## Textbook Corpus

The initial corpus uses openly licensed textbooks so they can be redistributed and indexed freely:

| Subject | Books |
|---|---|
| Engineering mathematics | OpenStax Calculus (Volumes 1-3), and other openly licensed texts for linear algebra and probability |
| Physics | OpenStax University Physics (Volumes 1-3) |

**Ingestion**
- Where available, prefer the source HTML or other structured formats over PDF extraction, since they preserve equations far better.
- Chunk by section headings, and keep formula blocks together with their surrounding text.
- Store metadata with every chunk: book, chapter, section, page, chunk ID.
- Index each chunk twice: a BM25 keyword index and a dense embedding index (`bge-small-en-v1.5`), then merge the rankings with reciprocal rank fusion.

> Do not index commercial textbooks you do not have the right to redistribute. The architecture works with any text, but the repository should only ship openly licensed material.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js (TypeScript), Tailwind CSS, shadcn/ui, KaTeX |
| Backend | Python, FastAPI, Pydantic, SQLite |
| Model | Small open model (Qwen2.5 0.5B-1.5B class), QLoRA fine-tuning (`peft`, `bitsandbytes`), GGUF 4-bit quantization |
| Inference | llama.cpp / Ollama |
| Retrieval | BM25, `bge-small-en-v1.5`, FAISS, reciprocal rank fusion |
| Solvers | SymPy, NumPy, SciPy, Pint |
| Evaluation | RAGAS plus a custom held-out test set |

> The initial subject focus is engineering mathematics and physics (calculus, linear algebra, probability and statistics, mechanics, electricity and magnetism). The architecture is subject-agnostic: a new subject needs a corpus and a set of solvers.

## Repository Structure

> Planned layout. Update as the project evolves.

```
STEM-Matrix/
├── frontend/              # Next.js app (chat UI, source labels, verification panel, practice mode)
├── stemmatrix-unix/
│   ├── backend/           # solver backend (default: health, chat, books, sources, practice, grade)
│   │   ├── app/
│   │   │   ├── api/       # FastAPI routes, streaming endpoints
│   │   │   ├── orchestrator/  # router, pipeline, self-healing loop
│   │   │   ├── retrieval/ # BM25 + dense + RRF, citation validation
│   │   │   ├── solvers/   # deterministic solver modules
│   │   │   ├── practice/  # question generation, grading, flashcards
│   │   │   ├── schemas/   # Pydantic models, answer segments, SLM-to-solver JSON schema
│   │   │   └── inputs/    # notation, units, constraints, preflight
│   │   └── tests/
│   └── reference-backend/ # full reference backend (every route in API_CONTRACT.md)
│       ├── app/           # retrieval, pipeline, chat, practice, model client
│       └── tests/
├── finetune/              # data generation, QLoRA training, GGUF export
├── corpus/                # openly licensed books, metadata, ingestion scripts
├── eval/                  # test sets, baselines, evaluation scripts
└── docs/                  # synopsis, report, architecture notes
```

## Getting Started

To run the current build, see [Run the demo](#run-the-demo).

> Commands below describe the intended workflow. Adjust paths and names to match the final code.

### Prerequisites

- Python 3.10+
- Node.js 20+
- [Ollama](https://ollama.com) or llama.cpp for local inference
- A GPU is only needed for fine-tuning (free Colab/Kaggle tiers are enough); inference runs on CPU

### 1. Clone

```bash
git clone https://github.com/ShakeebNaqash/STEM-Matrix.git
cd STEM-Matrix
```

### 2. Backend

The default solver backend serves health, chat, books, sources, practice, and grade. Build its retrieval index (see step 4) before using chat:

```bash
cd stemmatrix-unix/backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.api.main:app --reload --port 8000
```

The reference backend serves every route in `frontend/API_CONTRACT.md`. It lives in `stemmatrix-unix/reference-backend/` inside the repo:

```bash
node scripts/start.mjs --backend reference --setup
node scripts/start.mjs --full
```

`--setup` creates that backend's `.venv` and installs its requirements. `--full` starts it with `corpus/processed/chunks.jsonl` and makes every frontend route live.

### 3. Model (optional)

Both backends run without a language model. With no model, textbook questions return extracted passages and numerical questions are answered by the solvers.

`--with-ollama` requires every item below. If one is missing, `scripts/start.mjs` exits.

- `--full` or `--backend reference` (the reference backend lives in `stemmatrix-unix/reference-backend/`).
- The `ollama` command on PATH. Install it from [Ollama](https://ollama.com).
- A `.gguf` file in `stemmatrix-unix/backend/model/` or `stemmatrix-unix/backend/models/`. The weights are not in this repo.
- The repo-root `Modelfile`.

```bash
node scripts/start.mjs --full --with-ollama
```

The script starts `ollama serve` when port 11434 is free. It copies the repo-root `Modelfile` to a temp file, rewrites `FROM` to the GGUF path, and keeps the ChatML template, the `<|im_end|>` stop, and the sampling parameters. It registers that file as `stemmatrix` when the name is missing, then sets `STEMMATRIX_MODEL=ollama`. Set `OLLAMA_MODEL` to use a different name. With the reference backend and the model connected:

- textbook questions are answered from the retrieved passages and cited;
- numerical problems go through the model and the solver, with mismatches fed back to the model for up to three attempts before the solver's result is shown;
- `/api/health` reports `"model": "ollama"`.

### 4. Build the textbook index

Ingestion reads OpenStax CNXML, not PDFs. From the repository root:

```bash
python -m corpus.ingest --book all --out corpus/processed/chunks.jsonl
```

From `stemmatrix-unix/backend`, download the embedding model once, then build the index. Later searches stay offline. The solver backend reads this index; the reference backend reads `STEMMATRIX_CHUNKS` directly.

```bash
python -m app.retrieval.setup
python -m app.retrieval.build_index
python -m app.retrieval.search "What is a vertical asymptote?" --mode hybrid --k 5
```

### 5. Frontend

```bash
cd frontend
npm install
npm run dev                      # http://localhost:3000
```

### 6. Fine-tune the model (GPU)

The training set is generated from the deterministic solvers and the ingested
textbook chunks:

```bash
pip install -r finetune/requirements-train.txt
python finetune/generate_solver_data.py --per-op 150
python finetune/generate_textbook_data.py --limit 4000
python finetune/prepare_data.py
python finetune/train_qlora.py --config finetune/config.kaggle.yaml
```

Solver rows carry exact answers from the real solver registry; textbook rows are
short grounded answers with a `[1]` citation and are split by chunk so validation
passages never appear in training. Training uses ChatML, completion-only loss and
FP16. See `finetune/README.md` for details and `finetune/export_gguf.sh` for
merging and quantization.

### Run tests

From the repository root:

```bash
(cd stemmatrix-unix/backend && .venv/bin/python -m pytest -q)
(cd stemmatrix-unix/reference-backend && .venv/bin/python -m pytest -q)
(cd frontend && npm run test:all)
```

## Run the demo

From the repository root, with Node.js 20 or newer:

```bash
node scripts/start.mjs --setup
node scripts/start.mjs
```

`--setup` is the only step that uses the network. It creates the selected backend virtualenv, installs its `requirements.txt`, runs `npm ci` in `frontend/`, and builds the frontend. Later starts stay offline.

There are two backends:

| Backend | Folder | Routes | Use it for |
|---|---|---|---|
| Solver backend (default) | `stemmatrix-unix/backend` | `health`, `chat`, `books`, `sources`, `practice`, `grade` | Solvers, live chat, the indexed book list, and cited passages. Flashcards and feedback stay scripted |
| Reference backend | `stemmatrix-unix/reference-backend/` | every route in `frontend/API_CONTRACT.md` | Real retrieval, chat, books, sources, flashcards, feedback |

The default command starts the solver backend on port 8000 and `next start` on port 3000. It waits until `/api/health` answers, then prints the URL, the live routes, and the model mode. Ctrl+C stops both processes. If one of them exits, the script stops the other.

```bash
node scripts/start.mjs --help
node scripts/start.mjs --mock-ui                 # frontend only, scripted answers
node scripts/start.mjs --test-model              # STEMMATRIX_MODEL=mock, pill says Test model
node scripts/start.mjs --backend reference       # all API routes, real corpus
node scripts/start.mjs --full                    # same as --backend reference
node scripts/start.mjs --full --with-ollama  # requires the reference backend, ollama on PATH, a GGUF, and the repo-root Modelfile
node scripts/start.mjs --open                    # open the browser when the app answers
node scripts/start.mjs --rebuild                 # build the frontend, then start
```

`--backend reference` uses `corpus/processed/chunks.jsonl` by default. Override it with `--chunks PATH`. With no `scripts/demo.env`, the reference backend makes every route live (`BACKEND_LIVE_ROUTES=*`), while the solver backend uses `health,chat,books,sources,practice,grade`. `--mock-ui` leaves every route on the scripted preview.

Ports default to 8000 and 3000. Change them with `--backend-port` and `--frontend-port`. Copy `scripts/demo.env.example` to `scripts/demo.env` to override `BACKEND_LIVE_ROUTES`.

## API Overview

The FastAPI backend publishes an OpenAPI spec at `http://localhost:8000/docs`. TypeScript types for the frontend are generated from it. Chat history is stored locally in the browser.

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/chat` | POST (SSE) | Submit a question; streams answer segments (with source labels), solver attempts and the final answer |
| `/api/sources/{chunk_id}` | GET | Fetch a cited textbook passage with its book, chapter, section and page |
| `/api/books` | GET | List indexed books and subjects |
| `/api/practice` | POST | Generate practice questions (MCQ, MSQ, NAT, short answer) from a chapter |
| `/api/practice/capabilities` | GET | Which practice question types and filters the server can handle |
| `/api/practice/grade` | POST | Grade a submitted answer |
| `/api/feedback` | POST | Record thumbs up/down on an answer |
| `/api/health` | GET | Backend and model server status |

The default solver backend in this repo implements `/api/health`, `/api/chat`, `/api/books`, `/api/sources/{chunk_id}`, `/api/retrieve`, `/api/practice`, and `/api/practice/grade`. Flashcards and feedback stay on the scripted preview unless `BACKEND_LIVE_ROUTES` lists them. The reference backend implements every route, including flashcards and feedback.

## Evaluation Plan

We evaluate the two modes separately on held-out question sets that were not used in training.

**Problem solving (about 80-100 questions)** across four configurations:

1. Base SLM (no fine-tuning, no retrieval)
2. Base SLM + retrieval
3. Fine-tuned SLM + retrieval
4. Full StemMatrix (fine-tuned SLM + retrieval + solvers + self-healing loop)

Metrics: final-answer accuracy, number of repair attempts needed, latency.

**Textbook Q&A.** 60 hand-written questions, 30 calculus and 30 physics, plus 15 negatives that stay out of recall. A section hit is any chunk from the question's section or from an acceptable section. An answer-chunk hit is any chunk that states the formula or definition. 42 questions have more than one such chunk. Intervals are 1,000 bootstrap resamples, seed 23. Median latency is on CPU and includes the confidence check.

The index uses `bge-small-en-v1.5`, unweighted reciprocal rank fusion, and no reranker. A title prefix, bge-base, a cross-encoder over the top 20, and dense weights of 1.5 and 2 did not raise both section hit and answer-chunk hit under about 150 ms. A two-stage search, top 3 sections then BM25 or document order inside those sections, did not raise answer-chunk R@5 above the one-stage hybrid, and the document-order variant lowered section R@5. The default remains one-stage hybrid.

Section hit:

| mode | R@1 | R@5 | R@10 | MRR | ms |
| --- | --- | --- | --- | --- | --- |
| bm25 | 0.800 (0.700 to 0.883) | 0.933 (0.867 to 0.983) | 0.933 (0.867 to 0.983) | 0.861 (0.786 to 0.925) | 49 |
| dense | 0.817 (0.717 to 0.900) | 0.950 (0.900 to 1.000) | 0.967 (0.917 to 1.000) | 0.879 (0.807 to 0.942) | 6 |
| hybrid | 0.817 (0.717 to 0.900) | 0.950 (0.883 to 1.000) | 0.967 (0.917 to 1.000) | 0.877 (0.808 to 0.938) | 48 |

Dense and hybrid have the same section R@1 and the same section R@5. Dense section MRR is 0.879 and hybrid section MRR is 0.877. The intervals overlap.

Answer-chunk hit, counting every labeled chunk:

| mode | R@1 | R@5 | R@10 | MRR | ms |
| --- | --- | --- | --- | --- | --- |
| bm25 | 0.333 (0.217 to 0.450) | 0.733 (0.617 to 0.850) | 0.850 (0.750 to 0.933) | 0.493 (0.396 to 0.593) | 49 |
| dense | 0.433 (0.317 to 0.567) | 0.717 (0.600 to 0.833) | 0.850 (0.766 to 0.933) | 0.563 (0.463 to 0.671) | 6 |
| hybrid | 0.383 (0.267 to 0.517) | 0.750 (0.650 to 0.850) | 0.917 (0.850 to 0.983) | 0.547 (0.452 to 0.644) | 48 |

With only the primary chunk counted, hybrid answer-chunk R@5 is 0.683 (0.567 to 0.800) and MRR is 0.480 (0.389 to 0.579). Dense primary-only MRR is 0.339 (0.262 to 0.429). On the multi-label set, dense answer R@1 and answer MRR are higher than hybrid, and hybrid answer R@5 is higher than dense. Those intervals overlap.

`low_confidence` is the top-1 dense cosine below 0.721. On a fresh split of 100 positives and 50 negatives the report half rejected 2 of 50 positives and accepted 1 of 25 negatives. The positive and negative scores overlap on that half.

Citation accuracy, RAGAS, and source-label checks are still open.

## Roadmap

- [ ] Repository, API contract, answer-segment schema and SLM-to-solver JSON schema
- [ ] Frontend with mock backend (chat, KaTeX, source labels, verification panel)
- [ ] Textbook ingestion with metadata (book, chapter, section, page)
- [ ] Hybrid retrieval and textbook Q&A mode with citation validation
- [ ] Deterministic solvers with unit tests
- [ ] Synthetic data generation and first QLoRA fine-tune
- [ ] End-to-end integration with the router
- [ ] Self-healing loop, streamed to the UI
- [ ] Practice mode (MCQ, MSQ, NAT, short answer) and flashcards
- [ ] Second fine-tuning round driven by failure logs and feedback
- [ ] Evaluation against baselines
- [ ] Demo and final report

## Team

**Students**

- Salik Yousuf Shigan (CSE-23-14)
- Muizza Muayqeeb Akram (CSE-23-22)
- Shakeeb Arsalan Naqash (CSE-23-29)

**Supervisor:** Dr. Sahil Sholla, Assistant Professor, Department of CSE, IUST

**Work areas**

| Area | Owner |
|---|---|
| Model, data, retrieval and evaluation | Shakeeb |
| Solvers, router, self-healing loop and practice mode | Salik |
| Frontend and API layer | Muizza |

## References

1. Dettmers et al., *QLoRA: Efficient Finetuning of Quantized LLMs*, NeurIPS 2023.
2. Wei et al., *Chain-of-Thought Prompting Elicits Reasoning in Large Language Models*, NeurIPS 2022.
3. Gao et al., *PAL: Program-aided Language Models*, ICML 2023.
4. Schick et al., *Toolformer: Language Models Can Teach Themselves to Use Tools*, NeurIPS 2023.
5. Gou et al., *CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing*, ICLR 2024.
6. Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet*, ICLR 2024.
7. Gao et al., *Retrieval-Augmented Generation for Large Language Models: A Survey*, arXiv:2312.10997, 2023.
8. Asai et al., *Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection*, ICLR 2024.
9. Es et al., *RAGAS: Automated Evaluation of Retrieval Augmented Generation*, EACL 2024 (System Demonstrations).

## License

The code is MIT. The textbook corpus in `corpus/` is from OpenStax and is CC BY-NC-SA 4.0. See `corpus/NOTICE`.


