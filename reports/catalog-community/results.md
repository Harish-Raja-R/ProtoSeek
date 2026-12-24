# ProtoSeek retrieval comparison

Profile **catalog** · 9,886 rows · 100 queries · candidate depth 50

Source split `data/community.jsonl`. Missing current target IDs: 0.

| Method | nDCG@10 ↑ | MRR@10 ↑ | Recall@10 ↑ | Hit@10 ↑ | Stale@1 | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 + SPLADE (RRF) | 0.1021 | 0.1034 | 0.1579 | 0.2000 | — | 24.86 | 35.02 |
| TF-IDF | 0.0982 | 0.1037 | 0.1338 | 0.1800 | — | 0.48 | 0.64 |
| SPLADE | 0.0940 | 0.0895 | 0.1542 | 0.1900 | — | 23.34 | 36.85 |
| Tuned hybrid | 0.0918 | 0.0944 | 0.1363 | 0.1800 | — | 53.27 | 68.48 |
| RRF → ColBERTv2 | 0.0889 | 0.0896 | 0.1342 | 0.1700 | — | 49.55 | 69.52 |
| BM25 | 0.0884 | 0.0945 | 0.1404 | 0.1800 | — | 0.41 | 0.58 |
| BM25 → ColBERTv2 | 0.0813 | 0.0875 | 0.1142 | 0.1600 | — | 28.85 | 39.31 |
| Count cosine | 0.0715 | 0.0648 | 0.1180 | 0.1500 | — | 0.46 | 0.62 |

## Paired differences from TF-IDF

The 95% percentile intervals below resample questions 2,000 times. Intervals that include zero leave the direction of the difference uncertain. No correction for multiple comparisons was applied.

* Count cosine -0.0267 nDCG@10 (-0.0593 to +0.0026)
* BM25 -0.0099 nDCG@10 (-0.0332 to +0.0141)
* SPLADE -0.0042 nDCG@10 (-0.0442 to +0.0412)
* BM25 + SPLADE (RRF) +0.0039 nDCG@10 (-0.0227 to +0.0324)
* BM25 → ColBERTv2 -0.0169 nDCG@10 (-0.0502 to +0.0194)
* RRF → ColBERTv2 -0.0093 nDCG@10 (-0.0449 to +0.0296)
* Tuned hybrid -0.0064 nDCG@10 (-0.0414 to +0.0312)

## Scope

Accepted Network Engineering answers supply positive RFC citations. Hit@10 tests whether a cited RFC appears. Other relevant documents may be uncited. No stale labels are available.

Search timings include explanation generation after warm-up on Apple silicon. Other local work may affect timing. See [the machine-readable summary](summary.json) for hashes and [the project guide](../../README.md) for reproduction.

Tuned hybrid uses the [development grid winner](../tuning.json). Other methods use the depth in the header.
