# Fine-tuning

Two supervised datasets are generated from real sources, then merged and split
without passage leakage.

`finetune/data/train.jsonl` and `finetune/data/valid.jsonl` are rebuilt from
`finetune/data/solver.jsonl` and `finetune/data/textbook.jsonl` with
`prepare_data.py`. Regenerate `textbook.jsonl` after the teacher step when the
textbook corpus changes. `solver.jsonl` comes from the solver registry and does
not depend on textbook chunks.

## 1. Generate solver examples

```bash
./stemmatrix-unix/backend/.venv/bin/python finetune/generate_solver_data.py \
  --per-op 150 --output finetune/data/solver.jsonl
```

Each solver row is produced by running the real solver registry, so the
calculation is exact. Solver targets are the pieces JSON that
`request_fallback.py` reads, for example
`{"operation":"integral","expression":"x^2","variable":"x","lower":"0","upper":"1","point":"","matrix":"","rounding":"","select":""}`.
Every piece is copied exactly as it appears in the question. The generator
still builds a `SolverRequest` and dispatches it before a row is kept. A
derivative-at-a-point row copies the original function and the point. The
backend differentiates. Questions include paraphrased wording such as
gradient, slope, how fast, area under and d/dx. Refusal rows use the same
JSON format with `"operation":"refuse"`. Training uses the request system
prompt from `request_fallback.py` for solver and pieces-refusal rows.

The generator covers calculus, linear algebra, statistics, numerical methods
and domain physics, including kinematics, momentum, potential energy,
pressure, ideal gas and heat energy. With `--per-op 150` you get about 6,900
solver rows plus the refusal examples. Questions that overlap
`eval/data/problems.jsonl` or any held-out evaluation file are skipped.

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
`finetune/data/instructions.jsonl` is the concatenation of the train and valid
rows.

To confirm the training files stay disjoint from the evaluation questions:

```bash
./stemmatrix-unix/backend/.venv/bin/python eval/textbook/check_overlap.py \
  --questions eval/textbook/questions.csv \
  --train finetune/data/train.jsonl finetune/data/valid.jsonl
```

The solver generator additionally normalizes and checks every candidate against
`eval/data/problems.jsonl` and the held-out evaluation files, skipping exact,
contained or near-duplicate wording before writing a row.

## 4. Train (QLoRA, CUDA)

The Kaggle notebook is `STEM-Matrix-Kaggle.ipynb` in the repo root. Attach the
packaged training files as a Kaggle dataset and run the notebook cells in order.
Training can also be run from the command below after the training stack is installed.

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
