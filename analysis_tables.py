"""Paired comparisons over stored rankings, with exact row alignment."""

from pathlib import Path
import json
import numpy as np
from evaluate import bootstrap, metrics
from report import labels


def validate(summary, queries, m, rows):
    for q, r in zip(queries, rows, strict=True):
        assert len(r["ids"]) == len(set(r["ids"])) <= 10
        for key, v in metrics(r["ids"], q["current"], q.get("stale", [])).items():
            assert abs(r[key] - v) < 1e-8
    for key in ("ndcg10", "mrr10", "recall10", "current10", "stale1"):
        assert abs(np.mean([r[key] for r in rows]) - summary["methods"][m][key]) < 1e-8


def analyze(data, table):
    entries = []
    text = []
    for suffix, title in [
        ("questions-test", "Change-aware questions"),
        ("community", "Community citations"),
    ]:
        cat, queries, c = data["catalog-" + suffix]
        full, paired, p = data["full-" + suffix]
        assert paired == queries and cat["sha256"] == full["sha256"]
        groups = [q.get("component", q["qid"]) for q in queries]
        for m in labels:
            lo, hi = bootstrap(p[m], c[m], groups)
            delta = p[m] - c[m]
            entries.append(
                dict(
                    task=title,
                    method=m,
                    delta=float(delta.mean()),
                    lower=float(lo),
                    upper=float(hi),
                    gains=int((delta > 0).sum()),
                    losses=int((delta < 0).sum()),
                    ties=int((delta == 0).sum()),
                )
            )
        best = max(p, key=lambda k: p[k].mean())
        t = next(x for x in entries if x["task"] == title and x["method"] == "tuned")
        hits = [
            round(s["methods"]["tuned"]["current10"] * len(queries))
            for s in (cat, full)
        ]
        text.append(
            f"**{title}.** The tuned hybrid retrieved at least one labeled RFC in the first ten results for {hits[0]} of {len(queries)} queries with the catalog and {hits[1]} with passages. Its mean nDCG@10 changed by {t['delta']:+.4f} (95% interval {t['lower']:+.4f} to {t['upper']:+.4f}). Passage ranking improved {t['gains']} queries, lowered {t['losses']} and tied on {t['ties']}. The highest passage point estimate was {p[best].mean():.4f} for {labels[best]}."
        )
    Path("reports/representation.json").write_text(json.dumps(entries, indent=2))
    _, q, v = data["benchmark-test"]
    groups = [x["component"] for x in q]
    pairs = []
    for m, n in [
        ("colbert", "bm25"),
        ("hybrid", "rrf"),
        ("hybrid", "colbert"),
        ("splade", "tfidf"),
    ]:
        lo, hi = bootstrap(v[m], v[n], groups)
        pairs.append(
            [
                labels[m],
                labels[n],
                f"{(v[m] - v[n]).mean():+.4f}",
                f"{lo:+.4f}",
                f"{hi:+.4f}",
            ]
        )
    ablation = table(["Method", "Baseline", "Difference", "Lower", "Upper"], pairs)
    return "\n\n".join(text), ablation
