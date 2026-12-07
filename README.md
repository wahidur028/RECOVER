# Reproduce Local Evidence Repair (LER)

**Paper:** *Evidence-Conditioned Passage Selection for Bounded Repair in Multi-Hop Question Answering* (December 3 manuscript and supplement).

LER revisits an existing passage pool when the initial reader abstains. This repository lets you check the paper at three levels: recalculate reported results from saved scores, rescore saved model answers, or run the primary model pipeline with the original cohort files. Start with the CPU check below. The table after it points to the evidence for each experiment.

## Start with the main result

If you have access to the private GitHub repository, use its **Code** menu to copy the clone URL. Substitute it for `PRIVATE_CLONE_URL` in the first command. If you received the handoff ZIP instead, unzip it and use `./LER-TKDE-review.bundle` as the clone URL. Both routes use the same branch and include the four replay archives.

```sh
git clone --branch For_review PRIVATE_CLONE_URL LER-TKDE-review
cd LER-TKDE-review
python3.12 -B verify.py
```

Use Python 3.12 for the CPU checks. This first command needs only the standard library, runs offline, and prints the comparison for each result. Look for these lines:

```text
Relative F1 gain and whole-pool gain retained (%) | 24.3 | 89.8
Table II LER minus Append two | 0.0455
All requested publication-precision checks passed.
```

The first result uses the **complete repair policy** on 4,500 questions. Its macro F1 increases from 0.5114 to 0.6357 over initial RAG. The second uses a **separate matched-selector experiment** on the same questions. It compares LER with adding up to two question-ranked passages and gives a relative F1 gain of 7.75%. Use the study-specific files below when reproducing either result.

## Find a result and its inputs

Each linked CSV opens directly in the checkout. E2E means end-to-end over all questions. The matched and repeated studies use the paper's alias-inclusive scoring. Keep the cohort, dataset, question ID and, where applicable, execution ID when pairing rows.

| Paper location and question | Files to open | What you can verify |
|---|---|---|
| Table I and Fig. 2. How many abstentions were repaired? | [Primary cohort scores](evidence/primary.csv), [one record per initial abstention](evidence/triggers.csv), [frozen question IDs](manifests/) | The quick check averages three cohort summaries and counts 658 returned answers, including 501 exact, among 1,462 initial abstentions. The primary CSV has one row per cohort. |
| Table II. Does selection help with the same two-passage budget? | [18,000 question–policy scores](evidence/matched.csv), [support completion on initially abstained questions](evidence/support.csv) | Recompute the +0.0455 F1 contrast. The bootstrap command below gives the adjusted interval [0.0365, 0.0545]. LER and Append two completed 646 and 343 of the 1,056 Class B support sets. |
| Table III and S5. How do the adapted methods compare? | [900-question manifest](manifests/baselines_900.csv), [per-method scores and resources](evidence/baselines.csv), [native graph timers](evidence/graph_timers.csv) | The quick check reproduces all 45 displayed cells. LER F1 is 0.6370. The two graph times of 38.57 and 56.55 seconds are rounded lower bounds including indexing. Use the graph replay below to rescore the expanded comparison. |
| Table IV and Fig. 4. What changes under ablation? | [Component and reader ablations](evidence/ablation.csv), [budget and transfer summaries](evidence/transfer_budget.csv), [executed ablation runner](historical/arms_v2_runner.py) | Check the reported cohort-1 summaries for the 473 initially abstained questions. The complete policy's trigger F1 is 0.4155. These inputs contain summary values for the ablations. |
| Fig. 3 and S10. What does repair cost after abstention? | [Shared initial-reading tokens](evidence/baseline_tokens.csv), [per-trigger repair costs](evidence/repair_cost.csv) | LER uses 50.6% fewer repair-stage input tokens and 17.6% fewer total reader tokens than whole-pool rereading **after abstention**. |
| Fig. 3(b) and S18, Tables S69–S74. What if the reader receives more passages from the start? | [Question–execution scores and costs](evidence/common.csv), [whole-pool replay archive](artifacts/LER_COST_ANALYSIS_V2_WHOLE_POOL_2026-12-03.zip) | Three executions per question. In S74, conditional LER and whole-pool reading **from the outset** score 0.6413 and 0.6437 F1. LER uses 10.0% fewer reader tokens and takes 2.67 seconds longer per question in the recorded sessions. |
| Figs. 5–9. Where do gains persist? | [Residual abstentions](evidence/triggers.csv), [question-type exclusion](evidence/exclusion.csv), [title removal](evidence/title.csv), [second reader and retrieved pools](evidence/transfer_budget.csv) | Fig. 5 uses individual trigger records. The other files contain saved estimates, including +0.0224 F1 after bridge-comparison exclusion and +0.0312 after selector-side title removal. |

