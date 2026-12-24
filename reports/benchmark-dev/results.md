# ProtoSeek retrieval comparison

Profile **benchmark** · 9,852 rows · 735 queries · candidate depth 50

Source split `data/dev.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 → ColBERTv2 | 0.6530 | 0.6144 | 0.8405 | 0.8912 | 0.5469 | 10.59 | 15.80 |
| RRF → ColBERTv2 | 0.6527 | 0.6148 | 0.8400 | 0.8925 | 0.5469 | 15.45 | 22.67 |
| SPLADE | 0.6479 | 0.6147 | 0.8328 | 0.8952 | 0.5415 | 9.44 | 12.73 |
| BM25 + SPLADE (RRF) | 0.6086 | 0.5559 | 0.8433 | 0.8980 | 0.6054 | 7.47 | 9.44 |
| BM25 | 0.5711 | 0.5178 | 0.8173 | 0.8762 | 0.5973 | 0.42 | 0.64 |
| TF-IDF | 0.5577 | 0.5011 | 0.8116 | 0.8653 | 0.5891 | 0.46 | 0.68 |
| Count cosine | 0.5061 | 0.4556 | 0.7366 | 0.7878 | 0.5088 | 0.52 | 1.22 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0517 nDCG@10 (-0.0731 to -0.0322)
* BM25 +0.0133 nDCG@10 (-0.0024 to +0.0290)
* SPLADE +0.0902 nDCG@10 (+0.0530 to +0.1289)
* BM25 + SPLADE (RRF) +0.0509 nDCG@10 (+0.0309 to +0.0725)
* BM25 → ColBERTv2 +0.0953 nDCG@10 (+0.0622 to +0.1292)
* RRF → ColBERTv2 +0.0950 nDCG@10 (+0.0611 to +0.1299)

## Scope

The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.
