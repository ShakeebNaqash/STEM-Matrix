Retrieval metrics compare BM25, dense, and hybrid search on `data/retrieval_questions.jsonl`. A section hit is any relevant or acceptable chunk. An answer-chunk hit is one of the labeled `answer_chunk_ids`. The 15 negative questions stay out of recall and MRR. Confidence uses a separate file, `data/confidence_questions.jsonl`, and gates on the top-1 dense cosine. The sections in `data/heldout_sections.json` cover the recall questions and the confidence questions. `finetune/generate_data.py` skips those sections. They stay in the retrieval index. Do not train on these questions.

From the repository root, after `python -m app.retrieval.build_index` inside `stemmatrix-unix/backend`:

```bash
python eval/run_retrieval_baseline.py
```
