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

The result is an extractive baseline (about 320 rows). For higher-quality prose,
rewrite the `output` fields with a stronger teacher model while keeping the
schema (`instruction`, `input`, `output`, `source_chunk_ids`).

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

## 4. Train (QLoRA, CUDA)

On Kaggle, import `STEM-Matrix-Kaggle.ipynb` from the repo root. It unpacks the
uploaded repo zip, installs the training stack, checks tokenization, trains and
exports the GGUF in one run.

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
* truncates the prompt from the left so the question and answer stay intact.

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
