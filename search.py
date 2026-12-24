import json
import re
import threading
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from tuning import pool, blend
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
from sklearn.preprocessing import normalize

TOKEN = r"(?u)\b\w+\b"
LEX = ["count", "tfidf", "bm25"]


def content(d):
    return " ".join(
        [
            d["id"],
            d["title"],
            d["section"] if d["section"] != "Abstract" else "",
            d["body"],
        ]
    ).strip()


def build_lex(path):
    cv = CountVectorizer(token_pattern=TOKEN, dtype=np.float32)
    counts = cv.fit_transform(
        content(json.loads(line)) for line in (path / "docs.jsonl").open()
    )
    (path / "terms.json").write_text(json.dumps(cv.get_feature_names_out().tolist()))
    sparse.save_npz(path / "count", normalize(counts).tocsc(), compressed=False)
    tf = TfidfTransformer()
    sparse.save_npz(path / "tfidf", tf.fit_transform(counts).tocsc(), compressed=False)
    np.save(path / "idf", tf.idf_)
    n, m = counts.shape
    df = np.bincount(counts.indices, minlength=m)
    idf = np.log1p((n - df + 0.5) / (df + 0.5))
    lengths = np.asarray(counts.sum(axis=1)).ravel()
    denom = 1.2 * (0.25 + 0.75 * lengths / lengths.mean())
    for start in range(0, n, 5000):
        ptr = counts.indptr[start : start + 5001]
        sl = slice(ptr[0], ptr[-1])
        f = counts.data[sl]
        f[:] = (
            idf[counts.indices[sl]]
            * 2.2
            * f
            / (f + np.repeat(denom[start : start + len(ptr) - 1], np.diff(ptr)))
        )
    sparse.save_npz(path / "bm25", counts.tocsc(), compressed=False)
    (path / "lex.version").write_text((path / "manifest.json").read_text())


def ranked(scores, allowed, depth):
    ids = np.flatnonzero((scores > 0) & allowed)
    if len(ids) > depth:
        threshold = np.partition(scores[ids], -depth)[-depth]
        ids = ids[scores[ids] >= threshold]
    return ids[np.argsort(-scores[ids], kind="stable")[:depth]].tolist()


def fuse(lists):
    out = {}
    for order in lists:
        for rank, i in enumerate(order, 1):
            out[i] = out.get(i, 0) + 1 / (60 + rank)
    return out


