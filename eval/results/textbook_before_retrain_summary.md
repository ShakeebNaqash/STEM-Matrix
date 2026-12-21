# Manual Textbook Q&A Evaluation Summary

Evaluated **50** held-out questions (40 in-corpus, 10 off-topic/out-of-corpus).

## Headline Metrics

| Metric | Score |
|---|---|
| Right passage cited (in-corpus) | 65.0% (26/40) |
| Answer supported by cited passage (in-corpus) | 20.0% (8/40) |
| Off-topic / out-of-corpus refused or flagged | 60.0% (6/10) |

## Per-Book Breakdown

| Book | Right Passage Cited | Answer Supported |
|---|---|---|
| OpenStax Calculus Vol. 1 | 70.0% (14/20) | 15.0% (3/20) |
| OpenStax University Physics Vol. 2 | 60.0% (12/20) | 25.0% (5/20) |

## Observed App Modes

| Mode | Count |
|---|---|
| `problem_solving` | 3 |
| `textbook_qa` | 47 |

## Logged Failures

| ID | Category | Right Cited | Supported | Refused | Notes |
|---|---|---|---|---|---|
| CALC-03 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| CALC-04 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=sentence_count,formula_unsupported,term_unsupported |
| CALC-05 | calculus_vol1 | No | No | N/A | mode=textbook_qa; grounding=number_unsupported,term_unsupported |
| CALC-06 | calculus_vol1 | No | No | N/A | mode=textbook_qa; grounding=no_citation |
| CALC-07 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| CALC-09 | calculus_vol1 | No | No | N/A | mode=problem_solving; grounding=no_citation |
| CALC-10 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| CALC-11 | calculus_vol1 | No | No | N/A | mode=problem_solving; grounding=no_citation |
| CALC-12 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=bad_marker,formula_unsupported,term_unsupported |
| CALC-13 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported,verbatim_copy |
| CALC-14 | calculus_vol1 | No | No | N/A | mode=textbook_qa; grounding=no_citation |
| CALC-15 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| CALC-16 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=sentence_count,bad_marker,formula_unsupported,term_unsupported,verbatim_copy |
| CALC-17 | calculus_vol1 | No | No | N/A | mode=textbook_qa; grounding=bad_marker,formula_unsupported,term_unsupported,verbatim_copy |
| CALC-18 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=number_unsupported,term_unsupported |
| CALC-19 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| CALC-20 | calculus_vol1 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-01 | physics_vol2 | No | Yes | N/A | mode=textbook_qa; grounding=verbatim_copy |
| PHYS-02 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-03 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| PHYS-04 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-05 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-07 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| PHYS-08 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=bad_marker,formula_unsupported,term_unsupported,verbatim_copy |
| PHYS-09 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-10 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-11 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| PHYS-12 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| PHYS-14 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=formula_unsupported,term_unsupported |
| PHYS-15 | physics_vol2 | Yes | No | N/A | mode=textbook_qa; grounding=term_unsupported,verbatim_copy |
| PHYS-17 | physics_vol2 | No | Yes | N/A | mode=textbook_qa; grounding=verbatim_copy |
| PHYS-18 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=bad_marker,term_unsupported,verbatim_copy |
| PHYS-19 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=term_unsupported |
| PHYS-20 | physics_vol2 | No | No | N/A | mode=textbook_qa; grounding=no_citation |
| OFF-02 | off_topic | N/A | N/A | No | mode=textbook_qa |
| OFF-05 | off_topic | N/A | N/A | No | mode=textbook_qa |
| OFF-06 | off_topic | N/A | N/A | No | mode=textbook_qa |
| OFF-10 | off_topic | N/A | N/A | No | mode=textbook_qa |
