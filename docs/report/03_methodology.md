# Chapter 3: System Architecture and Methodology

## 3.1 System Overview

StemMatrix is organized into three decoupled pipelines: **(1) Offline Corpus Ingestion**, **(2) Offline QLoRA Fine-Tuning**, and **(3) Runtime Question Answering**. The frontend is a Next.js (TypeScript) application with KaTeX rendering and Server-Sent Events (SSE) streaming; the backend is a Python FastAPI service exposing typed Pydantic contracts.

## 3.2 Offline Knowledge Base Pipeline

1. **Source acquisition:** Openly licensed OpenStax textbooks (Calculus Volume 1 and University Physics Volume 2; the other volumes are not ingested) are ingested from structured HTML rather than PDF extraction so that mathematical notation and LaTeX blocks remain intact.
2. **Section-aware chunking:** Documents are chunked along section boundaries, keeping formula blocks attached to their surrounding explanatory text. Every chunk stores structured metadata: `book_id`, `chapter`, `section`, `page`, and `chunk_id`.
3. **Dual indexing:** Each chunk is indexed twice:
   - **Sparse index (`rank_bm25`):** Captures exact symbol names, theorem titles, and technical terminology.
   - **Dense index (`FAISS` + sentence embeddings):** Captures semantic paraphrase and conceptual similarity.

## 3.3 Offline Model Fine-Tuning Pipeline

- **Base model:** `Qwen/Qwen2.5-1.5B-Instruct`.
- **Dataset:** 3,000 grounded instruction rows generated from textbook chunks and solver traces, split 90/10 (`train.jsonl`: 2,700 rows; `valid.jsonl`: 300 rows; seed 42). **[Check before submission: the progress deck reports 5,632 rows (5,318 solver, 291 textbook Q&A, 23 refusals). Use one figure everywhere and describe the dataset the trained model actually used.]**
- **QLoRA configuration:** 4-bit NF4 quantization with double quantization (`bitsandbytes`), FP16 compute dtype (compatible with free Colab T4 GPUs), LoRA rank $r = 16$, scaling $\alpha = 32$, dropout $0.05$, sequence length $512$, learning rate $2 \times 10^{-4}$, 3 epochs, effective batch size 8 (per-device batch size 1 with 8 gradient accumulation steps).
- **On-device export:** After training, LoRA adapters are merged into the base weights, converted to F16 GGUF via `llama.cpp`, and quantized to `q4_k_m` for CPU inference through Ollama or `llama.cpp`.

## 3.4 Runtime Pipeline and Routing

Every student query enters `QuestionRouter`, which classifies the request into one of three modes:

1. **`out_of_scope`:** Non-STEM queries receive a polite refusal without invoking retrieval or solvers.
2. **`textbook_qa`:** Conceptual explanations and formula lookups enter the hybrid retrieval pipeline.
3. **`problem_solving`:** Numerical and symbolic problems enter the neuro-symbolic solver and self-healing loop.

### 3.4.1 Hybrid Retrieval, Confidence Gate, and Citation Verification

- **Reciprocal Rank Fusion (RRF):** BM25 and dense FAISS rankings are merged using $\text{RRF}(d) = \sum_i \frac{1}{k + \text{rank}_i(d)}$.
- **Confidence gate:** The top-1 dense cosine similarity score is compared against an empirically calibrated threshold of **0.721**. Queries scoring below 0.721 bypass textbook grounding and are explicitly labelled as **Model (LLM)** rather than risking fabricated citations.
- **Backend-owned provenance:** Although the SLM attaches inline markers such as `[1]`, the backend independently validates every citation against the retrieved chunk IDs. Any sentence without a valid retrieved chunk is downgraded to `source_type: "model"`.

### 3.4.2 Deterministic Neuro-Symbolic Layer (81 Operations)

All numerical computation is routed through `SolverDispatcher` and `SolverRegistry`, which currently expose **81 deterministic operations**:
- **Core Mathematics (51):** Arithmetic/foundations, symbolic algebra (SymPy), calculus (differentiation, definite/indefinite integration, limits, Taylor series), linear algebra (NumPy/SymPy), numerical methods (bisection, Newton, Simpson/trapezoid, regression), and probability/statistics (SciPy).
- **Domain STEM (30):** Physics (15 operations), chemistry (7 operations including formula molar mass and equation balancing), engineering (7 operations), and dimension-checked unit conversion (`unit_convert`).

Every registered solver is wrapped in `PreflightSolver`, a multi-stage validation layer that executes before any math runs:
1. Notation normalization (`x^2` / `x²` $\rightarrow$ `x**2`, unicode operators, scientific notation).
2. AST allow-list parsing (Python `eval()` is never used; node count, expression length, and exponent bounds are capped to prevent DoS or code injection).
3. Parameter and physical-constraint validation (separating missing inputs from invalid ones, rejecting `NaN`/`Inf`/booleans).
4. Quantity parsing and automatic SI unit conversion.
5. Dimensional consistency checking across equations and expected outputs.
6. Structured failure reporting (`status="failed"` with machine-readable `issues`) without invoking the solver.

### 3.4.3 Bounded Self-Healing Loop

In `SelfHealingSolver`, the SLM produces reasoning steps alongside a structured `SolverRequest` JSON payload and a proposed numeric answer. The solver computes the exact result and runs its internal verification check. Proposed answers are parsed (including equivalent expressions and compatible units) and compared via `math.isclose(..., rel_tol=1e-8, abs_tol=1e-12)`:

- **Match:** Returned with `status="verified"` and labelled **Solver (verified)**.
- **Mismatch:** Structured feedback containing the deterministic discrepancy is sent back to the SLM for up to `max_attempts = 2` repair iterations.
- **Retry exhaustion:** If the model still disagrees after the attempt budget is exhausted, the backend returns `status="solver_result_unmatched"` along with the verified solver value and a full attempt trace for the UI verification panel.
