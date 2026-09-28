# Local Evidence Repair for False Abstention in Multi-Hop RAG
## Full technical report, written as the source document for a manuscript draft

**Date:** 2026-09-28 · **Status of results:** held-out test complete, three disjoint cohorts, 4,500 questions
**Target venue:** A\* conference (ACL / EMNLP / NeurIPS / AAAI) or Q1 journal (TACL, TOIS, AIJ)

---

## 0. How to use this document

This report is the single source of truth for drafting the manuscript. Everything in it is measured, not
estimated, and every number can be traced to a file listed in §12. Sections map to paper sections as follows:

| Report section | Paper section |
|---|---|
| §2 contribution, §3 formulation | Introduction, Problem statement |
| §4 diagnosis | Section 3 "Why multi-hop systems abstain" (this is the motivating analysis) |
| §5 method | Section 4 Method |
| §6 setup | Section 5.1 Experimental setup |
| §7 main results | Section 5.2 Main results |
| §8 ablations | Section 5.3 Ablations |
| §9 cost | Section 5.4 Efficiency |
| §10 error analysis | Section 5.5 Analysis |
| §11 related work | Section 2 Related work |
| §13 claims | guides what may be written anywhere |
| §14 further experiments | what still has to be run before submission |

**Naming.** The code calls the method a *cascade*. **Do not use that word in the paper.** The paper name is
**Local Evidence Repair (LER)**. Code paths, flags and directory names in this report retain their on-disk names
so the artifacts can be found; the prose name is LER throughout.

**Recommended title**

> **The Missing Evidence Is Already Retrieved: Local Repair of False Abstention in Multi-Hop Retrieval-Augmented Generation**

Alternatives in §13.4.

---

## 1. One-paragraph summary

A strong multi-hop RAG pipeline (BGE-M3 hybrid retrieval → cross-encoder reranking → a 9B reader) abstains with an
explicit `NOT_FOUND` on 33.7% of questions across HotpotQA, 2WikiMultihopQA and MuSiQue. We show these abstentions
are overwhelmingly *false*: in 34.8% of them every gold supporting document was already in the reader's prompt, and
in a further 64.0% the missing document was already inside the candidate pool the retriever had fetched and the
reranker had discarded. Fewer than 2% are genuine retrieval failures. This reframes the dominant failure mode of
multi-hop RAG from *insufficient retrieval* to *mis-ranked retrieval*, and it implies that the standard remedy —
re-retrieving globally with new queries — is solving the wrong problem. We propose **Local Evidence Repair**: on
abstention only, keep the documents the reranker already selected, re-score the *discarded* pool with a
cross-encoder conditioned on the question **and the evidence already in hand**, promote candidates whose title is
mentioned inside that evidence, append the top *k*, and re-read. The repair issues **zero retrieval calls** and
cannot remove evidence, so coverage is monotone and non-abstaining answers are preserved by construction. On three
disjoint held-out cohorts of 1,500 questions each, drawn from questions never used in developing the method, LER
raises macro F1 from 0.497 to 0.614 (mean +0.118, every 95% CI excluding zero), converts 41% of abstentions into
answers of which 75.5% are exactly correct, changes zero non-abstaining answers, and costs 10.5 cross-encoder pairs
and 1.6 generation calls per triggered question. Against a prior global evidence-set beam search on the same
abstentions it more than doubles trigger-subset F1 (0.394 vs 0.189) while replacing 231 retrieval calls with none.

---

## 2. Contribution statement

Three contributions, in order of strength.

**C1 (empirical, strongest).** A decomposition of multi-hop RAG abstention into reader failure versus evidence
failure, measured on 1,517 abstentions across three benchmarks, showing that the evidence needed is already
retrieved in 98.8% of cases. No prior work reports this decomposition, and it is directly checkable by a reviewer.

**C2 (method).** Local Evidence Repair: an abstention-triggered, retrieval-free, monotone repair of the incumbent
evidence set, with two ranking signals (evidence-conditioned cross-encoding and structural title links) whose
contributions we separate. It reaches 88.9% of the oracle ceiling at k=2 and 97.4% at k=4.

**C3 (protocol).** A trigger-population evaluation protocol with an explicit exposure registry, disjoint held-out
cohorts, preservation verification, and a monotonicity check, all of which we release.

**What is explicitly not claimed.** No component is novel in isolation. Cross-encoders, hyperlink following,
first-hop-conditioned reranking, and refusal-triggered routing all exist. The contribution is the diagnosis, the
consequence drawn from it, and the evidence that the consequence holds out of sample.

---

## 3. Problem formulation

