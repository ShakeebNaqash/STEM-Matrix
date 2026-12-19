Retrieval metrics compare BM25, dense, and hybrid search on `data/retrieval_questions.jsonl`. A section hit is any relevant or acceptable chunk. An answer-chunk hit is one of the labeled `answer_chunk_ids`. The 15 negative questions stay out of recall and MRR. Confidence uses a separate file, `data/confidence_questions.jsonl`, and gates on the top-1 dense cosine. `data/heldout_sections.json` lists `retrieval_eval` for all 100 questions and `generation_eval` for 30 of them. `finetune/build_qa.py` skips only the `generation_eval` sections. Those sections stay in the retrieval index.

From the repository root, after `python -m app.retrieval.build_index` inside `stemmatrix-unix/backend`:

```bash
python eval/run_retrieval_baseline.py
```

`run_configurations.py` scores four answer setups on `data/problems.jsonl`. Each row needs `question` and `answer`. `answer` is the gold final value, as text or as a number. `topic` is kept when the row has one. The markdown result has one table for all questions and a second table by configuration and topic. Strict counts a reply only when the final-answer line parses. Lenient counts the last number in the reply. Timeouts and errors stay out of both. The training JSONL files are not this problem set.

The four setups are `base` (Qwen2.5-1.5B with no retrieved passages), `base_retrieval` (that model plus hybrid search, k 5, no reranker), `finetuned_retrieval` (the Ollama model named by `OLLAMA_MODEL`, default `stemmatrix`, plus the same search), and `stemmatrix` (that fine-tuned model through the chat pipeline, including the solver, the repair loop, and the same request fallback chat uses). The request fallback model defaults to `qwen2.5:1.5b` and can be set with `STEMMATRIX_REQUEST_MODEL`. `--no-request-fallback` turns that fallback off. The snapshot records whether the fallback was on. The base model name defaults to `qwen2.5:1.5b` and can be set with `STEMMATRIX_BASE_MODEL`. Every setup uses the same timeout, default 180 seconds (`OLLAMA_TIMEOUT`), and the same output cap, default 512 tokens (`OLLAMA_NUM_PREDICT`). A timed-out or failed call is recorded for that question and the run continues. Finished pairs are appended to `results/configurations.partial.jsonl`. `--resume` skips pairs already in that file. `--limit N` keeps the first N problems. `--config NAME` runs one setup.

```bash
stemmatrix-unix/backend/.venv/bin/python eval/run_configurations.py
```

If the problem set, Ollama, either model, or the retrieval index is missing, the script prints `not run` and writes no scores. A finished run writes `results/configurations.json` and `results/configurations.md`.
