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

    def test_duplicate_refused(self):
        row={'id':'SEC-001.1','result':'미확인'}
        with self.assertRaises(ValueError):evaluate(self.rows,[row,row])