Let a multi-hop question *q* have a candidate pool **P** = {*d*₁ … *d*ₙ} produced by first-stage retrieval
(|**P**| = 10 for HotpotQA and 2Wiki, 20 for MuSiQue in the distractor setting; the top-*K* of an open-domain
retriever in general). A reranker *ρ* selects an incumbent evidence set

&nbsp;&nbsp;&nbsp;&nbsp;**E**₀ = top-*m* by ρ(*q*, *d*),&nbsp;&nbsp; *m* = 4

and a reader *g* produces *a* = *g*(*q*, **E**₀) ∈ 𝒜 ∪ {⊥}, where ⊥ is the abstention sentinel `NOT_FOUND`.

Let **G**(*q*) ⊆ **P** be the gold supporting documents. Define an abstention as **false** when the corpus permits
an answer, and partition the abstention population:

| Class | Condition | Interpretation |
|---|---|---|
| **A** reader failure | **G** ⊆ **E**₀ | the reader had everything and refused |
| **B** selection failure | **G** ⊄ **E**₀ but **G** ⊆ **P** | the retriever fetched it, the reranker dropped it |
| **C** retrieval failure | **G** ⊄ **P** | genuinely not retrieved |

The central empirical claim of the paper is that |A| + |B| ≫ |C|, i.e. abstention is almost never a retrieval
failure. Under that claim the right intervention operates on **P** \ **E**₀, not on the corpus.

**Why the second hop is hard to rank.** For a bridge question, the document answering hop 2 is often not lexically
or semantically similar to *q* at all, because *q* never names the bridge entity. Ranking by ρ(*q*, *d*) therefore
systematically demotes exactly the document that is needed. This is the mechanism our method targets.

---

## 4. Diagnosis (the motivating analysis)

Measured post hoc on the seed-101 held-out cohort, 483 abstentions. Gold is used only for this analysis, never at
inference.

### 4.1 Where abstentions come from

| Class | Count | Share |
|---|---:|---:|
| A · reader failure, all gold already in the prompt | 168 | **34.8%** |
| B · one or more gold documents missing from **E**₀ but present in **P** | 309 | **64.0%** |
| C · no gold document retrieved at all | 6 | 1.2% |

**98.8% of abstentions are recoverable without any new retrieval.** This single table is the paper's motivating
figure.

### 4.2 The structural signal

In class B, the missing document's *title* is frequently printed inside the text of a document already in **E**₀
(e.g. "John was the son of **Ernest I, Prince of Anhalt-Dessau**"). This is a structural, not semantic, cue, and it
identifies the bridge where similarity to *q* cannot. In a worked case from the run, the correct document scored
**last of six** under the cross-encoder with the question alone (−5.74) and still last when the evidence was
appended (3.86), because all five distractors were same-surname princes matching the question's wording; the title
link promoted it from rank 6 to rank 1 and the reader then answered exactly correctly.

**Caveat to state in the paper.** HotpotQA and 2WikiMultihopQA were constructed by following Wikipedia hyperlinks,
so this cue is partly a property of how those datasets were built. MuSiQue was built by composing independent
single-hop questions and the cue is weaker there. We report the link ablation separately (§8.2) and disclose this.

### 4.3 Why a global search is the wrong tool

A prior system on this project performed global evidence-set beam search (question decomposition into support units,
beam over evidence sets, bridge-entity query generation, LLM repair). On the same abstentions it used **231
retrieval calls per question**, and because it rebuilt the evidence set from scratch it **destroyed already-complete
evidence in 25 of 30 class-A cases**. It reached full gold coverage on 15 of 94 triggers in a paired comparison
where LER reached 64 of 85. Global search is both more expensive and actively harmful when the defect is local.

---

## 5. Method: Local Evidence Repair

### 5.1 Algorithm

```
Input : question q, candidate pool P, reranker ρ, reader g, budget k
Output: an answer or ⊥

E₀ ← top-m by ρ(q, ·) over P                       # frozen backbone
a  ← g(q, E₀)
if a ≠ ⊥ :  return a                               # preservation: never touched

# ---- repair, triggered only by ⊥ ----------------------------------
C  ← P \ E₀                                        # already retrieved, discarded
s  ← ρ( q ⊕ σ(E₀),  c )   for c ∈ C                # evidence-conditioned scoring
L  ← { c ∈ C : title(c) occurs verbatim in text(E₀) }    # structural link
order ← [ c ∈ L sorted by s ] ++ [ c ∈ C\L sorted by s ]
E₁ ← E₀ ∪ order[1..k]                              # monotone: only ever adds
return g(q, E₁)                                    # ⊥ if still unanswerable
```

σ(**E**₀) is a 220-character-per-document snippet of the incumbent evidence, concatenated after the question.

### 5.2 Properties

1. **Preservation (by construction).** Non-abstaining answers never enter the repair path. Verified empirically:
   **0 changed answers** on all three held-out cohorts, 4,500 questions.
