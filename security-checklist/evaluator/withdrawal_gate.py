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
    ids = [r['ID'] for r in rows]
    if len(ids) != len(set(ids)) or not all(ids):
        raise ValueError('blank/duplicate checklist ID')
    required = {r['ID'] for r in rows if r['철수 전 필수 확인'] == '필수'}
    if not required or not isinstance(results, list):
        raise ValueError('empty required scope or invalid results')
    observed = {}
    for row in results:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
            raise ValueError('invalid result record')
        rid = row['id']
        if rid in observed or rid not in ids:
            raise ValueError('duplicate/unknown result ID')
        observed[rid] = row
    failures = []
    for rid in sorted(required):
        row = observed.get(rid)
        if row is None:
            reason = 'missing result'
        elif row.get('result') != '양호':
            reason = 'unverified, adverse, pending or unapproved exception'
        elif not isinstance(row.get('evidence'), str) or not row['evidence'].strip():
            reason = 'empty evidence'
        else:
            continue
        failures.append({'id': rid, 'gate': 'FAIL', 'reason': reason})
    return {'gate': 'FAIL' if failures else 'PASS', 'required': len(required),
            'observed_required': len(required & set(observed)),
            'missing': len(required-set(observed)), 'duplicate': 0,
            'unsupported_pass': sum(1 for rid in required if rid in observed and observed[rid].get('result')=='양호' and not str(observed[rid].get('evidence') or '').strip()),
            'verdicts':dict(Counter(observed[rid].get('result','missing') if rid in observed else 'missing' for rid in required)),
            'failures':failures, 'approval_claim':False}


if __name__ == '__main__':
    try:
        if len(sys.argv)!=3: raise ValueError(__doc__)
        with open(sys.argv[1],encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
        with open(sys.argv[2],encoding='utf-8') as f: results=json.load(f)
        report=evaluate(rows,results)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        sys.exit(1 if report['gate']=='FAIL' else 0)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr)
        sys.exit(2)
