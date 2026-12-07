# Primary inputs: the nine 500-question cohort files

This folder holds the exact inputs of the primary experiment (Table I, Fig. 2, Table II and S4–S16): three seeds × three datasets × 500 questions = 4,500 questions. It also holds everything that is necessary to redraw these files.

| Path | Content |
|---|---|
| `cohorts/seedNNN/{hotpotqa,2wiki,musique}_test500_seedNNN.jsonl` | The nine primary input files (NNN = 101, 102, 103). One benchmark record per line, copied byte for byte from the validation split. |
| `cohorts/cohort_manifest.json` | The original manifest of the draw: seeds, pool sizes, SHA-256 and size of each file, and zero pairwise overlap between seeds. |
| `exposure_cascade/` | The exposure registry (built 2026-09-24). `untouched_*.txt` are the candidate pools. `exposure_*.txt` are the questions used during development. `PROVENANCE.md` explains what the registry excludes and what it does not exclude. |
| `full_validation.zip` | The three full validation splits that the draw reads: HotpotQA 7,405, 2WikiMultihopQA 12,576 and MuSiQue 2,417 questions. |
| `SHA256SUMS` | SHA-256 of every file above. |

## Check the inputs

Run these commands from the branch root. The first command needs only the standard library. The second command also needs the CUDA/Ollama environment of [INFERENCE.md](../../INFERENCE.md) only if you add `--run`.

```sh
python3 -B check_studies.py --rebuild-cohorts
for s in 101 102 103; do python3 -B primary_inference.py --cohort $s --data-dir artifacts/primary/cohorts/seed$s; done
```

- `check_studies.py --rebuild-cohorts` runs the executed builder [build_test_cohort.py](../../source/anchored_cascade/build_test_cohort.py) in a temporary directory. A pass means that all nine cohort files and all nine frozen ID lists under [manifests/](../../manifests/) are byte-identical, and that the rebuilt manifest is equal to `cohort_manifest.json` (the server path `exposure_dir` is not compared).
- `primary_inference.py` without `--run` compares each file with the input digests in the recorded primary run manifests ([manifests/primary/](../../manifests/primary/)). It loads no model.

## How the cohorts were drawn

1. The exposure registry removed every question that appears in any development or evaluation artifact of the method: 945 HotpotQA, 972 2WikiMultihopQA and 858 MuSiQue questions. The candidate pools that remain have 6,460, 11,604 and 1,559 questions.
2. For each dataset, `build_test_cohort.py` shuffles the pool once with `random.Random(20260923)`. It gives the first 500 IDs to seed 101, the next 500 to seed 102 and the next 500 to seed 103. Thus the seeds are disjoint.
3. The builder copies the selected lines unchanged from the validation split and sorts them by question ID.

The seed labels 101–103 name the cohorts. They are not random seeds of the draw.

## Source and licences

The three splits are the full development (validation) sets of the public benchmarks, stored as one JSON object per line. Each cohort line is byte-identical to one line of these splits.

| Dataset | Licence | Record layout in this copy | SHA-256 of the split |
|---|---|---|---|
| HotpotQA, distractor setting (Yang et al., 2018) | CC BY-SA 4.0 | Hugging Face `hotpot_qa` layout: `id`, `context` {`title`, `sentences`}, `supporting_facts` {`title`, `sent_id`} | `c301b4d689fabff61df514e4511a4688e8e10a16ed2cee28484bc85ed8dc72e4` |
| 2WikiMultihopQA (Ho et al., 2020) | Apache License 2.0 | `_id`; `context`, `supporting_facts` and `evidences` are JSON-encoded strings | `7234ba683f479270a44704f3853dbf185edc1806e5ab6836cf0e6c0b873c855a` |
| MuSiQue-Ans v1.0 (Trivedi et al., 2022) | CC BY 4.0 | MuSiQue release layout: `id`, `paragraphs`, `question_decomposition`, `answer_aliases`, `answerable` | `3ffd7ae9eec994ea27b55d20cb2c19492b5947262891cbc7fc4014a4166f899d` |

The licence of each benchmark applies to its files in this folder. Under CC BY-SA 4.0, a redistributed copy of the HotpotQA records must keep the same licence. The record of the original download and of the conversion to one object per line is not retained on the experiment server. Thus, a fresh download from the official sources can have a different byte layout. Use `full_validation.zip` to reproduce the exact cohort bytes.

The 2WikiMultihopQA alias file (`id_aliases.json` in the official `data_ids.zip`) is not in this folder. The final alias references derived from it are in `artifacts/studies/alias_sensitivity_v1.zip` (`mapping/alias_refs.json`). See [INVENTORY.md](../INVENTORY.md).