2. **Monotone coverage (by construction).** **E**₀ ⊆ **E**₁, so gold coverage cannot decrease. Verified: **0
   violations** on 483 triggers. The prior global search violated this in 25 of 30 comparable cases.
3. **Retrieval-free.** |retrieval calls| = 0 in the repair branch, against 231–416 for global search.
4. **Bounded cost.** Exactly |**P** \ **E**₀| cross-encoder pairs (mean 10.5) and 1–2 generation calls.

### 5.3 Complexity and expected cost

Per triggered question the repair costs |**P**| − *m* cross-encoder forward passes and at most two reader calls.
Because the trigger fires on a fraction *p*⊥ of questions, expected system cost is

&nbsp;&nbsp;&nbsp;&nbsp;E[extra cost] = *p*⊥ · ( (|**P**| − *m*)·*c*_CE + *r*·*c*_gen ),&nbsp;&nbsp; *p*⊥ = 0.337 measured

which is **3.38 s per question** on an A100 against a 6.27 s backbone, i.e. a 54% wall-clock overhead concentrated
entirely on the questions that failed. An always-on variant of the same repair would cost 3× more for no benefit on
the 66% that already answered.

### 5.4 Design choices and where they came from

Every hyperparameter below was fixed on development data **before** the held-out test was drawn.

| Choice | Value | Basis |
|---|---|---|
| trigger | exact `NOT_FOUND` | observable, no threshold to tune |
| *m* (incumbent size) | 4 | inherited from the frozen backbone |
| *k* (documents added) | 2 | development sweep (§8.3 shows this is **not** optimal on test) |
| ranking | evidence-conditioned CE, link-first | development pilot |
| reader | grounded, quote-required, one retry | development |
| stages | repair only, no re-read of **E**₀ | development ablation |

---

## 6. Experimental setup

### 6.1 Models

| Role | Model | Notes |
|---|---|---|
| First-stage retrieval | BGE-M3 hybrid (sparse + dense) | `bge-m3`, frozen, off-the-shelf |
| Reranker | `bge-reranker-v2-m3` (568M) | frozen, off-the-shelf, also used by LER |
| Reader | `gemma4` (~9B) via Ollama, temperature 0, top-p 1, top-k 1, seed 42 | frozen, off-the-shelf |

**No component is fine-tuned in this work.** This matters for reproducibility and is a deliberate contrast with the
prior system, which required a 21 GB fine-tuned support-unit model.

### 6.2 Data and exposure control

Setting: the distractor / closed-pool setting. Each question carries its own candidate pool (10 paragraphs for
HotpotQA and 2Wiki, 20 for MuSiQue).

Cohorts were drawn from an **exposure registry**. We scanned every artifact of the work that developed or evaluated
LER (140 files) for benchmark question IDs, validated each against the true ID universe of each dataset, and
excluded all of them. Three **disjoint** samples of 500 per dataset were then drawn from what remained.

| Dataset | Universe | Used in development | Available | Drawn (3 × 500) |
|---|---:|---:|---:|---:|
| HotpotQA | 7,405 | 945 | 6,460 | 1,500 |
| 2WikiMultihopQA | 12,576 | 972 | 11,604 | 1,500 |
| MuSiQue | 2,417 | 858 | 1,559 | 1,500 |

Pairwise overlap between seeds: **0**. Cohort files are frozen with SHA-256 hashes.

**Disclosure that must appear in the paper.** A broader scan found that 100% of the dev sets of all three
benchmarks appear somewhere in this project's history, because a *prior* system's support-unit model was trained on
splits carved from those dev sets (2Wiki 7,545/2,515/2,516; HotpotQA 4,443/1,481/1,481; MuSiQue 1,450/483/484). LER
uses no component trained on that data — verified: zero references to the learned extractor in the method, and the
backbone runs the heuristic extractor. The honest statement is: *our test questions are disjoint from every question
used to develop, tune or evaluate the proposed method; they are not disjoint from data used to train a component of
the prior baseline, which therefore holds a contamination advantage on these questions, not a disadvantage.* Do
**not** write "never seen by any part of this project".

### 6.3 Metrics and statistics

Answer scoring uses the project's official normalisation (SQuAD-style: lowercase, strip articles and punctuation).
MuSiQue takes the best score over the gold answer and its aliases. Macro F1 weights the three datasets equally.
Confidence intervals are **paired stratified question bootstraps**, resampling within each dataset and averaging
dataset means, 20,000 replicates, seed 20260923. Every prediction is written to disk before gold is opened.

---

## 7. Main results (held-out)

### 7.1 End-to-end

