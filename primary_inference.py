"""Validate the original primary cohort files, or run the pinned reader on a GPU."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verify import ROOT, verify_files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', type=int, choices=(101,102,103), required=True)
    parser.add_argument('--data-dir', type=Path, required=True, help='Directory containing the three original *_test500_seedNNN.jsonl files')
    parser.add_argument('--run', action='store_true', help='Launch inference after verifying the cohort and code')
    parser.add_argument('--reranker-dir', type=Path, help='Local BGE reranker checkpoint directory')
    parser.add_argument('--out', type=Path, help='New output directory for generated records')
    parser.add_argument('--smoke', action='store_true', help='Run one question per dataset using the frozen cohort files')
    args = parser.parse_args()
    verify_files()
    manifest = json.loads((ROOT/f'manifests/primary/seed{args.cohort}.json').read_text())
    for name, expected in manifest['code'].items():
        source = ROOT/'source'/name.replace('RECOVER_ANCHORED_CASCADE_V1','anchored_cascade')
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            parser.error(f'Primary code differs from run manifest: {name}')
    files = []
    for dataset, expected in manifest['inputs'].items():
        src = args.data_dir/f'{dataset}_test500_seed{args.cohort}.jsonl'
        if not src.is_file() or hashlib.sha256(src.read_bytes()).hexdigest() != expected:
            parser.error(f'{src.name}: original 500-question file required, SHA-256 {expected}')
        files.append(src.resolve())
    print('Primary code and all three frozen cohort files match the run manifest.', flush=True)
    if not args.run:
        return
    if not args.out or args.out.exists() or not args.reranker_dir or not args.reranker_dir.is_dir():
        parser.error('--run needs a new --out directory and an existing --reranker-dir')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        code = root/'RECOVER_ANCHORED_CASCADE_V1'
        shutil.copytree(ROOT/'source/anchored_cascade',code)
        shutil.copytree(ROOT/'source/cessa_phase1',root/'cessa_phase1')
        model = root/manifest['config']['reranker_model']
        model.parent.mkdir(parents=True)
        model.symlink_to(args.reranker_dir.resolve(),target_is_directory=True)
        inputs = root/'reports/recover_untouched_test_v1/cohorts'/f'seed{args.cohort}'
        inputs.mkdir(parents=True)
        for path in files:
            (inputs/path.name).symlink_to(path)
        cmd = [sys.executable,'-B',str(code/'tkde_validation/ler_v2_runner.py'),'--root',str(root),'--out',str(args.out.resolve()),'--cohort-seed',str(args.cohort)]
        if args.smoke:
            cmd += ['--limit-per-dataset','1']
        subprocess.run(cmd,check=True)


if __name__=='__main__':
    main()
