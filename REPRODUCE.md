# Reproduction and data provenance

Use the root directory on macOS or Linux with Python 3.12, uv, make, curl and rsync. The prepared workspace already contains the data. Use a separate checkout to refresh live data. Rebuilding against a newer catalog changes its hash. Stop local services before replacing indexes.

```sh
make setup sync lexical models neural cache
make benchmark
make neural cache INDEX=data/benchmark
make questions
make tune
make full
BATCH=12 make neural INDEX=data/full
make verify
make study
```

The main Makefile uses serial targets. Run without parallel make flags. Full indexing is resumable at 256-row boundaries. Do not run multiple writers for the same index. The reference experiment uses fp32 neural inference on Apple M6 MPS, BATCH=8 on metadata and BATCH=12 on passages. The optional metadata token cache uses fp16 vectors. Full-text reranking is on demand. Check disk space, energy settings and RAM before large runs. Compare data digests before comparing exact numbers. ZIP container timestamps can change binary file hashes even if vectors agree.

## Run artifacts

- The grid in reports/tuning.json contains all 81 configurations, the development hash and selected parameters. The trained model parameters are unchanged. Run tuning.py only against the frozen benchmark.
- Folder names identify the corpus and query set. Each summary includes corpus and query hashes. JSONL files give query-level IDs, order, relevance metrics and timing. publication.py validates all 40 runs and recalculates family bootstrap intervals and the strict subset. Test metrics are descriptive after the original baseline comparison.
- Raw metadata, answer bodies and model checkpoints are excluded from the source release. See download.py for exact model revisions. The [official mirror](https://www.rfc-editor.org/series/rfc-download/) is mutable. Exact replication of the live profile requires the matching local snapshot. Do not treat a changed digest as the original run.
- The [Supersede-Bench RFC](https://huggingface.co/datasets/hatoum/supersede-rfc) revision 14672b69b16f0a166d4f754572fe816004e5f159 by Carl Hatoum provides the version splits, metadata and change-aware questions. Its annotations are CC BY 4.0. RFC material retains its original notices. The questions are generated from abstract evidence and can favor abstract retrieval.
- The [Network Engineering Stack Exchange](https://networkengineering.stackexchange.com/) sample uses positive citations in accepted answers. questions.py retrieves the pinned question and answer IDs through the [Stack Exchange API](https://api.stackexchange.com/docs/answers-by-ids). The local query file retains the question URL, author when available and returned license. Source posts are user contributions. Follow their individual attribution and share-alike terms for redistribution. The release includes IDs and derived rankings without question bodies. Live edits, deleted answers and changed access can affect reconstruction. Selection is popularity-biased. An RFC citation can be incidental or refer to an obsolete version.
- The independent unit for resampling is the connected RFC family in the supplied version data or a question in the community sample. Two questions may cite the same RFC. Confidence intervals are unadjusted and exploratory. No human relevance assessment is claimed.

## Deployment

Use `make run` for metadata or `make run INDEX=data/full PORT=8766` for passages. These local services have no login or public exposure. The tuned method takes its depth from the saved development result and raises it when an API caller explicitly requests more results. Use k=10 for the reported protocol. The landing page chart uses frozen benchmark scores across both services.

## Paper and archive

After the complete study, run `uv sync --frozen --extra neural --extra paper` and `make paper`. The paper generator validates saved query order against the source, recomputes query metrics from ordered RFC identifiers, validates all means and calculates paired intervals. It expects the original profile sizes and the same query set. The PDF renderer uses Georgia and Arial on macOS or DejaVu Serif and Sans on Linux. The archive includes per-query rankings and aggregate metrics, without raw question text, checkpoints or the RFC mirror.
