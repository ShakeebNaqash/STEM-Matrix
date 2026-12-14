# Fine-tuning

Two supervised datasets are generated from real sources, then merged and split
without passage leakage.

`finetune/data/train.jsonl`, `finetune/data/valid.jsonl`, and `finetune/data/textbook.jsonl` are stale. They were built from the old PDF page chunks. Regenerate them after the teacher step. `solver.jsonl` comes from the solver registry and does not depend on those chunks.

## 1. Generate solver examples

```bash
./stemmatrix-unix/backend/.venv/bin/python finetune/generate_solver_data.py \
  --per-op 150 --output finetune/data/solver.jsonl
```

Each row is produced by running the real solver registry, so the final answer is
exact. The generator covers 40 solver families: calculus, linear algebra,
statistics, numerical methods and domain physics/chemistry. With `--per-op 150`
you get roughly 5,900 rows.

## 2. Generate grounded textbook Q&A

```bash
python finetune/generate_textbook_data.py \
  --limit 4000 --output finetune/data/textbook.jsonl
```

This reads `corpus/processed/chunks.jsonl`, extracts definitional sentences,
turns them into questions, and uses the supporting sentence(s) as the answer
with a `[1]` citation. Front matter, licence text, exercise scaffolding and
equation-gap artifacts are filtered. It also adds refusal examples for
out-of-scope and not-found questions.

The result is an extractive baseline (about 320 rows). Regenerate the textbook
rows with `finetune/build_qa.py` after the teacher step. That script writes
`textbook_qa` and `refusal` rows in the same schema (`instruction`, `input`,
`output`, `task_type`, `source_chunk_ids`). A refusal row keeps the retrieved
passage in `input`.

## 3. Split without leakage

```bash
python finetune/prepare_data.py \
  --inputs finetune/data/solver.jsonl finetune/data/textbook.jsonl \
  --output finetune/data/train.jsonl \
  --valid-output finetune/data/valid.jsonl \
  --valid-frac 0.1
```

Rows derived from the same chunk stay in one split, and the split is stratified
by `task_type`, so both files keep solver, textbook and refusal examples.
`--mix solver=0.5,textbook=0.35,refusal=0.15` downsamples the larger task types
before that split. `textbook` means `textbook_qa`. Omit `--mix` to keep every row.

## 4. Train (QLoRA, CUDA)

`STEM-Matrix-Kaggle.ipynb` is not in this repo. Training on Kaggle is the command below after the training stack is installed.

Package only the training files. Do **not** zip the whole repo: Next.js dynamic
route folders such as `frontend/app/api/sources/[chunkId]` contain `[`, which
Kaggle rejects as a forbidden character.

```bash
ROOT=$(pwd)
BUILD=/tmp/stemmatrix-train-build
rm -rf "$BUILD"
mkdir -p "$BUILD/STEM-Matrix/corpus/processed"
rsync -a --exclude '__pycache__' --exclude '.DS_Store' --exclude 'outputs' \
  finetune "$BUILD/STEM-Matrix/"
cp corpus/processed/chunks.jsonl "$BUILD/STEM-Matrix/corpus/processed/"
cp README.md "$BUILD/STEM-Matrix/"
rm -f "$ROOT/stemmatrix-train.zip"
(cd "$BUILD" && zip -qr "$ROOT/stemmatrix-train.zip" STEM-Matrix)
```

Or run the same steps manually:

```bash
python finetune/train_qlora.py --config finetune/config.kaggle.yaml
```

The trainer:

* renders ChatML with `tokenizer.apply_chat_template`;
* masks prompt tokens (`-100`) so loss is computed on the answer only;
* uses FP16 on T4 GPUs and 4-bit NF4 weights;
* exits if any example is longer than `max_seq_length`, unless `--allow-truncation` is passed. That flag keeps the old left truncation. `config.kaggle.yaml` uses 2048 for multi-passage rows. A Kaggle T4 can still run out of memory on long batches at batch size 1.

Quick data check without a GPU:

```bash
python finetune/train_qlora.py --config finetune/config.yaml --dry-run
```

## 5. Export

Use `finetune/export_gguf.sh` to merge the adapter and quantize to GGUF. Then
register the GGUF as the Ollama model `stemmatrix` (see the root `README.md`).

## Deprecated

`finetune/generate_data.py` produced copy-target rows (the answer was a
truncated chunk) and now exits with an error. Use the two generators above.
