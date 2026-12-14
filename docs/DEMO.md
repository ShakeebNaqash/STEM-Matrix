# Demo

## Before demo day

Pick one mode and do a full dry run with Wi-Fi off.

**Default demo (solver backend).** Chat, flashcards, and textbook passages are scripted. Practice numeric questions and grading are live. The status pill says "No model".

```bash
node scripts/start.mjs --setup
node scripts/start.mjs
```

**Full live demo (reference backend).** This checkout cannot run it. `stemmatrix-backend/` is not in the repo, and `node scripts/start.mjs --full` exits until you place that backend inside the repo or beside it. After it is there, every frontend route calls it, and it searches `corpus/processed/chunks.jsonl`. With no model file, chat answers are extracted textbook passages or solver results, and the status pill says "No model".

```bash
node scripts/start.mjs --backend reference --setup
node scripts/start.mjs --full
```

The GGUF is not in this repo. `--with-ollama` also needs the `ollama` command on PATH and a `.gguf` file in `stemmatrix-unix/backend/model/` or `stemmatrix-unix/backend/models/`. The script copies the repo-root `Modelfile`, points `FROM` at that file, and registers the model as `stemmatrix`. Without the reference backend and that file, the model pill stays on "No model".

## On the day

Start the mode you rehearsed. Wait until the terminal prints "StemMatrix is ready", then open the URL it prints. Saved chats from the dry run are still in the browser. Keep them, or clear site data for this origin if you want the two sample chats only.

## What's real and what's scripted

**Default mode:** Practice numeric questions and their grades come from the solver backend. Chat answers, flashcards, and textbook passages are scripted. They are labelled "Preview answer" or "sample". There is no language model and no textbook search. Say that out loud when you present.

**Full live mode** needs `stemmatrix-backend/`, which this checkout does not have. Once that backend is in place, health, chat, books, sources, flashcards, practice, and feedback come from it. Retrieval runs over the ingested OpenStax corpus. Practice is live for numeric questions. Multiple choice, multiple select, and short answer show "Not available yet". Without a GGUF, there is no generated prose. Textbook answers are extractive and numerical answers come from the solvers.

`--with-ollama` also needs a GGUF that is not in this repo, plus Ollama on PATH. With both the reference backend and that file, the local model writes the textbook answer from the retrieved passage, and numerical answers go through the model and the solver check described in the README. This checkout cannot show that path.

## Questions to show

Default mode:

| Question | What it shows | What you should see |
| --- | --- | --- |
| Integrate x^2 from 0 to 3 | The first draft is wrong, and the solver sends it back | Preview answer. Textbook, Solver, and Model. Checked by the solver. The first attempt mismatches and the second matches. |
| Inverse of [[1,2],[2,4]] | A singular matrix | Preview answer. "That matrix has no inverse." |
| Integrate x^3 from 0 to 2 | The model's number never matches | Preview answer. "The model's answer didn't match. Showing the solver's result." |
| How fast is a car | The wording is too vague to calculate | Preview answer. A clarification, and "Edit your question" puts the text back in the composer. |
| Force on a 500 g mass accelerating at 2 m/s^2 | A unit conversion checked by the solver | Preview answer. 1 N. "Read 500 g as 0.5 kg." |
| Eigenvalues of [[0,-1],[1,0]] | Complex eigenvalues | Preview answer. i, -i |
| Integrate sin(x^2) from 0 to 1 | Stopping an answer that is still arriving | "Stopped before the answer finished." The parts that already arrived stay, and you can type again. |
| Practice: Evaluate the definite integral of x^2 from 0 to 3. Enter 9. | A live grade from the solver | Correct. This page does not say "sample questions". |

Full live mode adds the rows below only after `stemmatrix-backend/` is installed. This checkout does not include it. The citation rows also need the ingested corpus. They do not need the GGUF.

| Question | What it shows | What you should see |
| --- | --- | --- |
| State Lenz's law | Retrieval and a real citation | A textbook answer with a citation from University Physics Volume 2. Click the citation to open the passage. |
| Formula for integration by parts | Retrieval across books | A cited passage from Calculus Volume 1. |
| Integrate x^2 from 0 to 3 | The solver path still works | The solver result, 9. |
| Practice: generate a numeric set | Live practice and grading | A generated integral or force question. A correct answer is graded by the solver. |

## If something breaks

From this checkout, restart with `node scripts/start.mjs`. `node scripts/start.mjs --full` needs `stemmatrix-backend/`, which is not in the repo.

If the backend will not start, use `node scripts/start.mjs --mock-ui`. The pill says "Preview", and the answers are still labelled.

Do not present `--test-model` as a real model. That flag only makes the pill say "Test model".
