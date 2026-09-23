# Evaluation norms and reviewer expectations for multi-hop RAG papers at top venues (2024 – Sep 2026)

Scope note: findings are drawn from paper experimental sections (arXiv/ACL Anthology/GitHub/Hugging Face mirrors), the NeurIPS paper checklist, and the ACL ARR reviewer guidelines. OpenReview review/meta-review pages (ICLR/NeurIPS) were NOT accessible from this environment (bot-challenge redirect on both the forum and API endpoints), so "what reviewers actually wrote" is inferred from official reviewer guidelines and from how accepted papers pre-empt criticism, not from verbatim reviews. See Gaps in each section.

## KQ1. Which evaluation subsets are standard: full dev sets vs. random 500/1000 subsets? Who used which, and where were they accepted?

### Takeaway
Two lineages coexist and both are accepted at top venues: (a) the IRCoT lineage of 500 randomly sampled dev questions per dataset (IRCoT ACL 2023, Adaptive-RAG NAACL 2024, R1-Searcher 2025), (b) the HippoRAG lineage of 1,000 questions per dataset with a corpus built from those questions' gold+distractor passages (HippoRAG NeurIPS 2024, HippoRAG 2 ICML 2025, SiReRAG ICLR 2025, and many 2026 follow-ups), and (c) the FlashRAG/Search-R1 lineage that evaluates on the full dev sets (7,405 / 12,576 / 2,417 for HotpotQA / 2Wiki / MuSiQue) over the Wikipedia-2018 corpus (Search-R1 COLM 2025, ReSearch, FrugalRAG ICLR 2026). Reviewers have accepted 500- and 1,000-question subsets repeatedly; what matters is that the subset is inherited from a named prior protocol so numbers are comparable.

