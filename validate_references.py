#!/usr/bin/env python3
"""Offline exhaustive reference validation, saved for later experiments ground truth."""
from harness.results import write_json
from harness.tasks import ROOT, load_tasks
from harness.verifiers import verify


def main() -> None:
    rows = []
    for task in load_tasks():
        result = verify(task, task['reference'])
        rows.append({'id':task['id'], 'category':task['category'], **result})
    passed = sum(r['pass'] and r['score'] == 1 and r.get('public_tests_pass',True) for r in rows)
    write_json(ROOT / 'results' / 'reference-validation.json', {'passed':passed, 'total':len(rows), 'results':rows})
    print(f'References passing every check (including code public tests): {passed}/{len(rows)}')
    for row in rows:
        if not row['pass'] or not row.get('public_tests_pass',True):
            print(row)
    if passed != len(rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
