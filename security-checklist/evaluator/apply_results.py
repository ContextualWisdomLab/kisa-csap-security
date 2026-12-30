#!/usr/bin/env python3
"""results.json의 판정을 검증하고 체크리스트 엑셀 사본에 원자적으로 반영한다.

사용법: python apply_results.py INPUT.xlsx results.json OUTPUT.xlsx
결과 목록의 각 객체는 id, result와 판정별 필수 문자열을 가진다.
양호: evidence. 미흡: action, owner, due. 해당없음: evidence, exception_id.
조건부 이월: action, owner, due, exception_id. 평가 예정: owner, due.
미확인: evidence 또는 action. 해당없음 신청번호는 승인 자체가 아니다.
기한은 YYYY-MM-DD다. 양호·해당없음에서 기한을 생략하면 기존 기한을 지우고,
미확인에서 생략하거나 null이면 보존하며 빈 문자열이면 지운다.
원본과 출력은 다른 파일이어야 한다.
"""
import collections
import datetime
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

RESULTS = ("양호", "미흡", "해당없음", "미확인", "평가 예정", "조건부 이월")
ALIASES = {"evidence": ("evidence", "근거", "증적"), "action": ("action", "조치", "조치 계획"),
           "owner": ("owner", "담당"), "due": ("due", "기한"),
           "exception_id": ("exception_id", "예외신청번호", "신청번호")}
REQUIRED = ("ID", "결과", "해당없음 사유", "증적번호·파일명", "담당", "기한", "조치 계획")


def field(row, name):
    for key in ALIASES[name]:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def validate(results, known_ids):
    if not isinstance(results, list) or not results:
        return ["results.json은 비어 있지 않은 목록이어야 합니다"]
    errors, seen = [], set()
    for index, row in enumerate(results):
        label = f"[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{label}: 객체가 아닙니다")
            continue
        rid, result = row.get("id"), row.get("result")
        if not isinstance(rid, str) or not rid.strip() or rid != rid.strip():
            errors.append(f"{label}: id는 공백 없는 문자열이어야 합니다")
            continue
        if rid in seen:
            errors.append(f"{rid}: 중복 ID")
        seen.add(rid)
        if rid not in known_ids:
            errors.append(f"{rid}: 체크리스트에 없는 ID")
        for name, keys in ALIASES.items():
            supplied = [row[k] for k in keys if k in row and row[k] is not None]
            if any(not isinstance(v, str) or len(v) > 32767 or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", v) for v in supplied):
                errors.append(f"{rid}: {name}은 허용 길이의 문자열이어야 합니다")
            elif len({v.strip() for v in supplied if v.strip()}) > 1:
                errors.append(f"{rid}: {name} 별칭 값이 충돌합니다")
        if not isinstance(result, str) or result not in RESULTS:
            errors.append(f"{rid}: 판정값 오류")
            continue
        ev, act, owner, due, ex = (field(row, k) for k in ("evidence", "action", "owner", "due", "exception_id"))
        if ex and not re.fullmatch(r"EX-[A-Za-z0-9][A-Za-z0-9._-]*", ex):
            errors.append(f"{rid}: 예외 신청번호 형식 오류")
        if result == "양호" and not ev:
            errors.append(f"{rid}: 양호는 evidence 필수")
        if result == "미흡" and not (act and owner and due):
            errors.append(f"{rid}: 미흡은 action·owner·due 필수")
        if result == "해당없음" and not (ev and ex):
            errors.append(f"{rid}: 해당없음은 evidence·exception_id 필수")
        if result == "조건부 이월" and not (act and owner and due and ex):
            errors.append(f"{rid}: 조건부 이월은 action·owner·due·exception_id 필수")
        if result == "평가 예정" and not (owner and due):
            errors.append(f"{rid}: 평가 예정은 owner·due 필수")
        if result == "미확인" and not (ev or act):
            errors.append(f"{rid}: 미확인은 evidence 또는 action 필수")
        if due:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due):
                    raise ValueError
                datetime.date.fromisoformat(due)
            except ValueError:
                errors.append(f"{rid}: due 날짜 형식 오류")
    return errors


def main(xlsx_in, results_json, xlsx_out):
    if os.path.realpath(xlsx_in) == os.path.realpath(xlsx_out) or os.path.realpath(results_json) == os.path.realpath(xlsx_out):
        print("오류: 원본 또는 결과 JSON 덮어쓰기는 거부합니다.", file=sys.stderr)
        raise SystemExit(2)
    with open(results_json, encoding="utf-8") as source:
        results = json.load(source)
    wb = load_workbook(xlsx_in)
    try:
        ws = wb["체크리스트"]
        headers = [cell.value for cell in ws[1]]
        if any(headers.count(h) != 1 for h in REQUIRED):
            raise ValueError("필수 헤더가 없거나 중복됩니다")
        col = {h: headers.index(h) + 1 for h in REQUIRED}
        row_of = {}
        for row in ws.iter_rows(min_row=2):
            rid = row[col["ID"] - 1].value
            if rid is not None:
                if not isinstance(rid, str) or not rid.strip() or rid != rid.strip() or rid in row_of:
                    raise ValueError(f"체크리스트 ID 오류 또는 중복: {rid!r}")
                row_of[rid] = row[0].row
        errors = validate(results, set(row_of))
        if errors:
            print("전수 검증 실패 — 아무것도 쓰지 않았습니다:", file=sys.stderr)
            for error in errors:
                print(" -", error, file=sys.stderr)
            raise SystemExit(2)
        applied = collections.Counter()
        for row in results:
            rn, result = row_of[row["id"]], row["result"]
            applied[result] += 1
            ev, act, owner, due, ex = (field(row, k) for k in ("evidence", "action", "owner", "due", "exception_id"))
            vals = {"결과": result}
            if ev:
                vals["증적번호·파일명"] = ev
            if act:
                vals["조치 계획"] = act
            if owner:
                vals["담당"] = owner
            supplied_due = any(key in row and row[key] is not None for key in ALIASES["due"])
            if supplied_due:
                vals["기한"] = datetime.date.fromisoformat(due) if due else None
            elif result in ("양호", "해당없음") and not any(key in row for key in ALIASES["due"]):
                vals["기한"] = None
            if result in ("해당없음", "조건부 이월"):
                vals["해당없음 사유"] = f"{ex} {ev}".strip()
            else:
                vals["해당없음 사유"] = None
            for header, value in vals.items():
                cell = ws.cell(row=rn, column=col[header])
                cell.value = value
                # Excel 수식으로 오인 방지: 모든 문자열 셀을 텍스트 타입으로 강제
                # (Graphify P1: 증거 텍스트가 수식으로 저장되는 문제 해결)
                if isinstance(value, str):
                    cell.data_type = "s"
                if header == "기한" and value is not None:
                    cell.number_format = "yyyy-mm-dd"
        destination = Path(xlsx_out)
        fd, temporary = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".xlsx", dir=destination.parent)
        os.close(fd)
        try:
            wb.save(temporary)
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        print("applied", dict(applied), "->", destination)
    finally:
        wb.close()


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    try:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
    except (OSError, ValueError, KeyError, json.JSONDecodeError, InvalidFileException, zipfile.BadZipFile) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        raise SystemExit(2)
