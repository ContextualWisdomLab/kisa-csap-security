import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

TOOLS = Path(__file__).resolve().parents[1] / 'evaluator'
sys.path.insert(0, str(TOOLS))
import apply_results


class Results(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.results, self.out = (Path(tmp.name) / n for n in ('in.xlsx', 'in.json', 'out.xlsx'))
        self.book = Workbook()
        self.sheet = self.book.active
        self.sheet.title = '체크리스트'
        self.sheet.append(['ID', '결과', '해당없음 사유', '증적번호·파일명', '담당', '기한', '조치 계획'])
        self.sheet.append(['SEC-001.1', '미흡', '이전', '이전', '이전', dt.date(2026, 1, 1), '이전'])
        self.sheet.append(['SEC-001.2'])
        self.book.save(self.src)
        self.out.write_bytes(b'previous')

    def run_cli(self, rows, code=0):
        old = self.src.read_bytes()
        self.out.write_bytes(b'previous')
        self.results.write_text(json.dumps(rows), encoding='utf-8')
        run = subprocess.run([sys.executable, TOOLS / 'apply_results.py', self.src, self.results, self.out],
                             text=True, capture_output=True, timeout=25)
        self.assertEqual(run.returncode, code, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        self.assertEqual(old, self.src.read_bytes())
        if code:
            self.assertEqual(self.out.read_bytes(), b'previous')
            return run.stderr
        return load_workbook(self.out)['체크리스트']

    def test_unverified_preserves_both(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미확인', 증적='기록 일부', 조치='나머지 요청')])
        self.assertEqual([c.value for c in ws[2][1:]], ['미확인', None, '기록 일부', '이전', dt.datetime(2026, 1, 1), '나머지 요청'])
        self.assertIsNone(ws['B3'].value)

    def test_text_and_date(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미흡', evidence='=1+2', action='+계획',
                                owner='@담당', due='2028-02-29')])
        for key, text in [('D2', '=1+2'), ('E2', '@담당'), ('G2', '+계획')]:
            self.assertEqual((ws[key].data_type, ws[key].value), ('s', text))
        self.assertEqual(ws['F2'].value, dt.datetime(2028, 2, 29))
        self.assertEqual(ws['F2'].number_format, 'yyyy-mm-dd')

    def test_missing_fields_preserve_existing_values(self):
        self.sheet['B2'] = '해당없음'
        self.book.save(self.src)
        ws = self.run_cli([dict(id='SEC-001.1', result='양호', evidence='새 기록')])
        self.assertEqual([c.value for c in ws[2][1:]], ['양호', None, '새 기록', '이전', None, '이전'])

    def test_explicit_clear_action(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미흡', evidence='새 기록', action='조치', owner='담당', due='2028-02-29')])
        self.assertEqual([c.value for c in ws[2][1:]], ['미흡', None, '새 기록', '담당', dt.datetime(2028, 2, 29), '조치'])
        self.assertEqual((ws['B2'].value, ws['C2'].value, ws['E2'].value, ws['F2'].value, ws['G2'].value), ('미흡', None, '담당', dt.datetime(2028, 2, 29), '조치'))

    def test_good_omitted_due_clears_previous(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='양호', evidence='확인')])
        self.assertIsNone(ws['F2'].value)

    def test_not_applicable_omitted_due_clears_previous(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='해당없음', evidence='확인', exception_id='EX-1')])
        self.assertIsNone(ws['F2'].value)

    def test_unverified_omitted_due_preserves_previous(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미확인', action='확인')])
        self.assertEqual(ws['F2'].value, dt.datetime(2026, 1, 1))

    def test_unverified_empty_due_clears_previous(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미확인', action='확인', due='')])
        self.assertIsNone(ws['F2'].value)

    def test_unverified_null_due_preserves_previous(self):
        ws = self.run_cli([dict(id='SEC-001.1', result='미확인', action='확인', due=None)])
        self.assertEqual(ws['F2'].value, dt.datetime(2026, 1, 1))

    def test_required_due_verdicts_reject_omission(self):
        for result in ('미흡', '조건부 이월', '평가 예정'):
            with self.subTest(result=result):
                self.run_cli([dict(id='SEC-001.1', result=result, action='조치', owner='담당', exception_id='EX-1')], 2)

    def test_output_cannot_overwrite_results_json(self):
        self.results.write_text(json.dumps([dict(id='SEC-001.1', result='미확인', action='재확인')]), encoding='utf-8')
        before = self.results.read_bytes()
        with self.assertRaises(SystemExit):
            apply_results.main(self.src, self.results, self.results)
        self.assertEqual(self.results.read_bytes(), before)

    def test_invalid_xlsx_clean_error(self):
        self.src.write_bytes(b'not an xlsx')
        self.results.write_text(json.dumps([dict(id='SEC-001.1', result='미확인', action='재확인')]), encoding='utf-8')
        run = subprocess.run([sys.executable, TOOLS / 'apply_results.py', self.src, self.results, self.out], text=True, capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn('Traceback', run.stderr)

    def test_duplicate_sheet_id(self):
        self.sheet.append(['SEC-001.1'])
        self.book.save(self.src)
        self.run_cli([dict(id='SEC-001.1', result='미확인', action='재확인')], 2)

    def test_invalid_rows_collected(self):
        err = self.run_cli([{'id': []}, {'id': {'a': 1}}, {'id': [1]},
                            dict(id='SEC-001.1', result='양호', evidence={}),
                            dict(id='SEC-001.2', result='평가 예정', owner='A', due='20261230')], 2)
        for label in ('[0]', '[1]', '[2]', 'SEC-001.1', 'SEC-001.2'):
            self.assertIn(label, err)

    def test_invalid_or_duplicate_input(self):
        row = dict(id='SEC-001.1', result='양호', evidence='문서 3쪽')
        for index, bad in enumerate(([], [row, row], [dict(row, id='SEC-001.3')], [dict(row, evidence='   ')],
                    [dict(row, result='해당없음', exception_id='EX-')], [dict(row, evidence='A'*32768)],
                    [dict(row, 근거='다른 기록')], [dict(row, result='미흡')], [dict(row, due='2026-02-29')])):
            with self.subTest(case=index):
                self.run_cli(bad, 2)

    def test_atomic_save(self):
        self.results.write_text(json.dumps([dict(id='SEC-001.1', result='미확인', action='재확인')]))
        before = set(self.src.parent.iterdir())
        with patch.object(Workbook, 'save', side_effect=OSError('write failed')):
            with self.assertRaises((OSError, SystemExit)):
                apply_results.main(self.src, self.results, self.out)
        self.assertEqual(self.out.read_bytes(), b'previous')
        self.assertEqual(set(self.src.parent.iterdir()), before)