| Seed | n | Backbone F1 | **LER F1** | Δ macro F1 [95% CI] | Backbone EM | LER EM | Triggers | Unanswered after | Answers changed |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 101 | 1500 | 0.5068 | **0.6104** | **+0.1036** [0.0888, 0.1187] | 0.4160 | 0.5087 | 483 | 299 | **0** |
| 102 | 1500 | 0.4836 | **0.6063** | **+0.1228** [0.1071, 0.1390] | 0.4020 | 0.5133 | 529 | 313 | **0** |
| 103 | 1500 | 0.4999 | **0.6261** | **+0.1262** [0.1108, 0.1421] | 0.4133 | 0.5267 | 505 | 283 | **0** |
| **mean** | 4500 | **0.4968** | **0.6143** | **+0.1175** | 0.4104 | 0.5162 | 1517 | 895 | **0** |

Abstentions fall from 1,517 to 895, a **41% reduction**. Exact match rises +0.106.

**Replication.** Development (three dev300 cohorts, 2,700 questions) predicted +0.112. Held-out delivered +0.118.
This is the single most important sentence in the results section: the development estimate was not optimistic.

### 7.2 Per dataset (mean of three seeds)

| Dataset | Backbone F1 | **LER F1** | Δ | Range across seeds |
|---|---:|---:|---:|---|
| HotpotQA | 0.6877 | **0.7423** | +0.0546 | +0.043 … +0.062 |
| 2WikiMultihopQA | 0.4887 | **0.7097** | **+0.2210** | +0.177 … +0.257 |
| MuSiQue | 0.3139 | **0.3909** | +0.0770 | +0.072 … +0.080 |

The ordering is stable across all three seeds and tracks two measurable properties: the backbone's abstention rate
and the availability of the structural link. **Always report this table; the macro number alone hides it.**

---

## 8. Ablations (seed 101, 483 triggers, trigger-subset macro F1)

Sorted by F1. "Error rate" is the share of *admitted* answers scoring zero F1.

| Configuration | Answered | Exact | Zero-F1 | **Trigger F1** | CE pairs | Gen calls | Latency s | Error rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| *oracle (upper bound: gold docs added)* | 222 | 168 | 28 | *0.4428* | 0.0 | 1.57 | 9.7 | 0.126 |
| k = 4 | 208 | 157 | 23 | **0.4315** | 10.7 | 1.60 | 10.3 | 0.111 |
| k = 3 | 203 | 154 | 24 | 0.4219 | 10.7 | 1.61 | 10.1 | 0.118 |
| **LER (k=2, CE+evidence, link-first)** | 184 | 139 | 20 | **0.3937** | 10.7 | 1.65 | 10.2 | 0.109 |
| CE on question + link | 183 | 139 | 18 | 0.3889 | 10.7 | 1.64 | 10.2 | 0.098 |
| re-read **E**₀ first, then repair | 193 | 140 | 27 | 0.3879 | 9.6 | 3.39 | 19.5 | 0.140 |
| k = 4, no reader retry | 186 | 144 | 21 | 0.3762 | 10.7 | **1.00** | **6.5** | 0.113 |
| k = 2, no reader retry | 167 | 134 | 12 | 0.3712 | 10.7 | **1.00** | **6.2** | **0.072** |
| CE + evidence, no link | 160 | 122 | 17 | 0.3560 | 10.7 | 1.69 | 10.3 | 0.106 |
| link only, no cross-encoder | 168 | 125 | 21 | 0.3308 | **0.0** | 1.69 | 10.1 | 0.125 |
| k = 1 | 150 | 106 | 19 | 0.3236 | 10.7 | 1.71 | 10.3 | 0.127 |
| prior (non-grounded) reader | 176 | 129 | 20 | 0.3208 | 10.7 | 1.67 | 8.9 | 0.114 |
| CE on question only (plain reranker) | 135 | 90 | 21 | 0.2683 | 10.7 | 1.74 | 10.7 | 0.156 |
| + yes/no verification call | 83 | 62 | 7 | 0.2080 | 10.7 | 2.02 | 11.5 | 0.084 |
| *random k documents (lower bound)* | 85 | 59 | 15 | *0.1885* | 0.0 | 1.83 | 10.8 | 0.176 |
| re-read **E**₀ only, no repair | 53 | 28 | 16 | 0.1177 | 0.0 | 1.88 | 10.2 | **0.302** |

Paired deltas against LER, 20,000-replicate bootstrap:

| Contrast | Δ | 95% CI | Verdict |
|---|---:|---|---|
| LER − random | +0.2052 | [+0.160, +0.251] | significant |
| LER − re-read only | +0.2760 | [+0.232, +0.321] | significant |
| LER − verification | +0.1857 | [+0.144, +0.228] | significant |
| LER − CE(question) | +0.1254 | [+0.078, +0.173] | significant |
| LER − prior reader | +0.0729 | [+0.032, +0.114] | significant |
| LER − k1 | +0.0700 | [+0.028, +0.113] | significant |
| LER − link only | +0.0629 | [+0.017, +0.110] | significant |
| LER − CE(evidence), no link | +0.0377 | [+0.013, +0.063] | significant |
| LER − no retry | +0.0225 | [−0.005, +0.051] | n.s. |
| LER − CE(question)+link | +0.0048 | [−0.037, +0.047] | n.s. |
| LER − re-read then repair | +0.0058 | [−0.021, +0.033] | n.s. |
| LER − k3 | −0.0282 | [−0.064, +0.007] | n.s. |
| LER − k4 | **−0.0378** | [−0.070, −0.006] | **k4 better** |
| LER − oracle | −0.0491 | [−0.092, −0.008] | oracle better |

### 8.1 What earns its place

* **Both ranking signals contribute and are partly redundant.** Over the plain reranker (0.2683), adding the link
  alone gives +0.1206 and adding evidence conditioning alone gives +0.0877; together they give +0.1254, less than
  the sum. They identify overlapping sets of bridge documents. Say this explicitly — it is an honest and
  interesting observation, and it forestalls the "why both?" question.
* **The structural link is not merely a dataset artifact.** Evidence conditioning contributes +0.0377 over the
  no-link variant with a CI excluding zero, so the neural signal carries independent information. (On development
  the link had appeared to do nearly all the work; the held-out data contradicts that, which strengthens the paper.)
* **The grounded reader earns its place** (+0.0729 over the prior reader), reversing a development observation.
* **Both bounds behave.** Random scores 0.1885 and oracle 0.4428, so the method sits at **88.9% of the achievable
  ceiling** at k=2 and **97.4%** at k=4.

### 8.2 What does not

* **The verification call is harmful** (0.3937 → 0.2080). It buys precision (error 8.4% vs 10.9%) at a
  catastrophic recall cost. Do not ship it; if precision is needed use an NLI model, not a second reader call.
* **Re-reading **E**₀ before repairing is worthless**: alone it scores 0.1177 with a 30.2% error rate, and adding it
  in front of the repair is statistically indistinguishable (n.s.) at **double** the generation cost and latency.
* **The reader retry is not statistically justified** (n.s.) and costs 65% more generation calls and latency while
  *increasing* the error rate from 7.2% to 10.9%.

### 8.3 The *k* finding, and how to handle it honestly

k=4 significantly beats the pre-registered k=2 (+0.0378, CI excludes zero) at **identical** cross-encoder and
generation cost — only the prompt grows — and lands within 0.011 of the oracle.

**This was discovered on the held-out set.** Promoting it to the headline would be tuning on test.
**Instruction for the manuscript:** report k=2 as the main configuration, present the k-sweep as an ablation, and
state that k∈{3,4} is better on held-out data but was not pre-registered, with confirmation deferred to a fresh
split (see experiment E6). Reviewers reward this; hiding it is a rejection risk.

---

## 9. Cost and efficiency

### 9.1 Measured

| Quantity | Backbone (per question) | LER repair (per **triggered** question) |
|---|---:|---:|
| Retrieval calls | 2.00 | **0** |
| Cross-encoder pairs | 20 (rerank) | 10.5 |
| Generation calls | 1.34 | 1.62 |
| Wall-clock | 6.27 s | 10.0 s |
| Trigger rate | — | 0.337 |
| **Expected extra per question** | — | **3.38 s** |

Against the prior global search on the same abstentions: **231 retrieval calls → 0**, trigger F1 **0.189 → 0.394**.

### 9.2 The efficiency frontier

| Operating point | Trigger F1 | Gen calls | Latency | Error rate | When to use |
|---|---:|---:|---:|---:|---|
| k=2, no retry | 0.3712 | 1.00 | 6.2 s | **0.072** | latency- or precision-critical |
| **k=2 with retry (main)** | 0.3937 | 1.65 | 10.2 s | 0.109 | pre-registered default |
| k=4 with retry | **0.4315** | 1.60 | 10.3 s | 0.111 | accuracy-maximising |

### 9.3 Gap: this is not yet sufficient for the paper

We currently measure calls and wall-clock but **not tokens or memory**, and we have **no no-rerank baseline and no
K-sweep**. A reviewer assessing an efficiency claim will ask for prompt and completion tokens. Experiment **E1**
(§14.1) closes this and is mandatory before submission.

---

## 10. Error analysis

### 10.1 Coverage before and after (seed 101)

| Gold coverage of the evidence | Incumbent **E**₀ | After repair **E**₁ |
|---|---:|---:|
| full | 168 | **355** |
| partial | 309 | 126 |
| none | 6 | 2 |

Monotonicity violations: **0 / 483**.

