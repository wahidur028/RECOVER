# Artifact inventory

This file lists every study record in this branch: where it is, what it supports in the December 3 manuscript, how it was scored, and how you can check it. It also lists the records that are not in the branch.

## Check levels

| Level | Meaning |
|---|---|
| **rerun inference** | The model pipeline runs again on the original inputs. |
| **rescore** | Saved model answers are scored again and the analysis is repeated. |
| **recompute** | Results are calculated again from saved scores or saved retrieval lists. |
| **integrity** | Checksums only. The bytes are the retained server records, but no value is calculated. |
| **inspect** | Records and summaries are supplied. No command for this study was run for this delivery. |

"Reproduced" in [REHEARSAL.md](../REHEARSAL.md) means that the command ran in a clean clone and passed. Each row below gives the highest level that a command in this branch reaches.

## Scoring variants

The manuscript uses **variant B**: alias-inclusive scoring. 2WikiMultihopQA answers are scored against the gold answer plus the aliases of its answer ID. HotpotQA and MuSiQue scoring does not change. **Variant A** is the original single-answer scoring that the run folders recorded at run time. The variant-B values for those runs are in the alias study ledgers (`alias_sensitivity_v1`, `alias_variant_b_main`, `alias_variant_b_supplement`) and in the B exports named below. Variants C and D are sensitivity analyses in `alias_sensitivity_v1`.

## Branch-level commands

Run these from the branch root. The README uses Python 3.12. [REHEARSAL.md](../REHEARSAL.md) records the versions that ran each command for this delivery.

| Command | What it covers | Expected outcome | Level |
|---|---|---|---|
| `python3 -B verify.py` | Table I and Fig. 2 summaries, Table II contrast, all 45 Table III cells, Table IV levels, Fig. 3/S10 savings, S74, Figs. 5–9 estimates | `All requested publication-precision checks passed.` | recompute |
| `.venv/bin/python -B verify.py --bootstrap` | Table II adjusted F1 intervals (20,000 replicates, seed 20261002) | Append two [0.0365, 0.0545], Append four [0.0018, 0.0165], Title only [0.0095, 0.0221] | recompute |
| `.venv/bin/python -B replay_archive.py original-900 …` | Table III, S5, S25–S28: original nine configurations on 900 questions | 15/15 checks | rescore |
| `.venv/bin/python -B replay_archive.py graphs …` | Table III graph rows (HippoRAG 2, OG-RAG), ten F1 contrasts | 19/19 checks | rescore |
| `.venv/bin/python -B replay_archive.py cost-v1 …` | S69–S73: common reader and guided expansion costs | 73/73 checks | rescore |
| `.venv/bin/python -B replay_archive.py whole-pool …` | Fig. 3(b), S18, S69–S74: whole-pool reading from the outset | 101/101 checks | rescore |
| `python3 -B build_evidence.py …` ([REBUILD.md](../REBUILD.md)) | Every `evidence/*.csv` from the pinned public commit `ce2b007` | `Every evidence file matches the publication review snapshot.` | recompute |
| `python3 -B check_studies.py --rebuild-cohorts` | All study ZIPs and primary inputs; redraw of the nine primary cohorts | `All study-archive checks passed.` and 18/18 rebuilt files identical | integrity (ZIPs); recompute (cohorts) |
| `python3 -B primary_inference.py --cohort NNN --data-dir artifacts/primary/cohorts/seedNNN` | Input digests of each primary cohort against the recorded run manifests | Exit status 0 for 101, 102, 103 | integrity |
| `python -B primary_inference.py … --run --smoke` ([INFERENCE.md](../INFERENCE.md)) | Primary GPU pipeline, one question per dataset | Records in a new output directory | rerun inference (smoke only) |
| `python3 -B source/anchored_cascade/self_test.py` | Ranking, retry and admission rules on synthetic inputs | 5 tests pass | recompute (synthetic) |

## Study packages

Each study package is `artifacts/studies/<package>.zip`. Inside, the top folder `<package>/` keeps the original server paths relative to `RECOVER/reports/ler_tkde_validation_v1/`. Each package also holds:

- `PACKAGE_MANIFEST.sha256`: the SHA-256 of every included file.
- `EXCLUDED.tsv`: every file of the server folder that is not included, with its size and the reason.
- `SYMLINKS.tsv`: only if the folder has symbolic links. Links are never copied. Each row gives the target, its size and SHA-256, and the package that holds the target.
- `REVIEW_NOTE.md`: only where a warning is necessary.

To open a package, run `python3 -m zipfile -e artifacts/studies/<package>.zip <new-directory>`. The SHA-256 of each ZIP is in [studies/SHA256SUMS](studies/SHA256SUMS) and in the last section of this file. [studies/PACKAGING_REPORT.json](studies/PACKAGING_REPORT.json) records the counts, the exclusions and the privacy scan of each package. [tools/package_studies.py](../tools/package_studies.py) is the script that made the packages.

| Package (server folder) | Manuscript location | Questions × executions | Scoring | Start with / expected values | Level |
|---|---|---|---|---|---|
| `primary_av2_av3` (`AV2_AV3/`) | Table I, Fig. 2, S4–S16 | 4,500 (3 cohorts × 1,500) × 1; 1,462 initial abstentions (473 / 496 / 493) | A as recorded | `cohortNNN/{backbone,repair,requests}.jsonl`, `run_manifest.json`, `REPORT_THREE_COHORTS.md`. Variant-B levels (macro F1 0.5114 → 0.6357) are in `alias_sensitivity_v1/outputs/summary/main_recovery.csv`. Inputs: [primary/](primary/README.md). | recompute (summaries, via `verify.py`); rerun inference (smoke) |
| `alias_sensitivity_v1` | S4–S16 (B levels), Fig. 6 and S46–S54 (`outputs/tables_B/exclusion_results/`), S65–S68 error penalties (`outputs/tables_B/s17_results/`) | Saved answers of the rescored studies | A, B, C, D | `LER_2WIKI_ALIAS_SENSITIVITY_REPORT.md`; **final alias references** `mapping/alias_refs.json`, `mapping/reference_mapping.csv`; exclusion +0.0224 F1 on 4,171 questions | recompute (summaries, via `verify.py`) |
| `alias_variant_b_main` (`alias_sensitivity_v1_variantB_main/`) | Main-text values under B: Table IV, Fig. 4, Figs. 8–9, reader controls | Ledger | B | `VARIANT_B_MAIN_RESULTS.md`, `variant_B_main_values.csv`; complete-policy trigger F1 0.4155; adaptive-k trigger F1 0.3348 (B) against 0.3339 (original) | recompute (ledger values, via `verify.py`) |
| `alias_variant_b_supplement` (`alias_sensitivity_v1_variantB_supplement/`) | Supplement values under B | Ledger | B | `SUPPLEMENT_VARIANT_B_REPORT.md`, `supp_summary_by_location.csv`. Its line numbers refer to the 26 October supplement draft, not to the December 3 supplement. | inspect |
| `alias_sensitivity_r2_r3` (`alias_sensitivity_v1_r2/`, `_r3/`) | Background to the variant-B choice | Reports | A–D | `REPORT_r2.md`, `REPORT_r3.md` (r3 corrects the r2 contrast count); third-party licence and notice in `third_party/` | inspect |
| `class_ab_v2` (`classAB_v2_oct26/`) | Table II support completion, S4–S16, S46–S54 | 1,462 abstentions (406 Class A, 1,056 Class B) × 4 policies | B | `FINDINGS.md`, `tables/rows_fourpolicy.csv`; Class B support completed by LER 646, Append two 343 | recompute (via `verify.py`) |
| `residual_abstention` (`residual_abstention_nov06/`) | Fig. 5 | 1,462 abstentions × 1 | n/a (answer status) | `FINDINGS.md`, `records/triggers_1462.csv`; 658 answered, 804 unanswered = 404 evidence + 400 reader | recompute (via `verify.py`) |
| `full_v2_ablation_budget_qwen_judge` (`FULL_V2/` four stages) | Table IV, Fig. 4, S17–S24 (ablations, budget); Fig. 8 and S31–S33 (second reader); S34–S36 (judge) | Ablations: cohort 101, 473 abstentions; budget: cohort 102, 496; Qwen: cohort 103, 1,500 questions, 311 abstentions; judge: 192 judgements | A as recorded; B in `alias_variant_b_main` | `RESULTS_SUMMARY.md`, `README.md`. The executed ablation runner is [historical/arms_v2_runner.py](../historical/arms_v2_runner.py), SHA-256 `fd32d133…` (see [INFERENCE.md](../INFERENCE.md)). | recompute (summaries, via `verify.py`) |
| `full_v2_e4_context_profiling` (`FULL_V2/e4`, `context`, `profiling`, `microbench`, `logs`) | S55–S60 (resource profiling, E12). E4 baselines and the context study are earlier work that [COVERAGE.md](../COVERAGE.md) does not cite. | Profiling 60 questions; E4 and context 300 questions | A as recorded | `FULL_V2` `README.md` in the sibling package describes each stage | inspect |
| `closure_oct27` | Table II (variant-B four-policy export), Fig. 3 and S10 (repair cost rows), S17–S24, S37–S45, S55–S60 | 4,500 × 4 policies (18,000 rows) | B export | `CLOSURE_REPORT.md`, `outputs/fourpolicy_policy_scores_B.csv`, `outputs/rows/v2_costs_rows.csv`. **Warning:** `work/verify_two_stage_tracked.py` can fall back to variant A. Read `REVIEW_NOTE.md`. | recompute (Table II, via `verify.py --bootstrap`) |
| `addexp_oct28_r2` (`addexp_v1_oct28_r2/`) and `addexp_oct28_r2_linked_raw` | Fig. 7, S29–S30, S46–S54 | Studies 1–2: 1,462 abstentions × 3 executions; Study 3 (Iter-RetGen): 300 questions × 3 | B (D as sensitivity) | `HANDOVER.md`, `PRIMARY_CONTRASTS.csv`, `ERRATA.md`; title removal +0.0312 F1. The raw run files that `runs/` links to are in `addexp_oct28_r2_linked_raw.zip`. | recompute (estimates, via `verify.py`) |
| `av4_retrieved_pools` (`AV4/`) | Fig. 9, S31–S33 | Cohort 101, 1,500 questions × 2 pool sizes (P20: 711 abstentions; P50: 707) | A as recorded; B in `alias_variant_b_main` | `P20/`, `P50/`, `AV4_CORPUS_MANIFEST.json`. The union corpora are included as `corpus_*.jsonl`. | recompute (summaries, via `verify.py`) |
| `av4_retrieval_provenance` (`av4_retrieval_provenance_nov30/`) | S31–S33: BM25 and BGE-M3 retrieval settings | 3,000 retrieval rows | n/a | `HANDOVER.md`. Command, from the extracted `av4_retrieval_provenance_nov30/`: `python3 code/recheck_from_package.py --root .` → `"all_pass": true`, 10 checks. Check R6 needs PyYAML (tested with 6.0.3); without it, R6 is skipped and 9 checks run. | recompute |
| `review_closure_v1` | Table II four-policy runs, Fig. 6 question types, S37–S45, S65–S68 verification | 1,462 abstentions × 4 policies (5,848 repair outputs) | A as recorded; B in `closure_oct27` | `LER_REVIEW_CLOSURE_HANDOVER.md`, `four_policy/`, `question_types/`, `question_type_exclusion/` | inspect |
| `resource_accounting` (`resource_accounting_nov24/`) | Fig. 3, S10, S37–S45, S55–S60 | 4,500 | n/a (tokens, time) | `outputs/main_policy_resources.json`; 50.6% fewer repair-stage input tokens, 17.6% fewer total reader tokens | recompute (via `verify.py`) |
| `dev_evidence` (`dev_evidence_oct27/`) | S61–S64 (development evidence) | live300 and dev300 seeds | as recorded | `DEVELOPMENT_EVIDENCE_REPORT.md`, `ERRATA_2026-10-28.md` | inspect |
| `common_reader_v1` and `common_reader_v1_alias_scoring` | S69–S74 (common-reader protocol) | 4,500 × 3 executions × 4 policies (54,000 policy rows) | A as recorded; B in the alias-scoring package | `PROTOCOL_v1.0.md`; `CR_V1_ALIAS_FINDINGS.md`, `outputs/aliases/analysis/policy_scores.csv` | inspect (the `cost-v1` replay rescores its cost analysis) |
| `conditional_vs_always_on_v1` | S69–S74 (always-on guided expansion) | 4,500 × 3 executions | B | `analysis/FINAL_RESULTS.md`; macro F1 conditional 0.6413, U2 0.6271, U1 0.6033 | inspect (the `whole-pool` replay rescores S74) |
| `protocols` (`READER_CONTRACT.md`, `protocol_frozen.json`) | S1, S61–S64 (reader contract of the primary protocol) | n/a | n/a | Both files | inspect |
| `campaign_records` (`README.md`, `RERUN_SCOPE.md`, `audit_reconciliation.csv`, `tests/`) | Background to S1–S3 (campaign index, rerun decisions of 2026-10-02) | n/a | n/a | `RERUN_SCOPE.md`. `audit_reconciliation.csv` is an audit history: some rows use the earlier 1,517-abstention result. | inspect |

