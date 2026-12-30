#!/usr/bin/env python3
"""Conservative change/expiry planner. Never turns a cached result into approval.
Input: {target_sha, catalog_sha256, items:[{id, fingerprint, evidence_sha256,
expires_at, result, evidence}]}. Missing/unknown provenance forces whole scope.
Timestamps are explicit timezone-aware ISO 8601; expiry is inclusive.
"""
import datetime as dt
import json
import sys


def instant(value):
    date = dt.datetime.fromisoformat(value)
    if date.tzinfo is None:
        raise ValueError('timezone required')
    return date


def index(rows):
    if not isinstance(rows, list):
        raise ValueError('items must be a list')
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'].strip() or row['id'] != row['id'].strip():
            raise ValueError('invalid item ID')
        if row['id'] in result:
            raise ValueError('duplicate item ID')
        result[row['id']] = row
    return result


def plan(previous, current, now):
    import re
    if not isinstance(previous, dict) or not isinstance(current, dict):
        raise ValueError('snapshot must be objects')
    now = instant(now)
    old, new = index(previous.get('items', [])), index(current['items'])
    if not new:
        raise ValueError('empty scope')
    full_reasons = []
    for key, pattern in (('target_sha', r'[0-9a-fA-F]{40}'), ('catalog_sha256', r'[0-9a-fA-F]{64}')):
        current_value = current.get(key)
        prior_value = previous.get(key)
        if not isinstance(current_value, str) or not re.fullmatch(pattern, current_value) or current_value != prior_value:
            full_reasons.append(key + ' missing/invalid/changed')
    if set(old) != set(new):
        full_reasons.append('new/missing ID')
    required = ('fingerprint', 'evidence_sha256', 'expires_at')
    for row in new.values():
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in required):
            full_reasons.append('unknown impact/provenance')
            break
    if full_reasons:
        return {'reevaluate': sorted(new), 'reuse': [], 'whole_scope': True,
                'reasons': sorted(set(full_reasons)), 'removed_ids': sorted(set(old)-set(new))}
    changed = []
    for rid, row in new.items():
        prior = old[rid]
        try:
            expired = instant(row['expires_at']) <= now
        except (ValueError, TypeError):
            return {'reevaluate': sorted(new), 'reuse': [], 'whole_scope': True,
                    'reasons': ['invalid expiry/unknown impact'], 'removed_ids': []}
        if expired or any(row[k] != prior.get(k) for k in required) or any(
                candidate.get('result') != '양호' or not isinstance(candidate.get('evidence'), str)
                or not candidate['evidence'].strip() for candidate in (prior, row)):
            changed.append(rid)
    # Without an explicit reviewed dependency graph, any changed/expired item
    # can affect another item. Full re-evaluation is the safe fallback.
    if changed:
        return {'reevaluate': sorted(new), 'reuse': [], 'whole_scope': True,
                'reasons': ['changed/expired/unverified item; dependency impact unbounded'], 'trigger_ids': sorted(changed), 'removed_ids': []}
    return {'reevaluate': [], 'reuse': sorted(new), 'whole_scope': False,
            'reasons': ['same target/catalog/IDs/fingerprints/evidence; unexpired evidenced verdicts'], 'removed_ids': []}


if __name__ == '__main__':
    try:
        if len(sys.argv) != 4:
            raise ValueError('usage: reevaluate.py PREVIOUS.json CURRENT.json NOW_WITH_TIMEZONE')
        with open(sys.argv[1], encoding='utf-8') as f:
            previous = json.load(f)
        with open(sys.argv[2], encoding='utf-8') as f:
            current = json.load(f)
        print(json.dumps(plan(previous, current, sys.argv[3]), ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        sys.exit(2)
