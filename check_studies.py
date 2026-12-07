#!/usr/bin/env python3
"""Check the study archives and the primary input files of this review branch. Standard library only.

    python3 -B check_studies.py                    # archive checksums, then every file in every study ZIP
    python3 -B check_studies.py --rebuild-cohorts  # also redraw the nine primary cohort files from the validation splits

Study ZIPs: each ZIP must match artifacts/studies/SHA256SUMS. Inside it, every file must match
<study>/PACKAGE_MANIFEST.sha256, and the ZIP must hold no unlisted file except the four packaging records
(PACKAGE_MANIFEST.sha256, EXCLUDED.tsv, SYMLINKS.tsv, REVIEW_NOTE.md).
Primary inputs: every file in artifacts/primary/SHA256SUMS must match. With --rebuild-cohorts the executed cohort
builder runs in a temporary directory on the included validation splits and exposure registry, and each output must be
byte-identical to artifacts/primary/cohorts/ and to the frozen ID lists under manifests/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIES = HERE / "artifacts" / "studies"
PRIMARY = HERE / "artifacts" / "primary"
RECORDS = ("PACKAGE_MANIFEST.sha256", "EXCLUDED.tsv", "SYMLINKS.tsv", "REVIEW_NOTE.md")
SEEDS = ("101", "102", "103")
DATASETS = ("hotpotqa", "2wiki", "musique")


def fail(msg: str) -> None:
    raise SystemExit(f"FAILED: {msg}")


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def check_sums(listing: Path) -> list[str]:
    names = []
    for line in listing.read_text().splitlines():
        digest, name = line.split("  ", 1)
        p = listing.parent / name
        if not p.is_file():
            fail(f"missing file {p.relative_to(HERE)}")
        if sha_file(p) != digest:
            fail(f"checksum mismatch {p.relative_to(HERE)}")
        names.append(name)
    return names


def check_study_zip(z: Path) -> tuple[int, int]:
    study = z.stem
    with zipfile.ZipFile(z) as f:
        names = {n for n in f.namelist() if not n.endswith("/")}
        listed = set()
        for line in f.read(f"{study}/PACKAGE_MANIFEST.sha256").decode().splitlines():
            digest, rel = line.split("  ", 1)
            n = f"{study}/{rel}"
            if n not in names:
                fail(f"{z.name}: listed file absent: {rel}")
            if hashlib.sha256(f.read(n)).hexdigest() != digest:
                fail(f"{z.name}: checksum mismatch: {rel}")
            listed.add(n)
        extra = names - listed - {f"{study}/{r}" for r in RECORDS}
        if extra:
            fail(f"{z.name}: unlisted files: {sorted(extra)[:3]}")
        links = 0
        if f"{study}/SYMLINKS.tsv" in names:
            links = len(f.read(f"{study}/SYMLINKS.tsv").decode().splitlines()) - 1
    return len(listed), links


def rebuild_cohorts() -> None:
    builder = HERE / "source" / "anchored_cascade" / "build_test_cohort.py"
    with tempfile.TemporaryDirectory() as t:
        root = Path(t) / "root"
        with zipfile.ZipFile(PRIMARY / "full_validation.zip") as f:
            f.extractall(root)
        out = "reports/recover_untouched_test_v1/cohorts"
        subprocess.run([sys.executable, "-I", "-B", str(builder), "--root", str(root),
                        "--exposure", str(PRIMARY / "exposure_cascade"), "--out", out,
                        "--per-dataset", "500", "--seeds", *SEEDS], check=True, stdout=subprocess.DEVNULL)
        new = root / out
        a = json.loads((new / "cohort_manifest.json").read_text())
        b = json.loads((PRIMARY / "cohorts" / "cohort_manifest.json").read_text())
        a.pop("exposure_dir"), b.pop("exposure_dir")
        if a != b:
            fail("rebuilt cohort_manifest.json differs (other than exposure_dir)")
        n = 0
        for s in SEEDS:
            for d in DATASETS:
                pairs = ((new / f"seed{s}" / f"{d}_test500_seed{s}.jsonl", PRIMARY / "cohorts" / f"seed{s}" / f"{d}_test500_seed{s}.jsonl"),
                         (new / f"seed{s}" / f"{d}_ids_seed{s}.txt", HERE / "manifests" / f"seed{s}" / f"{d}_ids_seed{s}.txt"))
                for x, y in pairs:
                    if x.read_bytes() != y.read_bytes():
                        fail(f"rebuilt file differs: {y.relative_to(HERE)}")
                    n += 1
    print(f"Cohort rebuild: {n}/18 files byte-identical (9 cohort files, 9 frozen ID lists); manifest equal.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild-cohorts", action="store_true")
    a = ap.parse_args()
    zips = check_sums(STUDIES / "SHA256SUMS")
    files = links = 0
    for name in zips:
        nf, nl = check_study_zip(STUDIES / name)
        files += nf
        links += nl
    print(f"Study archives: {len(zips)}/{len(zips)} checksums match; {files} files match their package manifests; "
          f"{links} recorded links.")
    prim = check_sums(PRIMARY / "SHA256SUMS")
    print(f"Primary inputs: {len(prim)}/{len(prim)} files match artifacts/primary/SHA256SUMS.")
    if a.rebuild_cohorts:
        rebuild_cohorts()
    print("All study-archive checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
