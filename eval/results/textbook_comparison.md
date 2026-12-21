# Textbook Q&A Before/After Retraining

Same 50 held-out questions from `eval/textbook/questions.csv`. The
`answer_supported` column is the automated grounding-validator proxy; raw answers
are in the JSON snapshots for manual review.

| Metric | Before retrain | After retrain | Change |
|---|---|---|---|
| Right passage cited (in-corpus) | 65.0% (26/40) | 77.5% (31/40) | +12.5 pp (+5) |
| Answer supported by cited passage (in-corpus) | 20.0% (8/40) | 30.0% (12/40) | +10.0 pp (+4) |
| Off-topic / out-of-corpus refused or flagged | 60.0% (6/10) | 60.0% (6/10) | 0 |

| Book | Right passage cited (before → after) | Answer supported (before → after) |
|---|---|---|
| OpenStax Calculus Vol. 1 | 70.0% (14/20) → 85.0% (17/20) | 15.0% (3/20) → 20.0% (4/20) |
| OpenStax University Physics Vol. 2 | 60.0% (12/20) → 70.0% (14/20) | 25.0% (5/20) → 40.0% (8/20) |

Snapshots:

- Before: `eval/results/textbook_before_retrain.json`
- After: `eval/results/textbook_after_retrain.json`
