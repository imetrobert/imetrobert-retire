#!/usr/bin/env python3
"""Runs every scripts/test_*.py that neither .github/workflows/checks.yml nor .github/workflows/apply-changes.yml already runs.

Why: a change file cannot edit workflow files, so a new test would never run in CI. test_statements.py (the last test in both workflows) calls this script
right after its own checks pass, so every test in scripts/ runs automatically, in alphabetical order, one at a time, from the repo root.
The name is deliberately not test_*.py, so this script can never discover or run itself.
Behaviour: header per test and a final summary; a failure does not stop the rest; exit 1 if any failed; "OK: no unlisted tests" and exit 0 when there is none;
a note and exit 0 when neither workflow file exists; a note and exit 0 at once when PLANNER_UNLISTED_TESTS=1 (set for every test it launches, so it never recurses).
Run: python3 scripts/run_unlisted_tests.py
"""
import os, re, subprocess, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = [os.path.join(ROOT, '.github', 'workflows', n) for n in ('checks.yml', 'apply-changes.yml')]


def main():
    if os.environ.get('PLANNER_UNLISTED_TESTS') == '1':
        print('Note: PLANNER_UNLISTED_TESTS=1, so the unlisted-test runner does nothing here (it never recurses).')
        return 0
    found = [w for w in WORKFLOWS if os.path.isfile(w)]
    if not found:
        print('Note: neither checks.yml nor apply-changes.yml was found, so there is nothing to compare against; no unlisted tests were run.')
        return 0
    listed = set()
    for w in found:
        with open(w, encoding='utf-8') as f:
            listed.update(re.findall(r'scripts/(test_[A-Za-z0-9_]+\.py)', f.read()))
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, 'scripts', 'test_*.py')))
    todo = [n for n in names if n not in listed]
    if not todo:
        print('OK: no unlisted tests')
        return 0
    env = dict(os.environ, PLANNER_UNLISTED_TESTS='1')
    failed = []
    for n in todo:
        print('\n===== %s =====' % n, flush=True)
        rc = subprocess.run([sys.executable, os.path.join('scripts', n)], cwd=ROOT, env=env).returncode
        print('----- %s: %s' % (n, 'passed' if rc == 0 else 'FAILED (exit %d)' % rc), flush=True)
        if rc != 0:
            failed.append(n)
    print('\nUnlisted tests run: %d, passed: %d, failed: %d' % (len(todo), len(todo) - len(failed), len(failed)))
    if failed:
        print('FAILED: ' + ', '.join(failed))
        return 1
    print('OK: all unlisted tests passed (' + ', '.join(todo) + ')')
    return 0


if __name__ == '__main__':
    sys.exit(main())
