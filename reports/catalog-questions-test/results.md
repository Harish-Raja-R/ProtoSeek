# ProtoSeek retrieval comparison

Profile **catalog** · 9,886 rows · 49 queries · candidate depth 50

Source split `data/questions-test.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| SPLADE | 0.6720 | 0.6217 | 0.8793 | 0.9184 | 0.5102 | 31.93 | 51.55 |
| Tuned hybrid | 0.6470 | 0.6086 | 0.8520 | 0.8980 | 0.4694 | 57.99 | 74.46 |
| BM25 → ColBERTv2 | 0.6426 | 0.5974 | 0.8724 | 0.9184 | 0.4694 | 34.20 | 44.60 |
| RRF → ColBERTv2 | 0.6348 | 0.5932 | 0.8520 | 0.8980 | 0.4694 | 55.83 | 71.95 |
| BM25 + SPLADE (RRF) | 0.6342 | 0.5638 | 0.8929 | 0.9388 | 0.5918 | 30.37 | 41.52 |
| BM25 | 0.6041 | 0.5352 | 0.8588 | 0.9184 | 0.6122 | 0.55 | 0.60 |
| TF-IDF | 0.5977 | 0.5403 | 0.8622 | 0.9388 | 0.5510 | 0.63 | 0.85 |
| Count cosine | 0.5069 | 0.4569 | 0.7092 | 0.7755 | 0.3469 | 0.76 | 0.92 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0908 nDCG@10 (-0.1787 to -0.0105)
* BM25 +0.0064 nDCG@10 (-0.0519 to +0.0648)
* SPLADE +0.0743 nDCG@10 (-0.0111 to +0.1515)
* BM25 + SPLADE (RRF) +0.0365 nDCG@10 (-0.0350 to +0.1052)
* BM25 → ColBERTv2 +0.0449 nDCG@10 (-0.0398 to +0.1244)
* RRF → ColBERTv2 +0.0371 nDCG@10 (-0.0495 to +0.1203)
* Tuned hybrid +0.0493 nDCG@10 (-0.0342 to +0.1283)

## Scope

The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.

Tuned hybrid uses the [development grid winner](../tuning.json). Other methods use the depth in the header.
