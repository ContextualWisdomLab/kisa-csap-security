# ADR-001: Escaped Underscore Fix in CCE Checklist

## Status
Accepted

## Context
`appendix-cce-checklists.md` and `checklist-cce-504.md` are generated from the same source data (`item_summaries_final5.json`), but by different generators:
- `gen_md.py` applies an `esc()` normalization: `.replace('\\_', '_').replace('|', '\\|')`
- `gen_checklist.py` writes raw values without any escaping

This caused 14 discrepancies where the checklist had `\_` (escaped underscore) but the appendix had `_` (unescaped). The `verify_cross.py` script compares four fields (title, diagnosis criteria, corrective method, and count) between the two files and reported 14 problems before the fix.

## Decision
Instead of adding full `esc()` normalization to `gen_checklist.py` (which would also escape `|` → `\|` and introduce new discrepancies because `verify_cross.py` parses `\\|` differently in table cells vs. plain text), we applied a **manual targeted fix**: replace `\_` → `_` only in `checklist-cce-504.md`.

## Consequences
- Both files now have 0 occurrences of `\_`
- `verify_cross.py` reports 0 problems (39 sections, 504 items)
- `gen_checklist.py` remains unmodified (raw output), preventing future pipe-escaping inconsistencies
- The fix must be re-applied if `gen_checklist.py` is ever re-run from source (since it will re-introduce `\_` from the raw data)

## Root Cause Detail
The JSON source data contains `\_` in 18 field values (e.g., `sshd_config`, `grant_priv`, `xp_cmdshell`, `OS_ROLES`). `gen_md.py` normalizes these to `_` via `esc()`, but `gen_checklist.py` writes them raw. The `verify_cross.py` parser treats `\\|` as escaped pipes in table cells but stores raw `\\|` in plain-text checklist fields, causing mismatches if pipe escaping is added to the checklist.

## Verification
```bash
cd ~/.agents/skills/kisa-csap-security
python verify_cross.py
# Expected: appendix sections 39 items 504 / checklist sections 39 items 504 / problems: 0
```