### Cited Findings
- IRCoT (ACL 2023) established the 500-question protocol: its "test sets for HotpotQA, MuSiQue, and 2WikiMultihopQA ... were randomly sampled with 500 questions from the original dev set of each dataset"; the repo ships `processed_data/{dataset}/{dev|test}_subsampled.jsonl` — [IRCoT arXiv](https://arxiv.org/abs/2212.10509); [IRCoT GitHub](https://github.com/StonyBrookNLP/ircot)
- Adaptive-RAG (NAACL 2024 long) evaluates on 500 test questions for each of NQ, TriviaQA, SQuAD, HotpotQA, 2WikiMultiHopQA and MuSiQue; the "500 samples per dataset" design "was adopted from prior work", uses BM25 over Wikipedia via Elasticsearch, and reports F1/EM/Accuracy plus "the number of retrieval-and-generate steps and the average time for answering each query relative to the one-step approach" — [Adaptive-RAG ACL Anthology](https://aclanthology.org/2024.naacl-long.389/); [Adaptive-RAG GitHub](https://github.com/starsuzi/Adaptive-RAG); [Adaptive-RAG arXiv](https://arxiv.org/pdf/2403.14403)
- HippoRAG 2 (ICML 2025): "We randomly collect 1,000 queries from MuSiQue, 2WikiMultihopQA, and HotpotQA" plus "all 124 queries from LV-Eval", 1,000 each from NQ and PopQA, and 293 NarrativeQA queries — [HippoRAG 2 (HF paper page)](https://huggingface.co/papers/2502.14802); venue confirmed as ICML 2025 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2502.14802?fields=title,venue,year); [ICML poster](https://icml.cc/virtual/2025/poster/45585)
- The HippoRAG-family corpus is built per dataset from the sampled questions: "HippoRAG 2 randomly extracts 1,000 questions and collects all candidate passages (including supporting and distractor passages) forming a corpus for each of the three datasets"; a 2026 follow-up (BridgeRAG) reuses "the same 1,000-question subset used by HippoRAG2 ... with a passage pool of 9,811 unique paragraphs constructed from the distractor paragraphs provided per question" for HotpotQA — [BridgeRAG arXiv 2604.03384](https://arxiv.org/html/2604.03384v1); [Cross-Granularity Hypergraph RAG (AAAI 2026)](https://ojs.aaai.org/index.php/AAAI/article/view/40623/44584)
- HippoRAG (v1) is NeurIPS 2024 and HippoRAG 2 is ICML 2025 per the official repo ("NeurIPS '24", "ICML '25") — [HippoRAG GitHub](https://github.com/OSU-NLP-Group/HippoRAG)
- SiReRAG (ICLR 2025 poster) evaluates on "three multihop datasets (MuSiQue, 2WikiMultiHopQA, and HotpotQA)" reporting EM and F1 with "an average 1.9% improvement in F1 scores" over indexing baselines — [SiReRAG OpenReview](https://openreview.net/forum?id=yp95goUAT1); [ICLR 2025 poster page](https://iclr.cc/virtual/2025/poster/27699); [arXiv 2412.06206](https://arxiv.org/pdf/2412.06206)
- Search-R1 (accepted at COLM 2025) evaluates "on the test or validation sets of seven datasets" (NQ, TriviaQA, PopQA, HotpotQA, 2Wiki, MuSiQue, Bamboogle) with Exact Match, using the 2018 Wikipedia dump and E5 — [Search-R1 arXiv](https://arxiv.org/pdf/2503.09516); COLM 2025 acceptance noted in [AutoRAG-Research issue #185](https://github.com/NomaDamas/AutoRAG-Research/issues/185); repo uses `wiki-18.jsonl` and e5 — [Search-R1 GitHub](https://github.com/PeterGriffinJin/Search-R1)
- Full-dev-set sizes in this lineage: "Search-R1 evaluation is conducted on the full dev set of HotpotQA, 2WikiMultiHopQA, and MuSiQue, and the test set of Bamboogle, including 7,405, 12,576, 2,417, and 125 samples respectively" — [GlobalRAG arXiv 2510.20548](https://arxiv.org/pdf/2510.20548); the FlashRAG toolkit table lists NQ test 3,610, TriviaQA test 11,313, PopQA test 14,267, HotpotQA dev 7,405, 2Wiki dev 12,576, MuSiQue dev 2,417, Bamboogle test 125 — [FlashRAG GitHub](https://github.com/RUC-NLPIR/FlashRAG)
- ReSearch uses the same full sets ("7405, 12576, 2417, 125 samples respectively"), "Wikipedia data from Dec. 2018", E5-base-v2, and trains on MuSiQue's 19,938-example train set — [ReSearch (HF paper page)](https://huggingface.co/papers/2503.19470)
- R1-Searcher instead samples "500 examples" from the dev sets of HotpotQA, 2WikiMultiHopQA and MuSiQue plus the 125 Bamboogle items, with "the Wikipedia corpus released by KILT in August 2019" — [R1-Searcher GitHub](https://github.com/RUCAIBox/R1-Searcher)
- FrugalRAG (ICLR 2026) evaluates HotPotQA, 2Wiki and MuSiQue "under their full-wiki setting using a ColBERT-v2 retriever index over Wikipedia passages" — [FrugalRAG arXiv](https://arxiv.org/pdf/2507.07634); ICLR 2026 listing — [ML Anthology](https://mlanthology.org/iclr/2026/java2026iclr-frugalrag/)
- Other subset sizes seen in the literature: "200 samples from the MusiQue dataset were randomly selected"; "HotpotQA uses a fixed random sample of 5,000 questions drawn with a fixed seed" — [RAG vs. GraphRAG systematic evaluation arXiv 2502.11371](https://arxiv.org/pdf/2502.11371); [Know Your RAG arXiv 2411.19710](https://arxiv.org/html/2411.19710v1)

### Inferences
- 500-question subsets (IRCoT protocol) have been accepted at ACL 2023 and NAACL 2024 and are still used in 2025 RL-search papers (R1-Searcher); 1,000-question subsets have been accepted at NeurIPS 2024, ICML 2025 and ICLR 2025. Neither size appears to have been a blocker; the safer choice is to reuse an existing named subset (IRCoT's 500 or HippoRAG's 1,000) and say so explicitly, rather than drawing a fresh random subset.
- If the contribution is a trained search agent in the Search-R1/FlashRAG ecosystem, the community expectation has shifted to full dev sets over wiki-18 with E5, because that is what the comparison numbers in those tables assume.
- Mixing the two protocols in one table (e.g., quoting HippoRAG 2's F1 on its 1,000-question distractor corpus next to Search-R1's EM on full dev over full Wikipedia) would be flagged as non-comparable; treat them as separate tracks.

### Gaps
- Could not retrieve OpenReview reviews for HippoRAG, SiReRAG, or any NeurIPS 2025/ICLR 2026 RAG paper (OpenReview bot-challenge blocked all forum/API fetches), so there is no verbatim evidence of a reviewer objecting to or endorsing subset size.
- DRAGIN's and EfficientRAG's exact per-dataset test sizes were not confirmed from primary text.

## KQ2. Is the distractor setting still accepted for a retrieval-method contribution, or is open-domain retrieval over full Wikipedia expected?

### Takeaway
Both settings are accepted in 2025–2026, but they map to different sub-communities: graph/index-structure papers (HippoRAG 2 ICML 2025, SiReRAG ICLR 2025, GFM-RAG NeurIPS 2025, LinearRAG) evaluate over per-dataset candidate-passage corpora (gold + distractors, ~10k passages), whereas iterative/adaptive/RL-search papers (IRCoT, Adaptive-RAG, DRAGIN ACL 2024, Search-R1 COLM 2025, ReSearch, FrugalRAG ICLR 2026) retrieve over full Wikipedia. KG2RAG (NAACL 2025) is the clearest example of a paper reporting both HotpotQA settings to pre-empt the objection.

### Cited Findings
- HotpotQA's official definition: "In the 'distractor' setting, each question is paired with its two gold paragraphs plus eight TF-IDF–retrieved distractors, yielding 10 context paragraphs per instance"; the fullwiki setting requires retrieval over Wikipedia — [HotpotQA site](https://hotpotqa.github.io/); [Emergent Mind HotpotQA summary](https://www.emergentmind.com/topics/hotpotqa)
- KG2RAG (NAACL 2025 long) "conducts experiments on the HotpotQA dataset and its newly constructed variants ... adopting both distractor and fullwiki settings"; in its fullwiki setting "useful knowledge must be identified from 66,581 Wikipedia documents" (its own constructed corpus) — [KG2RAG ACL Anthology](https://aclanthology.org/2025.naacl-long.449.pdf); [KG2RAG GitHub](https://github.com/nju-websoft/KG2RAG)
- HippoRAG 2 (ICML 2025) corpora are the union of supporting and distractor passages of the 1,000 sampled questions (see KQ1) — [BridgeRAG arXiv](https://arxiv.org/html/2604.03384v1)
- GFM-RAG is a NeurIPS 2025 paper (DBLP conf/nips/LuoZHPGP25) in the graph-RAG family — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2502.01113?fields=title,venue,year)
- LinearRAG benchmarks graph-RAG systems and describes "Graph-based baselines such as LightRAG, HippoRAG2, and GFM-RAG" in the same protocol, with efficiency tables on 2WikiMultiHopQA — [LinearRAG arXiv 2510.10114](https://arxiv.org/pdf/2510.10114)
- Search-R1 (COLM 2025) and ReSearch retrieve from the December-2018 Wikipedia dump with E5 over full dev sets (see KQ1) — [Search-R1 arXiv](https://arxiv.org/pdf/2503.09516); [ReSearch HF](https://huggingface.co/papers/2503.19470)
- FrugalRAG (ICLR 2026) uses the "full-wiki setting using a ColBERT-v2 retriever index over Wikipedia passages" — [FrugalRAG arXiv](https://arxiv.org/pdf/2507.07634)
- DRAGIN (ACL 2024 long, oral) evaluates on 2WikiMultihopQA, HotpotQA, IIRC and StrategyQA with LLaMA-2-Chat-7B/13B and Vicuna-13B-v1.5 and BM25 retrieval over Wikipedia — [DRAGIN HF page](https://huggingface.co/papers/2403.10081); [DRAGIN ACL Anthology](https://aclanthology.org/2024.acl-long.702/); [DRAGIN GitHub (ACL 2024 oral)](https://github.com/oneal2000/DRAGIN)
- Adaptive-RAG (NAACL 2024) uses "Wikipedia as the document corpus" with BM25/Elasticsearch — [Adaptive-RAG GitHub](https://github.com/starsuzi/Adaptive-RAG)
- Performance drops sharply between settings, which is why the two are not interchangeable: original HotpotQA baselines reached "45.46% F1 in the distractor setting and 34.36% F1 in the full wiki setting" — [Emergent Mind HotpotQA](https://www.emergentmind.com/topics/hotpotqa)

### Inferences
- For a retrieval-method contribution, a pure 10-paragraph distractor evaluation (reading-comprehension style) is now rare among accepted papers; what is accepted is the HippoRAG-style "small open corpus" built from all candidate passages of 1,000 questions, which is a retrieval task (recall@5 is reported) but far easier than full Wikipedia.
- A paper claiming improvements in retrieval or in "when to retrieve" is safest reporting at least one full-Wikipedia setting (IRCoT/FlashRAG wiki-18 corpus) because the strongest 2025–2026 baselines in that space (Search-R1, ReSearch, FrugalRAG) live there; reporting both, as KG2RAG did, is the most defensible.

### Gaps
- No verbatim reviewer statement demanding full-Wikipedia retrieval was retrievable (OpenReview blocked).
- Could not confirm whether SiReRAG's corpus is exactly HippoRAG's 1,000-question protocol from primary text (only "three multihop datasets" confirmed).

## KQ3. What efficiency metrics do accepted adaptive/efficient RAG papers report?

### Takeaway
Accepted efficiency-oriented papers report per-query retrieval calls / iterations, LLM calls, tokens, and wall-clock latency; offline-index papers add indexing time, total indexing tokens and GPU memory. Dollar cost is rarely reported directly; token counts are the proxy.

### Cited Findings
- Adaptive-RAG (NAACL 2024): efficiency is "the number of retrieval-and-generate steps and the average time for answering each query relative to the one-step approach" — [Adaptive-RAG arXiv](https://arxiv.org/pdf/2403.14403)
- DRAGIN (ACL 2024): efficiency via "Retrieval Calls (RC) – the average number of retrievals per question"; DRAGIN "triggers retrieval fewer times than fixed-interval methods (FL-RAG, FS-RAG), though slightly more than FLARE" — [DRAGIN HF page](https://huggingface.co/papers/2403.10081); [LLM-Independent Adaptive RAG arXiv 2505.04253 (uses RC)](https://arxiv.org/html/2505.04253)
- EfficientRAG (EMNLP 2024 main): "Efficiency evaluation on different RAG paradigms calculated four indicators: LLM calls, iterations, latency, and GPU utilization"; also recall vs. number of retrieved chunks ("recall values of 81.84 and 84.08 ... with minimal chunks retrieved (6.41 for HotpotQA and 3.69 for 2WikiMQA)") — [EfficientRAG arXiv](https://arxiv.org/html/2408.04259v1); [EfficientRAG ACL Anthology](https://aclanthology.org/2024.emnlp-main.199/)
- HippoRAG 2 (ICML 2025): "We track the computational resources (# of tokens, indexing time, time per query and GPU memory)" (Table 12), e.g., "9.2M input tokens" and "99.5 minutes" indexing on the MuSiQue corpus — [HippoRAG 2 HF page](https://huggingface.co/papers/2502.14802)
- LinearRAG's efficiency analysis "comparing token usage and running time on the 2WikiMultiHopQA dataset across different GraphRAG models during indexing and retrieval stages": LightRAG "requiring 4,933.22 seconds for indexing and 10.963 seconds for retrieval"; "HippoRAG2 uses only 3.05M tokens during prompt construction and 0.98M tokens in the completion stage"; graph baselines "avoid retrieval-time LLM calls and therefore have zero token overhead" — [LinearRAG arXiv 2510.10114](https://arxiv.org/pdf/2510.10114)
- FrugalRAG (ICLR 2026): "Latency was computed as the total number of search operations performed to answer a given query"; claims "cutting retrieval cost nearly in half" and "state-of-the-art efficiency–accuracy tradeoffs" — [FrugalRAG arXiv](https://arxiv.org/pdf/2507.07634); [ML Anthology ICLR 2026](https://mlanthology.org/iclr/2026/java2026iclr-frugalrag/)
- An ICLR 2026 submission comparing cost per query reports "IRCoT+HippoRAG ... consuming an average of 2,023.53 tokens on multi-hop datasets ... Vanilla RAG (820.86 tokens)" (metric "CTPQ") — [Think Straight, Stop Smart (OpenReview PDF)](https://openreview.net/pdf/a84c0df36a5c053cb1baba2df656411f2c7faaad.pdf) (attribution from search snippet; could not open the PDF to confirm)
- CompactRAG (2026 arXiv) frames its contribution as "Reducing LLM Calls and Token Overhead in Multi-Hop Question Answering" — [CompactRAG arXiv 2602.05728](https://arxiv.org/pdf/2602.05728)
- LightRAG vs GraphRAG retrieval cost is stated in API calls and tokens: "LightRAG requires less than 100 tokens and a single API call, whereas GraphRAG requires `no. of communities x avg no. tokens per community` tokens, demanding excessive API calls" — [LightRAG summary (LearnOpenCV)](https://learnopencv.com/lightrag/)
- NeurIPS checklist requires compute disclosure: "the type of compute workers CPU or GPU, internal cluster, or cloud provider, including relevant memory and storage" and "the amount of compute required for each of the individual experimental runs as well as estimate the total compute" — [NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist)

### Inferences
- A conditional/fallback or adaptive method should report, per dataset: mean retrieval calls per question, mean LLM calls per question, mean input+output tokens per question, and mean latency per question relative to single-step RAG, plus the accuracy–cost Pareto curve. Reporting both "steps" (Adaptive-RAG style) and "tokens" (HippoRAG 2/LinearRAG style) covers both reviewer communities.
- Dollar cost is optional but easy to derive from tokens; no accepted paper found reports $ as a primary metric.

### Gaps
- Could not verify the exact CTPQ table source; the "Think Straight, Stop Smart" attribution is from a search snippet.
- Self-Ask cost analysis specifically was not found in accessible sources.

## KQ4. How do accepted papers handle statistical significance and multiple seeds? Any explicit reviewer guidelines?

### Takeaway
The official guidelines (NeurIPS checklist; ACL ARR) explicitly ask for error bars / CIs / significance tests on main results, but the dominant accepted multi-hop RAG papers (Adaptive-RAG, HippoRAG 2, Search-R1, SiReRAG) report single-run point estimates on fixed subsets. A minority of 2025–2026 papers add seeds + t-tests (ReSCORE: 10 seeds, Student's t, p<0.05), paired McNemar/t-tests with Holm-Bonferroni (SEAL-RAG), or paired bootstrap (HKVM-RAG); a 2026 methods paper argues for pre-registered, cluster-aware inference for LLM-judge RAG evaluation.

### Cited Findings
- NeurIPS checklist: "Does the paper report error bars suitably and correctly defined or other appropriate information about the statistical significance of the experiments?"; answer Yes "if the results are accompanied by error bars, confidence intervals, or statistical significance tests, at least for the experiments that support the main claims"; "The factors of variability that the error bars are capturing should be clearly stated (for example, train/test split, initialization, random drawing of some parameter...)"; "The method for calculating the error bars should be explained (closed form formula, call to a library function, bootstrap, etc.)" — [NeurIPS Paper Checklist Guidelines](https://neurips.cc/public/guides/PaperChecklist)
- ACL ARR reviewer guidelines: "Ideally, at least the main experimental results should be accompanied by appropriate information about their statistical significance (error bars, confidence intervals, statistical significance tests)" and reproducibility questions "Are there enough details to reproduce the experiments, including hyperparameter selection?" — [ARR Reviewer Guidelines](https://aclrollingreview.org/reviewerguidelines)
- ReSCORE "assesses statistical significance using Student's t-tests by comparing their method against several baselines over 10 independent runs with different random seeds ... (p-value < 0.05 for all comparisons)" on HotpotQA, MuSiQue, 2WikiMHQA — [ReSCORE arXiv 2505.21250](https://arxiv.org/pdf/2505.21250)
- SEAL-RAG ("Replace, Don't Expand") uses "McNemar's test for paired nominal data and paired two-sided t-tests for continuous retrieval metrics, with Holm-Bonferroni correction controlling family-wise error rate at α = 0.05", reporting a "Judge-EM" metric with p<0.001 vs all baselines on HotpotQA and 2Wiki — [SEAL-RAG arXiv 2512.10787](https://arxiv.org/pdf/2512.10787); [SEAL-RAG OpenReview PDF](https://openreview.net/pdf?id=QqjUfdPkkb)
- HKVM-RAG: "seed-13 unique-example paired bootstrap with 1,000 samples and α=0.05" — [HKVM-RAG arXiv 2606.07218](https://arxiv.org/pdf/2606.07218)
- A 2026 evaluation-methods paper proposes a "fixed-budget standard" that "fixes the top-100 candidate pool, evidence budget, answer cap, generator, and prompt; it also requires pre-registered hypotheses, cluster-aware inference, an exact cluster sign-flip check when feasible, and second-judge replication", warning that a judge "win" may come from "generating longer answers (length bias)" or "a statistical test that ignores clustered data" — [Fixed-Budget, Cluster-Aware Standard arXiv 2605.27789](https://arxiv.org/html/2605.27789)
- Adaptive-RAG, HippoRAG 2, Search-R1 and SiReRAG experimental descriptions retrieved here contain no mention of seeds, CIs or significance tests (single point estimates per dataset) — [Adaptive-RAG](https://arxiv.org/pdf/2403.14403); [HippoRAG 2 HF](https://huggingface.co/papers/2502.14802); [Search-R1](https://arxiv.org/pdf/2503.09516); [SiReRAG](https://arxiv.org/pdf/2412.06206)
- StepSearch "reports canonical word-level F1 and Exact Match (EM) scores and eschews third-party LLM judges due to their reproducibility and stability limitations" — [StepSearch arXiv 2505.15107](https://arxiv.org/pdf/2505.15107)

### Inferences
- Single-run results on 500/1,000-question subsets remain publishable, but with n=500 the 95% binomial CI on a 50% EM is roughly ±4.4 points, so 1–2 point gains are not distinguishable; a paper whose headline gains are small should add paired bootstrap CIs over questions (cheap, no re-runs needed) and, for stochastic decoding or trained components, 3+ seeds.
- Because NeurIPS reviewers see the checklist answer to the error-bar question, a "No" needs a stated justification (e.g., deterministic greedy decoding, API cost); ARR reviewers are told to look for the same.

### Gaps
- Could not confirm ReSCORE's venue (Semantic Scholar rate-limited); its 10-seed protocol is documented on arXiv only.
- No accepted top-venue multi-hop RAG paper with bootstrap CIs was verified from primary text; the examples found are arXiv/under-review.

## KQ5. What baselines are considered mandatory for a 2026 multi-hop RAG paper?

### Takeaway
By 2026 the baseline set has crystallised into (a) no-retrieval and single-step RAG (BM25 / dense e.g. NV-Embed-v2 / Contriever), (b) iterative prompting: IRCoT (and often Self-Ask/FLARE/Adaptive-RAG), (c) graph/index methods: RAPTOR, GraphRAG, LightRAG, HippoRAG, HippoRAG 2 (and GFM-RAG), and (d) RL-trained search agents: Search-R1 (plus R1-Searcher/ReSearch/Search-o1) when the paper trains models. Which group is mandatory depends on the track (graph-index vs. agentic search), but IRCoT and HippoRAG 2 appear in both.

### Cited Findings
- HippoRAG 2 (ICML 2025) compares against "BM25," "Contriever," "RAPTOR," "GraphRAG," "LightRAG," and "HippoRAG", plus embedding retrievers GTE-Qwen2-7B-Instruct, GritLM-7B and NV-Embed-v2 — [HippoRAG 2 HF page](https://huggingface.co/papers/2502.14802)
- A 2026 paper groups "Search-R1 (Jin et al., 2025), HippoRAG 2 (Gutiérrez et al., 2025), IRCoT (Trivedi et al., 2023), and ComposeRAG (Wu et al., 2025)" as the corpus-based RAG baselines — [Co-Evolving Graph and Text Memory arXiv 2607.23278](https://arxiv.org/html/2607.23278)
- LinearRAG's baselines include "LightRAG, HippoRAG2, and GFM-RAG" and G-Retriever — [LinearRAG arXiv](https://arxiv.org/pdf/2510.10114)
- Search-R1's baseline groups: direct inference, CoT, RAG, IRCoT, Search-o1, SFT and R1 (no-retrieval RL) — [Search-R1 arXiv](https://arxiv.org/pdf/2503.09516)
- EfficientRAG (EMNLP 2024) compared with Direct, CoT, Iter-RetGen, SelfAsk and IRCoT-style iterative baselines and reported recall vs chunks — [EfficientRAG arXiv](https://arxiv.org/html/2408.04259v1)
- DRAGIN (ACL 2024) compares with single-round RAG, fixed-length (FL-RAG), fixed-sentence (FS-RAG) and FLARE — [DRAGIN HF page](https://huggingface.co/papers/2403.10081)
- 2026 multi-hop papers continue to compare against HippoRAG 2's protocol and numbers (BridgeRAG, MultiCube-RAG, Reasoning in Trees, Retrieval is Cheap) — [BridgeRAG](https://arxiv.org/html/2604.03384v1); [MultiCube-RAG arXiv 2602.15898](https://arxiv.org/pdf/2602.15898); [Reasoning in Trees arXiv 2601.11255](https://arxiv.org/pdf/2601.11255); [Retrieval is Cheap, Show Me the Code arXiv 2605.12975](https://arxiv.org/html/2605.12975v1)
- ARR explicitly warns reviewers that "SOTA results are neither necessary nor sufficient for a scientific contribution" (H5) and that "A paper only needs to present sufficient evidence for the claim that the authors are making" (H13) — [ARR Reviewer Guidelines](https://aclrollingreview.org/reviewerguidelines)

### Inferences
- For a conditional/fallback retrieval method over Wikipedia, the minimum defensible set is: no-retrieval, single-step retrieve-(rerank)-read, IRCoT, Adaptive-RAG (as the canonical "conditional" baseline), and at least one strong 2025 method from the relevant track (HippoRAG 2 if index-based; Search-R1 or FrugalRAG if agentic/RL). Omitting HippoRAG 2 in a graph-track paper or IRCoT in an iterative-track paper is the most likely "missing baseline" objection.
- Re-running baselines under one shared retriever/corpus/LLM (as Adaptive-RAG did with BM25 for all) is preferred over copying numbers across protocols.

### Gaps
- No accessible reviewer text stating a specific baseline was "required"; the list is inferred from what accepted 2025–2026 papers include.

## KQ6. Are LLM-judge or human correctness evaluations expected in addition to EM/F1?

### Takeaway
EM/F1 remain the primary metrics in all accepted papers found, but a growing subset adds an LLM-judged accuracy (ReSearch: gpt-4o-mini "LLM-as-a-Judge"; R1-Searcher: Cover-EM + LLM-as-Judge; R3-RAG: LLM-judged Acc; s3 at EMNLP 2025: hybrid span-match + LLM judge validated at 96.4% human agreement). Some papers explicitly refuse LLM judges for reproducibility (StepSearch). Human correctness evaluation of system outputs in method papers was not found; humans appear mainly in benchmark curation or judge validation.

### Cited Findings
- ReSearch reports "Exact Match (EM)" and "LLM-as-a-Judge (LJ)": "use gpt-4o-mini with our defined judge prompt to score the correctness of the final answer" — [ReSearch HF page](https://huggingface.co/papers/2503.19470)
- R1-Searcher reports "ACC_R (Cover-Exact-Match)" and "ACC_L (LLM-as-Judge)" — [R1-Searcher GitHub](https://github.com/RUCAIBox/R1-Searcher)
- R3-RAG uses "Exact Match (EM) ... F1 Score ... and Accuracy (Acc) is based on LLM judgment of semantic correctness" — [R3-RAG arXiv 2505.23794](https://arxiv.org/pdf/2505.23794)
- s3 (EMNLP 2025 main) introduces "Generation Accuracy (GenAcc)" that "matches human labels on 96.4% of samples using a hybrid approach combining span matching and LLM judge evaluation"; when span check fails it invokes "a frozen LLM to assess whether the prediction semantically entails any gold answer" — [s3 arXiv 2505.14146](https://arxiv.org/pdf/2505.14146); [s3 ACL Anthology (EMNLP 2025 main)](https://aclanthology.org/2025.emnlp-main.1095.pdf)
- Adaptive-RAG's "Acc" metric ("whether the predicted answer contains the ground-truth answer") is a lexical containment metric, not an LLM judge — [Adaptive-RAG arXiv](https://arxiv.org/pdf/2403.14403)
- StepSearch "eschews third-party LLM judges due to their reproducibility and stability limitations" — [StepSearch arXiv](https://arxiv.org/pdf/2505.15107)
- SEAL-RAG reports a "Judge-EM" metric with paired significance tests — [SEAL-RAG arXiv](https://arxiv.org/pdf/2512.10787)
- Length bias risk in judge comparisons: a "win" "could also result from generating longer answers (length bias), matching specific lexical cues, or using more generous token budgets" — [Fixed-Budget Cluster-Aware Standard arXiv 2605.27789](https://arxiv.org/html/2605.27789)
- A 2026 ECIR SynIRgy workshop paper compares LLM-based retriever evaluation strategies for multi-hop RAG on HotpotQA/MuSiQue — [arXiv 2604.18234](https://arxiv.org/html/2604.18234v1)
- Human involvement appears in benchmark construction rather than output grading, e.g., GaRAGe (Findings ACL 2025) with "human curation" of grounding snippets — [GaRAGe ACL Anthology](https://aclanthology.org/2025.findings-acl.875.pdf)

### Inferences
- Expected practice in 2026: report EM and F1 as primary (comparable to prior tables) and add one LLM-judge accuracy column with the judge model, prompt, and a small human-agreement check (s3's 96.4% is the template). Cap answer length or normalise answers so judge gains cannot be attributed to verbosity.
- A human correctness study is not expected for multi-hop QA method papers; a judge-vs-human agreement check on ~100–200 items is the norm when a judge is used.

### Gaps
- Did not find any accepted multi-hop RAG method paper (2024–2026) with a full human evaluation of answer correctness; absence in accessible sources, not proof of absence.
- ReSearch's and R1-Searcher's final venues could not be confirmed (Semantic Scholar rate-limited; OpenReview blocked).

## KQ7. Common reviewer criticisms of "conditional/fallback" or "pipeline" contributions, and how accepted papers frame themselves

### Takeaway
Official reviewer guidelines (ARR) explicitly disallow "too simple" and "not surprising" as rejection grounds, but "combination of existing components / engineering" remains a common informal objection. Accepted pipeline-style papers frame the pipeline around one named mechanism (a classifier of question complexity, a real-time information-need signal, a learned stopping policy), evaluate the accuracy–cost trade-off as the scientific claim, and include ablations isolating that mechanism.

### Cited Findings
- ARR reviewer guidelines list heuristics reviewers must not use: "H7. This method is too simple — The goal is to solve the problem, not to solve it in a complex way. Simpler solutions are in fact preferable, as they are less brittle and easier to deploy"; "H1. The results are not surprising"; "H3. The results are not novel" (requires references); "H5. The results do not surpass the latest SOTA"; "H13. The authors could also do [extra experiment X]"; and "Limitations != weaknesses" — [ARR Reviewer Guidelines](https://aclrollingreview.org/reviewerguidelines)
- ARR also states NLP relies on "many kinds of contributions: models, resource, survey, data/linguistic/social analysis, position, and theory" — [ARR Reviewer Guidelines](https://aclrollingreview.org/reviewerguidelines)
- Adaptive-RAG (NAACL 2024) frames a conditional pipeline (no-retrieval / single-step / multi-step) around a trained "classifier" of question complexity and evaluates effectiveness and efficiency jointly (steps and time relative to one-step) — [Adaptive-RAG ACL Anthology](https://aclanthology.org/2024.naacl-long.389/)
- DRAGIN (ACL 2024 oral) frames "when and what to retrieve" around two named components, "RIND for determining optimal retrieval timing, and QFS for crafting queries using self-attention" — [DRAGIN HF page](https://huggingface.co/papers/2403.10081)
- FrugalRAG (ICLR 2026) frames a fallback-style controller as "a two-stage finetuning framework that adaptively reduces the number of retrieval steps based on a question's difficulty" and sells the trade-off: "state-of-the-art efficiency–accuracy tradeoffs" with "only 1000 annotated training examples" — [FrugalRAG arXiv](https://arxiv.org/pdf/2507.07634)
- ComposeRAG (2025) explicitly critiques monolithic pipelines: "Existing systems like RQ-RAG often employ monolithic designs where core modules are tightly coupled, making it difficult to independently substitute, upgrade, or analyze individual components", positioning modularity/analysability as the contribution — [ComposeRAG arXiv 2506.00232](https://arxiv.org/pdf/2506.00232)
- Diagnostic framing is another accepted route: "When Iterative RAG Beats Ideal Evidence" asks when iterative loops "meaningfully outperform traditional static RAG" against an "idealized static upper bound" — [arXiv 2601.19827](https://arxiv.org/pdf/2601.19827); [OpenReview](https://openreview.net/forum?id=pa5TnBdyDP)
- ICLR 2026 publishes a reviewer guide and area-chair guide; an ICLR blog retrospective on the 2026 review process exists — [ICLR 2026 Reviewer Guide](https://iclr.cc/Conferences/2026/ReviewerGuide); [ICLR 2026 review retrospective](https://blog.iclr.cc/2026/03/31/a-retrospective-on-the-iclr-2026-review-process/) (contents not retrievable from this environment)
- NeurIPS 2026 has introduced a separate Evaluations & Datasets track with its own reviewing guidelines, signalling stricter scrutiny of evaluation methodology — [NeurIPS 2026 Evaluations & Datasets reviewer guidelines](https://neurips.cc/Conferences/2026/EvaluationsDatasetsReviewerGuidelines); [NeurIPS blog announcement](https://blog.neurips.cc/2026/03/23/introducing-the-evaluations-datasets-track-at-neurips-2026/)

### Inferences
- For a cascade/fallback contribution: (1) name the decision mechanism and make it the paper's object of study (what signal triggers fallback, how it is calibrated); (2) report the accuracy–cost Pareto against Adaptive-RAG, IRCoT and a strong fixed pipeline; (3) include oracle-routing and random-routing controls to show the router's gain is not from extra compute; (4) ablate each stage; (5) show robustness across at least two LLM families (one open, one API) since reviewers ask whether gains persist with stronger readers.
- Citing ARR H7 verbatim in a rebuttal is legitimate at *ACL venues; at ICLR/NeurIPS the equivalent defence is empirical (ablations + cost) rather than guideline-based.

### Gaps
- Verbatim reviewer complaints ("engineering", "no single novel component") could not be collected because OpenReview forum pages were inaccessible; the framing patterns above are from how accepted papers present themselves.

## KQ8. Consolidated checklist: what recent accepted multi-hop RAG papers report (datasets, LLMs, metrics)

### Takeaway
Across the accepted papers surveyed, a typical 2025–2026 multi-hop RAG experimental section reports 3 multi-hop datasets (HotpotQA, 2WikiMultiHopQA, MuSiQue; often + Bamboogle), 2–4 LLMs spanning sizes (e.g., Qwen2.5-3B/7B or Llama-3.x 8B/70B) with at least one API model for graph-index work, EM/F1 (+ optional judge accuracy), recall@k for retrieval claims, and a per-query cost table.

### Cited Findings
- LLM choices: Adaptive-RAG used FLAN-T5-XL, FLAN-T5-XXL and GPT-3.5 — [Adaptive-RAG GitHub](https://github.com/starsuzi/Adaptive-RAG); DRAGIN used LLaMA-2-Chat-7B/13B and Vicuna-13B — [DRAGIN HF](https://huggingface.co/papers/2403.10081); HippoRAG 2 used Llama-3.3-70B-Instruct as extraction/filtering LLM with NV-Embed-v2 retriever — [HippoRAG 2 HF](https://huggingface.co/papers/2502.14802); ReSearch trained Qwen2.5-7B/7B-Instruct/32B/32B-Instruct — [ReSearch HF](https://huggingface.co/papers/2503.19470); the HippoRAG repo demonstrates gpt-4o-mini, GPT-4, Llama-3.3-70B-Instruct, NV-Embed-v2 and text-embedding-3-small — [HippoRAG GitHub](https://github.com/OSU-NLP-Group/HippoRAG)
- Retrieval metrics: HippoRAG 2 uses "passage recall@5 to evaluate the retrieval task" and "token-based F1 scores" for QA — [HippoRAG 2 HF](https://huggingface.co/papers/2502.14802); ReSCORE adds "Multi-hop recall at k (MHR@k), measuring recall across iterations" — [ReSCORE HF](https://huggingface.co/papers/2505.21250)
- Datasets: Search-R1's seven (NQ, TriviaQA, PopQA, HotpotQA, 2Wiki, MuSiQue, Bamboogle) — [Search-R1 arXiv](https://arxiv.org/pdf/2503.09516); HippoRAG 2's seven (NQ, PopQA, MuSiQue, 2Wiki, HotpotQA, LV-Eval, NarrativeQA) — [HippoRAG 2 HF](https://huggingface.co/papers/2502.14802)
- Journal venues: a 2025 multi-hop RAG method paper appears in ACM TKDD ("Retrieval-Augmented Generation for Multi-Hop Question Answering Based on Structured Planning") — [ACM TKDD](https://dl.acm.org/doi/10.1145/3789506); ACM TOIS published a Graph RAG survey — [ACM TOIS](https://dl.acm.org/doi/10.1145/3777378)
- Venue confirmations obtained: HopRAG = ACL 2025 (Findings) — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2502.12442?fields=title,venue,year); GFM-RAG = NeurIPS 2025 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2502.01113?fields=title,venue,year); ZeroSearch listed as arXiv only as of retrieval — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2505.04588?fields=title,venue,year); EfficientRAG = EMNLP 2024 main — [ACL Anthology](https://aclanthology.org/2024.emnlp-main.199/); DRAGIN = ACL 2024 main (oral) — [GitHub](https://github.com/oneal2000/DRAGIN); Adaptive-RAG = NAACL 2024 — [ACL Anthology](https://aclanthology.org/2024.naacl-long.389/); SiReRAG = ICLR 2025 — [ICLR poster](https://iclr.cc/virtual/2025/poster/27699); FrugalRAG = ICLR 2026 — [ML Anthology](https://mlanthology.org/iclr/2026/java2026iclr-frugalrag/); Search-R1 = COLM 2025 — [GitHub issue](https://github.com/NomaDamas/AutoRAG-Research/issues/185)

### Inferences
- Practical plan that matches accepted norms: (1) HotpotQA/2Wiki/MuSiQue (+Bamboogle) on a named subset (IRCoT-500 or HippoRAG-1000) AND one full-wiki run on wiki-18/E5 if the method is retrieval-side; (2) two open LLMs of different sizes plus one API model; (3) EM, F1, LLM-judge Acc with judge/human agreement; recall@k if retrieval is claimed; (4) per-query retrieval calls, LLM calls, tokens, latency vs. single-step and vs. Adaptive-RAG/IRCoT; (5) paired bootstrap CIs over questions and 3 seeds for any trained/stochastic component; (6) NeurIPS-style compute statement; (7) ablations + oracle/random routing controls for any conditional logic.

### Gaps
- No TACL or TOIS multi-hop RAG method paper (2024–2026) was located; TKDD and a TOIS survey were the only Q1-journal hits.
- Final venues for ReSearch, R1-Searcher, ReSCORE, LinearRAG and ZeroSearch remain unconfirmed (rate limits / blocked pages).
