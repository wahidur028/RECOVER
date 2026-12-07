"""Replay one author-supplied archive in an isolated working directory."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

# These digests identify the exact independently checked artifacts for the paper.
STUDIES = {
    "original-900": ("9ade0981c7a895bece73fb39fc1b763a1247db5dcfe696950cb68b69347e9c6c",
                     "replay/replay_900.py", "replay_outputs/replay_report.json", 15),
    "graphs": ("d5c620896e34fbfa6eae81670f6523a6897363790660a5b3b843f97d38fdcabb",
               "recompute/recompute_go_from_export.py", "recompute_outputs/recompute_report.json", 19),
    "cost-v1": ("709a4b4099be135bdf10596bb30953607b6db3a807bdd4123f2eda7ec290db88",
                "code/recompute_from_export.py", "new_report.json", 73),
    "whole-pool": ("517845bb6dbc84beda9c415b7d932e9f2ac1b4d7d48b68eff072e8b1363d63ab",
                   "code/recompute_from_export.py", "new_report.json", 101),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=STUDIES)
    parser.add_argument("zip", type=Path)
    args = parser.parse_args()
    expected_hash, entry, report, expected_checks = STUDIES[args.study]
    if hashlib.sha256(args.zip.read_bytes()).hexdigest() != expected_hash:
        parser.exit(2, "Archive SHA-256 differs from the registered study.\n")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.zip) as archive:
        archive.extractall(tmp)
        package, = Path(tmp).iterdir()
        dest = package / report
        dest.unlink(missing_ok=True)
        cmd = [sys.executable, "-B", str(package / entry)]
        if args.study in {"whole-pool", "cost-v1"}:
            cmd += ["--root", str(package), "--reps", "20000", "--out", str(dest)]
        subprocess.run(cmd, cwd=package, check=True)
        result = json.loads(dest.read_text())
        if result.get("all_pass") is not True or result.get("n_checks") != expected_checks:
            raise SystemExit(f"Expected {expected_checks} passed checks. See the replay output.")
        print(f"{args.study}: {expected_checks}/{expected_checks} checks passed.")


if __name__ == "__main__":
    main()
