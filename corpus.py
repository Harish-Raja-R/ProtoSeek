import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path("data")


def records(path):
    root = ET.parse(path).getroot()
    for el in root.iter():
        el.tag = el.tag.split("}")[-1]
    for item in root.findall("rfc-entry"):

        def value(key):
            return " ".join((item.findtext(key) or "").split())

        def links(key):
            return [x.text for x in item.findall(key + "/doc-id")]

        yield dict(
            id=value("doc-id"),
            title=value("title"),
            year=int(value("date/year") or 0),
            status=value("current-status"),
            replaced=links("obsoleted-by"),
            updates=links("updates"),
            updated_by=links("updated-by"),
            abstract=" ".join(
                " ".join(x.itertext()) for x in item.findall("abstract/p")
            ),
        )


def passages(text):
    section = "Introduction"
    words = []
    for line in text.splitlines():
        if re.search(r"\[Page \d+\]|^RFC\s+\d+", line):
            continue
        if re.match(r"^\d+(?:\.\d+)*\.?\s+\S", line) and "...." not in line:
            if words:
                yield section, " ".join(words)
            section, words = line.strip(), []
        else:
            words.extend(line.split())
        while len(words) >= 105:
            yield section, " ".join(words[:105])
            words = words[85:]
    if words:
        yield section, " ".join(words)


def build(mode):
    dest = DATA / mode
    dest.mkdir(parents=True, exist_ok=True)
    missing = []
    total = 0
    tmp = dest / "docs.tmp"
    with tmp.open("w") as out:
        for doc in records(DATA / "index.xml"):
            chunks = []
            if mode == "full":
                path = DATA / "text" / (doc["id"].lower() + ".txt")
                if path.exists():
                    chunks = list(passages(path.read_text(errors="replace")))
                if not chunks:
                    missing.append(doc["id"])
            if not chunks:
                chunks = [("Abstract", doc["abstract"])]
            for section, body in chunks:
                row = {**doc, "section": section, "body": body}
                del row["abstract"]
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                total += 1
    with tmp.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    tmp.replace(dest / "docs.jsonl")
    manifest = dict(mode=mode, rows=total, sha256=digest, metadata_fallback=missing)
    (dest / "manifest.json").write_text(json.dumps(manifest))
    print(mode, total, digest, len(missing), "fallbacks")


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    if "sync" in sys.argv:
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "https://www.rfc-editor.org/rfc-index.xml",
                "-o",
                "data/index.tmp",
            ],
            check=True,
        )
        ET.parse(DATA / "index.tmp")
        (DATA / "index.tmp").replace(DATA / "index.xml")
    if "mirror" in sys.argv:
        subprocess.run(
            ["rsync", "-az", "rsync.rfc-editor.org::rfcs-text-only", "data/text/"],
            check=True,
        )
    build("full" if "full" in sys.argv else "catalog")
