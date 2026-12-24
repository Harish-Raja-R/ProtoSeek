"""A fixed grid over weighted reciprocal rank and MaxSim rank."""

import itertools, json, hashlib
from pathlib import Path
import numpy as np


def pool(orders, depth, offset, splade_weight):
    scores = {}
    for order, w in zip(orders, [1 - splade_weight, splade_weight]):
        for r, i in enumerate(order[:depth], 1):
            scores[i] = scores.get(i, 0) + w / (offset + r)
    order = sorted(scores, key=scores.get, reverse=True)[:depth]
    return order, scores


def blend(order, first, late, offset, late_weight):
    late_order = sorted(order, key=late.get, reverse=True)
    scores = {
        i: late_weight / (offset + r) + (1 - late_weight) * first[i]
        for r, i in enumerate(late_order, 1)
    }
    return sorted(order, key=scores.get, reverse=True), scores


def tune():
    from evaluate import metrics
    from search import Engine, ranked
    from neural import Neural

    e = Engine("data/benchmark")
    e.neural = Neural(e.path)
    path = Path("data/dev.jsonl")
    queries = list(map(json.loads, path.open()))
    params = list(
        itertools.product(
            [20, 50, 100], [10, 60, 100], [0.25, 0.5, 0.75], [0.5, 0.75, 1.0]
        )
    )
    values = np.zeros((len(params), len(queries)))
    for j, q in enumerate(queries):
        orders = [
            ranked(e.score(m, q["text"])[0], e.years >= 0, 100)
            for m in ("bm25", "splade")
        ]
        union = list(dict.fromkeys(orders[0] + orders[1]))
        late, _ = e.neural.rerank(q["text"], union, e.docs, e.meta["sha256"])
        for row, (depth, offset, alpha, beta) in enumerate(params):
            order, first = pool(orders, depth, offset, alpha)
            order, _ = blend(order, first, late, offset, beta)
            ids = [e.docs[i]["id"] for i in order[:10]]
            values[row, j] = metrics(ids, q["current"], q["stale"])["ndcg10"]
        if j % 50 == 0:
            print(j, flush=True)
    grid = [
        dict(depth=d, offset=o, splade_weight=a, late_weight=b, ndcg10=float(s.mean()))
        for (d, o, a, b), s in zip(params, values)
    ]
    grid.sort(key=lambda x: (-x["ndcg10"], x["depth"]))
    report = dict(
        selected=grid[0],
        queries=len(queries),
        dev_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        corpus=e.meta["sha256"],
        grid=grid,
    )
    Path("reports").mkdir(exist_ok=True)
    Path("reports/tuning.json").write_text(json.dumps(report, indent=2))
    print(grid[0])


if __name__ == "__main__":
    tune()
