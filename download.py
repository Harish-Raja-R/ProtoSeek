import hashlib
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def fetch(name, repo, rev, file):
    dst = Path("data") / name / file
    dst.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{repo}/resolve/{rev}/{file}?download=true"

    def curl(*args):
        return subprocess.check_output(["curl", "-fsS", "--retry", "4", *args, url])

    if file.endswith((".json", ".txt")):
        dst.write_bytes(curl("-L"))
        return
    headers = curl("-I").decode().lower()
    size = int(re.search(r"x-linked-size: (\d+)", headers)[1])
    sha = re.search(r'x-linked-etag: "([0-9a-f]+)"', headers)[1]

    def valid(p):
        with p.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == sha

    if dst.exists() and valid(dst):
        return
    tmp = dst.with_suffix(".tmp")
    step = 8000000

    def chunk(start):
        end = min(start + step, size)
        path = Path(f"{dst}.{start}")
        if not path.exists() or path.stat().st_size != end - start:
            curl("-L", "-r", f"{start}-{end - 1}", "-o", str(path))
        return path

    with ThreadPoolExecutor(6) as pool, tmp.open("wb") as out:
        parts = list(pool.map(chunk, range(0, size, step)))
        for part in parts:
            out.write(part.read_bytes())
    if not valid(tmp):
        raise ValueError("Checksum failed")
    tmp.replace(dst)
    for part in parts:
        part.unlink()
    print(name, "verified", flush=True)


def model(args):
    for file in ("config.json", "vocab.txt", args[-1]):
        fetch(*args[:-1], file)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        list(
            pool.map(
                model,
                [
                    (
                        "colbert",
                        "colbert-ir/colbertv2.0",
                        "c1e84128e85ef755c096a95bdb06b47793b13acf",
                        "model.safetensors",
                    ),
                    (
                        "splade",
                        "naver/splade-cocondenser-ensembledistil",
                        "49cf4c7b0db5b870a401ddf5e2669993ef3699c7",
                        "pytorch_model.bin",
                    ),
                ],
            )
        )
