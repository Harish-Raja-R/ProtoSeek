"""Optional fixed-width, memory-mapped ColBERT document cache."""

import json
import sys
from pathlib import Path

import numpy as np

from neural import Neural
from search import content


def build(root):
    path = Path(root)
    meta = json.loads((path / "manifest.json").read_text())
    encoder = Neural()
    target = path / ("colbert-" + meta["sha256"])
    tensor = np.lib.format.open_memmap(
        str(target) + ".tmp.npy", "w+", dtype="float16", shape=(meta["rows"], 180, 128)
    )
    ids = np.lib.format.open_memmap(
        str(target) + ".ids.tmp.npy", "w+", dtype="int32", shape=(meta["rows"], 180)
    )
    tok = encoder.colbert[0]
    from itertools import islice

    with (path / "docs.jsonl").open() as f:
        for start in range(0, meta["rows"], 16):
            docs = [content(json.loads(x)) for x in islice(f, 16)]
            for i, (vec, labels) in enumerate(encoder.encode_colbert(docs), start):
                tensor[i, : len(labels)] = vec.numpy()
                ids[i, : len(labels)] = tok.convert_tokens_to_ids(labels)
            if start % 512 == 0:
                print(start, flush=True)
    tensor.flush()
    ids.flush()
    Path(str(target) + ".ids.tmp.npy").replace(str(target) + ".ids.npy")
    Path(str(target) + ".tmp.npy").replace(str(target) + ".npy")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "data/catalog")
