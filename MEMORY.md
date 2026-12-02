# MEMORY: CCE Checklist Cross-Check State (as of 2026-12-02)

## Current Verification Results
```
appendix sections 39 items 504
checklist sections 39 items 504
problems: 0
```

## Key Facts
- **Files**: `appendix-cce-checklists.md`, `checklist-cce-504.md`
- **Sections**: 39 CCE products (2.1 ~ 2.39)
- **Items**: 504 total diagnostic check items
- **Escaped underscores (`\_`)**: 0 in both files (fix applied)
- **Cross-check script**: `/tmp/recon/verify_cross.py`

## What Was Fixed
Manual replacement of all `\_` with `_` in `checklist-cce-504.md` (18 occurrences across fields like `sshd_config`, `grant_priv`, `xp_cmdshell`, `OS_ROLES`, etc.).

## What Was NOT Done (and Why)
- Did **not** add full `esc()` normalization to `gen_checklist.py`
- Reason: Adding `\\|` pipe escaping introduces 6 new cross-check problems because `verify_cross.py`'s cell parser handles `\\|` differently in appendix table cells vs. plain-text checklist fields
- The targeted `\_` → `_` fix (without pipe escaping) is the correct approach

## Verification Pipeline
```bash
cd ~/.agents/skills/kisa-csap-security
python verify_cross.py
# Output: appendix sections 39 items 504 / checklist sections 39 items 504 / problems: 0

# Also verify no escaped underscores remain:
grep -c '\\_' checklist-cce-504.md  # Expected: 0
grep -c '\\_' appendix-cce-checklists.md  # Expected: 0
```

## Source Generators
- `gen_md.py` — applies `esc()`: `.replace('\\_','_').replace('|','\\|')` → appendix output is clean
- `gen_checklist.py` — writes raw JSON field values → originally had `\_`, fixed manually

## Cross-checked Fields
`verify_cross.py` validates per-section:
1. Section count match (rows vs items)
2. Title consistency
3. Item ID ordering (`k-idx` format)
4. Item name consistency (title field)
5. Diagnosis criteria consistency (양호 field)
6. Corrective method consistency (조치 field)
7. Header item count consistency

All 7 checks pass with 0 problems after the `\_` → `_` fix.

## Related Files
- `SKILL.md`: Coverage numbers verified (39 sections, 504 items)
- `figures.md`: OCR index (3,831 images, 983 unique text blocks) — separate from checklist consistency
- `chapters/ch*.md`: Individual CCE product chapters — their content maps to the 39 sections
- `/tmp/recon/`: Source generators and data files (checklists.json, item_summaries_final5.json, etc.)