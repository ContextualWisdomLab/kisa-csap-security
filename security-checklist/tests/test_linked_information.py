import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'evaluator'
CATALOG = Path(__file__).resolve().parents[1] / 'checklist' / 'headless-software-security-checklist.csv'
CHECK = TOOLS / 'check_linked_information_reads.py'

GOOD = [
    {'role': 'linkage_only', 'target': 'linkage', 'decision': 'allowed', 'returned_data': True},
    {'role': 'linkage_only', 'target': 'resident_number', 'decision': 'authorization_denied', 'returned_data': False},
    {'role': 'resident_number_only', 'target': 'resident_number', 'decision': 'allowed', 'returned_data': True},
    {'role': 'resident_number_only', 'target': 'linkage', 'decision': 'authorization_denied', 'returned_data': False},
]


class LinkedInformation(unittest.TestCase):
    def run_check(self, observations):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'observations.json'
            path.write_text(json.dumps(observations), encoding='utf-8')
            proc = subprocess.run([sys.executable, CHECK, path], capture_output=True, text=True, timeout=10)
            return proc.returncode, json.loads(proc.stdout)['observations_match']

    def test_both_directions_and_positive_controls(self):
        self.assertEqual(self.run_check(GOOD), (0, True))
        for index in (1, 3):
            with self.subTest(index=index):
                leaked = copy.deepcopy(GOOD)
                leaked[index].update(decision='allowed', returned_data=True)
                self.assertEqual(self.run_check(leaked), (1, False))
                failed_route = copy.deepcopy(GOOD)
                failed_route[index]['decision'] = 'connection_error'
                self.assertEqual(self.run_check(failed_route), (1, False))
        for index in (0, 2):
            with self.subTest(index=index):
                denied_control = copy.deepcopy(GOOD)
                denied_control[index].update(decision='authorization_denied', returned_data=False)
                self.assertEqual(self.run_check(denied_control), (1, False))

    def test_incomplete_duplicate_and_sensitive_rows_fail_closed(self):
        self.assertEqual(self.run_check(GOOD[:-1]), (1, False))
        self.assertEqual(self.run_check(GOOD + [GOOD[0]]), (1, False))
        sensitive = copy.deepcopy(GOOD)
        sensitive[0]['raw_record'] = 'private'
        self.assertEqual(self.run_check(sensitive), (1, False))
        invalid = copy.deepcopy(GOOD)
        invalid[0]['returned_data'] = 1
        self.assertEqual(self.run_check(invalid), (1, False))

    def test_deeply_nested_json_fails_with_structured_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'deep.json'
            path.write_text('[' * 10000 + '0' + ']' * 10000, encoding='utf-8')
            proc = subprocess.run([sys.executable, CHECK, path], capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout), {'item': 'SEC-250.5', 'observations_match': False})
            self.assertNotIn('Traceback', proc.stderr)

    def test_packet_preserves_applicability_timing_and_test_criteria(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, TOOLS / 'prepare_evaluation.py', CATALOG, tmp, 'SEC-250'], capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            packet = json.loads((Path(tmp) / 'SEC-250.json').read_text(encoding='utf-8'))
            items = {item['id']: item for item in packet['items']}
            self.assertEqual(set(items), {f'SEC-250.{i}' for i in range(1, 8)})
            self.assertIn('사실 미확인은 미확인', items['SEC-250.1']['평가방법'])
            self.assertIn('2027-01-01', items['SEC-250.2']['평가방법'])
            self.assertIn('2027-05-01', items['SEC-250.7']['평가방법'])
            self.assertIn('2027-05-01', items['SEC-250.6']['평가방법'])
            # 대상 판단 근거가 없으면 미확인이며 미흡 사유가 아니다.
            self.assertIn('불명확하면 미확인', items['SEC-250.7']['평가방법'])
            self.assertNotIn('대상 판단 근거', items['SEC-250.7']['미흡기준'])
            self.assertIn('각 자격의 자기 측 허용', items['SEC-250.5']['평가방법'])
            self.assertIn('고시의 명시적 양방향 자격 분리 의무가 아닌', items['SEC-250.5']['평가방법'])


if __name__ == '__main__':
    unittest.main()
