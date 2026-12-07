#!/usr/bin/env python3
"""Package the retained server records of the LER studies into one ZIP per study for the private For_review branch.

Reads RECOVER/reports/ler_tkde_validation_v1/<folder> (read-only). Writes <out>/<study>.zip and <out>/PACKAGING_REPORT.json.
Each ZIP has one top folder <study>/ that keeps the server-relative paths, plus:
  <study>/PACKAGE_MANIFEST.sha256  SHA-256 of every included file (path relative to ler_tkde_validation_v1/)
  <study>/EXCLUDED.tsv             every server file left out, with its size and the reason
  <study>/SYMLINKS.tsv             every symbolic link (never followed, never copied), with its target, kind, size, SHA-256
                                   and the study ZIP that holds the target (or the reason it is not shared)
A ZIP that would exceed --max-mb is refused (the caller must split the study).
Privacy scan: every included text file is searched for e-mail addresses, access-token and private-key patterns.
"""
from __future__ import annotations
import argparse, hashlib, io, json, os, re, sys, zipfile
from pathlib import Path

V = Path("/home/jovyan/wahidur_vol/RECOVER_ASTAR/RECOVER/reports/ler_tkde_validation_v1")
STUDIES = {   # study name -> folders (relative to V)
    "primary_av2_av3": ["AV2_AV3"],
    "alias_sensitivity_v1": ["alias_sensitivity_v1"],
    "alias_variant_b_main": ["alias_sensitivity_v1_variantB_main"],
    "class_ab_v2": ["classAB_v2_oct26"],
    "residual_abstention": ["residual_abstention_nov06"],
    "full_v2_ablation_budget_qwen_judge": ["FULL_V2/README.md", "FULL_V2/RESULTS_SUMMARY.md", "FULL_V2/ablations_c101",
                                           "FULL_V2/ksweep_c102", "FULL_V2/qwen_c103", "FULL_V2/judge"],
    "closure_oct27": ["closure_oct27"],
    "addexp_oct28_r2": ["addexp_v1_oct28_r2"],
    "av4_retrieved_pools": ["AV4"],
    "av4_retrieval_provenance": ["av4_retrieval_provenance_nov30"],
    "review_closure_v1": ["review_closure_v1"],
    "resource_accounting": ["resource_accounting_nov24"],
    "dev_evidence": ["dev_evidence_oct27"],
    "common_reader_v1": ["common_reader_v1"],
    "common_reader_v1_alias_scoring": ["common_reader_v1_alias_scoring"],
    "conditional_vs_always_on_v1": ["conditional_vs_always_on_v1"],
    "protocols": ["READER_CONTRACT.md", "protocol_frozen.json"],
    "full_v2_e4_context_profiling": ["FULL_V2/e4", "FULL_V2/context", "FULL_V2/profiling", "FULL_V2/microbench", "FULL_V2/logs"],
    "alias_variant_b_supplement": ["alias_sensitivity_v1_variantB_supplement"],
    "alias_sensitivity_r2_r3": ["alias_sensitivity_v1_r2", "alias_sensitivity_v1_r3"],
    "campaign_records": ["README.md", "RERUN_SCOPE.md", "audit_reconciliation.csv", "tests"],
    # the 36 raw run files that addexp_v1_oct28_r2/runs links to (the rest of addexp_v1_oct28 is superseded by r2)
    "addexp_oct28_r2_linked_raw": sorted(x.resolve().relative_to(V).as_posix()
                                         for x in (V / "addexp_v1_oct28_r2/runs").rglob("*") if x.is_symlink()),
}
NOTE_NAMES = ("manuscript_handover", "MANUSCRIPT_PATCH_MAP", "MANUSCRIPT_INTEGRATION", "Claude_audit_closure_instructions",
              "manuscript_stale_check", "manuscript_text", "agent_handover_report")
