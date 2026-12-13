"""Run the retrieval experiments one at a time and append them to the baseline table.

A change is kept only when section-hit and answer-chunk-hit both improve, the
MRR intervals do not overlap the baseline, and median latency stays at or under
150 ms. Otherwise the script leaves the current index alone.

    python eval/run_retrieval_experiments.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "stemmatrix-unix" / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT / "eval"))

from app.retrieval.embedders import LocalEmbedder  # noqa: E402
from app.retrieval.index import build_index  # noqa: E402
from app.retrieval.paths import BGE_QUERY_PREFIX, CHUNKS_PATH, models_dir  # noqa: E402
from app.retrieval.rerank import reranker_dir  # noqa: E402
from run_retrieval_baseline import RESULTS, evaluate_mode, print_row  # noqa: E402

LATENCY_LIMIT_MS = 150.0


def _metric(row: dict[str, object], kind: str, name: str) -> tuple[float, list[float]]:
    block = row[kind]
    if not isinstance(block, dict):
        return 0.0, [0.0, 0.0]
    if name == "mrr":
        metric = block["mrr"]
    else:
        recall = block["recall"]
        metric = recall[name] if isinstance(recall, dict) else None
    if not isinstance(metric, dict):
        return 0.0, [0.0, 0.0]
    ci = metric["ci95"]
    if not isinstance(ci, list):
        return float(metric["value"]), [0.0, 0.0]
    return float(metric["value"]), [float(ci[0]), float(ci[1])]


def clearly_better(candidate: dict[str, object], baseline: dict[str, object]) -> tuple[bool, str]:
    latency = candidate.get("median_latency_ms")
    if latency is None or float(latency) > LATENCY_LIMIT_MS:
        return False, f"median latency {latency} ms is over {LATENCY_LIMIT_MS:.0f} ms"
    for kind in ("section", "answer"):
        for name in ("5", "mrr"):
            candidate_value, _ = _metric(candidate, kind, name)
            baseline_value, _ = _metric(baseline, kind, name)
            if candidate_value <= baseline_value:
                return False, f"{kind} {name} did not improve ({candidate_value:.3f} vs {baseline_value:.3f})"
        _, candidate_ci = _metric(candidate, kind, "mrr")
        _, baseline_ci = _metric(baseline, kind, "mrr")
        if candidate_ci[0] <= baseline_ci[1]:
            return False, f"{kind} MRR intervals overlap ({candidate_ci[0]:.3f} vs {baseline_ci[1]:.3f})"
    return True, "section and answer both improved with non-overlapping MRR intervals"


def _positives() -> list[dict[str, object]]:
    path = ROOT / "eval" / "data" / "retrieval_questions.jsonl"
    questions = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [question for question in questions if not question.get("negative")]


def _append(report: dict[str, object], row: dict[str, object]) -> None:
    rows = report.get("rows")
    if not isinstance(rows, list):
        rows = []
        report["rows"] = rows
    rows.append(row)
    RESULTS.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def _hybrid_row(name: str, positives: list[dict[str, object]], **kwargs: object) -> dict[str, object]:
    row = evaluate_mode(positives, mode="hybrid", **kwargs)
    row["name"] = name
    print_row(name, row)
    return row


def _build(out: Path, *, title_prefix: bool, model_dir: Path | None) -> None:
    if model_dir is None:
        from app.retrieval.embedders import load_local_embedder

        embedder: object = load_local_embedder()
    else:
        embedder = LocalEmbedder(model_dir, model_dir.name, BGE_QUERY_PREFIX)
    build_index(CHUNKS_PATH, out, embedder, title_prefix=title_prefix)


def main() -> int:
    if not RESULTS.is_file():
        raise SystemExit("Run eval/run_retrieval_baseline.py first.")
    report = json.loads(RESULTS.read_text(encoding="utf-8"))
    rows = report.get("rows")
    if not isinstance(rows, list):
        raise SystemExit("Baseline results have no rows.")
    report["rows"] = [row for row in rows if row.get("name") == "baseline"]
    rows = report["rows"]
    baseline = next((row for row in rows if row.get("name") == "baseline" and row.get("mode") == "hybrid"), None)
    if not isinstance(baseline, dict):
        raise SystemExit("Baseline hybrid row is missing.")
    positives = _positives()
    decisions: list[dict[str, object]] = []

    def record(name: str, row: dict[str, object]) -> None:
        ok, reason = clearly_better(row, baseline)
        decisions.append({"name": name, "clearly_better": ok, "reason": reason, "median_latency_ms": row["median_latency_ms"]})
        print(f"{name}: {'keep candidate' if ok else 'not clearly better'} ({reason})")
        _append(report, row)

    for weight in (1.5, 2.0):
        name = f"rrf-dense-{weight:g}"
        print(f"\n{name}")
        record(name, _hybrid_row(name, positives, dense_weight=weight))

    title_dir = BACKEND / "var" / "retrieval_title"
    print("\ntitle-prefix")
    _build(title_dir, title_prefix=True, model_dir=None)
    for mode in ("bm25", "dense", "hybrid"):
        row = evaluate_mode(positives, mode=mode, directory=title_dir)
        row["name"] = "title-prefix"
        print_row("title-prefix", row)
        if mode == "hybrid":
            record("title-prefix", row)
        else:
            _append(report, row)

    base_dir_model = models_dir() / "bge-base-en-v1.5"
    if not base_dir_model.is_dir():
        print("\nbge-base skipped: models/bge-base-en-v1.5 is missing")
        decisions.append({"name": "bge-base", "clearly_better": False, "reason": "model not downloaded"})
    else:
        base_index = BACKEND / "var" / "retrieval_base"
        print("\nbge-base")
        _build(base_index, title_prefix=False, model_dir=base_dir_model)
        for mode in ("bm25", "dense", "hybrid"):
            row = evaluate_mode(positives, mode=mode, directory=base_index)
            row["name"] = "bge-base"
            print_row("bge-base", row)
            if mode == "hybrid":
                record("bge-base", row)
            else:
                _append(report, row)

    if not reranker_dir().is_dir():
        print("\nreranker skipped: models/bge-reranker-base is missing")
        decisions.append({"name": "reranker", "clearly_better": False, "reason": "model not downloaded"})
    else:
        print("\nreranker")
        record("reranker", _hybrid_row("reranker", positives, rerank=True))

    clear = [str(item["name"]) for item in decisions if item["clearly_better"]]
    weights = [name for name in clear if name.startswith("rrf-dense-")]
    structural = [name for name in clear if name in {"title-prefix", "bge-base", "reranker"}]
    if len(weights) + len(structural) >= 2:
        weight = 1.0
        if weights:
            weight = max(float(name.rsplit("-", 1)[-1]) for name in weights)
            # The smaller weight is the simpler of two clear weights. Use it when
            # the larger one is not better on answer-chunk MRR.
            if len(weights) > 1:
                by_name = {name: _answer_mrr(report, name) for name in weights}
                weight = float(max(weights, key=lambda name: (by_name[name], -float(name.rsplit("-", 1)[-1]))).rsplit("-", 1)[-1])
        use_title = "title-prefix" in structural
        use_base = "bge-base" in structural
        use_rerank = "reranker" in structural
        model_dir = models_dir() / "bge-base-en-v1.5" if use_base else None
        directory = None
        if use_title or use_base:
            directory = BACKEND / "var" / "retrieval_combo"
            print("\ncombination")
            _build(directory, title_prefix=use_title, model_dir=model_dir)
        combo_name = "combo-" + "+".join(
            part
            for part, enabled in (
                (f"rrf-dense-{weight:g}", weight != 1.0),
                ("title-prefix", use_title),
                ("bge-base", use_base),
                ("reranker", use_rerank),
            )
            if enabled
        )
        if directory is not None or weight != 1.0 or use_rerank:
            print(f"\n{combo_name}")
            record(
                combo_name,
                _hybrid_row(
                    combo_name,
                    positives,
                    directory=directory,
                    dense_weight=weight,
                    rerank=use_rerank,
                ),
            )
            if combo_name not in [str(item["name"]) for item in decisions if item["clearly_better"]]:
                pass
            clear = [str(item["name"]) for item in decisions if item["clearly_better"]]
    report["experiment_decisions"] = decisions
    report["kept"] = _choose_kept(clear, report)
    RESULTS.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nClear improvements: {clear or ['none']}")
    print(f"Kept: {report['kept']}")
    print(f"Wrote {RESULTS}")
    return 0


def _answer_mrr(report: dict[str, object], name: str) -> float:
    rows = report.get("rows")
    if not isinstance(rows, list):
        return 0.0
    for row in rows:
        if isinstance(row, dict) and row.get("name") == name and row.get("mode") == "hybrid":
            answer = row.get("answer")
            if isinstance(answer, dict) and isinstance(answer.get("mrr"), dict):
                return float(answer["mrr"]["value"])
    return 0.0


def _choose_kept(clear: list[str], report: dict[str, object]) -> str:
    if not clear:
        return "baseline"
    simplicity = {
        "rrf-dense-1.5": 1,
        "rrf-dense-2": 2,
        "title-prefix": 3,
        "bge-base": 4,
        "reranker": 5,
    }

    def sort_key(name: str) -> tuple[float, float, int]:
        return (_answer_mrr(report, name), _section_mrr(report, name), -simplicity.get(name, 6))

    return max(clear, key=sort_key)


def _section_mrr(report: dict[str, object], name: str) -> float:
    rows = report.get("rows")
    if not isinstance(rows, list):
        return 0.0
    for row in rows:
        if isinstance(row, dict) and row.get("name") == name and row.get("mode") == "hybrid":
            section = row.get("section")
            if isinstance(section, dict) and isinstance(section.get("mrr"), dict):
                return float(section["mrr"]["value"])
    return 0.0


if __name__ == "__main__":
    sys.exit(main())
