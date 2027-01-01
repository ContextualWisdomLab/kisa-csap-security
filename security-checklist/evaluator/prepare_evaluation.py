#!/usr/bin/env python3
"""체크리스트 CSV를 부모 항목 단위 평가 패킷으로 나눈다.

범위(scope) 문법:
  all                     전체
  withdrawal              철수 전 필수 또는 차단선 항목 전건
  P0                      우선순위 P0만
  요구사항|설계|개발|테스트|배포|운영|폐기   생명주기 단계 누적 (해당 단계까지, 걸치는 단계 포함)
  단계:폐기               해당 생명주기 단계만
  `설계`, `개발`, `테스트`, `운영`은 생명주기 단계 범위다. 최초 평가 시점 누적 범위는 `시점:<TIMINGS 값>` 문법을 쓴다.
  `TIMINGS` branch is selected only by `시점:<name>`; bare stage names always use cumulative lifecycle selection.
  시점:배포 전               최초 평가 가능 시점 누적 (설계·개발·테스트·배포 전)
  agile:상시              Agile 적용 방식별 (상시/기능 단위/릴리스 단위/정기/사건 단위)
  A,B,AA,AC               영역 코드 목록 (CSV에 있는 영역)
  SEC-001,SEC-173         부모 항목 ID 목록
  SEC-001~SEC-010         부모 항목 ID 범위
  SEC-002.1               하위 항목 ID (부모와 섞어 쓸 수 있음)
  case:축=값,축=값        케이스 확정 (예: case:수행 주체=외주,형태=화면 있음,AI 기능=없음)
                          축 없는 값만 적는 구 문법도 받되, 여러 축에 걸치면 오류
잘못된 범위이거나 결과가 0건이면 패킷을 쓰지 않고 비정상 종료한다."""
import collections, csv, datetime, json, pathlib, re, sys

STAGES = ["요구사항", "설계", "개발", "테스트", "배포", "운영", "폐기"]
TIMINGS = ["설계", "개발", "테스트", "배포 전", "운영"]
AGILE_MODES = ["상시", "기능 단위", "릴리스 단위", "정기", "사건 단위"]

def fail(msg):
    print(f"오류: {msg}", file=sys.stderr); sys.exit(2)

