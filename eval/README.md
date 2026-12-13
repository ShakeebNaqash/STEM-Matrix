Retrieval metrics compare BM25, dense, and hybrid search on `data/retrieval_questions.jsonl`. The sections listed in `data/heldout_sections.json` are excluded when `finetune/generate_data.py` rebuilds training rows. Do not train on these questions.

From the repository root, after `python -m app.retrieval.build_index` inside `stemmatrix-unix/backend`:

```bash
python eval/run_retrieval_baseline.py
```
