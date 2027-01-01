import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluator'))
from build_workbook import build, DEFAULT_CSV, DEFAULT_MD, TABS
import apply_results


class WorkbookRoundtrip(unittest.TestCase):
    def test_published_disclosure_rows_match_catalog(self):
        from build_workbook import DEFAULT_OUT, csv_read

        expected = {row['ID']: row for row in csv_read(DEFAULT_CSV)
                    if row['ID'].startswith('SEC-249.')}
        self.assertEqual(set(expected), {f'SEC-249.{i}' for i in range(1, 6)})
        workbook = load_workbook(DEFAULT_OUT, read_only=True)
        self.addCleanup(workbook.close)
        records = workbook['체크리스트'].values
        headers = next(records)
        actual = {row[0]: dict(zip(headers, row)) for row in records
                  if str(row[0]).startswith('SEC-249.')}
        self.assertEqual(set(actual), set(expected))
        for rid, row in expected.items():
            for key in ('점검 요구사항', '근거 규정', '평가 방법', '제출 증적', '미흡 판정 기준'):
                with self.subTest(id=rid, field=key):
                    self.assertEqual(actual[rid][key], row[key])

    def test_full_and_subset_public_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            for name,count in [('headless-software-security-checklist.csv',768),('security-checklist-automatable-763.csv',768)]:
                with self.subTest(name=name):
                    output=Path(temp)/name.replace('.csv','.xlsx')
                    receipt=build(DEFAULT_CSV.parent/name,DEFAULT_MD,output,DEFAULT_CSV)
                    self.assertEqual(receipt['records'],count)
                    self.assertEqual(receipt['csv_md_field_mismatches'],0)
                    wb=load_workbook(output)
                    self.assertEqual(wb.sheetnames,TABS)
                    self.assertTrue(all(s.sheet_state=='visible' for s in wb))
                    self.assertTrue(all(not c.comment for s in wb for row in s for c in row))
                    headers=[c.value for c in wb['체크리스트'][1]]
                    for key in apply_results.REQUIRED:self.assertEqual(headers.count(key),1)
                    self.assertEqual(wb['요약']['B5'].value,'=COUNTA(체크리스트!T:T)-1')
                    wb.close()
                    results=Path(temp)/'results.json'
                    results.write_text(json.dumps([{'id':'SEC-001.1','result':'미확인','action':'test fixture: no submission'}]))
                    dest=Path(temp)/('applied-'+output.name)
                    apply_results.main(output,results,dest)
                    reopened=load_workbook(dest)
                    ws=reopened['체크리스트']; h=[c.value for c in ws[1]]
                    self.assertEqual(ws.cell(2,h.index('결과')+1).value,'미확인')
                    self.assertEqual(reopened.sheetnames,TABS)
                    reopened.close()