DRAFT_TEX = re.compile(r"^(LER_manuscript.*|LER_supplementary.*|main|supp|supplementary|manuscript)\.tex$")
EMAIL = re.compile(rb"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.(?:com|org|net|edu|io|ai|kr|ac\.kr|co|gov|de|uk)\b")
SECRET = re.compile(rb"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{32,}|sk-ant-[A-Za-z0-9-]{20,}|hf_[A-Za-z0-9]{30,}"
                    rb"|AKIA[0-9A-Z]{16}|xox[bpas]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
EMAIL_OK = (b"noreply@anthropic.com", b"review@localhost.invalid")
REVIEWED = {  # (path, match) -> note; reviewed by hand, kept on purpose
    ("alias_sensitivity_v1/downloads/repo_main_commit.json", "xanhhocntt@gmail.com"):
        "third-party public GitHub API record of the 2WikiMultihopQA source commit (upstream author metadata)",
    ("alias_sensitivity_v1/downloads/repo_main_commit.json", "noreply@github.com"): "GitHub service address in the same record",
    ("closure_oct27/repo/REPO_STATE.md", "git@github.com"): "SSH remote address of the LER code repository, not an e-mail address",
}
ROOT = V.parents[2]  # RECOVER_ASTAR
NOTES = {  # written as <study>/REVIEW_NOTE.md; the original files stay unchanged
    "closure_oct27": """# Review note (added at packaging; not part of the original study folder)

WARNING: `work/verify_two_stage_tracked.py` can silently fall back to variant-A scores.
If `outputs/fourpolicy_policy_scores_B.csv` is not found next to it, it reads the original single-answer rows
`review_closure_v1/four_policy/analysis/policy_scores.csv` (variant A) and still exits with success.

- For the Table II check, use `verify.py --bootstrap` in the branch root. It accepts variant-B inputs only.
- If you run this script, always pass `--fp-scores <extracted>/closure_oct27/outputs/fourpolicy_policy_scores_B.csv`.
  Then confirm that the output field `four_policy_scoring_variant` starts with `B`.
""",
    "alias_sensitivity_v1": """# Review note (added at packaging; not part of the original study folder)

- `downloads/data_ids.zip` (247 MB) is not included. It is the third-party 2WikiMultihopQA ID/alias download named in
  `SPEC.md`. Its `id_aliases.json` produced `mapping/alias_refs.json`, which is included and is the final alias reference.
- `outputs/existing/` and `outputs/aliases/` hold symbolic links to the source records of each rescored experiment.
  Links are never copied. `SYMLINKS.tsv` lists each link, its target, size and SHA-256, and the study ZIP that holds
  the target. Targets marked `not shared` are unrelated project logs, model weights or folders outside the study tree.
""",
}


def reason(p: Path) -> str | None:
    n = p.name
    if "__pycache__" in p.parts or n.endswith(".pyc"): return "python cache"
    if n.endswith((".pid", ".done")) or n.startswith("nohup"): return "process marker file"
    if "compile" in p.parts[len(V.parts):]: return "manuscript compile workspace (draft source, build logs, extracted text)"
    if n.endswith(".pdf"): return "compiled manuscript or paper PDF"
    if n.endswith(".bib") or "author_bib" in n: return "manuscript bibliography or its patch (draft source)"
    if n.startswith("SUGGESTED_") and "WORDING" in n: return "manuscript wording suggestion (drafting note)"
    if n.startswith("DCR_"): return "record of an unrelated project (DCR) on the shared server"
    if DRAFT_TEX.match(n): return "manuscript or supplement draft"
    if any(s in n for s in NOTE_NAMES): return "manuscript or agent instruction note"
    if n.endswith(".zip") and p.stat().st_size > 1_000_000: return "third-party benchmark download (re-obtainable; see INVENTORY.md)"
    return None


def files_of(entry: str):
    """Yield (path, is_link). Symbolic links are yielded but never followed into."""
    p = V / entry
    if p.is_symlink() or p.is_file(): yield p, p.is_symlink(); return
    out = []
    for d, dirs, files in os.walk(p, followlinks=False):
        for n in dirs + files:
            x = Path(d) / n
            if x.is_symlink(): out.append((x, True))
            elif n in files: out.append((x, False))
    yield from sorted(out)


def sha_file(f: Path) -> str:
    h = hashlib.sha256()
    with f.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""): h.update(b)
    return h.hexdigest()