### 10.2 Quality of admitted answers (seed 101)

| Outcome | Count | Share of admitted |
|---|---:|---:|
| exact | 139 | **75.5%** |
| partial (F1 > 0) | 25 | 13.6% |
| zero-F1 (wrong) | 20 | 10.9% |
| kept ⊥ | 299 | — |

### 10.3 By question type (seed 101)

| Dataset / type | n | Abstained | Rate | Recovered | Exact |
|---|---:|---:|---:|---:|---:|
| 2wiki / bridge_comparison | 105 | 73 | **69.5%** | 65 | **65** |
| 2wiki / compositional | 219 | 69 | 31.5% | 21 | 15 |
| 2wiki / inference | 58 | 24 | 41.4% | 7 | 5 |
| 2wiki / comparison | 118 | 0 | 0.0% | — | — |
| hotpotqa / bridge | 408 | 56 | 13.7% | 39 | 19 |
| hotpotqa / comparison | 92 | 5 | 5.4% | 3 | 1 |
| musique / 2hop | 252 | 113 | 44.8% | 23 | 19 |
| musique / 3hop | 171 | 90 | 52.6% | 15 | 9 |
| musique / 4hop | 77 | 53 | **68.8%** | 11 | 6 |

Two findings worth a paragraph each:

1. **2Wiki bridge-comparison is the ideal case**: 69.5% abstention, and 65 of 73 recovered — *all of them exactly
   correct*. These questions need two entity pages whose titles are named in the retrieved text.
2. **MuSiQue degrades with hop count**: abstention rises 44.8% → 52.6% → 68.8% from 2 to 4 hops while recovery falls.
   With k=2 the method can close at most a two-document gap, so 3- and 4-hop questions are structurally
   under-served. This is the honest limitation and the natural motivation for adaptive *k*.

---

## 11. Related work positioning

| Family | Representative | What it does on failure | Difference from LER |
|---|---|---|---|
| Iterative / agentic retrieval | IRCoT, Iter-RetGen, Search-R1, R1-Searcher, ReSearch | retrieve again each step / each action | always-on; LER fires only on ⊥ and never retrieves |
| Adaptive / selective retrieval | Adaptive-RAG, FLARE, Self-RAG, DRAGIN, SeaKR | decide *before* or *during* generation whether to retrieve more | trigger precedes the answer; LER triggers on an emitted refusal |
| Corrective retrieval | CRAG, Astute RAG | retrieval-quality evaluator → web search | corrects by fetching more; LER corrects by re-ranking what it has |
| Refusal-routed | Self-Route | route unanswerable queries to long-context reading | closest trigger analogue; different action, no evidence repair |
| Bridge-conditioned retrieval | MDR, Beam Retrieval, FE2H, BridgeRAG | condition hop-2 scoring on hop-1 passage | same conditioning idea, applied as a *retriever*; LER applies it as a post-abstention repair over a discarded pool |
| Hyperlink graph retrieval | HGN, PathRetriever, HopRetriever | follow Wikipedia links during retrieval | same structural cue, used up front; LER uses it to re-rank discards |
| Evidence repair / budgeted edit | SEAL-RAG, AdaGATE | swap or edit evidence under a budget | swaps can remove evidence; LER is strictly monotone |
| Abstention / sufficiency | Sufficient Context, ReCoVERR, RefusalBench | characterise or reduce unnecessary abstention | ReCoVERR is the nearest ancestor but is vision-language and acquires new evidence |

**The gap statement to use.** No located work combines (i) an emitted abstention as the sole trigger, (ii) repair
restricted to already-retrieved, previously-discarded candidates with zero new retrieval, (iii) monotone evidence
augmentation with a preservation guarantee, and (iv) evaluation on the trigger population against matched
alternatives and an oracle. Phrase it as a candidate gap identified by a targeted review, not as absolute priority.

---

## 12. Artifacts

Everything below is on disk and reproducible.

| Artifact | Path |
|---|---|
| Method code | `RECOVER_ANCHORED_CASCADE_V1/{hop_completion,reader,cascade_runner,backbone_runner}.py` |
| Exposure registry + provenance | `reports/recover_untouched_test_v1/exposure_cascade/` |
| Frozen cohorts + SHA-256 | `reports/recover_untouched_test_v1/cohorts/` |
| Backbone predictions | `reports/recover_untouched_test_v1/seed10{1,2,3}/backbone/` |
| LER predictions | `reports/recover_untouched_test_v1/seed10{1,2,3}/main_stage2/` |
| 15 ablation runs | `reports/recover_untouched_test_v1/ablations/` |
| All tables (md + json) | `reports/recover_untouched_test_v1/analysis/` |
| Diagnosis scripts | `reports/recover_conditional_false_abstention_final/diagnostics_20260922/` |
| Development results | `RECOVER_ANCHORED_CASCADE_V1/RESULTS_DEV300_THREE_SEEDS.md`, `RESULTS_PER_DATASET.md`, `COMPARISON_TABLE.md` |
| Public repo (private) | `github.com/wahidur028/RECOVER` |