The four original archives in `artifacts/` (registered SHA-256 in [SHA256SUMS](SHA256SUMS)) hold `adapted_baselines_900_v1/`, `graph_ontology_baselines_v1/`, `cost_analysis_v1/`, `cost_analysis_v2/` and `whole_pool_v1/`. Thus these folders are not repeated under `studies/`.

## Not in this branch

| Item | Reason | How to get it or what replaces it |
|---|---|---|
| `alias_sensitivity_v1/downloads/data_ids.zip` (247 MB) | Third-party download (2WikiMultihopQA IDs and aliases); above the size limit | Official 2WikiMultihopQA release (URL in `alias_sensitivity_v1/SPEC.md`). Its derived alias references are included. |
| Model weights: Gemma 4 E4B (Ollama `gemma4:latest`, digest `c6eb396d…`), Qwen second reader, `BAAI/bge-reranker-v2-m3`, BGE-M3 | Third-party models; size | Public model hubs. Digests are in the run manifests and in `av4_retrieval_provenance`. |
| Open-retrieval dense indexes and caches | Size; can be rebuilt | `av4_retrieved_pools` holds the union corpora and the saved retrieval lists; `av4_retrieval_provenance` holds the settings. |
| The 684 link targets marked `not shared` in `alias_sensitivity_v1/SYMLINKS.tsv` | Unrelated project logs (for example a 2 GB Ollama server log), model folders and earlier work outside the study tree | Each target is listed with its size and SHA-256. |
| `addexp_v1_oct28/` other than the 36 linked run files (6.7 GB) | Superseded by r2; includes repeated smoke runs and indexes | The r2 package and the 36 linked files. |
| Superseded or invalid runs: `AV0`, `AV1`, `AV2`, `AV3`, `AV5`, `AV6`, `AV4_invalid_missing_tokenizer`, `addexp_v1_oct28_r1`, `classAB_v1_oct26`, `FULL_V2/_smoke` | Replaced by the packaged versions | On request. |
| Work that the December 3 manuscript does not report: `answerability_hv_v1_nov02`, `clue_guided_selection_v1`, `open_retrieval_diag_nov03*`, `baseline_consolidation_nov10`, `policy_inference_nov24` | Outside the manuscript | On request. |
| Internal audits: `audit_v2_oct26`, `audit_export_nov05` | Audit working files, not study records | On request. |
| Manuscript drafts and drafting notes: draft `.tex` and `.bib`, PDFs, `compile/` folders, `MANUSCRIPT_PATCH_MAP.md`, `manuscript_handover_for_gpt.md`, `agent_handover_report.md`, `MANUSCRIPT_INTEGRATION.md`, `SUGGESTED_*WORDING.md`, agent instruction notes | Not study records; the manuscript is submitted separately | Each file is listed in the `EXCLUDED.tsv` of its package. |
| `DCR_PAUSE_RECORD.md`, `DCR_STATE_AS_FOUND.md` (addexp r2) | Records of an unrelated project on the shared server | Listed in `EXCLUDED.tsv`. |
| Process markers (`*.pid`, `*.done`, `nohup*`) and Python caches | No content | Listed in `EXCLUDED.tsv`. |
| Conversion record of the validation splits | Not retained on the experiment server | The exact split files are in `primary/full_validation.zip`. |

