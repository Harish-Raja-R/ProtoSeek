# ProtoSeek retrieval comparison

Profile **benchmark** · 9,852 rows · 1,511 queries · candidate depth 50

Source split `data/test.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 → ColBERTv2 | 0.6649 | 0.6127 | 0.8573 | 0.8835 | 0.5592 | 29.32 | 44.34 |
| RRF → ColBERTv2 | 0.6639 | 0.6115 | 0.8564 | 0.8822 | 0.5606 | 60.11 | 81.13 |
| Tuned hybrid | 0.6629 | 0.6096 | 0.8570 | 0.8822 | 0.5599 | 56.56 | 76.78 |
| SPLADE | 0.6548 | 0.5963 | 0.8657 | 0.8882 | 0.5612 | 24.12 | 36.22 |
| BM25 + SPLADE (RRF) | 0.5990 | 0.5260 | 0.8479 | 0.8749 | 0.6360 | 25.17 | 38.41 |
| BM25 | 0.5681 | 0.4934 | 0.8238 | 0.8471 | 0.5970 | 0.39 | 0.51 |
| TF-IDF | 0.5422 | 0.4641 | 0.8076 | 0.8312 | 0.5970 | 0.46 | 0.58 |
| Count cosine | 0.4852 | 0.4146 | 0.7348 | 0.7637 | 0.5447 | 0.46 | 0.61 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0569 nDCG@10 (-0.0718 to -0.0427)
* BM25 +0.0259 nDCG@10 (+0.0132 to +0.0386)
* SPLADE +0.1126 nDCG@10 (+0.0892 to +0.1358)
* BM25 + SPLADE (RRF) +0.0568 nDCG@10 (+0.0423 to +0.0718)
* BM25 → ColBERTv2 +0.1227 nDCG@10 (+0.1009 to +0.1426)
* RRF → ColBERTv2 +0.1218 nDCG@10 (+0.1000 to +0.1416)
* Tuned hybrid +0.1208 nDCG@10 (+0.0993 to +0.1405)

## Scope

The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.

Tuned hybrid uses the [development grid winner](../tuning.json). Other methods use the depth in the header.
