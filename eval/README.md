Retrieval metrics compare BM25, dense, and hybrid search on `data/retrieval_questions.jsonl`. A section hit is any relevant or acceptable chunk. An answer-chunk hit is one of the labeled `answer_chunk_ids`. The 15 negative questions stay out of recall and MRR. Confidence uses a separate file, `data/confidence_questions.jsonl`, and gates on the top-1 dense cosine. `data/heldout_sections.json` lists `retrieval_eval` for all 100 questions and `generation_eval` for 30 of them. `finetune/generate_data.py` skips only the `generation_eval` sections. Those sections stay in the retrieval index.

From the repository root, after `python -m app.retrieval.build_index` inside `stemmatrix-unix/backend`:

```bash
python eval/run_retrieval_baseline.py
```
