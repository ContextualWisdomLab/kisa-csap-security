#!/usr/bin/env python3
"""Fail-closed withdrawal gate. This is not approval or certification.
Usage: withdrawal_gate.py CHECKLIST.csv RESULTS.json
Only evidenced positives meet this automated gate. Exceptions and deferrals
require a separate authorized approval review and remain blocked here.
"""
import csv
import json
import sys
from collections import Counter


def evaluate(rows, results):
    if not isinstance(rows, list) or not rows or any(not isinstance(r, dict) for r in rows):
        raise ValueError('empty or invalid checklist rows')
    ids = [r.get('ID') for r in rows]
    if any(not isinstance(rid, str) or not rid.strip() or rid != rid.strip() for rid in ids) or len(ids) != len(set(ids)):
        raise ValueError('invalid/blank/duplicate checklist row ID')
    for row in rows:
        requirement = row.get('철수 전 필수 확인')
        if not isinstance(requirement, str) or requirement.strip() not in ('필수', '권장', '일반'):
            raise ValueError('invalid withdrawal requirement')
        if not isinstance(row.get('차단선', ''), str):
            raise ValueError('invalid redline')
    required = {r['ID'] for r in rows if r['철수 전 필수 확인'].strip() == '필수'}
    redline = {r['ID'] for r in rows if (r.get('차단선') or '').strip()}
    scope = required | redline
    if not scope:
        raise ValueError('empty required and redline scope')
    if not isinstance(results, list):
        raise ValueError('results must be a list')
    observed = {}
    for row in results:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
            raise ValueError('invalid result record')
        rid = row['id']
        if rid in observed or rid not in ids:
            raise ValueError('duplicate/unknown result ID')
        observed[rid] = row
    failures = []
    for rid in sorted(scope):
        row = observed.get(rid)
        if row is None:
            reason = 'missing result'
        else:
            result = row.get('result')
            if not isinstance(result, str) or result not in ('양호', '미흡', '해당없음', '미확인', '평가 예정', '조건부 이월'):
                reason = 'invalid verdict'
            elif result != '양호':
                reason = 'unverified, adverse, pending or unapproved exception'
            else:
                values = [row[key] for key in ('evidence', '근거', '증적') if key in row and row[key] is not None]
                if not values or any(not isinstance(value, str) for value in values) or len({value.strip() for value in values if value.strip()}) != 1:
                    reason = 'empty or conflicting evidence'
                else:
                    continue
        failures.append({'id': rid, 'gate': 'FAIL', 'reason': reason})
    unsupported = sum(1 for failure in failures if failure['reason'] == 'empty or conflicting evidence')
    return {
        'gate': 'FAIL' if failures else 'PASS',
        'required': len(required),
        'redline': len(redline),
        'scope': len(scope),
        'observed_required': len(required & set(observed)),
        'missing': len(scope - set(observed)),
        'duplicate': 0,
        'unsupported_pass': sum(1 for failure in failures if failure['reason'] == 'empty or conflicting evidence'),
        'verdicts': dict(Counter(
            (observed[rid].get('result') if isinstance(observed[rid].get('result'), str) else 'invalid verdict') if rid in observed else 'missing'
            for rid in scope
        )),
        'failures': failures,
        'approval_claim': False,
    }


if __name__ == '__main__':
    try:
        if len(sys.argv) != 3:
            raise ValueError(__doc__)
        with open(sys.argv[1], encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        with open(sys.argv[2], encoding='utf-8') as f:
            results = json.load(f)
        report = evaluate(rows, results)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(1 if report['gate'] == 'FAIL' else 0)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        sys.exit(2)
