# Public verification and reproduction

## Source and editions

Starting implementation commit: `ed1e5acced5d0774b0a5a6782c5fc3ba9e573cbe`. The PR moved normally to `945b268c30a64bcdc5805dfc7eccb7730698834b` and then `0391320c46115ec37fc793149705893be4c945f2` while implementation was in progress. The latter adds the supplied automation CSV. Its received SHA-256 was `7f487bfe27b3035771dac3c1b4a6d58a5e28cc801a32741c5bc2448ee2fde19a` (589818 bytes). This received identity is not the identity of the corrected edition.

The original 030eb0b edition contains 689 unique IDs. ed1e5ac preserves all 689 unchanged CSV rows and adds exactly SEC-230.1–236.3 (32 rows); no removals. Both source revisions have 27 domains, no blank IDs, no duplicates, and equal CSV/Markdown ID sets. SEC-237.1–12 now add 12 documentary criteria to both current editions; see the [source crosswalk](privacy-framework-crosswalk.md).

Current totals: full 733 / P0 439 / withdrawal-required 355 / redlines 27; automation 545 / P0 339 / withdrawal-required 280 / redlines 23. Automation is a subset excluding 188 IDs, not an independent full checklist. The original automation-only columns remain present. The three stale source rows SEC-230.5, SEC-231.4 and SEC-236.1 were synchronized to the later source wording; SEC-235.1 was separately corrected against the official decree. The workbook consumer headers `결과` and `증적번호·파일명` are explicit aliases of the CSV result and evidence-file headers; other common values are preserved.

## Official references and bounded policy decisions

- [AI Basic Act, current edition effective 2026-07-21](https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=282791&efYd=20260721): Article 31(1) applies to high-impact or generative-AI products/services, not all AI; Article 34(1)(4) requires human management/supervision by the relevant provider. SEC-231.1 and SEC-233.1 distinguish these current obligations from operator-expansion proposals.
- [Enforcement Decree, edition effective 2026-08-20](https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=288781&efYd=20260820): Article 23(4) allows specified notice exceptions; Article 27(2) requires five-year retention of the evidence of Article 34(1) measures, not only high-impact classification review. SEC-235.1 and evaluator guidance correct that scope.
- [Promulgated later edition effective 2027-04-21](https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=291229&efYd=20270421) is future law, not the current effective edition on the observation date. Public-hearing proposals are not treated as enacted duties. The inherited January-2027 transition schedule is a planning premise, not a legal exemption or a newly verified enforcement announcement; no grace-period approval is issued here.
- [RFC 7519 §4.1.4](https://www.rfc-editor.org/rfc/rfc7519#section-4.1.4) permits small clock-skew leeway. SEC-146.2 uses the approved skew-inclusive expiry boundary rather than simultaneously requiring strict expiry and leeway acceptance. SEC-026.2 and SEC-148.1 use the same approved logout-invalidation bound. These are documentary policy alignment changes, not live token tests.

## Actual offline observation (separate from regression tests)

At 2026-12-29 10:03 KST, `observe_repository.py --revision 0391320c46115ec37fc793149705893be4c945f2 --private-output <empty-private-directory>` ran against the fixed source. It evaluated submission completeness for all 343 required IDs of that revision: 343 `미확인`, no missing/duplicate result IDs, no unsupported positive verdicts, no approved exceptions, no submitted item-specific evidence objects. `withdrawal_gate.py` returned **FAIL, exit 1**. This is a real gate failure due to unverified submission completeness, not 343 observed runtime defects or an attack outcome. No live runtime observation was performed. Detailed per-ID records remain private; public requirements alone do not prove the deployed controls.

A second gate execution against the separately retained adviser result set also returned FAIL (342 `미확인`, 1 version-identity `양호`, unsupported pass 0). That adviser execution is independent prior work, not a new evaluator result by this worker. Neither run authorizes withdrawal. Exception references are not invented; the automated gate blocks exceptions/deferrals pending separate authorized review.

## Local software verification

`python3 -m unittest discover -s security-checklist/tests -v` exercises result fields, formula-safe strings, exact dates, old-date clearing, duplicate IDs, invalid types, atomic save, parent/child scope, case metadata, overlapping design/disposal scope, stale packets, change/expiry boundaries, unknown impacts, and fail-closed withdrawal behavior. Fixtures are labelled tests and do not represent approved business evidence. The final execution count is recorded in the accompanying handoff; earlier counts of 14, 19, 22 and 23 describe earlier file states only.

`build_workbook.py` creates the full workbook and the automation workbook/Markdown. Both are explicitly **generated**, not recovered original workbooks. `verify_catalog.py` reopens both workbooks and compares every source cell by ID (19058 full-edition cells, 15260 automation-edition cells), headers, IDs, 11 visible worksheets, comments and external links. The full Markdown common-field comparison excludes link markup only. Summary formulas are also evaluated by LibreOffice, not by openpyxl. The recalculated native summaries observed full 733/duplicate 0/required 355 and automation 545/duplicate 0/required 280, with all verdict totals 0 in the blank delivery templates. No fake assessments are embedded.

The 11 sheets are checklist, summary, fixed thresholds, lifecycle gates, Agile cadence, case guidance, evidence register, verdict rules, SOC 2 mapping, ITGC/SOC 1 mapping and change log. The sheets are public requirement/evidence templates. SOC mapping rows are source-derived references, not certification claims. No hidden sheets or comments are permitted. Readback is native-content verification; complete print-page visual acceptance is not claimed.

`reevaluate.py` reuses only evidenced positives with unchanged target/catalog/IDs/fingerprints/evidence and future expiry. Expiry at the exact boundary, changed evidence, new/missing IDs, unknown provenance or unverified results forces full re-evaluation because a reviewed dependency graph is absent. It does not execute the underlying controls or auto-renew approvals.

## CI constraints

Runs [52086594932](https://github.com/ContextualWisdomLab/kisa-csap-security/actions/runs/52086594932) and [51799827296](https://github.com/ContextualWisdomLab/kisa-csap-security/actions/runs/51799827296) have 0 jobs. Their workflow parsing failed at line 19, column 7: `Unexpected value 'code-security-policy'`. The invalid permission declaration was removed while keeping hosted `ubuntu-latest` and existing events. `actionlint` passes locally. No manual rerun, runner registration, permission expansion or repository setting change was performed. This error is not a billing diagnosis. Closed PR #5 records the owner decision to keep hosted CodeQL; its rejected self-hosted proposal was not revived.

## Reproduction commands

From repository root, install `openpyxl==3.1.5` into an isolated environment, then run:

1. `python3 -m unittest discover -s security-checklist/tests -v`
2. `python3 security-checklist/evaluator/build_workbook.py`
3. `python3 security-checklist/evaluator/build_workbook.py --csv security-checklist/checklist/security-checklist-automatable-533.csv --output security-checklist/checklist/security-checklist-automatable-533.generated.xlsx`
4. `python3 security-checklist/evaluator/verify_catalog.py`
5. `python3 security-checklist/evaluator/observe_repository.py --revision 0391320c46115ec37fc793149705893be4c945f2 --private-output <new-empty-private-directory>` — expected gate exit 1 with no supplied evidence.
6. `actionlint .github/workflows/codeql-analysis.yml`

Do not publish the private output directory. Use `apply_results.py INPUT.xlsx results.json OUTPUT.xlsx` with distinct files; it checks format, not evidence truth. Final business decisions and exceptions remain with the authorized business team, not the test operator.
