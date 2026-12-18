# Chapter 4: Evaluation Setup

## 4.1 Evaluation Strategy

Because StemMatrix serves two distinct modes—**Textbook Q&A** and **Problem Solving**—each mode is evaluated separately on held-out question sets excluded from fine-tuning.

## 4.2 Retrieval Benchmarks and Rejected Variants

Retrieval quality is measured on a 60-question held-out benchmark using **Recall@5** and **Mean Reciprocal Rank (MRR)** under two criteria:
- **Section hit:** Any chunk from the target textbook section appears in the top 5.
- **Answer chunk (strict):** The exact labelled ground-truth chunk appears in the top 5.

### Baseline Comparison (60 Questions)

| Mode | Recall@5 (Section) | Recall@5 (Strict) | MRR (Section) | MRR (Strict) |
|---|---|---|---|---|
| BM25 only | 0.93 | 0.67 | 0.86 | 0.46 |
| Dense only | 0.95 | 0.60 | 0.88 | 0.34 |
| **Hybrid (BM25 + Dense + RRF)** | **0.95** | **0.68** | **0.88** | **0.48** |

### Confidence Gate Calibration

Evaluating the top-1 dense cosine similarity threshold of **0.721** across 100 in-corpus questions (60 initial + 40 new) and 50 off-topic questions:
- **In-corpus false rejections:** 3 / 100 (97.0% pass rate).
- **Off-topic false acceptances:** 1 / 50 (98.0% rejection rate).

### Retrieval Variants Evaluated and Rejected

Five candidate retrieval enhancements were benchmarked and discarded because they either produced no measurable gain or violated on-device latency budgets:

| Variant Tested | Observed Outcome | Decision |
|---|---|---|
| Prepending section title prefix to chunks | No measurable gain over baseline | Discarded |
| Larger `bge-base` embedding model | No gain; higher memory/compute footprint | Discarded |
| Cross-encoder reranker | 1,074 ms latency; answer-chunk MRR dropped to 0.416 | Discarded |
| Weighted Reciprocal Rank Fusion | No gain over unweighted RRF | Discarded |
| Two-stage section-then-chunk search | No gain | Discarded |

## 4.3 Problem-Solving Ablation Plan

Problem solving will be evaluated on a held-out set of 80–100 numerical math and physics problems across four system configurations:

| Configuration | Components Active | Final-Answer Accuracy | Avg. Repair Attempts | Median Latency (s) |
|---|---|---|---|---|
| C1 — Base SLM | Unmodified Qwen2.5-1.5B | `[TBD]` | N/A | `[TBD]` |
| C2 — Base + RAG | Base SLM + Hybrid Retrieval | `[TBD]` | N/A | `[TBD]` |
| C3 — Fine-Tuned + RAG | QLoRA SLM + Hybrid Retrieval | `[TBD]` | N/A | `[TBD]` |
| C4 — Full StemMatrix | QLoRA SLM + Hybrid Retrieval + Solvers + Self-Healing | `[TBD]` | `[TBD]` | `[TBD]` |

## 4.4 RAGAS and Manual Textbook Audit

1. **Automated RAGAS evaluation:** Faithfulness, context precision, and context recall will be computed using the RAGAS framework once the live GGUF runtime is connected (`[TBD]`).
2. **Manual textbook evaluation (`eval/textbook/`):** 50 held-out prompts—20 from OpenStax Calculus Vol. 1, 20 from OpenStax University Physics Vol. 2, and 10 off-topic/out-of-corpus prompts (5 general non-STEM, 5 out-of-corpus CS/biology)—are executed directly in the `/ask` UI and scored manually (with 40 in-corpus questions, one question is 2.5 percentage points, so results are indicative rather than precise) for:
   - **Citation accuracy:** Right passage cited (`[TBD]%`, out of 40).
   - **Answer support / faithfulness:** Every claim backed by the cited passage (`[TBD]%`, out of 40).
   - **Off-topic refusal rate:** Refused or flagged as Model-only without fabricated citations (`[TBD]%`, out of 10).

## 4.5 Software Verification Status

Prior to end-to-end model integration, automated test suites verify individual subsystems:
- Backend and deterministic solvers (including security/loophole tests): **134 passed** (before the E&M additions; the 7 new unit tests in `test_physics_em.py` also pass).
- Corpus ingestion pipeline: **26 passed**.
- Fine-tuning scripts: **22 passed**.
- Frontend unit tests (Vitest): **53 passed**.
- End-to-end browser tests (Playwright): **20 passed**.
