# ProtoSeek: Explainable hybrid retrieval of network protocol standards with SPLADE and ColBERTv2

## Abstract

Internet standards change over time, and individual protocol details often appear outside an RFC abstract. We compare eight retrieval configurations on two tasks that reward current versions and one task that rewards citations in accepted community answers. On 1,511 version queries against a frozen 9,852-document collection, the BM25–SPLADE fusion pipeline with ColBERTv2 reranking achieved 0.6639 nDCG@10. BM25 with the same reranker achieved 0.6649 and TF-IDF achieved 0.5422. Selecting a 20-candidate weighted pipeline from 81 development configurations achieved 0.6629. We also compare titles and abstracts with 850,525 passage records across the live collection of 9,886 RFCs, using 49 change-aware questions and 100 community questions. We provide index audits, per-query rankings and retrieval explanations. Relevance labels measure successor recovery or citation recovery, with different implications for search quality.

## 1. Motivation and prior work

A protocol engineer can know an old specification’s name, ask which document defines a behavior, or seek the reason a specification was returned. A literal match may favor an obsolete document. A model that expands a query into related language can improve coverage while introducing misleading terms. A token-level reranker can distinguish contexts only within its candidates.

We ask three questions. How much does late interaction improve version retrieval over sparse lexical baselines? Does learning a sparse first-stage representation add value when the reranker stays the same? How does passage retrieval affect recovery of sources for natural-language protocol questions? ProtoSeek combines existing retrieval methods in a controlled application. Its contribution is the comparison and inspectable retrieval pipeline.

BM25 [7] uses term frequency saturation and document length normalization. SPLADE [4] instead learns vocabulary weights from contextual token representations. This gives a sparse ranker a way to score terms absent from the input. Reciprocal rank fusion [5] avoids a shared score scale, but agreement between two first stages need not favor the current version of an RFC. ColBERTv2 [6] preserves token representations for late interaction. We isolate its contribution by holding the candidate source fixed when comparing rankings. We do not implement the compressed retrieval infrastructure of the original ColBERTv2 system.

## 2. Collections and evaluation design

**Version titles.** We used the Supersede-Bench RFC snapshot [1] with 9,852 RFCs, 735 development queries in 242 connected families and 1,511 test queries in 558 families. We verified no family intersection across splits. The test has 1,102 distinct query strings. We retain the benchmark’s query rows, including repeated strings. The target set contains the benchmark’s current successors. Known stale versions remain in the index.

**Protocol questions.** The benchmark’s change-aware test contains 49 generated questions in 45 families, with evidence drawn from abstracts. We kept all test queries and repeated the analysis after dropping the eight whose reference revision was flagged as superseded. We score retrieval of current RFC IDs. We do not evaluate a generated answer.

**Community citation recovery.** We selected questions from Network Engineering Stack Exchange [2] with accepted answers, in descending vote order. We excluded titles containing explicit RFC numbers and kept the first 100 distinct question IDs whose accepted answers contained an RFC identifier in the catalog. The title alone forms the query. A case-insensitive pattern extracts identifiers from answer HTML, including links. There were 161 distinct within-question citation labels across 100 questions. We fixed the question and answer IDs before scoring. Citations are incomplete positive labels. They can identify a predecessor, incidental reference or historical context. Uncited results receive zero gain. Such scores cannot estimate precision under exhaustive human judgments.

**Representations.** Both question tests use the same live RFC Editor snapshot [3]. The catalog indexes ID, title and available abstract. The full-text profile includes ID, title, a heuristically detected heading and passage text. We split by numbered sections and use windows of 105 whitespace-delimited words, overlapping by 20 words within long sections. We remove common headers and page markers. RFCs 8, 9, 51, 418, 500, 530 and 598 use metadata because usable text was unavailable. The resulting sparse index has {{POSTINGS}} nonzero postings over 30,522 dimensions. Headings, tables of contents, long tokens and boilerplate can distort passage scores.

**Target coverage.** A single correct document is not always enough to recover all the labels. The version test includes 598 unique target RFCs and 128 queries with more than one target. The 49 change-aware queries refer to 57 distinct targets and include nine multi-target questions. The community questions cite 99 distinct RFCs and 30 questions cite multiple documents. We use set-valued labels for every method and report both hit rate and recall.

**Evaluation unit.** Catalog and passage results are evaluated at the RFC level. For example, retrieving three sections of the same target counts as one document hit. The passage experiment changes the text, the number of ranking units and the document-frequency statistics at the same time. We therefore interpret differences as effects of the entire representation and retrieval procedure. We cannot attribute them solely to the availability of more text.

## 3. Methods

The count vector space model uses raw word-frequency cosine. TF-IDF uses smoothed log((1+N)/(1+df))+1 and L2 normalization. BM25 uses positive log(1+(N−df+0.5)/(df+0.5)), k1=1.2 and b=0.75. These methods use lowercase Unicode word tokens. SPLADE [4] maps each vocabulary item to its maximum log(1+ReLU(logit)) over nonpadding positions. We use NAVER’s ensemble-distilled CoCondenser checkpoint, top 256 document dimensions and sparse dot products. The query and document limits are 64 and 256 wordpieces.

Reciprocal rank fusion [5] sums reciprocal ranks shifted by 60 over the two top-50 lists. ColBERTv2 [6] uses a 128-dimensional projection, normalized vectors, mask-augmented queries of length 32, and documents of at most 180 tokens with punctuation filtered from scoring. The final MaxSim score sums the best document dot product for each query position. We rerank either BM25 candidates or fused candidates. We do not use an exhaustive ColBERT index. Score explanations expose source ranks, up to ten term contributions and the strongest document alignment for each visible query token. Mask and special positions affect the total. The display supports inspection of the computation and does not test human understanding.