def link_row(x: Path) -> str:
    t = x.resolve(); rel = x.relative_to(V).as_posix()
    tgt = t.relative_to(ROOT).as_posix() if t.is_relative_to(ROOT) else str(t)
    if not t.exists(): return f"{rel}\t{tgt}\tbroken\t\t\tnot shared (target missing)\n"
    kind = "dir" if t.is_dir() else "file"
    size = t.stat().st_size if kind == "file" else ""
    sha = sha_file(t) if kind == "file" else ""
    holder = "not shared (outside the packaged study tree)"
    if t.is_relative_to(V):
        top = t.relative_to(V).as_posix()
        for st, ents in STUDIES.items():
            if any(top == e or top.startswith(e.rstrip("/") + "/") for e in ents):
                holder = f"artifacts/studies/{st}.zip" if not reason(t) else f"excluded from {st}.zip ({reason(t)})"; break
    return f"{rel}\t{tgt}\t{kind}\t{size}\t{sha}\t{holder}\n"


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True, type=Path); ap.add_argument("--max-mb", type=float, default=95.0)
    ap.add_argument("--only", nargs="*"); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = {}; problems = []
    for study, entries in STUDIES.items():
        if a.only and study not in a.only: continue
        inc, exc, links = [], [], []
        for e in entries:
            for f, is_link in files_of(e):
                if is_link: links.append(link_row(f)); continue
                r = reason(f); rel = f.relative_to(V).as_posix()
                (exc if r else inc).append((rel, f.stat().st_size, r) if r else (rel, f))
        man, hits, reviewed = [], [], []
        zpath = a.out / f"{study}.zip"
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for rel, f in inc:
                data = f.read_bytes(); man.append(f"{hashlib.sha256(data).hexdigest()}  {rel}")
                for m in set(EMAIL.findall(data)):
                    md = m.decode(errors="replace")
                    if m in EMAIL_OK: continue
                    if (rel, md) in REVIEWED: reviewed.append((rel, md, REVIEWED[(rel, md)])); continue
                    hits.append((rel, "email", md))
                for m in set(SECRET.findall(data)): hits.append((rel, "secret-pattern", m[:12].decode(errors="replace") + "..."))
                z.write(f, f"{study}/{rel}")
            z.writestr(f"{study}/PACKAGE_MANIFEST.sha256", "\n".join(man) + "\n")
            z.writestr(f"{study}/EXCLUDED.tsv", "path\tbytes\treason\n" + "".join(f"{r}\t{s}\t{why}\n" for r, s, why in exc))
            if study in NOTES: z.writestr(f"{study}/REVIEW_NOTE.md", NOTES[study])
            if links: z.writestr(f"{study}/SYMLINKS.tsv", "link\ttarget\tkind\tbytes\tsha256\twhere\n" + "".join(links))
        mb = zpath.stat().st_size / 2 ** 20
        if mb > a.max_mb: problems.append(f"{study}: {mb:.1f} MB > {a.max_mb} MB")
        report[study] = {"folders": entries, "files_included": len(inc), "bytes_included": sum(f.stat().st_size for _, f in inc),
                         "files_excluded": len(exc), "bytes_excluded": sum(s for _, s, _ in exc),
                         "excluded_by_reason": {k: sum(1 for *_, w in exc if w == k) for k in sorted({w for *_, w in exc})},
                         "symlinks": len(links), "symlinks_not_shared": sum(1 for l in links if "\tnot shared" in l),
                         "zip_mb": round(mb, 2), "zip_sha256": hashlib.sha256(zpath.read_bytes()).hexdigest(), "scan_hits": hits,
                         "scan_reviewed": reviewed}
        print(f"{study:38s} incl {len(inc):5d} files  excl {len(exc):4d}  links {len(links):4d}  zip {mb:7.2f} MB  scan hits {len(hits)}", flush=True)
    rp = a.out / "PACKAGING_REPORT.json"
    old = json.loads(rp.read_text()) if rp.exists() and a.only else {}
    old.update(report); rp.write_text(json.dumps(old, indent=1) + "\n")
    for p in problems: print("SIZE PROBLEM:", p)
    return 1 if problems or any(v["scan_hits"] for v in report.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
