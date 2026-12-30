# PR #7 review-thread dispositions

Exact-head inventory: PR #7 GraphQL `reviewThreads(first:100)` at head `0af72902d5e8ea9a2cd39a3643166b918daa198c` returned 47 threads and 27 unresolved. No GitHub thread was closed or posted by this worker.

| Comment ID | State | Disposition and evidence |
|---:|---|---|
| 5055657056 | current | valid; SEC-026.2/148.1 wording retained |
| 5081304365 | current | valid; SEC-233.1 input updated |
| 5081304369 | current | valid; SEC-235.1 requires location and owner |
| 5081304376 | current | valid; SEC-146.2 expiry boundary updated |
| 5081304379 | current | valid; case-axis workbook guidance corrected |
| 5081304386 | current | valid; Git environment filtering implemented |
| 5081304391 | current | valid; TIMINGS/STAGES tests pass |
| 5081304393 | current | valid; reassessment identifier validation implemented |
| 5081304399 | current | valid; required/redline union implemented |
| 5081304404 | current | valid; evidence alias/conflict validation implemented |
| 5081304410 | current | valid; catalog report still requires final regeneration |
| 5081448306 | current | valid; missing owner/due fields preserve existing values |
| 5081448315 | current | valid; generated-Markdown newline handling remains unresolved |
| 5081448320 | current | valid; lifecycle counts use source records |
| 5081448330 | current | valid; timing/stage scope tests pass |
| 5081448339 | current | valid; invalid XLSX has handled failure |
| 5081448344 | current | valid; invalid requirement values fail closed |
| 5081448353 | current | valid; invalid verdicts fail closed |
| 5081448359 | current | valid; UTF-8 packet reading path covered |
| 5081448365 | current | valid; unique subtest labels implemented |
| 5093193414 | current | valid; missing result fields preserve workbook values |
| 5055569332 | outdated | already fixed; direct due-date regression exists |
| 5055657089 | outdated | already fixed; missing observations fail the gate |
| 5065506553 | outdated | already fixed; SEC-231.1 scope retained |
| 5065506563 | outdated | already fixed; SEC-235.1 correction retained |
| 5065506575 | outdated | already fixed; provider/operator distinction retained |

## 733 versus 763 source reconciliation

The 763-item definition was not found in the checked repository, branch history, PR file list, or `security-checklist/reports` receipts. The exact checks were: `git show 0af7290:security-checklist/checklist/headless-software-security-checklist.csv` (733 data rows), `git show 0af7290:security-checklist/checklist/security-checklist-automatable-533.csv` (545 data rows), `gh api repos/ContextualWisdomLab/kisa-csap-security/pulls/7/files --paginate` (no 763 source file), `git log --all -- security-checklist/checklist/headless-software-security-checklist.csv` (baseline 689→721→733), and repository-wide search for `763|733|545|721|533`. `reports/privacy-framework-crosswalk.md` and `reports/catalog-verification.json` document 721/533 plus SEC-237.1–12, yielding 733/545; no 763 producer, input, or receipt exists. Therefore 763 remains an unverified external claim and is not substituted for the measured 733/545.

## Verification state

Local tests: 31 passed. `verify_catalog.py`: passed; reopened both generated 11-tab workbooks and compared 19,058 full-edition and 15,260 automation-edition cells. Current generated workbook hashes are full `504ca102db6c99c11c2dd57e99614582744519dc2b679ab40f17e782ac8b3c62` and automation `a1300d5301ed6dcc5f881b2b829bac0b77b5e0d92c74e65aeffe38d9108566b2`. Commit/push remains pending because the current worktree still needs final `git diff --check` cleanup and exact-head CI verification. No merge was performed.
