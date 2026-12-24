"""Rebuild cross-task tables and verify each per-query run before writing the manuscript."""

import json, hashlib, shutil
from pathlib import Path
from evaluate import bootstrap
from report import labels
from analysis_tables import analyze, validate
import numpy as np

ROOT = Path("reports")
TASKS = {
    "benchmark-test": "Versions",
    "catalog-questions-test": "Questions / catalog",
    "full-questions-test": "Questions / passages",
    "catalog-community": "Citations / catalog",
    "full-community": "Citations / passages",
}


def load(name):
    root = ROOT / name
    summary = json.loads((root / "summary.json").read_text())
    path = Path(summary["queries"])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == summary["sha256"]
    queries = list(map(json.loads, path.open()))
    assert len(queries) == summary["count"] and not summary["missing_targets"]
    runs = {}
    for m in labels:
        rows = list(map(json.loads, (root / (m + ".jsonl")).open()))
        assert [r["qid"] for r in rows] == [q["qid"] for q in queries]
        validate(summary, queries, m, rows)
        runs[m] = np.array([r["ndcg10"] for r in rows])
        assert np.isclose(np.mean(runs[m]), summary["methods"][m]["ndcg10"])
    return summary, queries, runs


def table(headers, rows):
    return "\n".join(
        "| " + " | ".join(row) + " |"
        for row in [headers, ["---"] + ["---:"] * (len(headers) - 1)] + rows
    )


def build():
    data = {name: load(name) for name in TASKS}
    grid = json.loads((ROOT / "tuning.json").read_text())
    assert grid["corpus"] == data["benchmark-test"][0]["snapshot"]["sha256"]
    assert not (
        {q["component"] for q in map(json.loads, open("data/dev.jsonl"))}
        & {q["component"] for q in data["benchmark-test"][1]}
    )
    summary = table(
        ["Method", *TASKS.values()],
        [
            [labels[m]] + [f"{runs[m].mean():.4f}" for _, _, runs in data.values()]
            for m in labels
        ],
    )
    ci = []
    for name, (_, queries, runs) in data.items():
        for other in ("tfidf", "hybrid", "colbert"):
            groups = [q.get("component", q["qid"]) for q in queries]
            lo, hi = bootstrap(runs["tuned"], runs[other], groups)
            ci.append(
                [
                    TASKS[name],
                    labels[other],
                    f"{(runs['tuned'] - runs[other]).mean():+.4f}",
                    f"{lo:+.4f}",
                    f"{hi:+.4f}",
                ]
            )
    intervals = table(["Task", "Comparator", "Difference", "Lower", "Upper"], ci)
    strict = []
    for m in labels:
        scores = []
        for mode in ["catalog", "full"]:
            _, q, r = data[mode + "-questions-test"]
            keep = [not x["reference_new_is_superseded"] for x in q]
            assert sum(keep) == 41
            scores.append(f"{r[m][keep].mean():.4f}")
        strict.append([labels[m], *scores])
    strict = table(["Method", "Catalog", "Passages"], strict)
    sizes = json.loads((ROOT / "full-audit.json").read_text())
    assert sizes["dimensions"] == [850525, 30522] and not sizes["empty_rows"]
    discussion, ablation = analyze(data, table)
    template = Path("manuscript.template.md").read_text()
    for key, value in {
        "DISCUSSION": discussion,
        "ABLATION": ablation,
        "TABLE": summary,
        "INTERVALS": intervals,
        "STRICT": strict,
        "POSTINGS": f"{sizes['nonzero']:,}",
    }.items():
        template = template.replace("{{" + key + "}}", value)
    assert "{{" not in template
    Path("MANUSCRIPT.md").write_text(template)
    shutil.copyfile(ROOT / "benchmark-test/summary.json", "static/results.json")


if __name__ == "__main__":
    build()
