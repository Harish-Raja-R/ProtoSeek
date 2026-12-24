# ProtoSeek retrieval comparison

Profile **catalog** · 9,886 rows · 735 queries · candidate depth 50

Source split `data/dev.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Current@10 ↑ | Stale@1 ↓ | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 → ColBERTv2 | 0.6530 | 0.6144 | 0.8405 | 0.8912 | 0.5469 | 27.93 | 35.13 |
| RRF → ColBERTv2 | 0.6527 | 0.6148 | 0.8400 | 0.8925 | 0.5469 | 19.47 | 53.17 |
| SPLADE | 0.6479 | 0.6147 | 0.8328 | 0.8952 | 0.5415 | 26.76 | 37.94 |
| BM25 + SPLADE (RRF) | 0.6085 | 0.5558 | 0.8433 | 0.8980 | 0.6054 | 25.23 | 32.12 |
| BM25 | 0.5710 | 0.5177 | 0.8173 | 0.8762 | 0.5973 | 0.38 | 0.58 |
| TF-IDF | 0.5572 | 0.5008 | 0.8102 | 0.8639 | 0.5891 | 0.44 | 0.63 |
| Count cosine | 0.5060 | 0.4555 | 0.7366 | 0.7878 | 0.5088 | 0.46 | 0.67 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample RFC families 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0512 nDCG@10 (-0.0727 to -0.0318)
* BM25 +0.0138 nDCG@10 (-0.0020 to +0.0296)
* SPLADE +0.0907 nDCG@10 (+0.0534 to +0.1295)
* BM25 + SPLADE (RRF) +0.0513 nDCG@10 (+0.0310 to +0.0728)
* BM25 → ColBERTv2 +0.0958 nDCG@10 (+0.0629 to +0.1299)
* RRF → ColBERTv2 +0.0955 nDCG@10 (+0.0618 to +0.1305)

## Scope

The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) version queries reward current successor RFCs. Labels are binary. The experiment includes superseded documents, disables exact ID shortcuts and uses the same corpus within each comparison. Results do not establish general protocol question relevance.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.
