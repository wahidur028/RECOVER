# Primary inference and artifact boundaries

The three frozen evaluation manifests contain 500 IDs per dataset and cohort. The 900-question baseline manifest contains 100 per dataset and cohort. The recorded primary run manifests preserve the original reader digest, six code hashes, input hashes and settings. The review launcher checks those hashes. Dataset IDs and saved scores are sufficient for the default statistical checks. A fresh reader run also needs the nine primary cohort files, which hold the candidate passages of each question, the checkpoint files and the serving environment. The cohort files are in `artifacts/primary/cohorts/` (see [artifacts/primary/README.md](artifacts/primary/README.md)).

## Validate primary inputs without loading a model

```sh
python -B primary_inference.py --cohort 101 --data-dir artifacts/primary/cohorts/seed101
```

Each seed folder `artifacts/primary/cohorts/seedNNN/` holds `hotpotqa_test500_seedNNN.jsonl`, `2wiki_test500_seedNNN.jsonl` and `musique_test500_seedNNN.jsonl`. Repeat the command for seeds 102 and 103. The gold records inside the graph replay have similar names and contain the 100-question subset. The launcher rejects them for primary inference. The release includes the expected SHA-256 values in `manifests/primary/` and the individual IDs under `manifests/seed*/`.

## Exercise the model-backed path

The recorded primary stack used Python 3.10.19, Ollama 0.34.2, PyTorch 2.5.1 with CUDA 12.4 and Transformers 5.7.0, on one A100-SXM4 40 GB. Use the original project inference environment or a validated equivalent. The NumPy replay requirements cover the CPU analysis only. Serve the Gemma 4 E4B Q4_K_M model locally through Ollama. The primary runner checks the model digest recorded in the run manifest. Supply the BAAI/bge-reranker-v2-m3 checkpoint directory. S1 records generation settings and S13 describes the retained artifacts.

```sh
python -B primary_inference.py --cohort 101 --data-dir artifacts/primary/cohorts/seed101 \
  --reranker-dir /path/to/bge-reranker-v2-m3-complete --out /path/to/new-smoke-output --run --smoke
```

The smoke processes one question per dataset, which may produce no repair trigger. Remove `--smoke` to run the full cohort. Use a new output directory per run. This launcher arranges the paths expected by the executed source in a temporary directory and writes records to the supplied destination. Generated answers still require the paper's alias-inclusive scoring for comparison with the publication. The archived alias-scoring routines are under `source/alias_scoring/`. On 2026-12-07 the smoke ran on the original model server with the recorded versions above. The initial stage was identical to the original records for 3 of 3 questions. One of the two repair answers differed from the original run. [REHEARSAL.md](REHEARSAL.md) gives the details. A full cohort run and the rescoring of fresh outputs were not done for this release.

For the budget ablation, the executed runner is from upstream commit `50a0f1c0c4bce886f68f1c7f75b8380bc8784919`, SHA-256 `fd32d13353998b930b71dce005aba10847c964ffd9984b5b42a60916034cb03d`. The December integration tip's runner has SHA-256 `e72fa2b4fe1a6f3ed8a9a5d94a491efd8a3028a049f5cdfe3ead405526f0e762`. The published adaptive-k trigger F1 is 0.3348 after variant-B rescoring. The original scoring produced 0.3339.
