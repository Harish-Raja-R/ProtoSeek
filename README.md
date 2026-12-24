# ProtoSeek

Explainable hybrid retrieval of network protocol standards with SPLADE and ColBERTv2, compared with TF-IDF and raw-count vector space retrieval.

[Live search](https://protoseek-rfc-lab.netlify.app/) · [Research plan](PLAN.md) · [Reproduction guide](REPRODUCE.md) · [Deployment](deploy/README.md)

The hosted catalog searches titles and abstracts with quantized neural models. The local research results cover [version retrieval](reports/benchmark-test/results.md), [change-aware questions](reports/catalog-questions-test/results.md) and [community questions](reports/catalog-community/results.md). Full-text SPLADE indexing and passage evaluation are in progress.

## Run locally

Use Python 3.11 or 3.12, uv, make, curl and rsync on macOS or Linux. Run commands from the project root. With the prepared workspace use `make run` and visit http://127.0.0.1:8765. Set PORT=8766 if needed. A fresh checkout can be prepared with these commands.

```sh
make all
make cache
make run
```

For a quick lexical-only setup use `uv sync --frozen` followed by `make sync lexical run`. For the neural upgrade stop the server and run `make setup models neural cache test`. The model downloader checks SHA-256 against the pinned Hugging Face weight files and resumes completed parts. The optional cache stores ColBERT document vectors as float16 for faster repeated searches. Without it the app encodes candidates on demand. Restart after rebuilding any index. Do not rebuild an index while serving it.

Search for an RFC number, acronym, or question. Select a method, publication status, minimum publication year and whether to exclude obsoleted documents. Expand a result for score components, follow version links, or export the ranked results as JSON. The URL retains the settings. Numeric queries perform exact lookup. Hide obsoleted excludes only documents with replacement links, so historic or informational material may still appear. Check the source and errata before using a result as protocol guidance.

```sh
curl 'http://127.0.0.1:8765/api/search?q=HTTP%2F3&method=hybrid&current=true&depth=50&k=5'
curl http://127.0.0.1:8765/api/info
```

Interactive API docs at /docs. The service binds to loopback, serializes inference to limit memory use, and has no authentication. It is intended for local research.

## Three corpus profiles

* **data/catalog** uses the [RFC Editor XML index](https://www.rfc-editor.org/rfc-index.xml). Each document combines RFC ID, title and available abstract. Earlier RFCs can lack abstracts. This is the default.
* **data/benchmark** uses the frozen [Supersede-Bench RFC corpus by Hatoum](https://huggingface.co/datasets/hatoum/supersede-rfc) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapter renames fields and selects ID, title and abstract for ranking. Run `make benchmark` to download the pinned data and prepare lexical indexes.
* **data/full** uses the [RFC Editor text mirror](https://www.rfc-editor.org/series/rfc-download/). Run `make full` after sync. The parser removes common page headers, detects numbered headings heuristically and creates 105-word windows with 20-word overlap. It falls back to metadata for missing or empty files. Its manifest lists these RFCs. Text may contain tables of contents or boilerplate. Offsets and original formatting are not preserved.

For a nondefault profile append `INDEX=data/benchmark` or `INDEX=data/full` to make targets neural, cache, run and evaluate. Each profile needs its own indexes. Build lexical first. Full-text neural indexing can take many hours. SPLADE checkpoints every 256 passages. The optional ColBERT cache uses about 47 KB per passage. Set BATCH=4 to reduce working memory or DEVICE=cpu to override automatic CUDA or Apple MPS selection. Use CACHE_DOCS to bound the in-memory ColBERT cache. Retain data locally and respect [RFC rights and notices](https://trustee.ietf.org/license-info/) and checkpoint licenses before redistribution.

## Ranking and explanations

| Method | Computation |
|---|---|
| count | Cosine similarity of raw word-frequency vectors |
| tfidf | Cosine with smoothed IDF, log((1+N)/(1+df))+1 |
| bm25 | Positive Robertson IDF, k1 1.2, b 0.75, repeated query terms counted |
| splade | [SPLADE ensemble-distilled CoCondenser](https://huggingface.co/naver/splade-cocondenser-ensembledistil), maximum log(1+ReLU(logit)) over nonpadding positions, top 256 document dimensions, sparse dot product |
| rrf | Add 1/(60+rank) from each BM25 and SPLADE candidate list |
| colbert | BM25 candidates reranked by [ColBERTv2](https://huggingface.co/colbert-ir/colbertv2.0) |
| hybrid | RRF candidates reranked by ColBERTv2 |

Lexical methods lowercase Unicode word tokens and split punctuation. Neural token budgets include special tokens. SPLADE uses 64 query and 256 document tokens. ColBERT uses 32 query positions with mask augmentation and up to 180 document positions. It sums each normalized query vector's maximum dot product with normalized document vectors after punctuation removal. The implementation uses local BERT weights and projection, without PLAID compression or exhaustive collection-wide ColBERT ranking. First-stage misses cannot be recovered. A passage may be truncated. Candidate depth defaults to 50, with duplicate RFCs removed after ranking, so fewer than k documents may appear.

Explanations show up to ten actual term products per source, including learned expansion terms. ColBERT shows nearest document tokens for visible query tokens. Special and mask tokens also contribute to the score. Highlighting is literal. Scores across methods have different scales. Explanations show how the model ranked text and cannot establish factual correctness.

## Reproduce the comparison

```sh
make benchmark
make neural cache INDEX=data/benchmark
make evaluate INDEX=data/benchmark
make evaluate INDEX=data/benchmark SPLIT=test
```

For lexical-only runs append `METHODS="tfidf count bm25"`. For ablations vary the depth with `.venv/bin/python evaluate.py --index data/benchmark --depth 20 --methods tfidf splade rrf colbert hybrid --out reports/depth20`. Use separate output directories. Each run writes a summary and per-query JSONL. A custom judgment file uses one JSON object per line with qid, text, current (list of relevant RFC IDs), optional stale and optional component for grouped resampling. The evaluator uses binary relevance.

The supplied version queries test recovery of current successors from older titles. They do not measure general question answering. No automatic ID lookup, recency adjustment or obsolescence filter is applied in evaluation. MRR@10 considers the first relevant result. Recall@10 measures the fraction of relevant RFCs found. Current@10 measures whether any was found. Stale@1 counts a known obsolete top hit. nDCG@10 discounts lower ranks. Confidence intervals resample connected RFC families 2,000 times with seed 42. Timings cover local search and explanations after a warm-up, excluding network and startup. Record hardware, active cache, cold-start cost and model build times for deployment decisions.

See [PLAN.md](PLAN.md) for the protocol-specific relevance study. No expert judgments are included. All queries, weights, indexes and generated results stay local. The repository ignores raw datasets and large model artifacts.

## Prepared workspace

The initial catalog has 9,886 RFCs. Start the catalog with `make run` and the full-text service in a separate terminal with `make run INDEX=data/full PORT=8766`. The first provides all seven methods. The second initially provides three lexical methods and BM25 followed by ColBERTv2 on demand. Its 850,525 rows include seven metadata fallbacks (RFCs 8, 9, 51, 418, 500, 530 and 598). To add learned sparse passage retrieval stop the second service, run `make neural INDEX=data/full`, then restart it. The optional dense token cache for this profile needs approximately 40 GB. The supplied results cover titles and abstracts only.

* [Frozen benchmark test comparison](reports/benchmark-test/results.md)
* [Frozen benchmark development comparison](reports/benchmark-dev/results.md)
* [Live catalog development comparison](reports/catalog-dev/results.md)

All reported neural comparisons fix the candidate depth at 50 and use the precomputed ColBERT cache. No hyperparameter sweep or fine-tuning was used to select these runs. Machine timings include concurrent local indexing or other experiments during parts of the run.

## Interactive explorer

Select a protocol on the satellite orbit for an exact lookup, or press / to focus search. The sliders beside the search field open the retrieval and publication filters. Use **Compare rankings** after a text search to inspect the union of two result lists. The base column is the original method and the other column is the selected comparison. Exact RFC lookups bypass retrieval and have no comparison. The Research drawer shows the frozen version benchmark.

Bookmarks, up to twelve recent searches and the theme preference are saved only in this browser's local storage, separately for each origin. Remove individual history entries or clear the list from Recent searches. Switch between Orbit and Signal in the footer, or pause movement. The explorer respects the system's reduced-motion preference. Fonts, illustration, animations and chart data are served locally.
