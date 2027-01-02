#!/usr/bin/env python3
"""Build a public, reproducible 11-tab workbook from the checklist CSV.

This is a generated presentation workbook, not an original submission workbook.
It deliberately contains checklist requirements and evidence fields only; the
case rules, legal-status explanation, and measurement definitions are restated
as public checklist-derived reference sheets.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

REPO = Path(__file__).resolve().parents[2]
DEFAULT_CSV = REPO / 'security-checklist/checklist/headless-software-security-checklist.csv'
DEFAULT_MD = REPO / 'security-checklist/checklist/headless-software-security-checklist.md'
DEFAULT_OUT = REPO / 'security-checklist/checklist/security-checklist-workbook.generated.xlsx'
TABS = ['체크리스트','요약','확정 수치','생명주기 게이트','Agile 운영','케이스 적용','증거 목록','판정 기준','SOC 2 매핑','ITGC·SOC 1 매핑','변경 기록']


def csv_read(path):
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def md_extract(path):
    text = path.read_text(encoding='utf-8-sig')
    # Markdown's checklist tables are ordered as ID, issue title, then a
    # compact set of fields. It includes the fields commonly used to decide
    # applicability and evidence, but not every CSV lifecycle detail.
    result = {}
    for line in text.splitlines():
        if not line.startswith('| SEC-'):
            continue
        cells = [x.strip() for x in line.strip().strip('|').split('|')]
        if cells and cells[0].startswith('SEC-'):
            if cells[0] in result:
                raise ValueError('duplicate Markdown ID: ' + cells[0])
            result[cells[0]] = cells
    return result


def add_table(ws, headers, rows, table_name):
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h, '') if isinstance(row, dict) else row[i] for i, h in enumerate(headers)])
    if ws.max_row > 1:
        ref = f'A1:{get_column_letter(len(headers))}{ws.max_row}'
        tab = Table(displayName=table_name, ref=ref)
        tab.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        ws.add_table(tab)
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_view.showGridLines = False
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='17365D')
        cell.alignment = Alignment(wrap_text=True, vertical='top')
    for col in ws.columns:
        idx = col[0].column
        max_len = min(55, max(12, max(len(str(c.value or '')) if c.data_type != 'f' else 15 for c in col[:min(ws.max_row, 150)])))
        ws.column_dimensions[get_column_letter(idx)].width = max_len
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical='top', wrap_text=True)


def build(csv_path=DEFAULT_CSV, md_path=DEFAULT_MD, out_path=DEFAULT_OUT, reference_csv=None):
    records = csv_read(Path(csv_path))
    edition_match = re.search(r'security-checklist-automatable-(\d+)\.csv$', Path(csv_path).name)
    if edition_match:
        edition = Path(out_path).with_suffix('.md')
        edition.parent.mkdir(parents=True, exist_ok=True)
        columns = list(records[0]) if records else []
        escape = lambda v: v.replace('|', '&#124;').replace(chr(13) + chr(10), '<br>').replace(chr(10), '<br>')
        text = '# 자동화 판본 — CSV에서 생성한 공개용 문서\n\n'
        text += f'현재 {len(records)}개 항목. 파일명의 {edition_match.group(1)}은 수령 판본 식별자이며 현재 행 수가 아니다. 자동화는 도구·시험 또는 LLM의 증적 판정 가능성을 뜻하며 구현 완료나 보안 통과를 뜻하지 않는다.\n\n'
        text += '| ' + ' | '.join(columns) + ' |\n|' + '---|'*len(columns) + '\n'
        text += ''.join('| ' + ' | '.join(escape(row[h]) for h in columns) + ' |\n' for row in records)
        edition.write_text(text, encoding='utf-8')
    if reference_csv is None:
        reference_csv = Path(csv_path)
    full = csv_read(Path(reference_csv))
    if not records or not records[0].get('ID'):
        raise ValueError('CSV header or checklist data is missing')
    source_records = [dict(row) for row in records]
    ids = [r['ID'] for r in records]
    if len(ids) != len(set(ids)) or any(not x.strip() for x in ids):
        raise ValueError('CSV has a blank or duplicate ID')
    md_ids = md_extract(Path(md_path))
    reference = {r['ID']: r for r in full}
    if set(reference) != set(md_ids) or not set(ids) <= set(reference):
        raise ValueError('Markdown/reference CSV IDs differ or subset contains unknown IDs')
    for row in records:
        for key in reference[row['ID']]:
            if row.get(key) != reference[row['ID']][key]:
                raise ValueError(f"Subset/reference field mismatch: {row['ID']} {key}")
    mismatches = []
    md_headers = ['ID','점검 요구사항','근거 규정','화면 없는 경우의 확인 방법','자동 평가','평가 방법','평가 가능성','평가에 필요한 입력','최초 평가 가능 시점','재평가 주기/트리거','생명주기 단계','걸치는 단계','Agile 적용 방식','철수 전 필수 확인','차단선','증빙 방법','제출 증적','미흡 판정 기준','우선순위','결과','담당·기한']
    compare_headers = md_headers[:19]
    if len(md_headers) != 21:
        raise ValueError('unexpected shared Markdown/CSV schema')
    for row in records:
        cells = md_ids[row['ID']]
        if len(cells) != len(md_headers):
            mismatches.append((row['ID'], 'markdown-cell-count', len(cells), len(md_headers)))
            continue
        for h, md_value in zip(compare_headers, cells):
            clean = lambda value: re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', value).replace('<br>', ' ').strip()
            csv_value = clean(reference[row['ID']][h])
            md_value = clean(md_value)
            if csv_value != md_value:
                mismatches.append((row['ID'], h))
    if mismatches:
        raise ValueError(f'Markdown/CSV shared-field mismatch: {mismatches[:5]}')
    aliases = {'결과(양호/미흡/해당없음/평가 예정/조건부 이월)': '결과', '증적 파일': '증적번호·파일명'}
    records = [{aliases.get(k, k): v for k, v in row.items()} for row in source_records]
    headers = list(records[0])

    wb = Workbook()
    wb.properties.creator = 'Security Checklist'
    wb.properties.lastModifiedBy = 'Security Checklist'
    wb.properties.description = 'Generated from public CSV; not an original submission workbook.'
    ws = wb.active
    ws.title = TABS[0]
    add_table(ws, headers, records, 'ChecklistItems')

    summary = wb.create_sheet(TABS[1])
    summary.append(['지표','수식/값','설명'])
    summary.append(['체크리스트 ID 수','=COUNTA(체크리스트!A:A)-1','체크리스트 데이터 행 수'])
    summary.append(['중복 ID 수','=SUMPRODUCT((체크리스트!A2:A2000<>"")*(COUNTIF(체크리스트!A2:A2000,체크리스트!A2:A2000)>1))','중복이면 1 이상; 빈 셀 제외'])
    summary.append(['철수 전 필수 수','=COUNTIF(체크리스트!O:O,"필수")','철수 전 필수 확인 열 기준'])
    summary.append(['판정 입력 수','=COUNTA(체크리스트!T:T)-1','결과 열의 입력 수; 헤더 제외'])
    summary.append(['양호','=COUNTIF(체크리스트!T:T,"양호")','증적 기재를 별도로 검증해야 함'])
    summary.append(['미흡','=COUNTIF(체크리스트!T:T,"미흡")','조치·담당·기한 입력 필요'])
    summary.append(['해당없음','=COUNTIF(체크리스트!T:T,"해당없음")','사유·승인 참조 필요; 승인 자체 아님'])
    summary.append(['미확인','=COUNTIF(체크리스트!T:T,"미확인")','양호가 아님'])
    summary.append(['평가 예정','=COUNTIF(체크리스트!T:T,"평가 예정")','담당·기한 필요'])
    summary.append(['조건부 이월','=COUNTIF(체크리스트!T:T,"조건부 이월")','차단선에 사용할 수 없음'])
    for row in summary.iter_rows():
        for c in row: c.alignment=Alignment(wrap_text=True,vertical='top')
    for c in summary[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='17365D')
    summary.freeze_panes='A2'; summary.column_dimensions['A'].width=25; summary.column_dimensions['B'].width=65; summary.column_dimensions['C'].width=65

    # Reference tabs are generated from checklist contents, not invented tests.
    numeric = [r for r in records if r['평가 가능성'].startswith('D.')]
    add_table(wb.create_sheet(TABS[2]), ['ID','영역','점검 요구사항','평가에 필요한 입력','재평가 주기/트리거','확정값(사업팀 입력)','승인/근거 참조'],
              [[r['ID'],r['영역'],r['점검 요구사항'],r['평가에 필요한 입력'],r['재평가 주기/트리거'],'',''] for r in numeric], 'Thresholds')
    stages = ['요구사항','설계','개발','테스트','배포','운영','폐기']
    lifecycle = wb.create_sheet(TABS[3])
    add_table(lifecycle, ['단계','게이트 의미','재평가 조건','검토 ID 수'],
              [[s,'해당 단계와 걸치는 단계에 지정된 점검 항목 확인','각 항목의 생명주기·걸치는 단계·재평가 트리거 확인',0] for s in stages], 'LifecycleGates')
    for row in source_records:
        stage = row.get('생명주기 단계','')
        overlap = {part.strip() for part in row.get('걸치는 단계','').split('·') if part.strip()}
        for index, stage_name in enumerate(stages,2):
            if stage == stage_name or stage_name in overlap:
                cell = lifecycle.cell(index,4)
                cell.value += 1

    modes = ['상시','기능 단위','릴리스 단위','정기','사건 단위']
    add_table(wb.create_sheet(TABS[4]), ['Agile 적용 단위','운영 방식','적용 ID 수'], [[m,'해당 항목의 Agile 적용 방식과 보조 cadence를 함께 적용',f'=COUNTIF(체크리스트!N:N,"{m}*")'] for m in modes], 'AgileCadence')
    add_table(wb.create_sheet(TABS[5]), ['축','적용 기준','대체 확인','케이스 규칙의 판정 영향'], [
        ['수행 주체','자체 개발·외주·공동 등 실제 수행 주체를 선택','계약·역할 및 단계/반복 게이트 증적을 확인','해당없음 후보는 자동 확정 아님'],
        ['형태','화면 유무와 무관하게 API·배치·에이전트·데이터 흐름 적용','화면이 없으면 API 호출·설정·로그·산출물로 대체','UI 전제 시험은 대체 증적 명시'],
        ['인프라','폐쇄망·온프레미스·퍼블릭 클라우드·하이브리드 등 실제 조건 선택','해당 환경의 제출 증적 및 승인된 대체 확인을 기록','필수 점검 결과를 추측해 면제하지 않음'],
        ['개발 방식','폭포수·Agile·하이브리드 등 실제 수행 방식 선택','단계별 검토 증적과 반복 게이트 확인','개발 방식은 수행 주체와 별도 축'],
        ['케이스 충돌','여러 적용 축에서 켜기와 해당없음 후보를 비교','충돌이면 켜기를 우선하고 대체 확인을 수행','사업팀의 최종 판정·예외 승인 필요'],
    ], 'CaseGuidance')
    add_table(wb.create_sheet(TABS[6]), ['ID','영역','증빙 방법','제출 증적','증적 파일','기한','판정 상태'], [[r['ID'],r['영역'],r['증빙 방법'],r['제출 증적'],'','',''] for r in records], 'EvidenceRegister')
    add_table(wb.create_sheet(TABS[7]), ['결과','요구 필드','결정권','차단선 제약','비고'], [
        ['양호','제출 증거(evidence) 필수','평가자는 근거로 제안; 사업팀이 최종 판정','증거 없는 양호 불가','증거가 실제 요구사항·대상·시점과 일치해야 함'],
        ['미흡','조치·담당·기한','평가자 제안; 담당 조직이 조치','차단선은 이월·조건부 승인 불가','관찰 실패·증적 부재·미작성은 양호 불가'],
        ['해당없음','근거와 EX-번호','사업팀 승인 필요','차단선 예외 승인으로 우회 불가','EX-번호 입력만으로 승인이 성립하지 않음'],
        ['미확인','근거 또는 재확인 조치','사업팀은 후속 판정','철수 필수 항목 미확인은 철수 통과 아님','관찰 불가와 미흡 관찰 결과를 구별'],
        ['평가 예정','담당·기한','사업팀 최종 판정','필수 미작성은 통과 아님','실제 수행 후 재평가'],
        ['조건부 이월','조치·담당·기한·EX 참조','사업팀 승인 필요','차단선은 이월 불가','신청/참조는 승인 증거가 아님'],
    ], 'VerdictRules')
    add_table(wb.create_sheet(TABS[8]), ['ID','영역','SOC 2 근거 규정','점검 요구사항'], [[r['ID'],r['영역'],r['근거 규정'],r['점검 요구사항']] for r in records if 'SOC 2' in r['근거 규정']], 'Soc2Mapping')
    add_table(wb.create_sheet(TABS[9]), ['ID','영역','ITGC·SOC 1 근거 규정','점검 요구사항'], [[r['ID'],r['영역'],r['근거 규정'],r['점검 요구사항']] for r in records if ('ITGC' in r['근거 규정'] or 'SOC 1' in r['근거 규정'])], 'ItgcSoc1Mapping')
    add_table(wb.create_sheet(TABS[10]), ['기록 시각(UTC)','유형','대상 ID/버전','변경·판정 근거','증거 참조','재평가 필요','확인자'], [], 'ChangeLog')

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = 'auto'
    wb.save(out_path)
    wb.close()
    # Reopen and verify structural invariants, exact checklist content and formulas.
    check = load_workbook(out_path, data_only=False)
    try:
        if check.sheetnames != TABS:
            raise AssertionError(f'tab mismatch: {check.sheetnames}')
        ws = check['체크리스트']
        if ws.max_row != len(records)+1 or ws.max_column != len(headers):
            raise AssertionError('checklist dimensions mismatch')
        reopened_ids = [ws.cell(i,1).value for i in range(2,ws.max_row+1)]
        if len(reopened_ids) != len(set(reopened_ids)) or set(reopened_ids) != set(ids):
            raise AssertionError('reopened workbook ID mismatch/duplicate')
        if check['요약']['B2'].value != '=COUNTA(체크리스트!A:A)-1':
            raise AssertionError('summary formula missing')
        for i, row in enumerate(records, 2):
            if any((ws.cell(i,j).value or '') != row[h] for j,h in enumerate(headers,1)):
                raise AssertionError(f'content mismatch row {i}')
    finally:
        check.close()
    return {'records':len(records),'areas':len({r['영역'].split('.')[0] for r in records}),'ids':len(set(ids)),
            'csv_md_ids_equal':set(ids)==set(md_ids), 'csv_ids_subset_of_markdown':set(ids)<=set(md_ids),'csv_md_field_mismatches':len(mismatches),'first_field_mismatches':mismatches[:10],
            'tabs':TABS,'sha256':hashlib.sha256(out_path.read_bytes()).hexdigest(),'path':str(out_path)}

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--csv',default=str(DEFAULT_CSV)); ap.add_argument('--markdown',default=str(DEFAULT_MD)); ap.add_argument('--output',default=str(DEFAULT_OUT))
    ap.add_argument('--reference-csv',default=str(DEFAULT_CSV),help='full source, used to compare Markdown and subset CSV')
    args=ap.parse_args()
    print(json.dumps(build(args.csv,args.markdown,args.output,args.reference_csv),ensure_ascii=False,indent=2))