For Algorithm 1, start with the [selector](source/anchored_cascade/tkde_validation/v2_common.py), [primary runner](source/anchored_cascade/tkde_validation/ler_v2_runner.py), and [repair reader](source/anchored_cascade/reader.py). To see which supplementary analyses have runnable commands and which have retained summaries, use the [paper-to-evidence index](COVERAGE.md). The [evidence provenance file](evidence/provenance.json) records the original path and checksum of each source used to build the CSVs.

## Recompute intervals and rescore saved answers

From the repository root, create the analysis environment once. These commands use a POSIX shell and Python 3.12. The tested dependency is pinned in [requirements-replay.txt](requirements-replay.txt).

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-replay.txt
.venv/bin/python -B verify.py --bootstrap
```

For Table II the last command resamples questions within the nine cohort–dataset groups, using 20,000 replicates and seed 20261002. It prints the adjusted F1 intervals for Append two, Append four and Title only. All three must agree with the paper at the printed precision.

To repeat one study's original analysis, choose its command below. The ZIPs are under [artifacts/](artifacts/) and the launcher extracts each to a temporary directory. The launcher verifies the archive checksum before executing the scorer and exits with an error on disagreement. To retain the console output, redirect it to a local text file.

```sh
.venv/bin/python -B replay_archive.py original-900 artifacts/LER_ADAPTED_BASELINES_900_REPLAY_2026-12-01.zip
.venv/bin/python -B replay_archive.py graphs artifacts/LER_GO_V1_FULL_HANDOVER_2026-12-02.zip
.venv/bin/python -B replay_archive.py cost-v1 artifacts/LER_COST_ANALYSIS_V1_2026-11-30.zip
.venv/bin/python -B replay_archive.py whole-pool artifacts/LER_COST_ANALYSIS_V2_WHOLE_POOL_2026-12-03.zip
```

| Command | Successful outcome | Which result it covers |
|---|---|---|
| `original-900` | 15/15 checks | Original nine configurations on 900 questions. Its eight F1 contrasts use 99.375% adjusted intervals. |
| `graphs` | 19/19 checks | Graph-extended comparison on the same 900 questions. Use this for the final Table III family of ten F1 contrasts with 99.5% intervals. |
| `cost-v1` | 73/73 checks | Earlier common-reader and guided-expansion cost study. |
| `whole-pool` | 101/101 checks | Extended cost study including first-read whole-pool controls, 148,500 policy–question–execution records and Table S74. |

To inspect the raw evidence, extract the relevant ZIP separately. In `original-900`, start with its README and `original_export/`. In `graphs`, start with `HANDOVER.md` and `study/runs/`. In `whole-pool`, start with `export/per_question.csv`, `export/references.jsonl` and `whole_pool_v1/`. The two cost studies overlap. Concatenating them would count earlier runs twice.

## Run the model on the original questions

The commands above operate on recorded outputs. To inspect ranking, retry and admission behavior using synthetic inputs, run:

```sh
python3.12 -B source/anchored_cascade/self_test.py
```

For an actual model run, follow [the primary inference guide](INFERENCE.md). You need the three full 500-question JSONL files per cohort, the pinned reader and reranker, and the CUDA/Ollama environment. The [primary manifests](manifests/primary/) give the expected input and code digests. At handoff preparation, the nine full primary input files were still on the server-side collection list. Check the published branch's artifact inventory or request the exact files from the authors. The similarly named 100-question subsets inside the graph archive cannot run the full primary experiment. Fresh GPU answers and timings may vary with the serving session.

If you need to trace a CSV back to its original export, follow [the evidence rebuild instructions](REBUILD.md). A checksum or numerical mismatch makes the relevant command exit unsuccessfully. If a ZIP is missing, check that you cloned `For_review` and compare the filename with the [archive manifest](artifacts/SHA256SUMS).

**Versions.** This package targets the December 3 manuscript, SHA-256 `6bf080d51fb24a3094516e75c9f4aec2819687a4aa729c1a2671d783ca382aec`. The implementation snapshot is [LER integration commit ce2b007](https://github.com/wahidur028/LER/tree/ce2b0072ca1156389b1a7ca6a5b2e83d21176f53).
