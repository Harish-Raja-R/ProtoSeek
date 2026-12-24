# ProtoSeek research and delivery plan

**Question.** Does learned sparse retrieval followed by late interaction improve RFC ranking over count cosine, TF-IDF cosine and BM25 at an acceptable cost? Measure quality and latency separately. No assumed winner.

1. Freeze the [RFC Editor index](https://www.rfc-editor.org/rfc-index.xml), record SHA-256 and preserve status, updates and supersession. Start with all published titles and abstracts. For passage experiments use [official plain text](https://www.rfc-editor.org/series/rfc-download/), split into overlapping windows with section labels, and collapse to the highest-ranked passage per RFC. Keep exact ID lookup separate.
2. Reproduce the sparse cosine idea from [rfsee](https://github.com/matthewmturner/rfsee). Define the unweighted vector space baseline explicitly as raw counts with L2 normalization. Add BM25 for length normalization. Use common lexical tokenization.
3. Follow [NAVER SPLADE](https://github.com/naver/splade) for log-saturated masked-LM expansion and [Stanford ColBERT](https://github.com/stanford-futuredata/ColBERT) for token MaxSim. Use pretrained checkpoints and cache representations offline. Fuse BM25 with SPLADE by reciprocal rank, then rerank a bounded pool. Compare with ColBERT on BM25 candidates. Expose terms, ranks and token alignments.
4. Deliver a local web interface and JSON API with filters, source links, warnings and query explanations. Keep the lexical path usable during neural indexing.
5. Benchmark identical snapshots and queries. Separate development and held-out queries. Sweep candidate depths 20/50/100 on development data, track recall, nDCG, MRR, tail latency, disk and build time. Select the smallest depth within 1% of best development nDCG meeting the deployment latency budget. Freeze before testing.
6. For publication, pool top 10 from every method, blind and randomize, obtain two independent protocol reviewers' grades 0–3, adjudicate disagreements and report weighted kappa. Stratify by acronym, natural language, normative clause and version. Bootstrap paired query differences. Use [Supersede-Bench](https://huggingface.co/datasets/hatoum/supersede-rfc) separately for version drift, matching its corpus snapshot and splits. Keep superseded RFCs visible during unbiased comparisons.

Acceptance requires repeatable builds, passing tests, genuine checkpoint outputs for neural claims, and explicit limitations on missing text, judgments and hardware. Benchmark numbers from a small smoke set cannot establish superiority.

## Research references and implementation boundaries

* [SPLADE v2, Formal et al.](https://arxiv.org/abs/2109.10086) motivates max pooling across token positions and expansion into vocabulary dimensions. Inspect expanded terms separately from literal highlights. Document top-k pruning is a local storage choice.
* [ColBERTv2, Santhanam et al.](https://aclanthology.org/2022.naacl-main.272/) motivates token-level late interaction. ProtoSeek uses its weights with a local MaxSim scorer. Paper speed and compression figures do not transfer to this implementation.
* [RFC Editor bulk access](https://www.rfc-editor.org/series/rfc-download/) provides the authoritative text mirror. The XML catalog supplies version links. Updating an RFC does not automatically obsolete it.
* [Supersede-Bench RFC data and task definitions](https://huggingface.co/datasets/hatoum/supersede-rfc) support evaluating stale results separately from topic match. The linked labels are incomplete for other relevance questions. Results on older-title queries cannot establish performance for implementation questions.
