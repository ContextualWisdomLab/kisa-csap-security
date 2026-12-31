# Builder input format

Run the portable builder from the repository root. Create the output directory first:

```sh
python -c "from pathlib import Path; Path('output').mkdir(exist_ok=True)"
python skills/ai-compliance-report/scripts/build_report.py \
  --input examples/sample-report.json --output output/report.docx
```

For a standalone installed skill, use its actual `scripts/build_report.py` path and supply your own JSON input and an existing output directory.

`--output` must name a **new** file. The builder does not create parent directories and will not overwrite an existing file. It builds a new `Document()`; it does not open, copy, or reuse a source DOCX.

## JSON schema

The input is UTF-8 JSON and must be one object with exactly these fields:

| Field | Type | Rule |
|---|---|---|
| `title` | nonempty string | Report title; at most 255 characters (DOCX core-metadata limit). |
| `date` | string | Valid ISO calendar date: `YYYY-MM-DD`. |
| `intro` | nonempty string | Introductory paragraph. |
| `sections` | nonempty array | Ordered report sections. |

A section has exactly one required field and two optional fields:

| Field | Type | Rule |
|---|---|---|
| `heading` | nonempty string | Section heading, including any desired literal numbering such as `1. 개요`. |
| `paragraphs` | array of strings | Optional; defaults to `[]`. Each value is one body paragraph. |
| `tables` | array of table objects | Optional; defaults to `[]`. Tables appear after the section paragraphs. |

A table object has exactly these fields:

| Field | Type | Rule |
|---|---|---|
| `headers` | nonempty array of strings | Column labels. |
| `rows` | array of arrays of strings | Each row has exactly the number of header cells. An empty array is allowed. |
| `caption` | string | Optional; rendered bold above the table. Every table should carry one, `표 N. 제목` form. |
| `widths_mm` | array of positive finite numbers | Exactly one width per column; values must total exactly `180` mm (within 0.000001). |

All text must be nonempty after trimming and XML-safe. Unknown fields are rejected at every level.

JSON member names must be unique in authoring: the current Python parser uses the last value when a name is repeated, rather than rejecting duplicates. Column widths are rounded to DOCX twips; extremely small positive widths can quantize to zero. Supply practical, content-appropriate widths (not sub-twip values) and inspect the rendered table. These are known input-authoring limits, not additional implemented rejection checks.

## Complete sample

```json
{
  "title": "서식 시연 보고서",
  "date": "2026-11-03",
  "intro": "실제 사업 내용이 아닌 합성 서식 예시입니다.",
  "sections": [
    {
      "heading": "1. 문단 시연",
      "paragraphs": ["예시 본문입니다."]
    },
    {
      "heading": "2. 표 시연",
      "paragraphs": [],
      "tables": [
        {
          "headers": ["구분", "예시", "비고"],
          "rows": [["가", "합성 값", "서식만 확인"]],
          "widths_mm": [30, 65, 85]
        }
      ]
    }
  ]
}
```

The repository copy is `examples/sample-report.json`. Its content is synthetic and only demonstrates layout.

## Validation and safe rejection

Before it writes the output, the builder parses the entire JSON document and validates the full nested schema. It rejects, with a short `error: ...` message and exit status 2:

- malformed or non-UTF-8 JSON;
- missing, unknown, incorrectly typed, blank, or XML-unsafe fields;
- non-ISO or impossible dates;
- missing section headings, bad paragraph/table lists, non-string table cells, or row/header length mismatches;
- non-positive, non-finite, wrong-count, or non-180-mm table widths;
- an existing output path;
- input and output paths that resolve to the same file, including symlink aliases.

The output is built in memory and created using exclusive creation, so a newly appearing output path is also not overwritten.

## Fixed layout produced

The builder applies the skill's fixed layout: A4 pages, 20/15 mm margins, a relative bundled logo path, `조직 AI사업팀`, dynamic centered `- PAGE -` footer, `바탕` font slots, and the prescribed title/body/table treatments. The date renders as `YYYY. MM. DD.(요일)` from `date`. Organization is fixed; it is not an input field.

## Unsupported features

This intentionally small contract does **not** support rich-text runs, bullet/numbering semantics beyond literal text, nested tables, images other than the bundled header logo, hyperlinks, citations, page breaks, headers/footers supplied by JSON, per-paragraph formatting, merged cells, cell spans, alternate organizations, external templates, or arbitrary document metadata. Lists are written as literal numbered paragraphs: every list item carries its number (`1.`, `2.`, `3.`, restarting at 1 per list block; nested items use `1.1.`, `1.2.`). Never flatten a source list into unnumbered paragraphs. The builder typesets numbered items with a hanging indent: the number sits at the level margin, wrapped lines align under the item text, and each nesting level indents 10 mm. Body paragraphs have no first-line indent and are separated by paragraph spacing. Do not fake indentation with leading spaces. Use literal paragraph/heading text only; a future extension must add schema validation and tests before supporting more.

Commands, configuration files, and code blocks go in tables, not body paragraphs: one column headed `명령어`, one row per block, line breaks preserved, full 180 mm width.
