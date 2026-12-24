# ProtoSeek retrieval comparison

Profile **catalog** · 9,886 rows · 735 queries · candidate depth 50

Source split `data/dev.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 0.5710 | 0.5177 | 0.8173 | 0.8762 | 0.5973 | 0.31 | 0.40 |
| TF-IDF | 0.5572 | 0.5008 | 0.8102 | 0.8639 | 0.5891 | 0.36 | 0.47 |
| Count cosine | 0.5060 | 0.4555 | 0.7366 | 0.7878 | 0.5088 | 0.35 | 0.48 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0512 nDCG@10 (-0.0727 to -0.0318)
* BM25 +0.0138 nDCG@10 (-0.0020 to +0.0296)

## Scope

The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.
