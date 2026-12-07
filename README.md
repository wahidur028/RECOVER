# Local Evidence Repair — TKDE review materials

**Evidence-Conditioned Passage Selection for Bounded Repair in Multi-Hop Question Answering**, December 3 submission. The primary evaluation uses 4,500 questions from HotpotQA, 2WikiMultihopQA and MuSiQue. LER raises end-to-end macro F1 from 0.5114 to 0.6357. In the separate matched-selector experiment, LER exceeds question-only Append two by 0.0455 F1. These numbers come from different repair executions.

## Start here

From the repository root on Python 3.12, run:

```sh
python -B verify.py
python -B source/anchored_cascade/self_test.py
```

The first command uses the standard library and runs offline. It checks evidence digests, question identities and duplicates, recalculates results from the bundled scores, and compares the values at manuscript precision. It exits with a failure on disagreement. The second exercises ranking and reader logic with synthetic inputs. For the exact evidence available for each table and figure see [COVERAGE.md](COVERAGE.md).

To recompute the three adjusted Table II F1 intervals, install the tested CPU dependency and run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-replay.txt
.venv/bin/python -B verify.py --bootstrap
```

The paired bootstrap draws 20,000 replicates within the nine cohort–dataset cells with seed 20261002. The frozen alias-inclusive scores are the publication scoring variant. The 98.33% intervals apply to this three-comparison family.

## Replay saved answers with an author-supplied archive

Run from this checkout using the original ZIP filenames below. Replace the `/path/to/` prefix with the archive directory. The launcher checks the ZIP digest, runs the archived scorer in a temporary directory and checks the resulting report. The optional NumPy environment above supports all three commands. The graph and whole-pool archives contain model outputs and additional experiment records. Obtain them from the authors through the agreed reviewer access route.

```sh
.venv/bin/python -B replay_archive.py original-900 /path/to/LER_ADAPTED_BASELINES_900_REPLAY_2026-12-01.zip
.venv/bin/python -B replay_archive.py graphs /path/to/LER_GO_V1_FULL_HANDOVER_2026-12-02.zip
.venv/bin/python -B replay_archive.py whole-pool /path/to/LER_COST_ANALYSIS_V2_WHOLE_POOL_2026-12-03.zip
```

| Study | Expected result | Interpretation |
|---|---|---|
| Original 900-question comparison | 15/15 | 8,100 saved answers, nine configurations. Eight original F1 contrasts use 99.375% adjusted intervals. |
| Graph-extended comparison | 19/19 | Same 900 questions. Table III uses native graph answers. The expanded primary family has ten F1 contrasts and 99.5% intervals. Two common-reader graph variants are separate diagnostics. |
| Whole pool from the outset | 101/101 | 148,500 policy–question–execution rows, 11 policies and 20,000 bootstrap replicates. The archive supplies the scoring reference file omitted from the development repository. |

**Read resource comparisons by study.** The Table III graph times, 38.57 and 56.55 seconds, are rounded lower bounds from index and query request plus embedding times. The default verification reconstructs them from per-question timing components. LLM counts include generation for indexing. In S10, conditional whole-pool rereading gives 50.6% repair-input and 17.6% total reader-token savings for LER. In S18, reading the whole pool from the first call gives 10.0% total reader-token savings for LER and 2.67 seconds longer observed policy time in separate serving sessions.

## Trace the score exports

To rebuild every bundled evidence CSV and its source digests, check out the recorded integration commit, extract the registered graph handover, and run:

```sh
python -B build_evidence.py --upstream /path/to/LER --graph-study /path/to/LER_GO_V1_FULL_HANDOVER_2026-12-02/study --out /path/to/new-evidence
```

The command compares rebuilt evidence with the release manifest. The graph archive supplies the four original timing components for each native question. All other projections come from the pinned Git tree.

## Method inspection and fresh inference

The primary method is in `source/anchored_cascade/tkde_validation/v2_common.py` and `ler_v2_runner.py`. The repair reader is in `source/anchored_cascade/reader.py`. The publication configuration uses four initial passages, up to two additions, a 220-character digest prefix, a joint 512-token reranker limit, and a 1,800-character display limit per passage. Supplement S1 defines the retry and lexical admission rules. `historical/arms_v2_runner.py` is the executed cohort-1 ablation runner. `evidence/provenance.json` maps each projected evidence file back to the original records and SHA-256.

For reproducing primary inference, see [INFERENCE.md](INFERENCE.md). The CPU checks above use retained results. A successful CPU replay does not establish that a fresh GPU run will emit identical answers or timing.

Source snapshot: `wahidur028/LER`, commit `ce2b0072ca1156389b1a7ca6a5b2e83d21176f53`. The source files under `source/` are inspection copies; some historical scripts retain original server paths. The documented reviewer entry points resolve paths from this checkout or explicit arguments. The manuscript ZIP used for this mapping has SHA-256 `6bf080d51fb24a3094516e75c9f4aec2819687a4aa729c1a2671d783ca382aec`. The source license and bundled third-party notices accompany their respective code.
