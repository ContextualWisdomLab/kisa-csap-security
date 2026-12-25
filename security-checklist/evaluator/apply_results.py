#!/usr/bin/env python3
"""results.json 판정을 엑셀 사본에 반영한다. 원본은 수정하지 않으며,
출력 경로가 원본과 같으면 거부한다. 전수 검증(중복·없는 ID·판정값·필수 필드)에
실패하면 아무것도 쓰지 않고 비정상 종료한다.

results.json 형식:
[{"id":"SEC-001.1","result":"양호|미흡|해당없음|미확인|평가 예정|조건부 이월",
  "evidence":"근거·증적번호","action":"조치 계획","owner":"담당","due":"YYYY-MM-DD",
  "exception_id":"EX-001"}]
한글 키(근거/조치/담당/기한/예외신청번호)도 받는다.
필수 필드: 양호=evidence, 미흡=action+owner+due, 해당없음=evidence+exception_id,
조건부 이월=action+owner+due+exception_id, 평가 예정=owner+due, 미확인=evidence 또는 action.
미확인은 결과 열을 비우고 조치 계획에 사유를 적는다. 판정이 바뀌면 반대 칸
(해당없음 사유·증적·담당·기한·조치)의 옛 값을 남기지 않고 초기화한다."""
import collections, datetime, json, os, shutil, sys
from openpyxl import load_workbook

RESULTS = ("양호", "미흡", "해당없음", "미확인", "평가 예정", "조건부 이월")
ALIASES = {"evidence": ("evidence", "근거", "증적"), "action": ("action", "조치", "조치 계획"),
           "owner": ("owner", "담당"), "due": ("due", "기한"),
           "exception_id": ("exception_id", "예외신청번호", "신청번호")}

def field(r, name):
    for k in ALIASES[name]:
        v = r.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""

def validate(results, known_ids):
    errors = []
    if not isinstance(results, list):
        return ["results.json 최상위는 목록이어야 합니다"]
    seen = set()
    for i, r in enumerate(results):
        if not isinstance(r, dict):
            errors.append(f"[{i}] 객체가 아닙니다"); continue
        rid, result = r.get("id"), r.get("result")
        if not rid:
            errors.append(f"[{i}] id 없음"); continue
        if rid in seen:
            errors.append(f"{rid}: 중복 ID")
        seen.add(rid)
        if rid not in known_ids:
            errors.append(f"{rid}: 체크리스트에 없는 ID")
        if result not in RESULTS:
            errors.append(f"{rid}: 판정값 오류 {result!r} (허용: {'/'.join(RESULTS)})"); continue
        ev, act, owner, due, ex = (field(r, k) for k in ("evidence", "action", "owner", "due", "exception_id"))
        if ex and not ex.startswith("EX-"):
            errors.append(f"{rid}: 예외 신청번호는 EX-로 시작해야 합니다: {ex}")
        if result == "양호" and not ev:
            errors.append(f"{rid}: 양호는 evidence(증적) 필수")
        if result == "미흡" and not (act and owner and due):
            errors.append(f"{rid}: 미흡은 action·owner·due 필수")
        if result == "해당없음" and not (ev and ex):
            errors.append(f"{rid}: 해당없음은 evidence(사유)·exception_id(EX-번호) 필수")
        if result == "조건부 이월" and not (act and owner and due and ex):
            errors.append(f"{rid}: 조건부 이월은 action·owner·due·exception_id 필수")
        if result == "평가 예정" and not (owner and due):
            errors.append(f"{rid}: 평가 예정은 owner·due(예정일) 필수")
        if result == "미확인" and not (ev or act):
            errors.append(f"{rid}: 미확인은 evidence 또는 action(사유) 필수")
        if due:
            try:
                datetime.date.fromisoformat(due)
            except ValueError:
                errors.append(f"{rid}: due 날짜 형식 오류 {due!r} (YYYY-MM-DD)")
    return errors

def main(xlsx_in, results_json, xlsx_out):
    if os.path.realpath(xlsx_in) == os.path.realpath(xlsx_out):
        print("오류: 출력 경로가 원본과 같습니다. 원본 덮어쓰기는 거부합니다.", file=sys.stderr); sys.exit(2)
    results = json.load(open(results_json, encoding="utf-8"))
    wb = load_workbook(xlsx_in); ws = wb["체크리스트"]
    headers = [c.value for c in ws[1]]
    col = {h: i + 1 for i, h in enumerate(headers)}
    row_of = {}
    for row in ws.iter_rows(min_row=2):
        if row[col["ID"] - 1].value:
            row_of[row[col["ID"] - 1].value] = row[0].row
    errors = validate(results, set(row_of))
    if errors:
        print("전수 검증 실패 — 아무것도 쓰지 않았습니다:", file=sys.stderr)
        for e in errors:
            print(" -", e, file=sys.stderr)
        sys.exit(2)
    applied = collections.Counter()
    for r in results:
        rn = row_of[r["id"]]; result = r["result"]; applied[result] += 1
        ev, act, owner, due, ex = (field(r, k) for k in ("evidence", "action", "owner", "due", "exception_id"))
        due_val = datetime.date.fromisoformat(due) if due else None
        # 반대 칸 초기화 후 판정에 맞는 칸만 채운다 (옛 양호·사유·증적 잔존 방지)
        vals = {"결과": "", "해당없음 사유": "", "증적번호·파일명": "", "담당": "", "기한": None, "조치 계획": ""}
        if result == "양호":
            vals.update({"결과": "양호", "증적번호·파일명": ev, "담당": owner, "기한": due_val, "조치 계획": act})
        elif result == "미흡":
            vals.update({"결과": "미흡", "증적번호·파일명": ev, "담당": owner, "기한": due_val, "조치 계획": act})
        elif result == "해당없음":
            vals.update({"결과": "해당없음", "해당없음 사유": f"{ex} {ev}", "담당": owner, "기한": due_val, "조치 계획": act})
        elif result == "조건부 이월":
            vals.update({"결과": "조건부 이월", "해당없음 사유": f"{ex} {ev}", "담당": owner, "기한": due_val, "조치 계획": act})
        elif result == "평가 예정":
            vals.update({"결과": "평가 예정", "담당": owner, "기한": due_val, "조치 계획": act})
        elif result == "미확인":
            vals.update({"담당": owner, "기한": due_val, "조치 계획": act or ev})
        for h, v in vals.items():
            cell = ws.cell(row=rn, column=col[h], value=v)
            if h == "기한" and v is not None:
                cell.number_format = "yyyy-mm-dd"
    shutil.copy(xlsx_in, xlsx_out)
    wb.save(xlsx_out)
    print("applied", dict(applied), "->", xlsx_out)

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr); sys.exit(2)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
