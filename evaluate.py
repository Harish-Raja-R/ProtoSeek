import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from search import Engine


def metrics(ids, truth, stale):
    rel = set(truth)
    if not rel:
        raise ValueError("Empty current set")
    positions = [r for r, d in enumerate(ids[:10], 1) if d in rel]
    return dict(
        mrr10=1 / positions[0] if positions else 0,
        ndcg10=sum(1 / np.log2(1 + r) for r in positions)
        / sum(1 / np.log2(1 + r) for r in range(1, min(10, len(rel)) + 1)),
        recall10=len(positions) / len(rel),
        current10=int(bool(positions)),
        stale1=int(bool(ids) and ids[0] in stale),
    )


def bootstrap(a, b, groups):
    delta = np.subtract(a, b)
    _, indices = np.unique(groups, return_inverse=True)
    totals = np.bincount(indices, weights=delta)
    counts = np.bincount(indices)
    sample = np.random.default_rng(42).integers(len(counts), size=(2000, len(counts)))
    return np.quantile(
        totals[sample].sum(1) / counts[sample].sum(1), [0.025, 0.975]
    ).tolist()


def run(args):
    engine = Engine(args.index)
    path = Path(args.queries)
    queries = [json.loads(x) for x in path.read_text().splitlines()][: args.limit]
    report = dict(
        snapshot=engine.meta,
        queries=str(path),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        count=len(queries),
        missing_targets=sorted(
            {d for q in queries for d in q["current"] if d not in engine.by_id}
        ),
        hardware=platform.machine(),
        depth=args.depth,
        methods={},
    )
    output = Path(args.out)
    output.mkdir(exist_ok=True, parents=True)
    values = {}
    for m in args.methods:
        engine.search("transport protocol", m, depth=args.depth, lookup=False)
        rows = []
        with (output / (m + ".jsonl")).open("w") as f:
            for q in queries:
                res = engine.search(q["text"], m, depth=args.depth, lookup=False)
                ids = [h["id"] for h in res["hits"]]
                row = metrics(ids, q["current"], q.get("stale", []))
                rows.append(row)
                f.write(
                    json.dumps(dict(qid=q["qid"], ids=ids, ms=res["ms"], **row)) + "\n"
                )
                row["ms"] = res["ms"]
        stats = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k != "ms"}
        stats["p50_ms"], stats["p95_ms"] = np.percentile(
            [r["ms"] for r in rows], [50, 95]
        ).tolist()
        values[m] = [r["ndcg10"] for r in rows]
        if "tfidf" in values and m != "tfidf":
            stats["ndcg_delta_vs_tfidf_ci95"] = bootstrap(
                values[m],
                values["tfidf"],
                [q.get("component", q["qid"]) for q in queries],
            )
        report["methods"][m] = stats
        print(m, stats, flush=True)
        (output / "summary.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--index", default="data/catalog")
    p.add_argument("--queries", default="data/dev.jsonl")
    p.add_argument("--methods", nargs="+", default=["tfidf", "count", "bm25"])
    p.add_argument("--depth", type=int, default=50)
    p.add_argument("--limit", type=int)
    p.add_argument("--out", default="reports/dev")
    run(p.parse_args())