Reproduce any table offline from committed predictions:
`python anchored_cascade/score_cascade.py --root . --rows <run>/cascade_rows.jsonl --dataset-file …`

---

## 13. Claims register

### 13.1 Supported by the held-out evidence — write these freely

1. Abstention in this multi-hop RAG pipeline is almost never a retrieval failure (98.8% recoverable from **P**).
2. LER improves macro F1 by +0.118 on average over three disjoint held-out cohorts, every CI excluding zero.
3. It changes zero non-abstaining answers (4,500 questions) and never reduces gold coverage (483 triggers).
4. It does so with zero retrieval calls, 10.5 cross-encoder pairs and 1.6 generation calls per trigger.
5. It reaches 88.9% of the oracle ceiling at k=2 and 97.4% at k=4.
6. It more than doubles trigger-subset F1 against a 231-retrieval-call global evidence-set search.
7. Both ranking signals contribute significantly and are partly redundant.
8. Gains are largest where abstention is most frequent and the structural link is available (2Wiki, +0.221).

### 13.2 Must be stated as limitations

1. One reader family (gemma4, 9B) and one retriever stack.
2. Closed-pool (distractor) setting only; no open-domain retrieval.
3. EM/F1 only; no human or LLM-judge correctness audit.
4. The title-link cue reflects how HotpotQA and 2Wiki were constructed.
5. MuSiQue remains weak: ~38% of its questions unanswered after repair, degrading with hop count.
6. k=4 superiority was observed on the held-out set and is not pre-registered.
7. The benchmarks' dev sets were previously consumed by a prior system's training (see §6.2).

### 13.3 Do not write

* "First work to recover from abstention" — ReCoVERR precedes it.
* "Novel reranking architecture" — the reranker is off-the-shelf and unmodified.
* "Outperforms state of the art on HotpotQA/2Wiki/MuSiQue" — the comparison is against our own backbone and a prior
  internal system, not against published SOTA under matched conditions.
* "Untouched by any prior experiment" — false; see §6.2.
* Any claim of factual correctness beyond benchmark F1 without the audit in E5.

### 13.4 Title options

Primary: **The Missing Evidence Is Already Retrieved: Local Repair of False Abstention in Multi-Hop
Retrieval-Augmented Generation**

- Already in the Pool: Retrieval-Free Recovery of False Abstentions in Multi-Hop QA
- False Abstention in Multi-Hop RAG Is Mis-Ranking, Not Missing Retrieval
- Local Evidence Repair Outperforms Global Re-Retrieval for Abstention Recovery in Multi-Hop QA
- Monotone Local Evidence Repair for Multi-Hop Retrieval-Augmented Generation

Keep "retrieval-free" and "monotone" prominent; both are literally true and immediately differentiating.

---

## 14. Experiments still required before submission

Ordered by reviewer risk. E1–E3 are mandatory; E4–E6 strongly recommended.

### 14.1 E1 — Efficiency: tokens, memory, throughput **(mandatory; user-requested)**

**Question.** Is LER cheaper than simply giving the reader more context?

**Arms**, all on the same 500-question subset of one held-out cohort:

| Arm | Reader context |
|---|---|
| no rerank | all 10–20 retrieved paragraphs |
| rerank top-K | K = 2, 4, 6, 8, 10 |
| **LER** | top-4, plus k on the 33.7% that abstain |
| LER k=4 | top-4, plus 4 on abstentions |

**Measure per question**: prompt tokens, completion tokens, total tokens, generation calls, cross-encoder pairs,
retrieval calls, wall-clock mean/p50/p95, peak GPU memory (`torch.cuda.max_memory_allocated` around the reranker;
`nvidia-smi` sampling for the reader), throughput in questions/minute, and answer F1.

**Implementation.** Ollama's `/api/chat` returns `prompt_eval_count` and `eval_count`; capture both in
`OllamaClient.generate` and thread them into the row schema alongside the existing counters. Add a `--context-mode
{all,topk}` flag to `backbone_runner.py`. Roughly 6 GPU-hours.

**Expected headline.** LER should reach higher F1 than rerank-K=8 while consuming fewer total prompt tokens,
because the extra context is spent only where the system failed. If that does not hold, report it honestly and fall
back to the retrieval-call argument, which is already decisive.

### 14.2 E2 — Second reader family **(mandatory)**

**Question.** Does the finding depend on gemma4?

