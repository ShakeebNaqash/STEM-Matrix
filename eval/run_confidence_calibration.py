"""Calibrate the low-confidence gate on one half and score the other half.

The gate score is the top-1 dense cosine, unless --rerank is set, in which case
it is the cross-encoder score of the final top-1 chunk. The threshold is chosen
only on the calibrate half.

    python eval/run_confidence_calibration.py
    python eval/run_confidence_calibration.py --rerank
    python eval/run_confidence_calibration.py --dense-weight 1.5 --directory path
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stemmatrix-unix" / "backend"))

from app.retrieval.index import load_index  # noqa: E402
from app.retrieval.index import search  # noqa: E402


def _summary(scores: list[float]) -> dict[str, float | None]:
    if not scores:
        return {"min": None, "median": None, "max": None}
    ordered = sorted(scores)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2], "max": ordered[-1]}


def _rates(positives: list[float], negatives: list[float], threshold: float) -> tuple[float, float, int, int]:
    false_rejects = sum(1 for score in positives if score < threshold)
    false_accepts = sum(1 for score in negatives if score >= threshold)
    false_reject_rate = false_rejects / len(positives) if positives else 0.0
    false_accept_rate = false_accepts / len(negatives) if negatives else 0.0
    return false_reject_rate, false_accept_rate, false_rejects, false_accepts


def choose_threshold(positives: list[float], negatives: list[float]) -> float:
    candidates = sorted(set(positives + negatives))
    if not candidates:
        return 0.0
    best_threshold = candidates[0]
    best_key = (10**9, 10**9, 0.0)
    for threshold in candidates:
        false_reject_rate, false_accept_rate, _, _ = _rates(positives, negatives, threshold)
        key = (false_reject_rate + false_accept_rate, false_reject_rate, -threshold)
        if key < best_key:
            best_key = key
            best_threshold = threshold
    return best_threshold


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate the retrieval confidence gate")
    parser.add_argument("--directory", type=Path, default=None)
    parser.add_argument("--dense-weight", type=float, default=1.0)
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument("--write-config", action="store_true")
    args = parser.parse_args()
    path = ROOT / "eval" / "data" / "confidence_questions.jsonl"
    questions = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    positives = [question for question in questions if not question.get("negative")]
    negatives = [question for question in questions if question.get("negative")]
    if len(positives) != 40 or len(negatives) != 50:
        raise SystemExit(f"Expected 40 positives and 50 negatives, got {len(positives)} and {len(negatives)}.")
    rng = random.Random(23)
    rng.shuffle(positives)
    rng.shuffle(negatives)
    halves = {
        "calibrate": positives[:20] + negatives[:25],
        "report": positives[20:] + negatives[25:],
    }
    scored: dict[str, dict[str, list[float]]] = {}
    for name, rows in halves.items():
        pos_scores: list[float] = []
        neg_scores: list[float] = []
        for question in rows:
            hits = search(
                str(question["question"]),
                mode="hybrid",
                k=1,
                retriever_k=40,
                directory=args.directory,
                dense_weight=args.dense_weight,
                rerank=args.rerank,
            )
            if not hits:
                score = 0.0
            elif args.rerank:
                score = float(hits[0]["score"])
            else:
                dense_score = hits[0].get("dense_score")
                score = float(dense_score) if dense_score is not None else 0.0
            if question.get("negative"):
                neg_scores.append(score)
            else:
                pos_scores.append(score)
        scored[name] = {"positive": pos_scores, "negative": neg_scores}
    threshold = choose_threshold(scored["calibrate"]["positive"], scored["calibrate"]["negative"])
    report_rates = _rates(scored["report"]["positive"], scored["report"]["negative"], threshold)
    fit_rates = _rates(scored["calibrate"]["positive"], scored["calibrate"]["negative"], threshold)
    gate = "reranker" if args.rerank else "dense_cosine"
    result = {
        "gate": gate,
        "threshold": threshold,
        "split": {"seed": 23, "calibrate": "20 positives and 25 negatives", "report": "20 positives and 25 negatives"},
        "comparison": f"low_confidence when the top-1 {gate} score is below the threshold",
        "fit_half": {
            "false_reject_rate": fit_rates[0],
            "false_accept_rate": fit_rates[1],
            "false_rejects": fit_rates[2],
            "false_accepts": fit_rates[3],
            "positive": _summary(scored["calibrate"]["positive"]),
            "negative": _summary(scored["calibrate"]["negative"]),
        },
        "report_half": {
            "false_reject_rate": report_rates[0],
            "false_accept_rate": report_rates[1],
            "false_rejects": report_rates[2],
            "false_accepts": report_rates[3],
            "positive": _summary(scored["report"]["positive"]),
            "negative": _summary(scored["report"]["negative"]),
            "positive_scores": scored["report"]["positive"],
            "negative_scores": scored["report"]["negative"],
        },
    }
    out = ROOT / "eval" / "results" / "confidence_calibration.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        f"Threshold {threshold:.6f} on {gate}. "
        f"Report half false-reject {report_rates[2]}/20 ({report_rates[0]:.3f}), "
        f"false-accept {report_rates[3]}/25 ({report_rates[1]:.3f})."
    )
    print(
        f"Fit half false-reject {fit_rates[2]}/20 ({fit_rates[0]:.3f}), "
        f"false-accept {fit_rates[3]}/25 ({fit_rates[1]:.3f})."
    )
    if args.write_config:
        stored = load_index(args.directory)
        raw = stored.config.get("low_confidence", {})
        if not isinstance(raw, dict):
            raw = {}
        raw["gate"] = gate
        raw[gate] = threshold
        for unused in ("hybrid", "bm25", "dense", "dense_cosine", "reranker"):
            if unused != gate:
                raw[unused] = None
        stored.config["low_confidence"] = raw
        config_path = stored.directory / "config.json"
        config_path.write_text(json.dumps(stored.config, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {gate} threshold into {config_path}")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