**Development grid.** For a candidate at ranks r_B and r_S we use F=(1−α)/(c+r_B)+α/(c+r_S), with absent terms zero. We rerank the top d by MaxSim to obtain rank r_C. The final score is (1−β)F+β/(c+r_C). We exhaustively cross d in {20,50,100}, c in {10,60,100}, α in {0.25,0.50,0.75} and β in {0.50,0.75,1}. We reuse MaxSim scores for the union of candidate sets. Mean development nDCG@10 selects d=20, c=60, α=0.75 and β=0.75, with a score of 0.6567. We fix these values for every subsequent task. The original test baselines had already been examined before this follow-up grid. The analysis is exploratory. No training or checkpoint fine-tuning was performed.

**Scoring.** We rank passages, then retain the first passage per RFC and return up to ten distinct IDs. Duplicate passages can exhaust a candidate pool. Missing ranks give zero gain. We disable exact numeric lookup and version filters. Primary nDCG@10 uses binary gain and log-base-two discount. Run reports also give reciprocal rank, recall, hit rate, and known stale top hits where labels exist. We estimate paired percentile intervals from 2,000 bootstrap resamples with seed 42. The sampling unit is a connected family for benchmark queries and a question for community queries. Intervals are unadjusted for multiple comparisons.

**Grid sensitivity.** Across the 27 configurations at each depth, mean development nDCG@10 was 0.6492, 0.6493 and 0.6494 for 20, 50 and 100 candidates respectively. The corresponding best scores were 0.6567, 0.6551 and 0.6558. Giving the late-interaction rank half the final weight yielded a mean of 0.6405, compared with 0.6544 at three quarters and 0.6530 at full weight. These are descriptive development comparisons, not independent test observations.

## 4. Results

**Table 1. Mean nDCG@10.** Comparisons across methods within a column use the same collection and queries. The two question sets use different relevance definitions.

{{TABLE}}

On version queries the tuned method exceeded TF-IDF by 0.1208 nDCG@10, with a paired interval of 0.0993 to 0.1405. The difference against the original hybrid was −0.0010, with an interval of −0.0045 to 0.0024. The selected configuration reduces the maximum number of reranked candidates by 60%. This does not imply a 60% reduction in elapsed time. The BM25-only first stage with ColBERTv2 had the highest point estimate on version titles. The tuned method still returned a known obsolete RFC first on approximately 56% of those queries.

{{DISCUSSION}}

**Table 2. Sensitivity analysis on 41 change-aware questions.** These exclude flagged reference versions. Values are nDCG@10.

{{STRICT}}

**Table 3. Version retrieval ablations.** Paired differences in nDCG@10 with 95% intervals. The first two comparisons isolate reranking. The third changes the candidate source while keeping the reranker fixed.

{{ABLATION}}

**Table 4. Tuned hybrid minus comparator.** Endpoints are the 2.5th and 97.5th percentiles of paired bootstrap differences.

{{INTERVALS}}

## 5. Limitations and reproducibility

The question sets are small and selected. Abstract-derived questions favor wording available in the catalog. Community citations can favor common protocols, and missing judgments penalize plausible alternatives. Pretraining overlap is unknown. We cannot claim superiority on general protocol questions, factual correctness of retrieved answers, or effectiveness of explanations for users. Validation by independent domain specialists and a user study would be needed for those claims.

Experiments ran on a 16 GB Apple M6 with PyTorch MPS. Metadata reranking used cached float16 document vectors, while passage reranking encoded documents on demand with a bounded cache. Search timing includes explanation generation after warm-up. Background indexing and application activity varied across runs. The timing logs are diagnostic and do not support controlled speedup claims. Corpus and query digests, weights, scripts and a step-by-step reproduction procedure are provided in the accompanying artifact. The live mirror and community posts can change.

## 6. Conclusion

The strongest measured version-title ranking used BM25 candidates and ColBERTv2. Adding SPLADE to that candidate stage yielded similar quality on this test. Development tuning identified a smaller reranking pool, but the test results do not establish an advantage over the original hybrid. Version recovery and citation recovery should be reported separately. A highly ranked current revision can still miss the historical document discussed in a community answer.

## References

1. Carl Hatoum. 2026. [Supersede-Bench: Document Versions in Retrieval-Augmented Generation](https://huggingface.co/datasets/hatoum/supersede-rfc). RFC subset, revision 14672b69b16f0a166d4f754572fe816004e5f159.
2. Network Engineering contributors. [Network Engineering Stack Exchange](https://networkengineering.stackexchange.com/). Accepted answers retrieved through the Stack Exchange API. Source IDs are included in the replication package.
3. RFC Editor. [RFC index](https://www.rfc-editor.org/rfc-index.xml) and [plain-text mirror](https://www.rfc-editor.org/series/rfc-download/).
4. Thibault Formal et al. 2021. [SPLADE v2: Sparse Lexical and Expansion Model for Information Retrieval](https://arxiv.org/abs/2109.10086). [Model checkpoint](https://huggingface.co/naver/splade-cocondenser-ensembledistil).
5. Gordon V. Cormack, Charles L. A. Clarke and Stefan Büttcher. 2009. [Reciprocal rank fusion outperforms Condorcet and individual rank learning methods](https://doi.org/10.1145/1571941.1572114). SIGIR.
6. Keshav Santhanam et al. 2022. [ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction](https://aclanthology.org/2022.naacl-main.272/). NAACL. [Model checkpoint](https://huggingface.co/colbert-ir/colbertv2.0).

7. Stephen Robertson and Hugo Zaragoza. 2009. [The Probabilistic Relevance Framework: BM25 and Beyond](https://doi.org/10.1561/1500000019). Foundations and Trends in Information Retrieval 3(4), 333–389.
