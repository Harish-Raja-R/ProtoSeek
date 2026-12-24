"""Create a Markdown comparison from the evaluation output."""

from pathlib import Path
import json
import sys

labels = {
    "tuned": "Tuned hybrid",
    "count": "Count cosine",
    "tfidf": "TF-IDF",
    "bm25": "BM25",
    "splade": "SPLADE",
    "rrf": "BM25 + SPLADE (RRF)",
    "colbert": "BM25 → ColBERTv2",
    "hybrid": "RRF → ColBERTv2",
}


def report(folder):
    root = Path(folder)
    data = json.loads((root / "summary.json").read_text())
    methods = data["methods"]
    lines = [
        "# ProtoSeek retrieval comparison",
        "",
        f"Profile **{data['snapshot']['mode']}** · {data['snapshot']['rows']:,} rows · {data['count']:,} queries · candidate depth {data['depth']}",
        "",
        f"Source split `{data['queries']}`. Missing current target IDs: {len(data['missing_targets'])}.",
        "",
        "| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in sorted(methods.items(), key=lambda p: -p[1]["ndcg10"]):
        lines.append(
            "| "
            + labels[name]
            + " | "
            + " | ".join(
                f"{row[k]:.4f}"
                for k in ["ndcg10", "mrr10", "recall10", "current10", "stale1"]
            )
            + f" | {row['p50_ms']:.2f} | {row['p95_ms']:.2f} |"
        )
    lines += [
        "",
        "## Paired differences from TF-IDF",
        "",
        "The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.",
        "",
    ]
    for name, row in methods.items():
        if "ndcg_delta_vs_tfidf_ci95" in row:
            lo, hi = row["ndcg_delta_vs_tfidf_ci95"]
            lines.append(
                f"* {labels[name]} {row['ndcg10'] - methods['tfidf']['ndcg10']:+.4f} nDCG@10 ({lo:+.4f} to {hi:+.4f})"
            )
    lines += [
        "",
        "## Scope",
        "",
        "The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.",
        "",
        "Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.",
    ]
    if "community" in data["queries"]:
        lines[lines.index("## Scope") + 2] = (
            "Accepted Network Engineering answers supply positive RFC citations. Hit@10 tests whether a cited RFC appears. Other relevant documents may be uncited. No stale labels are available."
        )
        lines = [
            line.replace("Current@10", "Hit@10")
            .replace("Stale@1 ↓", "Stale@1")
            .replace("RFC families", "questions")
            for line in lines
        ]
        for i, line in enumerate(lines):
            if line.startswith("| ") and "Hit@" not in line:
                cells = line.split("|")
                cells[6] = " — "
                lines[i] = "|".join(cells)
    if "tuned" in methods:
        lines += [
            "",
            "Tuned hybrid uses the [development grid winner](../tuning.json). Other methods use the depth in the header.",
        ]
    (root / "results.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        report(folder)
