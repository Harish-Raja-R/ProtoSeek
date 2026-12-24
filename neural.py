"""Local inference for pinned BERT checkpoints. No remote model code."""

import functools
import json
import os
import string
import sys
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from scipy import sparse
from torch.nn import functional as F
from transformers import BertConfig, BertForMaskedLM, BertModel, BertTokenizerFast

from search import content


def device():
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class Neural:
    def __init__(self, path=None):
        self.path = path
        self.disk = None
        self.device = os.getenv("DEVICE", device())
        self.cache = {}
        self.limit = int(os.getenv("CACHE_DOCS", "1500"))

    @functools.cached_property
    def splade(self):
        tok = BertTokenizerFast(vocab_file="data/splade/vocab.txt")
        model = BertForMaskedLM.from_pretrained(
            "data/splade", local_files_only=True, weights_only=True
        )
        return (
            tok,
            model.eval().to(self.device),
            tok.convert_ids_to_tokens(list(range(len(tok)))),
        )

    @torch.inference_mode()
    def encode_sparse(self, texts, query=False):
        tok, model, _ = self.splade
        batch = tok(
            texts,
            padding=True,
            truncation=True,
            max_length=64 if query else 256,
            return_tensors="pt",
        ).to(self.device)
        logits = model(**batch).logits
        logits.masked_fill_(batch.attention_mask.unsqueeze(-1) == 0, -1e4)
        weights = torch.log1p(F.relu(logits.amax(dim=1)))
        if query:
            return sparse.csr_matrix(weights.cpu().numpy())
        vals, ids = weights.topk(256, dim=1)
        matrix = sparse.csr_matrix(
            (
                vals.cpu().numpy().flatten(),
                ids.cpu().numpy().flatten(),
                np.arange(len(texts) + 1) * 256,
            ),
            shape=weights.shape,
        )
        matrix.eliminate_zeros()
        return matrix

    def sparse_query(self, q):
        return self.encode_sparse([q], True), self.splade[2]

    @functools.cached_property
    def colbert(self):
        tok = BertTokenizerFast(vocab_file="data/colbert/vocab.txt")
        state = load_file("data/colbert/model.safetensors")
        model = BertModel(BertConfig.from_json_file("data/colbert/config.json"))
        model.load_state_dict(
            {
                k[5:]: v
                for k, v in state.items()
                if k.startswith("bert.") and not k.endswith("position_ids")
            }
        )
        punct = set(tok.convert_tokens_to_ids(list(string.punctuation)))
        return (
            tok,
            model.eval().to(self.device),
            state["linear.weight"].to(self.device),
            punct,
        )

    @torch.inference_mode()
    def encode_colbert(self, texts, query=False):
        tok, model, proj, punct = self.colbert
        batch = tok(
            [". " + t for t in texts],
            truncation=True,
            max_length=32 if query else 180,
            padding="max_length" if query else True,
            return_tensors="pt",
        )
        ids = batch.input_ids
        ids[:, 1] = tok.convert_tokens_to_ids("[unused0]" if query else "[unused1]")
        if query:
            ids[ids == 0] = tok.mask_token_id
        labels = ids.tolist()
        states = model(**batch.to(self.device)).last_hidden_state
        vecs = F.normalize(F.linear(states, proj), dim=-1).cpu()
        rows = []
        for vec, row in zip(vecs, labels):
            keep = [j for j, t in enumerate(row) if query or (t and t not in punct)]
            rows.append((vec[keep], tok.convert_ids_to_tokens([row[j] for j in keep])))
        return rows

    @torch.inference_mode()
    def rerank(self, q, order, docs, version):
        query, query_labels = self.encode_colbert([q], True)[0]
        vectors = {
            i: self.cache[version, i] for i in order if (version, i) in self.cache
        }
        missing = [i for i in order if i not in vectors]
        if self.path:
            prefix = str(self.path / ("colbert-" + version))
            if self.disk is None and Path(prefix + ".npy").exists():
                self.disk = (
                    np.load(prefix + ".npy", mmap_mode="r"),
                    np.load(prefix + ".ids.npy", mmap_mode="r"),
                )
            if self.disk is not None:
                tensor, ids = self.disk
                for i in missing:
                    row = ids[i]
                    labels = self.colbert[0].convert_ids_to_tokens(
                        row[row != 0].tolist()
                    )
                    vectors[i] = (
                        torch.from_numpy(tensor[i, : len(labels)].astype("float32")),
                        labels,
                    )
                missing = []
        for start in range(0, len(missing), 16):
            group = missing[start : start + 16]
            for i, pair in zip(
                group, self.encode_colbert([content(docs[j]) for j in group])
            ):
                vectors[i] = self.cache[version, i] = pair
        while len(self.cache) > max(0, self.limit):
            self.cache.pop(next(iter(self.cache)))
        scores, align = {}, {}
        for i, (vec, tokens) in vectors.items():
            best, idx = (query @ vec.T).max(dim=1)
            scores[i] = best.sum().item()
            align[i] = [
                [t, tokens[idx[j]], best[j].item()]
                for j, t in enumerate(query_labels)
                if t not in {"[CLS]", "[SEP]", "[MASK]", "[unused0]"}
            ]
        return scores, align


def index(path):
    path = Path(path)
    version = json.loads((path / "manifest.json").read_text())["sha256"]
    parts = path / ("shards-" + version)
    parts.mkdir(exist_ok=True)
    encoder = Neural()
    batch = int(os.getenv("BATCH", "8"))
    from itertools import islice

    files = []
    with (path / "docs.jsonl").open() as stream:
        while lines := list(islice(stream, 256)):
            part = parts / f"{len(files)}.npz"
            files.append(part)
            if part.exists():
                continue
            texts = [content(json.loads(line)) for line in lines]
            order = np.argsort([len(t) for t in texts])
            matrix = sparse.vstack(
                [
                    encoder.encode_sparse([texts[i] for i in order[j : j + batch]])
                    for j in range(0, len(lines), batch)
                ]
            )
            sparse.save_npz(parts / "tmp.npz", matrix[np.argsort(order)])
            (parts / "tmp.npz").replace(part)
            print(len(files), encoder.device, flush=True)
    sparse.save_npz(
        path / "pending.npz",
        sparse.vstack([sparse.load_npz(f) for f in files], format="csc"),
        compressed=False,
    )
    (path / "pending.npz").replace(path / "splade.npz")
    (path / "splade.version").write_text(version)


if __name__ == "__main__":
    index(sys.argv[1] if len(sys.argv) > 1 else "data/catalog")
