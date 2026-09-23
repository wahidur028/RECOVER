# Anchored Recovery Cascade

**Cheap local evidence repair beats expensive global search when a multi-hop RAG system abstains.**

A strong retrieve-rerank-read pipeline answers most multi-hop questions, but on roughly a third of
HotpotQA / 2WikiMultihopQA / MuSiQue questions it returns the sentinel `NOT_FOUND`. We show that most of
those abstentions are *false*: the answer is reachable from documents the system had already retrieved.

The Anchored Recovery Cascade is a conditional fallback that fires **only** on that explicit abstention. It keeps the
documents the first pass selected, ranks the remaining already-retrieved candidates with a cross-encoder conditioned on
the question *and* the incumbent evidence, adds the top one or two, and re-reads. It issues **zero new retrieval
calls** and cannot change an answer the system was willing to give.

| | Macro F1 (mean of 3 seeds, 900 questions each) | Unanswered |
|---|---:|---:|
| BGE-M3 hybrid + cross-encoder rerank (backbone) | 0.505 | 296 / 900 |
| Prior beam-search recovery branch | 0.557 (seed 42) | 243 / 900 |
| **Anchored Recovery Cascade** | **0.617** | **172 / 900** |

Per triggered question the cascade uses **0 retrieval calls** (against 231–416 for the beam-search branch), about
11 cross-encoder pairs, and 1.6 generation calls in its recommended configuration.

> **Status: development results.** All cohorts here are development data reused from earlier work on this project.
> No untouched test set has been run. Read [docs/DESIGN_AND_PROTOCOL.md](docs/DESIGN_AND_PROTOCOL.md) §6 before
> citing any number.

---

## The method

```text
run the frozen backbone (hybrid retrieval → cross-encoder rerank → reader)
if the answer is not exactly NOT_FOUND:
    return it unchanged                                  ← preservation by contract
else:
    E0 = the documents the backbone already selected
    P  = the candidate pool the backbone already retrieved
    stage 1 (optional): re-read E0 with a grounded reader
    stage 2: E1 = E0 + top-k of LocalHopRank(question, E0, P \ E0)      ← 0 retrieval calls
             re-read E1
    return the answer, or keep NOT_FOUND
```

`LocalHopRank` scores each unused candidate with a cross-encoder on `question ⊕ snippet(E0)`, and places candidates
whose title is mentioned in the incumbent text first. Evidence is only ever **added**, never removed, so gold coverage
cannot decrease.

### Why it works (measured, not assumed)

On the 94 abstentions of the live cohort, with gold used only after prediction:

| Observation | Count |
|---|---|
| Abstentions where every gold document was **already in the prompt** (reader failure) | 30 / 94 |
| Abstentions missing gold documents, of which exactly one was missing | 64 / 94, 57 of them one doc |
| Prior beam search **destroyed** complete evidence it started with | 25 / 30 |
| Prior beam search reached full gold coverage | 15 / 94 |
| **Cascade reached full gold coverage** | **64 / 85** |

Full diagnosis and the scripts that produced it: [diagnostics/](diagnostics/).

---

## Results

| Document | Contents |
|---|---|
| [docs/RESULTS_DEV300_THREE_SEEDS.md](docs/RESULTS_DEV300_THREE_SEEDS.md) | headline results, all ablations, cost |
| [docs/RESULTS_PER_DATASET.md](docs/RESULTS_PER_DATASET.md) | HotpotQA / 2Wiki / MuSiQue breakdown with per-dataset CIs |
| [docs/COMPARISON_TABLE.md](docs/COMPARISON_TABLE.md) | every cached baseline vs the cascade, three seeds |
| [docs/LITERATURE_SURVEY_AND_SOTA.md](docs/LITERATURE_SURVEY_AND_SOTA.md) | 2026 SOTA survey and honest novelty assessment |
| [docs/DESIGN_AND_PROTOCOL.md](docs/DESIGN_AND_PROTOCOL.md) | frozen design rationale and evaluation protocol |

Headline ablations, both measured on all three cohorts:

* **Dropping the stage-1 re-read halves the cost** (3.4 → 1.7 generation calls, 19.9 s → 10.4 s per trigger) for a
  small accuracy cost (end-to-end macro F1 0.630 → 0.627 and 0.614 → 0.609 on seeds 43 and 44). Stage 2 only is the
  efficient default; the full cascade is the accuracy-maximising variant.