def main(csv_path, out_dir, scope="all"):
    with open(csv_path, encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        fail("체크리스트가 비어 있습니다")
    areas = {r["영역"].split(".")[0] for r in rows}
    parents = {r["ID"].rsplit(".", 1)[0] for r in rows}
    ids = {r["ID"] for r in rows}
    case_candidates = set(); case_modules = []; case_fix = []; selected_cases = []
    if scope.startswith("case:"):
        table = json.load(open(pathlib.Path(__file__).with_name("case_modules.json"), encoding="utf-8"))
        axes = dict(table["축"]); axes["AI 기능"] = table.get("AI 기능", {})
        tokens = [v.strip() for v in scope[5:].split(",") if v.strip()]
        if not tokens:
            fail("case: 뒤에 축=값이 없습니다")
        for tok in tokens:
            if "=" in tok:
                axis, val = (x.strip() for x in tok.split("=", 1))
                if axis not in axes:
                    fail(f"알 수 없는 케이스 축: {axis} (가능: {', '.join(axes)})")
                if val not in axes[axis]:
                    fail(f"축 '{axis}'에 없는 값: {val} (가능: {', '.join(axes[axis])})")
                rule = axes[axis][val]
            else:
                hits = [(a, vals[tok]) for a, vals in axes.items() if tok in vals]
                if not hits:
                    fail(f"알 수 없는 케이스 값: {tok} (축=값 문법을 쓰세요)")
                if len(hits) > 1:
                    fail(f"케이스 값 '{tok}'이 여러 축({', '.join(a for a, _ in hits)})에 있어 축=값 문법이 필요합니다")
                axis, rule = hits[0]
                val = tok
            if any(pair[0] == axis for pair in selected_cases):
                fail(f"중복되거나 충돌하는 케이스 축: {axis}")
            selected_cases.append((axis, val))
            if rule.get("대체확인"):
                case_fix.append(rule["대체확인"])
            case_modules += rule.get("켜기", [])
            case_candidates.update(rule.get("끄기후보", []))
        conflict = sorted(set(case_modules) & case_candidates)
        case_candidates -= set(case_modules)
        if conflict:
            print(f"경고: 켜기 모듈이면서 해당없음 후보인 항목(해당없음 후보에서 제외): {', '.join(conflict)}")
        print("적용 모듈:", sorted(set(case_modules)))
        print("해당없음 후보:", sorted(case_candidates))
        for note in case_fix:
            print("대체 확인:", note)
    elif scope == "withdrawal":
        rows = [r for r in rows if r.get("철수 전 필수 확인", "").strip() == "필수" or r.get("차단선", "").strip()]
    elif scope == "P0":
        rows = [r for r in rows if r["우선순위"].strip().upper() == "P0"]
    elif scope in STAGES:
        upto = set(STAGES[:STAGES.index(scope) + 1])
        rows = [r for r in rows if r.get("생명주기 단계", "") in upto or any(
            part in upto for part in r.get("걸치는 단계", "").split("·"))]
    elif scope.startswith("시점:"):
        timing = scope.split(":", 1)[1].strip()
        if timing not in TIMINGS:
            fail(f"알 수 없는 시점: {timing} (가능: {', '.join(TIMINGS)})")
        upto = set(TIMINGS[:TIMINGS.index(timing) + 1])
        rows = [r for r in rows if r.get("최초 평가 가능 시점", "") in upto]
    elif scope.startswith("단계:"):
        stage = scope.split(":", 1)[1].strip()
        if stage not in STAGES:
            fail(f"알 수 없는 단계: {stage} (가능: {', '.join(STAGES)})")
        rows = [r for r in rows if r.get("생명주기 단계", "") == stage]
    elif scope.startswith("agile:"):
        mode = scope.split(":", 1)[1].strip()
        if mode not in AGILE_MODES:
            fail(f"알 수 없는 Agile 방식: {mode} (가능: {', '.join(AGILE_MODES)})")
        rows = [r for r in rows if r.get("Agile 적용 방식", "").startswith(mode)]
    elif scope != "all":
        tokens = [t.strip() for t in scope.split(",") if t.strip()]
        if not tokens:
            fail("빈 범위입니다")
        selected = []
        for tok in tokens:
            m = re.fullmatch(r"(SEC-\d+)~(SEC-\d+)", tok)
            if m:
                lo, hi = int(m.group(1)[4:]), int(m.group(2)[4:])
                if lo > hi:
                    fail(f"범위 시작이 끝보다 큽니다: {tok}")
                hit = [r for r in rows if lo <= int(r["ID"].split(".")[0][4:]) <= hi]
                if not hit:
                    fail(f"범위에 해당하는 항목 없음: {tok}")
                selected += hit
            elif tok in parents:
                selected += [r for r in rows if r["ID"] == tok or r["ID"].rsplit(".", 1)[0] == tok]
            elif tok in ids:
                selected += [r for r in rows if r["ID"] == tok]
            elif tok in areas:
                selected += [r for r in rows if r["영역"].split(".")[0] == tok]
            else:
                fail(f"알 수 없는 범위: {tok} (CSV 영역 코드, 부모 ID SEC-###, 하위 ID, SEC-###~SEC-### 중 하나)")
        seen = set(); rows = []
        for r in selected:
            if r["ID"] not in seen:
                seen.add(r["ID"]); rows.append(r)
    if not rows:
        fail(f"범위 '{scope}'에 해당하는 항목이 0건입니다. 패킷을 쓰지 않았습니다.")
    packets = collections.OrderedDict()
    for r in rows:
        parent = r["ID"].rsplit(".", 1)[0]
        packets.setdefault(parent, {"parent": parent, "영역": r["영역"], "items": []})
        packets[parent]["items"].append({
            "id": r["ID"], "요구사항": r["점검 요구사항"], "근거": r["근거 규정"],
            "확인방법": r["화면 없는 경우의 확인 방법"], "평가방법": r.get("평가 방법", ""),
            "증빙방법": r["증빙 방법"], "제출증적": r["제출 증적"],
            "미흡기준": r["미흡 판정 기준"], "우선순위": r["우선순위"],
            "평가가능성": r.get("평가 가능성", ""), "필요입력": r.get("평가에 필요한 입력", ""),
            "최초평가시점": r.get("최초 평가 가능 시점", ""), "재평가트리거": r.get("재평가 주기/트리거", ""),
            "생명주기단계": r.get("생명주기 단계", ""), "걸치는단계": r.get("걸치는 단계", ""),
            "Agile적용방식": r.get("Agile 적용 방식", ""), "철수전필수확인": r.get("철수 전 필수 확인", ""),
            "차단선": r.get("차단선", ""),
            "해당없음후보": (r["영역"] in case_candidates or parent in case_candidates or r["ID"] in case_candidates),
        })
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    existing = {p.name for p in out.glob("*.json") if p.is_file()}
    planned = {f"{parent}.json" for parent in packets}
    stale = existing - planned
    if stale:
        fail(f"출력 디렉터리에 이전 실행 패킷이 남아 있습니다: {', '.join(sorted(stale))}. "
             "실행별 디렉터리를 사용하거나 이전 패킷을 제거한 뒤 다시 실행하세요.")
    for parent, packet in packets.items():
        if scope.startswith('case:'):
            packet['case_selection'] = dict(selected_cases)
            packet['alternative_checks'] = case_fix
            packet['enabled_modules'] = sorted(set(case_modules))
        (out / f"{parent}.json").write_text(json.dumps(packet, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps({
        "scope": scope, "packets": sorted(planned), "items": len(rows),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"packets {len(packets)} items {len(rows)} -> {out}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr); sys.exit(2)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "all")
