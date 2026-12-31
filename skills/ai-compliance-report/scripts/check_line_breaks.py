#!/usr/bin/env python3
"""Find reader-harmful line breaks in a rendered report PDF.

The checker reads text lines from ``pdftotext -layout`` output and reports
breaks that split a hostname, a fraction, a number from its unit, an
identifier from its Korean particle, or that start a line with punctuation.
It is a fast first pass; it never replaces page-image review.

Exit codes: 0 = no findings, 1 = findings, 2 = usage or extraction error.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

WORD_JOINER = '\u2060'
DEFAULT_HOST_PATTERN = r'[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+'
# A unit is followed by whitespace/punctuation or a common Korean ending such as '대입니다'.
UNIT_TOKEN = r'(?:개월|대|건|곳|분|일|월|호기|개|회|행|초|%)(?:은|는|이|가|을|를|의|에|와|과|도|만|간|입니다|이다|였다)?(?=[\s.,)·]|$)'
PARTICLE_TOKEN = r'(?:은|는|이|가|을|를|의|에|에서|와|과|로|으로|도|만)(?=[\s.,)]|$)'
SENTENCE_END = re.compile(r'[.!?。:;]\s*$|[다요죠까]\.?$')
# Only flag known infrastructure/model identifier families; generic product names
# followed by a version are ordinary prose, not necessarily a split identifier.
IDENTIFIER_HINT = re.compile(r'(?:llm-|api-|svc-|operation)', re.I)
HOST_LIKE_END = re.compile(r'(?:^|[\s(,·])[a-z][a-z0-9]*(?:-[a-z0-9]+)*[a-z]{2,}$')
VERSION_NEXT = re.compile(r'\d+(?:\.\d+)*\s')


def rules(host_pattern):
    """Rules in priority order; scan() records only the first match per break."""
    host_fragment = re.compile(r'(?:^|[\s(,·])[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*-$')

    def continues(a):
        return not SENTENCE_END.search(a)

    def identifier_mid(a, b):
        match = re.search(r'([A-Za-z][A-Za-z0-9.-]*)$', a)
        return bool(match and IDENTIFIER_HINT.search(match.group(1))
                    and HOST_LIKE_END.search(a)
                    and re.match(r'[a-z]{0,3}\d', b)
                    and not VERSION_NEXT.match(b))

    return [
        ('identifier-hyphen-split', lambda a, b: bool(host_fragment.search(a)) and bool(re.match(r'[A-Za-z0-9]', b))),
        ('spaced-host-list-split', lambda a, b: bool(re.search(r'[A-Za-z0-9](?:\s·\s|\s·)$', a)) and bool(re.match(r'(?:[A-Za-z]+-?)+', b))),
        # Restrict the hint to the token at the physical line end. A prior word such
        # as '조직' must not make an ordinary trailing word look like an identifier.
        ('identifier-mid-split', identifier_mid),
        ('fraction-split', lambda a, b: bool(re.search(r'\d/$', a)) or (bool(re.search(r'\d$', a)) and b.startswith('/'))),
        ('number-unit-split', lambda a, b: bool(re.search(r'\d$', a)) and bool(re.match(UNIT_TOKEN, b))),
        ('identifier-particle-split', lambda a, b: bool(re.search(r'(?:' + host_pattern + r'|[A-Za-z]+\d+)$', a))
         and bool(re.match(PARTICLE_TOKEN, b))),
        ('latin-particle-split', lambda a, b: bool(re.search(r'[A-Za-z]{2,}$', a)) and bool(re.match(PARTICLE_TOKEN, b))),
        ('leading-punctuation', lambda a, b: bool(re.match(r'[.,;:)\]}·]', b))),
        # A particle only orphans when the previous line did not end a sentence.
        ('lone-particle', lambda a, b: continues(a) and bool(re.match(PARTICLE_TOKEN, b))),
    ]


def page_lines(pdf):
    if not shutil.which('pdftotext'):
        raise RuntimeError('pdftotext is required (Poppler)')
    result = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(pdf), '-'],
                            capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError('pdftotext failed: ' + result.stderr.strip()[:300])
    output = result.stdout or ''
    pages = output.replace(WORD_JOINER, '').split('\f')
    # Preserve page indices even for blank pages; filter only blank-page-text
    filtered_pages = []
    for i, page in enumerate(pages):
        if page.strip():
            filtered_pages.append((i, [line for line in page.splitlines()]))
        else:
            # blank page — keep index but mark empty
            filtered_pages.append((i, []))
    return [lines for _, lines in filtered_pages]


def column_segments(line):
    """Split a layout-mode line into (start column, text) segments."""
    return [(match.start(), match.group().strip())
            for match in re.finditer(r'\S(?:.*?\S)?(?=\s{3,}|$)', line)]


def pair_segments(lines, index, tolerance=4, lookahead=3):
    """Pair each segment with the next segment that starts in the same column.

    Layout output interleaves cell lines of neighbouring columns, so the next line of a
    cell can sit two or three physical lines lower.
    """
    for start, before in lines[index]:
        for following in lines[index + 1:index + 1 + lookahead]:
            match = next((text for other, text in following if abs(start - other) <= tolerance), None)
            if match is not None:
                yield before, match
                break


def scan(pdf, ignore_urls=True, host_pattern=DEFAULT_HOST_PATTERN):
    checks = rules(host_pattern)
    findings = []
    for page_number, lines in enumerate(page_lines(pdf), 1):
        columns = [column_segments(line) for line in lines]
        for index in range(len(columns) - 1):
            for before, after in pair_segments(columns, index):
                if ignore_urls and ('http' in before or 'github.com' in before):
                    continue
                # A page/section boundary is not an identifier split.
                if re.match(r'\d+[.)]\s', after) or re.match(r'[0-9]+\.', after):
                    continue
                # One physical break is one finding: keep the highest-priority rule.
                for name, test in checks:
                    if test(before, after):
                        findings.append({'page': page_number, 'rule': name,
                                         'end': before[-40:], 'next': after[:40]})
                        break
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--json', action='store_true', help='print findings as JSON')
    parser.add_argument('--include-urls', action='store_true', help='also check reference URL lines')
    args = parser.parse_args(argv)
    if not args.pdf.is_file():
        print('PDF not found: ' + str(args.pdf), file=sys.stderr)
        return 2
    try:
        findings = scan(args.pdf, ignore_urls=not args.include_urls)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"p{item['page']} {item['rule']}: {item['end']!r} | {item['next']!r}")
        print(f'{len(findings)} finding(s)')
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main())
