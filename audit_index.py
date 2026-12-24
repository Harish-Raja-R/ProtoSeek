"""Verify alignment and numeric integrity before running full-text experiments."""

import hashlib, json
from pathlib import Path
from scipy import sparse
import numpy as np


def check(path):
    path = Path(path)
    meta = json.loads((path / "manifest.json").read_text())
    with (path / "docs.jsonl").open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == meta["sha256"]
    assert (path / "splade.version").read_text() == meta["sha256"]
    x = sparse.load_npz(path / "splade.npz")
    assert x.shape == (meta["rows"], 30522)
    x.check_format(full_check=True)
    for i in range(0, x.nnz, 1000000):
        a = x.data[i : i + 1000000]
        assert np.isfinite(a).all() and a.min() >= 0
    nnz = np.bincount(x.indices, minlength=x.shape[0])
    assert nnz.max() <= 256 and nnz.min() > 0
    with (path / "splade.npz").open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    result = dict(
        snapshot=meta,
        index_sha256=digest,
        dimensions=x.shape,
        nonzero=x.nnz,
        mean_terms=float(nnz.mean()),
        empty_rows=int((nnz == 0).sum()),
        size_bytes=(path / "splade.npz").stat().st_size,
    )
    Path("reports", path.name + "-audit.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        check(arg)
