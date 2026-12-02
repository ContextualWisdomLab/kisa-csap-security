import re, sys, difflib

APP = "appendix-cce-checklists.md"
CHK = "checklist-cce-504.md"

def split_cells(line):
    line = line.strip()
    assert line.startswith("|") and line.endswith("|"), line
    body = line[1:-1]
    cells, cur, i = [], "", 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body) and body[i+1] == "|":
            cur += "|"; i += 2; continue
        if c == "|":
            cells.append(cur.strip()); cur = ""
        else:
            cur += c
        i += 1
    cells.append(cur.strip())
    return cells

def parse_appendix(path):
    secs, cur = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        m = re.match(r"^## (\d+\.\d+) (.+?) — (\d+)항목$", line)
        if m:
            cur = m.group(1)
            secs[cur] = {"title": m.group(2), "n": int(m.group(3)), "rows": []}
            continue
        if cur and line.startswith("|"):
            cells = split_cells(line)
            if len(cells) == 4 and not cells[0].startswith("---") and cells[0] != "구분":
                secs[cur]["rows"].append(cells)
    return secs

def parse_chk(path):
    secs, cur = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        m = re.match(r"^## (\d+\.\d+) (.+?) — (\d+)항목$", line)
        if m:
            cur = m.group(1)
            secs[cur] = {"title": m.group(2), "n": int(m.group(3)), "items": []}
            continue
        if not cur:
            continue
        m = re.match(r"^- \[( |x)\] \*\*(\d+\.\d+-\d+) (.+?)\*\*$", line)
        if m:
            secs[cur]["items"].append({"id": m.group(2), "title": m.group(3),
                                       "good": None, "act": None})
            continue
        if secs[cur]["items"]:
            it = secs[cur]["items"][-1]
            s = line.strip()
            if s.startswith("- 양호: "):
                it["good"] = s[len("- 양호: "):]
            elif s.startswith("- 조치: "):
                it["act"] = s[len("- 조치: "):]
    return secs

a = parse_appendix(APP)
c = parse_chk(CHK)

print("appendix sections", len(a), "items", sum(len(v["rows"]) for v in a.values()))
print("checklist sections", len(c), "items", sum(len(v["items"]) for v in c.values()))

problems = []
for k in sorted(set(a) | set(c), key=lambda s: [int(x) for x in s.split(".")]):
    if k not in a:
        problems.append(f"[{k}] 부록에 구간 없음"); continue
    if k not in c:
        problems.append(f"[{k}] 체크리스트에 구간 없음"); continue
    rows, items = a[k]["rows"], c[k]["items"]
    if len(rows) != len(items):
        problems.append(f"[{k}] 개수 불일치 부록 {len(rows)} vs 체크 {len(items)} ({a[k]['title']})")
    if a[k]["title"] != c[k]["title"]:
        problems.append(f"[{k}] 제품명 불일치 '{a[k]['title']}' vs '{c[k]['title']}'")
    for idx, (r, it) in enumerate(zip(rows, items), 1):
        want_id = f"{k}-{idx:02d}"
        if it["id"] != want_id:
            problems.append(f"[{k}] ID 순서 이상: {it['id']} (기대 {want_id})")
        if r[1] != it["title"]:
            problems.append(f"[{k}] {it['id']} 항목명 불일치\n     부록: {r[1]}\n     체크: {it['title']}")
        if (r[2] or "") != (it["good"] or ""):
            problems.append(f"[{k}] {it['id']} 진단기준 불일치\n     부록: {r[2]}\n     체크: {it['good']}")
        if (r[3] or "") != (it["act"] or ""):
            problems.append(f"[{k}] {it['id']} 조치 불일치\n     부록: {r[3][:120]}\n     체크: {str(it['act'])[:120]}")

# summary table cross-check: per-section counts
for k, v in c.items():
    if v["n"] != len(v["items"]):
        problems.append(f"[{k}] 헤더 항목수 {v['n']} vs 실제 {len(v['items'])}")
for k, v in a.items():
    if v["n"] != len(v["rows"]):
        problems.append(f"[{k}] 부록 헤더 항목수 {v['n']} vs 실제 {len(v['rows'])}")

print("problems:", len(problems))
for p in problems[:80]:
    print(" -", p)
