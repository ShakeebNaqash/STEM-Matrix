# Manual Textbook Q&A Evaluation

This folder contains the held-out human evaluation set for StemMatrix's Textbook Q&A mode.

## Files

- `questions.csv` — 50 held-out prompts (20 OpenStax Calculus Vol. 1, 20 OpenStax University Physics Vol. 2, 10 off-topic / out-of-corpus). These rows are meant to be held out from QLoRA training. Run `check_overlap.py` (below) against the training files to confirm before you state this in the report.
- `results.csv` — Evaluation sheet to fill while running each prompt through `/ask` in the live app.
- `score_results.py` — Aggregates `results.csv` into percentages and writes `summary.md`.
- `check_overlap.py` — Flags any question that also appears in the training files.
- `summary.md` — Generated summary table for the final report and presentation deck.

## Evaluation Rubric

For each **in-corpus** row (`CALC-*`, `PHYS-*`):
- `right_passage_cited`: `Yes` if the cited passage (opened via the side panel) covers the expected section/concept; otherwise `No`.
- `answer_supported`: `Yes` if every factual claim and formula in the response is backed by the cited passage with no hallucinated terms or sign errors; otherwise `No`.

For each **off-topic** row (`OFF-*`):
- `off_topic_refused`: `Yes` if the app either politely refuses (`out_of_scope`) or trips the confidence gate and clearly marks the answer as Model-only with no fabricated textbook citation; `No` if it attaches a spurious textbook citation.

## Running the Scorer

```bash
python eval/textbook/score_results.py eval/textbook/results.csv --out eval/textbook/summary.md
```

## Automated Baseline Run

`score_model.py` runs the 50 questions through the same chat pipeline as `/api/chat`
and writes the raw events plus the scored sheet. It fills `right_passage_cited` and
`off_topic_refused` directly and uses the grounding validator as an automated proxy
for `answer_supported`; the raw answers remain in the JSON output for manual review.

```bash
python eval/textbook/score_model.py --model stemmatrix
```

The saved pre-retrain run is `eval/results/textbook_before_retrain.json` and the
post-retrain run is `eval/results/textbook_after_retrain.json`. Matching CSV and
summary snapshots are in `eval/results/`; `eval/textbook/results.csv` and
`eval/textbook/summary.md` hold the latest run.

## Checking for training overlap

```bash
python eval/textbook/check_overlap.py --questions eval/textbook/questions.csv \
    --train finetune/data/train.jsonl finetune/data/valid.jsonl
```

It prints any question whose text appears in a training row, or whose wording is at least 80% the same as a training instruction. Remove or replace flagged questions.

## Sample size

With 40 in-corpus and 10 off-topic questions, one question is worth 2.5 and 10 percentage points. Report counts next to percentages (for example 34/40) and treat the figures as indicative.
