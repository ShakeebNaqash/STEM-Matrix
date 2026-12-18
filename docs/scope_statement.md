# StemMatrix — Project Scope Statement

**Project:** StemMatrix: On-Device Neuro-Symbolic SLM  
**Department:** Computer Science & Engineering, Islamic University of Science and Technology (IUST)  
**Team:** Salik Yousuf Shigan (CSE-23-14), Muizza Muayqeeb Akram (CSE-23-22), Shakeeb Arsalan Naqash (CSE-23-29)  
**Supervisor:** Dr. Sahil Sholla  
**Date:** December 2026  
**Status:** Agreed with the project supervisor, Dr. Sahil Sholla.  

---

## 1. Purpose

This note reconciles the subject scope written in the initial project synopsis with the corpus and solver suite implemented in the repository, and documents the agreed scope for the final evaluation and report.

## 2. Synopsis vs. Implemented Build

| Dimension | Initial Synopsis | Implemented Build |
|---|---|---|
| **Target subjects (v1)** | Core Computer Science (OS, Algorithms, etc.) | Engineering Mathematics (Calculus) and University Physics |
| **Representative problems** | Page replacement, disk scheduling, recurrences | Definite/indefinite integrals, linear algebra, ODE/numerical roots, mechanics, E&M, chemistry, basic engineering |
| **Textbook corpus** | Offline textbook corpus (unspecified source) | OpenStax Calculus Volume 1 and OpenStax University Physics Volume 2 (other volumes are not ingested) |
| **Deterministic solvers** | Neuro-symbolic solver layer | 81 registered operations across core math (51) and domain STEM (30), wrapped in a shared input preflight layer (notation, syntax, constraint, unit and dimension checks) |
| **Core architecture** | Fine-tuned SLM + Hybrid RAG + Solver + Self-Healing Loop | Same four components as the synopsis (fine-tuned SLM, hybrid RAG, solver layer, self-healing loop), plus a confidence gate: Qwen2.5-1.5B-Instruct QLoRA, BM25 + FAISS + RRF, bounded repair loop |

## 3. Rationale for the Subject Pivot

1. **Open licensing and redistribution:** OpenStax textbooks are published under open Creative Commons licences, which allow indexing, chunking, and quoting citation passages (each book's exact licence is listed on its copyright page and recorded in the corpus metadata; this is a non-commercial academic project). Standard undergraduate CS textbooks (e.g., Silberschatz, CLRS, Tanenbaum) are commercially restricted and cannot be redistributed in a public repository.
2. **Structured source fidelity:** OpenStax books are available in structured HTML with clean MathML/LaTeX equations. Extracting formulas from commercial CS PDFs introduces OCR/layout noise that degrades both retrieval and citation verification.
3. **Dense numerical verification surface:** Engineering mathematics and physics provide a broad, unambiguous set of symbolic and unit-checked numerical problems to stress-test the preflight validator, solver registry, and self-healing loop.

## 4. Architectural Continuity (Subject-Agnostic Design)

The StemMatrix pipeline does not hardcode calculus or physics into its core orchestration:

- **Retrieval:** Any section-chunked corpus with `{book_id, chapter, section, page, chunk_id}` metadata can be indexed into BM25 + FAISS.
- **Solvers:** Adding a new domain (such as OS scheduling or page-replacement simulators) requires only registering new functions in `SolverRegistry` and adding corresponding input specs.
- **Fine-tuning:** The QLoRA pipeline consumes standard instruction/context/output JSONL rows generated from any ingested corpus and solver set.

Core CS subjects remain part of the documented future work once an openly licensed CS textbook set (e.g., OpenDSA / OSTEP) is ingested.

## 5. Agreed Evaluation Scope for Final Submission

- **Textbook Q&A:** Evaluated on OpenStax Calculus Volume 1 and University Physics Volume 2 (40 held-out in-corpus questions + 10 off-topic/out-of-corpus questions) alongside automated retrieval metrics (Recall@5, MRR) and RAGAS faithfulness/precision.
- **Problem Solving:** Evaluated across the 4-configuration ablation (Base SLM, Base + RAG, Fine-tuned + RAG, Full StemMatrix with solvers and self-healing loop) on held-out math and physics numerical problems.

---

**Supervisor Sign-Off**

- [x] Agreed by the supervisor as the final evaluation and report scope.

Dr. Sahil Sholla (Supervisor) — Date of agreement: _______________ (fill in)
