import json
from pathlib import Path

import numpy as np
import pytest

from corpus import passages
from evaluate import bootstrap, metrics
from search import LEX, Engine, fuse, ranked


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    path = tmp_path_factory.mktemp("index")
    rows = [
        ("RFC1", "Old QUIC", 1980, ["RFC2"]),
        ("RFC2", "QUIC transport", 2021, []),
        ("RFC2", "QUIC streams", 2021, []),
        ("RFC3", "IPv6", 2000, []),
    ]
    docs = [
        dict(
            id=i,
            title=t,
            year=y,
            replaced=r,
            section="Abstract",
            body="",
            status="STANDARD",
        )
        for i, t, y, r in rows
    ]
    (path / "docs.jsonl").write_text("".join(json.dumps(d) + "\n" for d in docs))
    (path / "manifest.json").write_text('{"sha256":"fixture"}')
    return Engine(path)


@pytest.mark.parametrize("method", LEX)
def test_lexical(engine, method):
    hits = engine.search("QUIC transport", method)["hits"]
    assert [x["id"] for x in hits] == ["RFC2", "RFC1"]
    for hit in hits:
        terms = hit["evidence"][method]["terms"]
        assert sum(w for t, w in terms) == pytest.approx(hit["score"])
    assert engine.search("unseen", method)["hits"] == []
    assert len(engine.search("QUIC", method, current=True)["hits"]) == 1
    assert engine.search("QUIC", method, since=2022)["hits"] == []


def test_lookup(engine):
    assert engine.search("RFC 001")["hits"][0]["replaced"] == ["RFC2"]
    assert not engine.search("1", current=True)["hits"]
    assert not engine.search("RFC 123")["hits"]
    with pytest.raises(ValueError):
        engine.search("text", "invented")


def test_fusion():
    scores = fuse([[1, 2], [3, 2]])
    assert scores[2] == pytest.approx(2 / 62)
    assert ranked(np.ones(8), np.ones(8, dtype=bool), 3) == [0, 1, 2]


def test_sections():
    chunks = list(passages("1.  First\n" + "one " * 130 + "\n2.1.  Second\nnext"))
    assert chunks[-1] == ("2.1.  Second", "next")
    assert len(chunks[1][1].split()) == 45


def test_metrics():
    row = metrics(["old", "new"], ["new"], ["old"])
    assert row["stale1"] == 1 and row["mrr10"] == 0.5
    assert row["ndcg10"] == pytest.approx(1 / np.log2(3))
    assert bootstrap([1, 1], [0, 0], ["a", "b"]) == [1, 1]


@pytest.mark.skipif(
    not Path("data/catalog/docs.jsonl").exists(), reason="run corpus.py"
)
def test_api():
    from fastapi.testclient import TestClient

    from app import app

    with TestClient(app) as c:
        assert c.get("/").status_code == 200
        assert c.get("/api/search?q=RFC793").json()["hits"][0]["replaced"] == [
            "RFC9293"
        ]
        assert c.get("/api/search?q=TLS&k=0").status_code == 422
        assert c.get("/api/search?q=TLS&method=bad").status_code == 400


@pytest.mark.skipif(
    not Path("data/catalog/splade.version").exists(),
    reason="requires checkpoints and index",
)
def test_neural():
    e = Engine("data/catalog")
    hit = e.search("QUIC streams", "hybrid", depth=10)["hits"][0]
    assert hit["alignments"] and hit["evidence"]["splade"]["score"] > 0
    assert np.isfinite(hit["score"])
    assert [pair[0] for pair in hit["alignments"]] == ["qui", "##c", "streams"]


def test_tuning():
    from tuning import pool, blend

    order, first = pool([[0, 1], [1, 0]], 2, 60, 0.75)
    assert order == [1, 0]
    assert first[1] == pytest.approx(0.75 / 61 + 0.25 / 62)
    final, scores = blend(order, first, {0: 5.0, 1: 3.0}, 60, 0.75)
    assert final == [0, 1] and scores[0] > scores[1]


@pytest.mark.skipif(
    not Path("reports/tuning.json").exists()
    or not Path("data/catalog/splade.version").exists(),
    reason="requires tuned neural models",
)
def test_tuned():
    e = Engine("data/catalog")
    r = e.search("HTTP semantics", "tuned")
    assert r["hits"]
    t = r["settings"]
    for h in r["hits"]:
        a = t["splade_weight"]
        b = t["late_weight"]
        rank = lambda m: h["evidence"][m]["rank"]
        rr = lambda m: 1 / (t["offset"] + rank(m)) if rank(m) else 0
        expected = (1 - b) * ((1 - a) * rr("bm25") + a * rr("splade")) + b * rr(
            "maxsim"
        )
        assert h["score"] == pytest.approx(expected)


def test_question_selection():
    if Path("question_ids.json").exists():
        ids = json.loads(Path("question_ids.json").read_text())
        assert len(ids) == len(set(ids.values())) == 100