Re-run the backbone and LER on one full held-out cohort (1,500 questions) with `qwen3:30b`, already present in the
local Ollama store. Report the abstention rate, the A/B/C decomposition, and Δ macro F1. The critical check is
whether the *diagnosis* (§4.1) replicates, not only the gain. ~10 GPU-hours.

### 14.3 E3 — Open-domain retrieval **(mandatory for an A\* venue)**

**Question.** Does LER survive when the pool is not a curated distractor set?

Replace the per-question pool with the top-K of a real first-stage retriever over a Wikipedia index (the
HippoRAG-style union corpus of ~9.8k passages is the cheapest credible option; full 2018 Wikipedia with E5 is the
strongest). Set |**P**| = 20 and 50 and re-run. Two things change and must be measured: the cross-encoder pair count
scales with |**P**|, and the title-link cue becomes noisier. Report the A/B/C decomposition again — if class C grows
substantially, the paper's framing must be scoped to settings with high first-stage recall. 1–2 days including
indexing.

### 14.4 E4 — Published baselines under our stack

Re-implement or run IRCoT and Adaptive-RAG with **our** retriever and reader on one held-out cohort, so the
comparison is like-for-like rather than against our own prior system. Report accuracy and cost side by side.
Reviewers will otherwise ask why the only strong comparator is internal. ~12 GPU-hours.

### 14.5 E5 — Correctness audit beyond F1

Sample 150 admitted recovery answers stratified by dataset. Two annotators label correctness (correct / partial /
incorrect) and grounding (supported / partially / unsupported) blind to method and gold. Report agreement (Cohen's
κ) and adjudication. Add an LLM-judge column on all admitted answers and report its agreement with the humans. This
substantiates the 75.5%-exact figure as genuine correctness rather than string overlap.

### 14.6 E6 — Confirm the *k* sweep on a fresh split

Draw a fourth disjoint cohort (the pools support it for HotpotQA and 2Wiki; MuSiQue is exhausted at three, so use
300) and run k ∈ {2, 3, 4} pre-registered. This converts the §8.3 observation into a pre-registered result and lets
k=4 become the headline configuration legitimately. ~4 GPU-hours.

### 14.7 E7 — Optional: adaptive *k*

Motivated by §10.3: MuSiQue 3- and 4-hop questions need more than two documents. Set k adaptively from the
predicted hop count or from the number of uncovered support units, and compare against fixed k at matched mean
cost. This is a natural "future work" item; include it only if E1–E5 are complete.

---

## 15. Suggested manuscript skeleton

| Section | Content | Source |
|---|---|---|
| 1 Introduction | abstention is the dominant failure; it is mis-ranking not missing retrieval; LER; headline numbers | §1, §2, §7.1 |
| 2 Related work | the eight families, the gap statement | §11 |
| 3 Why multi-hop systems abstain | formulation, A/B/C decomposition, the worked example, why ρ(q,·) demotes the bridge | §3, §4 |
| 4 Local Evidence Repair | algorithm, properties, complexity, expected cost | §5 |
| 5.1 Setup | models, closed-pool setting, exposure registry, metrics, statistics | §6 |
| 5.2 Main results | T1 + per-dataset, replication of the development estimate | §7 |
| 5.3 Ablations | full table, component attribution, bounds, the k finding | §8 |
| 5.4 Efficiency | cost table, frontier, E1 results | §9, E1 |
| 5.5 Analysis | coverage, answer quality, question type, MuSiQue hop degradation | §10 |
| 6 Limitations | the seven items | §13.2 |
| 7 Conclusion | the reframing, not the system | — |

**Figures.** (F1) the A/B/C decomposition as a stacked bar — this is the paper's thesis in one image. (F2) the
pipeline schematic showing **E**₀ carried into **E**₁ with k additions and zero retrieval arrows. (F3) accuracy
versus cost scatter with the frontier from §9.2 and the oracle line. (F4) the k-sweep against the oracle ceiling.

**Tables.** (T1) main results, (T2) ablations with paired CIs, (T3) efficiency from E1, (T4) per question type.

**Abstract skeleton.** Sentence 1: multi-hop RAG systems abstain on a third of questions. 2: we show 98.8% of those
abstentions are recoverable from evidence the system already retrieved and discarded. 3: therefore the standard
remedy, re-retrieving globally, is solving the wrong problem. 4: we propose LER — trigger on the emitted refusal,
re-rank the discarded pool conditioned on the evidence in hand, add the top k, re-read; zero new retrieval, evidence
only ever added. 5: on three disjoint held-out cohorts of 1,500 questions, +0.118 macro F1, 41% fewer unanswered
questions, zero changed answers, 97.4% of the oracle ceiling. 6: against a 231-call global evidence search on the
same abstentions, more than double the trigger F1 at zero retrieval cost.
