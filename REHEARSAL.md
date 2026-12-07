# Rehearsal record

This file records the checks that ran for this delivery. Each check ran in a new clone of the `LER-Review` branch. "Reproduced" in [the artifact inventory](artifacts/INVENTORY.md) refers only to these runs.

## Clean-clone CPU checks (2026-12-07, commit `85f629e`)

The clone had a clean working tree before and after the checks. No file was a Git LFS pointer. The next commit adds only this file and two documentation notes about PyYAML.

| Environment | Version |
|---|---|
| CPU checks | Python 3.13.9; NumPy 2.3.5 (installed from `requirements-replay.txt` in a new virtual environment); Git 2.34.1 |
| Python 3.12 | Not installed on the experiment server. The README commands ran with `python3` (3.13.9). |

| Command | Result | Time |
|---|---|---|
| `cd artifacts && sha256sum -c SHA256SUMS` | 4/4 OK | 1 s |
| `python3 -B verify.py` | `All requested publication-precision checks passed.` | 1 s |
| `python3 -B source/anchored_cascade/self_test.py` | `SELF_TEST=PASS` | 1 s |
| `.venv/bin/python -B verify.py --bootstrap` | Passed. Append two [0.0365, 0.0545], Append four [0.0018, 0.0165], Title only [0.0095, 0.0221] | 51 s |
| `replay_archive.py original-900` | 15/15 checks passed | 51 s |
| `replay_archive.py graphs` | 19/19 checks passed | 105 s |
| `replay_archive.py cost-v1` | 73/73 checks passed | 75 s |
| `replay_archive.py whole-pool` | 101/101 checks passed | 132 s |
| Evidence rebuild ([REBUILD.md](REBUILD.md), public LER at `ce2b007` over HTTPS) | `Every evidence file matches the publication review snapshot.` | 8 s |
| `python3 -B check_studies.py --rebuild-cohorts` | 22/22 study ZIPs; 1,727 files match their package manifests; 19/19 primary files; 18/18 rebuilt cohort files byte-identical | 10 s |
| `primary_inference.py --cohort 101/102/103` (validation only) | All three: `Primary code and all three frozen cohort files match the run manifest.` | < 1 s each |
| `av4_retrieval_provenance`: `code/recheck_from_package.py --root .` (all 3,000 rows) | `all_pass: true`; 9 checks passed, R6 skipped because PyYAML was not installed in the replay environment. With PyYAML 6.0.3, R6 passed on a 50-row sample. | 121 s |

## GPU smoke (2026-12-07, same branch content)

Command: `primary_inference.py --cohort 101 --data-dir artifacts/primary/cohorts/seed101 --reranker-dir <bge-reranker-v2-m3-complete> --out <new directory> --run --smoke`.

| Environment | Version |
|---|---|
| Python, PyTorch, CUDA, Transformers | 3.10.19, 2.5.1, 12.4, 5.7.0 (the recorded primary stack) |
| Ollama and reader | 0.34.2; `gemma4:latest`, digest `c6eb396dbd59…` (Q4_K_M) |
| GPU | One NVIDIA A100-SXM4-40GB, driver 575.57.08 |

Result: exit status 0 in 83 s. `STATUS=COMPLETE`, 3 questions (one per dataset), 2 repair triggers, 2 repair rows, `GOLD_USED=NONE`.

Comparison with the original cohort-101 records (`artifacts/studies/primary_av2_av3.zip`, `AV2_AV3/cohort101/`):

| Question | Initial stage | Repair stage |
|---|---|---|
| HotpotQA `5a71148b5542994082a3e567` | Same answer, ranking, pool and trigger decision (no trigger) | Not triggered |
| 2Wiki `00fe8ebc08e311ebbda4ac1f6bf848b6` | Same answer, ranking, pool and trigger decision | Same answers: LER and whole pool both `Cross Of Love`. Quotes, completion tokens and times differ. |
| MuSiQue `2hop__10620_49084` | Same answer, ranking, pool and trigger decision | **Different answers.** LER: `Liam Garrigan` (original `NOT_FOUND`); whole pool: `Liam Garrigan` (original `Liam Thomas Garrigan`). The number of LER generation calls, the token counts and the admission fields also differ. |

For both triggers, the passage selection was identical to the original: the fields `added` and `evidence` of both arms, `ranking` and `query` of the LER arm, and the initial-stage record `e0`. Thus the differences come from generation in this serving session. The fields `arm_order` and `trigger_index` also differ: the smoke run has 2 triggers and the original run has 473. A full cohort run and the rescoring of fresh outputs were not done.
