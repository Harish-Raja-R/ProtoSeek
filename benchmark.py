"""Convert Hatoum's CC BY 4.0 Supersede-Bench RFC snapshot to ProtoSeek rows."""

from pathlib import Path
import hashlib, json


def convert():
    dest = Path("data/benchmark")
    dest.mkdir(exist_ok=True)
    rows = []
    for line in open("data/benchmark.jsonl"):
        d = json.loads(line)
        row = dict(
            id=d["doc_id"],
            title=d["title"],
            year=d["year"] or 0,
            status=d["status"],
            updates=d["updates"],
            updated_by=d["updated_by"],
            replaced=d["obsoleted_by"],
            section="Abstract",
            body=d["abstract"] or "",
        )
        rows.append(json.dumps(row, ensure_ascii=False) + "\n")
    if len(rows) != 9852:
        raise ValueError("Unexpected benchmark size")
    raw = "".join(rows).encode()
    (dest / "docs.jsonl").write_bytes(raw)
    (dest / "manifest.json").write_text(
        json.dumps(
            dict(
                mode="benchmark",
                rows=len(rows),
                sha256=hashlib.sha256(raw).hexdigest(),
                metadata_fallback=[],
            )
        )
    )


if __name__ == "__main__":
    convert()