Some frozen records contain absolute paths of the experiment server, and some historical scripts read those paths. These scripts are kept unchanged as the record. Use the branch-level commands above for checks.

## Privacy and licence review

`tools/package_studies.py` scanned every included file for e-mail addresses, access tokens and private-key patterns. Three matches were reviewed and kept: the GitHub service address and the upstream author address in the public GitHub API record `alias_sensitivity_v1/downloads/repo_main_commit.json`, and the SSH remote address in `closure_oct27/repo/REPO_STATE.md`. A second scan opened the nested archive (`LER_question_type_map.zip`) and searched for credential words. All matches were benchmark passage text. Third-party notices are kept: `alias_sensitivity_v1_r2/third_party/` (2WikiMultihopQA, Apache 2.0) and the vendored Search-o1 prompts under `source/` (MIT). Benchmark licences are in [primary/README.md](primary/README.md) and [LICENSE](../LICENSE).

## Checksums

SHA-256 of every archive and primary input in this branch, copied from the three manifest files.

```text
9ade0981c7a895bece73fb39fc1b763a1247db5dcfe696950cb68b69347e9c6c  artifacts/LER_ADAPTED_BASELINES_900_REPLAY_2026-12-01.zip
709a4b4099be135bdf10596bb30953607b6db3a807bdd4123f2eda7ec290db88  artifacts/LER_COST_ANALYSIS_V1_2026-11-30.zip
517845bb6dbc84beda9c415b7d932e9f2ac1b4d7d48b68eff072e8b1363d63ab  artifacts/LER_COST_ANALYSIS_V2_WHOLE_POOL_2026-12-03.zip
d5c620896e34fbfa6eae81670f6523a6897363790660a5b3b843f97d38fdcabb  artifacts/LER_GO_V1_FULL_HANDOVER_2026-12-02.zip
0a31b8dc839d30f1095b308957490defccbf3733061061f9bc41660c79262c24  artifacts/studies/addexp_oct28_r2.zip
f7dd981bbfa1edfbc5d59f3bb371b4f1dac1960e770e6442f3787dbe39cd6f29  artifacts/studies/addexp_oct28_r2_linked_raw.zip
44693b4889a371dffb2a58862b7e53a74c486d8218e9d417250bf7d2f6be3928  artifacts/studies/alias_sensitivity_r2_r3.zip
18dbded3c6d751aa0538bdcd04dfe4667b580c2ca320ecb55f87e267f837e28b  artifacts/studies/alias_sensitivity_v1.zip
ba330f3d854291d914c5b3f405807acb58ba8630eaf310379c8aa5fc0b10f6eb  artifacts/studies/alias_variant_b_main.zip
c5e288548e1d53904b42893adcdd7e7944f988107bd9244605b82164c3807994  artifacts/studies/alias_variant_b_supplement.zip
fe515fd6717b33e356da0e14730c61da2d33efd502519c18540d9c12ed96a64b  artifacts/studies/av4_retrieval_provenance.zip
5c69b64f14816ef621e574968a545df6cc8d634398dc66ed0143a420e5f74099  artifacts/studies/av4_retrieved_pools.zip
c8b9e6c7c853e6ebf57e9f147a11e933a17f2f76219471c1cf44d068df2a7f14  artifacts/studies/campaign_records.zip
9d73987eff46bea7021839dbb8a6e5d97cd3ba25aeb64e0979bf6206cffd72e1  artifacts/studies/class_ab_v2.zip
dab72177b7079b6a9eaae71fb72ed76fa8f4149fd4612e5ba41ab9c6f2454b49  artifacts/studies/closure_oct27.zip
f47f73e847a27989503dd67357a9584e37b699951a6e11fe77afc334a4ad39f1  artifacts/studies/common_reader_v1.zip
f46f4f29a6e8cd3c06c3db976fd86a636d6ed1f6e818102b19eb1f10c209cac9  artifacts/studies/common_reader_v1_alias_scoring.zip
8fcb2393daf7b4d2068dcf70d78076aa106622472f68d22c62f8fd3241b92739  artifacts/studies/conditional_vs_always_on_v1.zip
34bf66d7b5dddd7964a96fe702784593235b45b2b360970519d1551dc2fd8998  artifacts/studies/dev_evidence.zip
88cab07bfb99ab3050537deb4710f1599be5ecf2b69d9b93e6380a1149526c46  artifacts/studies/full_v2_ablation_budget_qwen_judge.zip
c68c093014df2ddca682b9f1fd5094a22b220d1a268021d742199dff80487c2e  artifacts/studies/full_v2_e4_context_profiling.zip
8eb7e836382003573d437e8f5020a288d6404742453f64e05fa5fca3a5c42145  artifacts/studies/primary_av2_av3.zip
dc39fa945688145c6082a3ff69202a38ace541b9e8888fbcd51c205c3a37c147  artifacts/studies/protocols.zip
fb00ca0a298bbeafd4b08aa19c24c12b37f602db239346fb3a9bf5bc1d0fda2a  artifacts/studies/residual_abstention.zip
fe87a8ef1b371e5d878a7f45edcca9d03e84aa77192f569345a8b3fc959864a0  artifacts/studies/resource_accounting.zip
d187b6609988c639f33556853bd7c405b536c701562a5f6094f535017a0f801c  artifacts/studies/review_closure_v1.zip
8d0799277d3a456b82b1b45b8c1334baac65c9e657f62ecf1eeae7414f128874  artifacts/primary/full_validation.zip
f25901a08edcfde0b26d19af6a509091f3e9aa5f577a1ca718ff34baf9cd32af  artifacts/primary/cohorts/cohort_manifest.json
93e22cbe8a3137becc7448018969fab6c4c644a0f140767ab093ca55da4dc413  artifacts/primary/cohorts/seed101/2wiki_test500_seed101.jsonl
7a9d61f608a878fb160fe84ad77eda58304119b004c10dc4fbf70a20eb155073  artifacts/primary/cohorts/seed101/hotpotqa_test500_seed101.jsonl
eb112e0e4a982c7edcb8cbf99e9456a881b4915582b3a5cf14ccca06a9a5a7ca  artifacts/primary/cohorts/seed101/musique_test500_seed101.jsonl
c229cafcdf1de03f145e19f44b784a3489d6721f46f9e8c51bed7bd05c831e96  artifacts/primary/cohorts/seed102/2wiki_test500_seed102.jsonl
90d0945a9b9266562c3887d00769d6ec16867b44049812837bbf90297ae1eb14  artifacts/primary/cohorts/seed102/hotpotqa_test500_seed102.jsonl
06d28863aa98197ba0dcd218525ae4a560fae8659569b428b8c6897028be6d5b  artifacts/primary/cohorts/seed102/musique_test500_seed102.jsonl
8aea2f9bf1f57f7b6d6a95dbe7140127e9fe019c36e5ede5f4479cd713aee105  artifacts/primary/cohorts/seed103/2wiki_test500_seed103.jsonl
a136840da2c6e3c92fbb554f57006e60a90cde1c3ac98dab44421b4d09927cb9  artifacts/primary/cohorts/seed103/hotpotqa_test500_seed103.jsonl
74bac22585b7547f7ddaf65078a2b362e2cf6e73692b39b333173656c46afb42  artifacts/primary/cohorts/seed103/musique_test500_seed103.jsonl
704b8555848b979c780c0fe937f4c67fc8e5274b6d944cf1256f66bc00b7ddf2  artifacts/primary/exposure_cascade/PROVENANCE.md
b72f2da8c461324fd21c6e56ba14319b9a9b63da196440810edd0d4526d78e44  artifacts/primary/exposure_cascade/exposure_2wiki.txt
7a0a51746e5d938b95276965131dcf972511be3b650d919a52c26fa375c0f463  artifacts/primary/exposure_cascade/exposure_hotpotqa.txt
ff2ccd8c7809b289ecaf9a32712e11fdf1e04abbf468e3b7cd0f5309d631329b  artifacts/primary/exposure_cascade/exposure_manifest.json
055817155cb3261efc1de61128eaf07257de7602331004a8f82e582fd8163382  artifacts/primary/exposure_cascade/exposure_musique.txt
70e51e3e8fbccaa52378e796d1773ec1b43fac6264df10168242004699dc142b  artifacts/primary/exposure_cascade/untouched_2wiki.txt
5e595326c78cbae6fdc8bd716a039be6f2cfe849f27d5efd9d3a9d64ce7c8b90  artifacts/primary/exposure_cascade/untouched_hotpotqa.txt
48ef46b918ed1e9da8d7d2533b36296cb51d707dbe8c9944fae79ab329169358  artifacts/primary/exposure_cascade/untouched_musique.txt
```