* **The gain comes from the evidence, not the prompt.** Running the *original, unmodified* reader on the cascade's
  augmented evidence scores 0.466 trigger macro F1, as good as the new grounded reader (0.438). The grounded reader
  contributes precision, not recall.

---

## Reproducing

### 1. Environment

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install torch transformers          # for the cross-encoder
```

Tested with Python 3.10, torch 2.5.1, transformers 5.7.0, one NVIDIA A100.

### 2. Models (all public)

| Role | Model | Source |
|---|---|---|
| First-stage dense retrieval | `BAAI/bge-m3` | Hugging Face |
| Cross-encoder reranker (**used by the cascade**) | `BAAI/bge-reranker-v2-m3` | Hugging Face |
| Reader | `gemma4` via [Ollama](https://ollama.com) | `ollama pull gemma4` |

**The cascade itself needs only the reranker and the reader.** It does not use the fine-tuned support-unit model that
the prior beam-search branch required, which is why re-running it needs no custom checkpoint.

```bash
ollama serve &                       # reader must be reachable at :11434
ollama pull gemma4
```

### 3. Verify without any model

```bash
python anchored_cascade/self_test.py            # dependency-free unit tests
```

### 4. Re-score the published results without running anything

Every prediction is committed, so all tables can be rebuilt offline:

```bash
python anchored_cascade/score_cascade.py --root . \
  --rows results/live94_grounded/cascade_rows.jsonl \
  --dataset-file hotpotqa=data/benchmarks/official/hotpotqa_dev.jsonl \
  --dataset-file 2wiki=data/benchmarks/official/2wiki_dev.jsonl \
  --dataset-file musique=data/benchmarks/official/musique_dev.jsonl
```

For the seed cohorts, first obtain the original dev sets (see [data/README.md](data/README.md)) and point
`--dataset-file` at them; the question ids of each cohort are in [data/cohort_ids/](data/cohort_ids/).

### 5. Run the cascade

```bash
python anchored_cascade/cascade_runner.py --root . \
  --manifest results/trigger_manifest.jsonl --source live_run \
  --output-dir runs/my_run --stages 2 \
  --dataset-file hotpotqa=data/benchmarks/official/hotpotqa_dev.jsonl \
  --dataset-file 2wiki=data/benchmarks/official/2wiki_dev.jsonl \
  --dataset-file musique=data/benchmarks/official/musique_dev.jsonl
```

`--stages 2` is the recommended configuration. Other flags: `--k-add`, `--no-link-first`, `--no-retry`, `--verify`,
`--reader legacy`. The runner writes one JSON row per question with per-stage answers, evidence ids and costs, and
**never loads gold**.

---

## Layout

```
anchored_cascade/     the method: hop completion, reader, runner, scorers, self-test
cessa_phase1/         the frozen backbone package (retrieval, reader, metrics) this builds on
data/                 the 300-question live cohort + question-id lists for the seed cohorts
diagnostics/          the failure analysis scripts and their outputs
docs/                 design, protocol, results, per-dataset tables, literature survey
results/              every prediction row, run manifest and scoring output behind the tables
results/baselines/    cached predictions of all baselines, so comparisons need no re-run
results/prior_work/   the frozen reference and five-control rows of the prior system
```

## Honest limitations

* Development cohorts only; all three seeds were used by earlier experiments on this project.
* One reader (gemma4, ~9B) and one retriever stack. No second model family, no open-domain corpus.
* EM/F1 only. No human or LLM-judge correctness audit of the recovered answers.
* Title-link-first ordering exploits the fact that HotpotQA and 2Wiki were constructed from Wikipedia hyperlinks. It
  is ablated ([docs/RESULTS_DEV300_THREE_SEEDS.md](docs/RESULTS_DEV300_THREE_SEEDS.md) §3) and contributes almost
  nothing on MuSiQue.
* MuSiQue remains weak: about 38 % of its questions are still unanswered after recovery.

## Datasets

This repository redistributes a 300-question subset (100 per dataset) for convenience. The source datasets are
HotpotQA (CC BY-SA 4.0), 2WikiMultihopQA (Apache 2.0) and MuSiQue (CC BY 4.0); please cite the original papers and
respect their licenses. See [data/README.md](data/README.md).

## License

MIT for the code and results in this repository; see [LICENSE](LICENSE). The bundled benchmark
subsets keep their original licenses, listed in [data/README.md](data/README.md).
