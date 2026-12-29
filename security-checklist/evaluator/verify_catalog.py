#!/usr/bin/env python3
"""Compare public catalog editions and reopened generated workbooks by ID."""
import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path
from openpyxl import load_workbook
from build_workbook import DEFAULT_CSV, DEFAULT_MD, TABS, md_extract

ROOT = DEFAULT_CSV.parent
ALIASES = {'결과(양호/미흡/해당없음/평가 예정/조건부 이월)': '결과', '증적 파일': '증적번호·파일명'}


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))


def keyed(records):
    keys=[r['ID'] for r in records]
    if not all(isinstance(k,str) and k.strip() for k in keys) or len(keys)!=len(set(keys)):
        raise ValueError('blank/duplicate ID')
    return {r['ID']:r for r in records}


def main():
    full=keyed(rows(DEFAULT_CSV)); auto_path=ROOT/'security-checklist-automatable-533.csv'
    auto=keyed(rows(auto_path)); md=md_extract(DEFAULT_MD)
    assert set(full)==set(md) and set(auto)<=set(full)
    assert not [(i,k) for i in auto for k in full[i] if full[i][k]!=auto[i][k]]
    auto_md = (ROOT/'security-checklist-automatable-533.generated.md').read_text(encoding='utf-8')
    auto_md_rows = {}
    for line in auto_md.splitlines():
        if not line.startswith('| SEC-'): continue
        cells = [v.strip().replace('&#124;', '|').replace('<br>', '\n') for v in line.strip().strip('|').split('|')]
        assert cells[0] not in auto_md_rows
        auto_md_rows[cells[0]] = dict(zip(list(next(iter(auto.values()))), cells))
    assert auto_md_rows == auto
    result={'full':{},'automation':{},'difference_ids':sorted(set(full)-set(auto)), 'common_field_mismatches':0}
    for name,data,csv_path,book in [('full',full,DEFAULT_CSV,ROOT/'security-checklist-workbook.generated.xlsx'),('automation',auto,auto_path,ROOT/'security-checklist-automatable-533.generated.xlsx')]:
        w=load_workbook(book,data_only=False)
        assert w.sheetnames==TABS
        assert all(s.sheet_state=='visible' for s in w)
        assert not any(c.comment for s in w for row in s for c in row)
        assert not w._external_links
        sheet=w['체크리스트']; hdr=[c.value for c in sheet[1]]
        actual=keyed([{h:(v or '') for h,v in zip(hdr,row)} for row in sheet.iter_rows(min_row=2,values_only=True)])
        assert set(actual)==set(data)
        checked=0
        for rid,row in data.items():
            for k,v in row.items():
                assert actual[rid][ALIASES.get(k,k)]==v,(rid,k)
                checked+=1
        assert w['요약']['B2'].data_type=='f'
        assert all(w['요약'].cell(i,2).data_type=='f' for i in range(2,12))
        result[name]={'count':len(data),'P0':sum(r['우선순위']=='P0' for r in data.values()),'withdrawal':sum(r['철수 전 필수 확인']=='필수' for r in data.values()),'redline':sum(bool(r['차단선']) for r in data.values()),'areas':len({r['영역'] for r in data.values()}),'blank_ids':0,'duplicate_ids':0,'missing_ids':0,'checked_cells':checked,'tabs':w.sheetnames,'hidden_sheets':0,'comments':0,'external_links':0,'csv_sha256':hashlib.sha256(csv_path.read_bytes()).hexdigest(),'xlsx_sha256':hashlib.sha256(book.read_bytes()).hexdigest()}
        w.close()
    revisions={}
    for ref in ['030eb0b','ed1e5ac','0391320']:
        content=subprocess.check_output(['git','show',ref+':security-checklist/checklist/headless-software-security-checklist.csv'])
        revisions[ref]=keyed(list(csv.DictReader(io.StringIO(content.decode('utf-8-sig')))))
    a,b=revisions['030eb0b'],revisions['ed1e5ac']
    result['baseline']={'old':len(a),'new':len(b),'added_ids':sorted(set(b)-set(a)),'removed_ids':sorted(set(a)-set(b)),'changed_ids':sorted(k for k in set(a)&set(b) if a[k]!=b[k])}
    result['new_privacy_ids']=sorted(set(full)-set(revisions['0391320']))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
