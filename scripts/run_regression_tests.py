#!/usr/bin/env python3
"""Run all retained suites in separate processes; no fixture module name collisions."""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
def select_suites(suites, changed):
    # Narrow only documentation/skill Markdown changes. Shared policy,
    # implementation, deleted/renamed files, or unknown changes run everything.
    if not changed or not all(
        p.endswith('.md') and (p == 'README.md' or p.startswith('docs/')
                               or re.fullmatch(r'custom-skills/[^/]+/[^/]+/SKILL\.md', p))
        for p in changed
    ):
        return suites
    names = {p.split('/')[2] for p in changed if p.startswith('custom-skills/')}
    tokens = set(changed) | names
    selected = []
    for path in suites:
        relative = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding='utf-8')
        if any(token in relative or token in source for token in tokens):
            selected.append(path)
    # Always retain foundational repository and approval contracts.
    required = {'test_devkit_default_profile.py', 'test_devkit_session_approval.py',
                'test_devkit_boot_barrier.py', 'test_devkit_naming_contract.py'}
    return sorted(set(selected) | {p for p in suites if p.name in required})


def changed_paths(base):
    if not base:
        return None
    try:
        result = subprocess.run(
            ['git', 'diff', '--name-status', '--no-renames', '-z', base, 'HEAD', '--'],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
        fields = result.stdout.rstrip('\0').split('\0')
        if len(fields) % 2 or any(fields[i] != 'M' for i in range(0, len(fields), 2)):
            return None
        return fields[1::2]
    except (OSError, subprocess.CalledProcessError):
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--changed-from', help='Narrow existing Markdown-only changes against a base commit')
    args = parser.parse_args()
    suites=sorted({*ROOT.glob('scripts/test_*.py'),*ROOT.glob('scripts/verification/tests/test_*.py'),
                   *ROOT.glob('custom-skills/*/*/tests/test_*.py')})
    total = len(suites)
    suites = select_suites(suites, changed_paths(args.changed_from))
    print(f'[INFO] Regression suites selected: {len(suites)}/{total}; {total-len(suites)} not run', flush=True)
    results=[]
    for path in suites:
        start=time.monotonic(); relative=str(path.relative_to(ROOT))
        try:
            proc=subprocess.run([sys.executable,str(path)],cwd=ROOT,text=True,capture_output=True,timeout=180)
            output=proc.stdout+proc.stderr; code=proc.returncode
        except subprocess.TimeoutExpired:
            output='Suite timed out; not PASS';code=124
        match=re.search(r'Ran (\d+) tests?',output)
        results.append(dict(path=relative,exit_code=code,tests=int(match.group(1)) if match else None,
                            seconds=round(time.monotonic()-start,2)))
        print(f'[{"PASS" if code==0 else "FAIL"}] {relative}',flush=True)
        print(output,flush=True)
    report=Path(os.getenv('DEVKIT_TEST_REPORT','/tmp/devkit-regression-results.json'))
    report.write_text(json.dumps(results,indent=2)+'\n')
    failures=[r for r in results if r['exit_code']]
    print(f'SUITES={len(results)} FAILURES={len(failures)} UNIT_TESTS={sum(r["tests"] or 0 for r in results)}')
    return bool(failures)
if __name__=='__main__': raise SystemExit(main())
