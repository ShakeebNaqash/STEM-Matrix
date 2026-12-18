# Chapter 1: Introduction

## 1.1 Background and Rationale

Undergraduate STEM coursework requires two distinct forms of academic support: accurate conceptual explanations grounded in standard textbooks, and exact multi-step numerical problem solving. In analytical problems—such as evaluating definite integrals, computing matrix eigenvalues, or applying electromagnetic laws—a single intermediate arithmetic or sign error invalidates the final result.

Frontier cloud-hosted Large Language Models (LLMs) are widely used as study assistants, but they introduce recurring operational and reliability barriers for students and academic institutions:

- **Ongoing cost and connectivity:** Per-token API pricing and mandatory internet access limit accessibility in bandwidth- or budget-constrained environments.
- **Data privacy:** Student queries and learning history are transmitted to external servers.
- **Unverified arithmetic:** Autoregressive language models predict the next likely token rather than executing computation, resulting in silent arithmetic errors across multi-step derivations.
- **Weak self-correction:** Empirical work shows that without external verifier feedback, LLMs rarely improve their own reasoning and can overwrite correct answers with wrong ones.

Recent progress in Quantized Low-Rank Adaptation (QLoRA) and 4-bit GGUF quantization demonstrates that Small Language Models (SLMs) in the 0.5B–1.5B parameter range can run locally on consumer laptops while matching specialist performance on bounded domains when paired with retrieval and external tools. **StemMatrix** builds on these results to deliver an offline, zero-cloud-cost neuro-symbolic learning platform.

## 1.2 Motivation

The motivation behind StemMatrix is to separate *language understanding and pedagogical explanation* from *factual grounding* and *exact numerical computation*:

1. **Zero-cloud-cost execution:** The quantized SLM, retrieval indices, and deterministic solvers all run locally on CPU.
2. **Explicit provenance:** Every segment of an answer is labelled by the backend—never by the model itself—as **Textbook (RAG)**, **Solver (verified)**, or **Model (LLM)**, so students always know what is verified and what is not.
3. **Solver-backed self-healing:** Rather than trusting the SLM's arithmetic or asking it to critique itself in isolation, StemMatrix delegates calculations to deterministic solvers and feeds any mismatch back to the model for bounded iterative repair.

## 1.3 Problem Statement

Cloud-hosted LLM tutoring platforms incur recurring API charges, depend on continuous internet connectivity, and suffer from silent arithmetic hallucinations in multi-step STEM derivations. Because autoregressive models do not compute deterministically—and cannot reliably self-correct without external verification—students receive plausible-looking but numerically wrong solutions. Meanwhile, dense-only retrieval pipelines frequently miss exact technical terms and theorem names across overlapping STEM sub-disciplines. StemMatrix addresses these gaps by combining an offline QLoRA-tuned SLM, hybrid dense-plus-BM25 retrieval with a calibrated confidence gate, and a deterministic neuro-symbolic solver layer driving a bounded self-healing reasoning loop.

## 1.4 Objectives

1. Design and implement an offline hybrid retrieval pipeline (BM25 + dense FAISS merged via Reciprocal Rank Fusion) paired with a fine-tuned Small Language Model for on-device inference.
2. Design and implement a bounded self-healing chain-of-thought reasoning loop in which solver mismatches are fed back to the SLM for iterative repair.
3. Build a deterministic neuro-symbolic verification layer with strict input preflight validation (notation normalization, AST allow-listing, unit conversion, and dimensional checks) to compute exact numerical answers.
4. Evaluate both Textbook Q&A and Problem-Solving modes against baseline configurations using automated retrieval metrics, RAGAS, ablation benchmarks, and human textbook audits.

## 1.5 Scope Note

While the initial project synopsis framed the target domain around core Computer Science subjects, the implemented v1 corpus and evaluation target **OpenStax Calculus Volume 1** and **OpenStax University Physics Volume 2** alongside 81 deterministic math, physics, chemistry, and engineering solvers. This pivot was agreed with the project supervisor, Dr. Sahil Sholla. It ensures legal use under open licensing and clean LaTeX preservation from OpenStax sources. The underlying architecture remains subject-agnostic; extending to core CS subjects requires only ingesting an open CS corpus and registering domain-specific CS solvers (see `docs/scope_statement.md`).
