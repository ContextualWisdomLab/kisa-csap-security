import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluator'))
from withdrawal_gate import evaluate


class Gate(unittest.TestCase):
    def setUp(self):
        self.rows=[{'ID':'SEC-001.1','철수 전 필수 확인':'필수'}]

    def test_missing_observation_is_failure_not_pass(self):
        for result in [[],[{'id':'SEC-001.1','result':'미확인','evidence':'관찰 실패'}],
                       [{'id':'SEC-001.1','result':'양호','evidence':''}],
                       [{'id':'SEC-001.1','result':'해당없음','evidence':'신청만','exception_id':'EX-TEST'}]]:
            with self.subTest(result=result):
                self.assertEqual(evaluate(self.rows,result)['gate'],'FAIL')

    def test_evidenced_positive_gate_only(self):
        r=evaluate(self.rows,[{'id':'SEC-001.1','result':'양호','evidence':'test fixture evidence'}])
        self.assertEqual(r['gate'],'PASS')
        self.assertFalse(r['approval_claim'])

    def test_non_required_redline_is_in_gate_scope(self):
        rows = [
            {'ID': 'SEC-001.1', '철수 전 필수 확인': '일반', '차단선': '비밀값 유출'},
            {'ID': 'SEC-001.2', '철수 전 필수 확인': '필수', '차단선': ''},
        ]
        results = [{'id': 'SEC-001.2', 'result': '양호', 'evidence': 'ok'}]
        report = evaluate(rows, results)
        self.assertEqual(report['redline'], 1)
        self.assertEqual(report['missing'], 1)
        self.assertEqual(report['gate'], 'FAIL')

    def test_invalid_redline_row_and_results(self):
        report = evaluate([{'ID': 'SEC-001.1', '철수 전 필수 확인': '필수', '차단선': ''}], [{'id':'SEC-001.1','result':[]}])
        self.assertEqual(report['gate'], 'FAIL')
        self.assertEqual(report['verdicts'], {'invalid verdict': 1})
        with self.assertRaises(ValueError):
            evaluate([{'ID': 'SEC-001.1', '철수 전 필수 확인': '필슈'}], [])
        with self.assertRaises(ValueError):
            evaluate([{'ID': ''}], [])

        row={'id':'SEC-001.1','result':'미확인'}
        with self.assertRaises(ValueError):
            evaluate(self.rows,[row,row])

    def test_evidence_failure_reason_and_count(self):
        for fields, reason in [({'근거': 1}, 'non-string evidence'),
                               ({'증적': []}, 'non-string evidence'),
                               ({'evidence': {}}, 'non-string evidence'),
                               ({'evidence': ' '}, 'empty or conflicting evidence'),
                               ({'evidence': 'a', '근거': 'b'}, 'empty or conflicting evidence')]:
            with self.subTest(fields=fields):
                report = evaluate(self.rows, [dict(id='SEC-001.1', result='양호', **fields)])
                self.assertEqual(report['gate'], 'FAIL')
                self.assertEqual(report['unsupported_pass'], 1)
                self.assertEqual(report['failures'][0]['reason'], reason)