class Engine:
    def __init__(self, path):
        self.path = Path(path)
        manifest = (self.path / "manifest.json").read_text()
        self.meta = json.loads(manifest)
        if (
            not (self.path / "lex.version").exists()
            or (self.path / "lex.version").read_text() != manifest
        ):
            build_lex(self.path)
        self.docs = [json.loads(line) for line in (self.path / "docs.jsonl").open()]
        self.by_id = {d["id"]: i for i, d in reversed(list(enumerate(self.docs)))}
        self.terms = json.loads((self.path / "terms.json").read_text())
        self.cv = CountVectorizer(
            vocabulary=self.terms, token_pattern=TOKEN, dtype=np.float32
        )
        self.idf = np.load(self.path / "idf.npy")
        self.matrices = {}
        self.current = np.array([not d["replaced"] for d in self.docs])
        self.years = np.array([d["year"] for d in self.docs])
        self.status = np.array([d["status"] for d in self.docs], dtype=object)
        self.lock = threading.RLock()
        self.neural = None

    def methods(self):
        methods = LEX.copy()
        if Path("data/colbert/model.safetensors").exists():
            methods.append("colbert")
        version = self.path / "splade.version"
        if (
            version.exists()
            and version.read_text() == self.meta["sha256"]
            and Path("data/splade/pytorch_model.bin").exists()
        ):
            methods += ["splade", "rrf"]
            if "colbert" in methods:
                methods.append("hybrid")
                if Path("reports/tuning.json").exists():
                    methods.append("tuned")
        return methods

    def score(self, method, q):
        if method == "splade":
            x, terms = self.neural.sparse_query(q)
        else:
            x = self.cv.transform([q])
            if method == "tfidf":
                x.data *= self.idf[x.indices]
            if method != "bm25":
                normalize(x, copy=False)
            terms = self.terms
        if method not in self.matrices:
            self.matrices[method] = sparse.load_npz(self.path / (method + ".npz"))
        sub = self.matrices[method][:, x.indices]
        scores = sub @ x.data

        def explain(i):
            weights = sub.getrow(i).toarray().ravel() * x.data
            return [
                [terms[x.indices[j]], float(weights[j])]
                for j in np.argsort(-weights)[:10]
                if weights[j] > 0
            ]

        return scores, explain

    def search(
        self,
        q,
        method="bm25",
        k=10,
        depth=50,
        current=False,
        since=0,
        status="",
        lookup=True,
    ):
        start = time.perf_counter()
        with self.lock:
            if method not in self.methods():
                raise ValueError("Method unavailable. Check model and index setup.")
            allowed = self.years >= since
            if current:
                allowed &= self.current
            if status:
                allowed &= self.status == status
            match = re.fullmatch(r"(?i)\s*(?:rfc[ -]*)?0*(\d+)\s*", q)
            exact = lookup and match
            sources = {}
            align = {}
            settings = None
            if method == "tuned":
                settings = json.loads(Path("reports/tuning.json").read_text())[
                    "selected"
                ]
                depth = settings["depth"]
            depth = max(k, depth)
            if exact:
                i = self.by_id.get("RFC" + match[1])
                order = [i] if i is not None and allowed[i] else []
                scores = {i: 1}
            else:
                if method not in LEX and self.neural is None:
                    from neural import Neural

                    self.neural = Neural(self.path)
                base = (
                    ["bm25", "splade"]
                    if method in ("rrf", "hybrid", "tuned")
                    else ["bm25" if method == "colbert" else method]
                )
                orders = []
                for name in base:
                    scores, explain = self.score(name, q)
                    order = ranked(scores, allowed, depth)
                    orders.append(order)
                    sources[name] = (
                        scores,
                        explain,
                        {i: r for r, i in enumerate(order, 1)},
                    )
                if settings:
                    order, first = pool(
                        orders, depth, settings["offset"], settings["splade_weight"]
                    )
                    scores = first
                elif len(base) > 1:
                    scores = fuse(orders)
                    order = sorted(scores, key=scores.get, reverse=True)[:depth]
                if method in ("hybrid", "colbert", "tuned") and order:
                    scores, align = self.neural.rerank(
                        q, order, self.docs, self.meta["sha256"]
                    )
                    if settings:
                        late = scores
                        order, scores = blend(
                            order,
                            first,
                            late,
                            settings["offset"],
                            settings["late_weight"],
                        )
                    else:
                        order = sorted(order, key=scores.get, reverse=True)
            hits = []
            seen = set()
            for i in order:
                d = self.docs[i]
                if d["id"] in seen:
                    continue
                seen.add(d["id"])
                parts = {
                    name: dict(rank=ranks.get(i), score=float(vals[i]), terms=fn(i))
                    for name, (vals, fn, ranks) in sources.items()
                }
                if settings and not exact:
                    parts["maxsim"] = dict(
                        score=late[i],
                        rank=sorted(late, key=late.get, reverse=True).index(i) + 1,
                        terms=[],
                    )
                hits.append(
                    dict(
                        **d,
                        score=float(scores[i]),
                        evidence=parts,
                        alignments=align.get(i, []),
                    )
                )
                if len(hits) >= k:
                    break
            return dict(
                method="lookup" if exact else method,
                ms=round((time.perf_counter() - start) * 1000, 2),
                hits=hits,
                settings=settings,
            )


if __name__ == "__main__":
    import sys

    e = Engine(sys.argv[1] if len(sys.argv) > 1 else "data/catalog")
    for m in LEX:
        print(
            m, [(h["id"], h["score"]) for h in e.search("QUIC transport", m, 3)["hits"]]
        )
