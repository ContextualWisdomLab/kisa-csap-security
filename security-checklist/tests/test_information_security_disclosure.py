import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'checklist'
EVALUATOR = ROOT / 'evaluator'
sys.path.insert(0, str(EVALUATOR))
from build_workbook import DEFAULT_CSV, DEFAULT_MD, build, csv_read, md_extract


class InformationSecurityDisclosure(unittest.TestCase):
    def setUp(self):
        self.full = {row['ID']: row for row in csv_read(DEFAULT_CSV)}
        self.auto = {row['ID']: row for row in csv_read(CATALOG / 'security-checklist-automatable-763.csv')}
        self.ids = {f'SEC-249.{i}' for i in range(1, 6)}

    def test_rows_and_sources_propagate_without_claiming_full_automation(self):
        self.assertEqual(self.ids, {key for key in self.full if key.startswith('SEC-249.')})
        baseline = set((ROOT / 'tests/fixtures/automatable-763-baseline-ids.txt').read_text(encoding='utf-8').splitlines())
        self.assertEqual(len(baseline), 763)
        self.assertLessEqual(baseline, set(self.auto))
        self.assertLessEqual(set(self.auto), set(self.full))
        self.assertLessEqual(self.ids, set(self.auto))
        for rid in self.ids:
            with self.subTest(id=rid):
                row = self.full[rid]
                self.assertEqual(row['영역'], 'AC. 정보보호 공시')
                self.assertEqual(row['평가 가능성'], 'B. 증적 제출 시 평가 가능')
                self.assertIn('information-security-disclosure-crosswalk.md', row['근거 규정'])
                self.assertTrue(row['제출 증적'])
                self.assertEqual({key: self.auto[rid][key] for key in row}, row)
        source = (ROOT / 'reports/information-security-disclosure-crosswalk.md').read_text(encoding='utf-8')
        for term in ('제8조제1항', '제1호', '제2호', '제3호', '제4호', '기업인수목적회사',
                     '2027년 1월 1일', '2029년 1월 1일', '다른 법률', '6월 30일',
                     '별표 1', '별표 2', '별표 3', '다음 날까지', '감가상각', '월평균',
                     '한국거래소', '활동 현황만'):
            with self.subTest(term=term):
                self.assertIn(term, source)

    def test_each_field_in_published_markdown_matches_csv(self):
        markdown = md_extract(DEFAULT_MD)
        columns = ['ID', '점검 요구사항', '근거 규정', '화면 없는 경우의 확인 방법',
                   '자동 평가', '평가 방법', '평가 가능성', '평가에 필요한 입력',
                   '최초 평가 가능 시점', '재평가 주기/트리거', '생명주기 단계', '걸치는 단계',
                   'Agile 적용 방식', '철수 전 필수 확인', '차단선', '증빙 방법', '제출 증적',
                   '미흡 판정 기준', '우선순위']
        for rid in self.ids:
            self.assertEqual(markdown[rid][:len(columns)], [self.full[rid][col] for col in columns])

    def test_changed_markdown_and_subset_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            markdown = temp / 'checklist.md'
            text = DEFAULT_MD.read_text(encoding='utf-8')
            requirement = self.full['SEC-249.3']['점검 요구사항']
            self.assertEqual(text.count(requirement), 1)
            markdown.write_text(text.replace(requirement, requirement + ' 변경'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Markdown/CSV shared-field mismatch'):
                build(DEFAULT_CSV, markdown, temp / 'mutated.xlsx', DEFAULT_CSV)
            subset = temp / 'subset.csv'
            records = csv_read(CATALOG / 'security-checklist-automatable-763.csv')
            row = next(row for row in records if row['ID'] == 'SEC-249.3')
            row['평가 방법'] += ' 변경'
            with subset.open('w', encoding='utf-8-sig', newline='') as out:
                writer = csv.DictWriter(out, fieldnames=records[0].keys())
                writer.writeheader()
                writer.writerows(records)
            with self.assertRaisesRegex(ValueError, 'Subset/reference field mismatch'):
                build(subset, DEFAULT_MD, temp / 'subset.xlsx', DEFAULT_CSV)

    def test_disclosure_packet_is_complete_and_scoped(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'packet'
            proc = subprocess.run([sys.executable, str(EVALUATOR / 'prepare_evaluation.py'),
                                   str(DEFAULT_CSV), str(out), 'SEC-249'],
                                  text=True, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['items'], 5)
            self.assertEqual(manifest['packets'], ['SEC-249.json'])
            packet = json.loads((out / 'SEC-249.json').read_text(encoding='utf-8'))
            items = {item['id']: item for item in packet['items']}
        self.assertEqual(set(items), self.ids)
        for rid, required in {
            'SEC-249.2': ('변동사항의 사유 발생일', '다음 날까지 별표 3의2', '신고'),
            'SEC-249.4': ('계약상 투입공수(단위·투입기간 포함)', '단순 인원수로 대체하지 않는다'),
            'SEC-249.5': ('공시연도의 직전년도 말 기준', '활동 현황을 갈음', '점검 현황 자체는 갈음하지 않는다'),
        }.items():
            with self.subTest(rid=rid):
                for phrase in required:
                    self.assertIn(phrase, items[rid]['평가방법'])
