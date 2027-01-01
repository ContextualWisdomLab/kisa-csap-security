import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'evaluator'
CSV = Path(__file__).resolve().parents[1] / 'checklist' / 'headless-software-security-checklist.csv'
sys.path.insert(0, str(TOOLS))
import prepare_evaluation


class Pack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / 'pack'

    def pack(self, scope, code=0, expect_count=None):
        proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', str(CSV),
                               str(self.out), scope], text=True, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        if code:
            return proc.stderr
        files = [p.name for p in self.out.glob('*.json') if p.is_file() and p.name != 'manifest.json']
        if expect_count is not None:
            self.assertEqual(len(files), expect_count, f"scope={scope} files={sorted(files)}")
        return files

    def test_all_packets_count(self):
        files = self.pack('all', expect_count=249)
        manifest = json.loads((self.out / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['scope'], 'all')
        self.assertEqual(manifest['items'], 768)
        self.assertIn('SEC-249.json', files)
        del manifest['generated_at']
        self.assertEqual(set(manifest), {'scope', 'packets', 'items'})

    def test_information_security_disclosure_scope(self):
        self.assertEqual(self.pack('AC,SEC-249', expect_count=1), ['SEC-249.json'])
        packet = json.loads((self.out / 'SEC-249.json').read_text(encoding='utf-8'))
        self.assertEqual([item['id'] for item in packet['items']],
                         [f'SEC-249.{i}' for i in range(1, 6)])
        for item in packet['items']:
            self.assertEqual(item['평가가능성'], 'B. 증적 제출 시 평가 가능')
            self.assertTrue(item['제출증적'])
            self.assertIn('information-security-disclosure-crosswalk.md', item['근거'])

    def test_range_excludes_stale(self):
        self.pack('SEC-001~SEC-002', expect_count=2)
        err = self.pack('SEC-001~SEC-002', code=2)
        self.assertIn('이전 실행 패킷', err)

    def test_parent_also_child(self):
        files = self.pack('SEC-001', expect_count=1)
        packet = json.loads((self.out / 'SEC-001.json').read_text(encoding='utf-8'))
        self.assertEqual(packet['parent'], 'SEC-001')
        self.assertTrue(all(it['id'].startswith('SEC-001.') for it in packet['items']))
        self.assertEqual(len(packet['items']), 3)

    def test_timing_includes_children(self):
        files = self.pack('설계')
        self.assertIn('SEC-001.json', files)
        packet = json.loads((self.out / 'SEC-001.json').read_text(encoding='utf-8'))
        self.assertTrue(
            any(it['생명주기단계'] == '설계' or '설계' in (it.get('걸치는단계') or '') for it in packet['items']))

    def test_timing_requires_explicit_prefix(self):
        self.pack('시점:운영')
        stage_out = self.out.parent / 'stage'
        proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', str(CSV), str(stage_out), '테스트'], text=True, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        items = {item['id'] for packet in stage_out.glob('SEC-*.json') for item in json.loads(packet.read_text(encoding='utf-8'))['items']}
        self.assertIn('SEC-003.4', items)
        timing_out = self.out.parent / 'timing'
        proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', str(CSV), str(timing_out), '시점:테스트'], text=True, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        timing_items = {item['id'] for packet in timing_out.glob('SEC-*.json') for item in json.loads(packet.read_text(encoding='utf-8'))['items']}
        self.assertNotIn('SEC-003.4', timing_items)

    def test_case_modules_written(self):
        proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', str(CSV),
                               str(self.out), 'case:수행 주체=외주,형태=화면 있음,AI 기능=없음'],
                              text=True, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('적용 모듈:', proc.stdout)
        self.assertIn('해당없음 후보:', proc.stdout)
        self.assertIn('대체 확인:', proc.stdout)

    def test_case_ai_high_impact_conflict_not_auto_exempt(self):
        proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', str(CSV),
                               str(self.out), 'case:규제=AI기본법 고영향 AI,AI 기능=없음'],
                              text=True, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        files = [p.name for p in self.out.glob('*.json') if p.is_file() and p.name != 'manifest.json']
        modules_line = [l for l in proc.stdout.splitlines() if l.startswith('적용 모듈:')][0]
        self.assertIn('O. AI·위험관리', modules_line)
        candidate_line = [l for l in proc.stdout.splitlines() if l.startswith('해당없음 후보:')][0]
        self.assertNotIn('O. AI·위험관리', candidate_line)

    def test_parent_id_row_and_children(self):
        import csv
        fixture = self.out.parent / 'fixture.csv'
        with CSV.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        parent = dict(rows[0], ID='SEC-001')
        with fixture.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(parent))
            writer.writeheader(); writer.writerows([parent] + rows)
        prepare_evaluation.main(fixture, self.out, 'SEC-001')
        items = [i['id'] for p in self.out.glob('SEC-*.json') for i in json.loads(p.read_text(encoding='utf-8'))['items']]
        self.assertEqual(set(items), {'SEC-001', 'SEC-001.1', 'SEC-001.2', 'SEC-001.3'})

    def test_case_metadata_survives_packet(self):
        self.pack('case:규모=1인 개발')
        packet = json.loads((self.out / 'SEC-001.json').read_text(encoding='utf-8'))
        self.assertEqual(packet['case_selection'], {'규모':'1인 개발'})
        self.assertTrue(packet['alternative_checks'])
        self.assertTrue(packet['enabled_modules'])

    def test_overlap_design_includes_disposal(self):
        self.pack('설계')
        packet = json.loads((self.out / 'SEC-083.json').read_text(encoding='utf-8'))
        self.assertIn('SEC-083.1', [i['id'] for i in packet['items']])

    def test_p0_normalizes_priority(self):
        import csv
        with CSV.open(encoding='utf-8-sig', newline='') as source:
            rows = list(csv.DictReader(source))[:3]
        for row, priority in zip(rows, ('P0', ' p0 ', 'P1')):
            row['우선순위'] = priority
        path = self.out.parent / 'priorities.csv'
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        prepare_evaluation.main(path, self.out, 'P0')
        items = json.loads((self.out / 'SEC-001.json').read_text(encoding='utf-8'))['items']
        self.assertEqual({item['id'] for item in items}, {row['ID'] for row in rows[:2]})

    def test_wrong_scope_fails(self):
        err = self.pack('SEC-999~SEC-999', code=2)
        self.assertIn('범위에 해당하는 항목 없음', err)
        err = self.pack('ZZ,QQ', code=2)
        self.assertIn('알 수 없는 범위', err)
        err = self.pack('단계:엉터리', code=2)
        self.assertIn('알 수 없는 단계', err)
