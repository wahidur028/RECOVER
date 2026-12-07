# Rebuild the evidence CSVs

Run from the root of the review checkout. Use a new working directory outside the repository. The upstream snapshot provides the original score exports; the included graph study supplies the four native timing components for each question.

```sh
workdir=$(mktemp -d)
git clone --no-checkout https://github.com/wahidur028/LER.git "$workdir/upstream"
git -C "$workdir/upstream" checkout --detach ce2b0072ca1156389b1a7ca6a5b2e83d21176f53
python3.12 -m zipfile -e artifacts/LER_GO_V1_FULL_HANDOVER_2026-12-02.zip "$workdir"
python3.12 -B build_evidence.py --upstream "$workdir/upstream" \
  --graph-study "$workdir/LER_GO_V1_FULL_HANDOVER_2026-12-02/study" \
  --out "$workdir/rebuilt-evidence"
```

A successful run prints `Every evidence file matches the publication review snapshot.` The rebuilt files remain under `$workdir/rebuilt-evidence`. If the pinned Git snapshot is already available locally, supply that checkout to `--upstream` to run the rebuild offline.
