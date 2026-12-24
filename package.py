"""Create a release containing source, results, and paper without model or corpus redistribution."""

from pathlib import Path
import zipfile

target = Path("output/ProtoSeek-research.zip")
target.parent.mkdir(exist_ok=True)
paths = [
    "*.py",
    "*.md",
    "*.sh",
    "static/*",
    "reports/**/*.json",
    "reports/**/*.md",
    "reports/**/*.jsonl",
    "output/pdf/ProtoSeek.pdf",
    ".github/workflows/tests.yml",
    ".gitignore",
    "index.html",
    "Makefile",
    "question_ids.json",
    "pyproject.toml",
    "uv.lock",
]
files = {f for pat in paths for f in Path(".").glob(pat) if f.is_file()}
assert Path("MANUSCRIPT.md") in files and Path("output/pdf/ProtoSeek.pdf") in files
with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for f in sorted(files):
        z.write(f, "ProtoSeek/" + str(f))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    print(len(z.namelist()), target)
