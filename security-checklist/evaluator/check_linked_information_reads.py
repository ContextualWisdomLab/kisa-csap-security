#!/usr/bin/env python3
"""Check the four sanitized read observations for SEC-250.5 (not a legal verdict)."""
import argparse
import json
from pathlib import Path

EXPECTED = {
    ('linkage_only', 'linkage'): ('allowed', True),
    ('linkage_only', 'resident_number'): ('authorization_denied', False),
    ('resident_number_only', 'resident_number'): ('allowed', True),
    ('resident_number_only', 'linkage'): ('authorization_denied', False),
}
FIELDS = {'role', 'target', 'decision', 'returned_data'}


def check(observations):
    if not isinstance(observations, list):
        return False
    seen = set()
    for row in observations:
        if not isinstance(row, dict) or set(row) != FIELDS:
            return False
        if not all(isinstance(row[k], str) for k in ('role', 'target', 'decision')):
            return False
        pair = (row['role'], row['target'])
        if pair in seen or EXPECTED.get(pair) != (row['decision'], row['returned_data']):
            return False
        if type(row['returned_data']) is not bool:
            return False
        seen.add(pair)
    return seen == EXPECTED.keys()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations', type=Path, help='sanitized JSON observations from an isolated test')
    args = parser.parse_args()
    try:
        accepted = check(json.loads(args.observations.read_text(encoding='utf-8')))
    except (OSError, ValueError, RecursionError):
        accepted = False
    print(json.dumps({'item': 'SEC-250.5', 'observations_match': accepted}))
    return 0 if accepted else 1


if __name__ == '__main__':
    raise SystemExit(main())
