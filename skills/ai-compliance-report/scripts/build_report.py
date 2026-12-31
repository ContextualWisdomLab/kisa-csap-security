"""Build a fresh AI compliance report from a strictly validated JSON object.

CLI: python build_report.py --input report.json --output report.docx
No reference DOCX is opened. Output parents must already exist.
"""
import argparse
from datetime import date, datetime, timezone
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import sys

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt
from docx.image.exceptions import UnrecognizedImageError

TEAM = 'AI Compliance Team'
FONT = '바탕'
_XML_BAD = re.compile('[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]')


def _object(value, required, optional, path):
    if not isinstance(value, dict):
        raise ValueError(f'{path} must be an object')
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f'{path}: missing {", ".join(sorted(missing))}')
    if unknown:
        raise ValueError(f'{path}: unknown field {", ".join(sorted(unknown))}')


def _text(value, path):
    if not isinstance(value, str) or not value.strip() or _XML_BAD.search(value):
        raise ValueError(f'{path} must be nonempty XML-safe text')


def _list(value, path, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f'{path} must be {"a nonempty" if nonempty else "a"} list')


def validate_report(data):
    """Validate every nested field before any output is created; return data."""
    _object(data, ('title', 'date', 'intro', 'sections'), (), 'report')
    for key in ('title', 'date', 'intro'):
        _text(data[key], key)
    if len(data['title']) > 255:
        raise ValueError('title must be at most 255 characters (DOCX metadata limit)')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', data['date'], flags=re.ASCII):
        raise ValueError('date must be ISO YYYY-MM-DD')
    try:
        date.fromisoformat(data['date'])
    except ValueError:
        raise ValueError('date must be a valid calendar date') from None
    _list(data['sections'], 'sections', nonempty=True)
    for i, section in enumerate(data['sections']):
        path = f'sections[{i}]'
        _object(section, ('heading',), ('paragraphs', 'tables'), path)
        _text(section['heading'], path + '.heading')
        paragraphs = section.get('paragraphs', [])
        _list(paragraphs, path + '.paragraphs')
        for j, text in enumerate(paragraphs):
            _text(text, f'{path}.paragraphs[{j}]')
        tables = section.get('tables', [])
        _list(tables, path + '.tables')
        for j, table in enumerate(tables):
            loc = f'{path}.tables[{j}]'
            _object(table, ('headers', 'rows', 'widths_mm'), ('caption',), loc)
            if 'caption' in table:
                _text(table['caption'], loc + '.caption')
            _list(table['headers'], loc + '.headers', nonempty=True)
            columns = len(table['headers'])
            for k, header in enumerate(table['headers']):
                _text(header, f'{loc}.headers[{k}]')
            _list(table['rows'], loc + '.rows')
            for k, row in enumerate(table['rows']):
                _list(row, f'{loc}.rows[{k}]')
                if len(row) != columns:
                    raise ValueError(f'{loc}.rows[{k}] must have {columns} cells')
                for n, cell in enumerate(row):
                    _text(cell, f'{loc}.rows[{k}][{n}]')
            widths = table['widths_mm']
            _list(widths, loc + '.widths_mm')
            if len(widths) != columns:
                raise ValueError(f'{loc}.widths_mm must have {columns} widths')
            if any(type(w) not in (int, float) or w <= 0 or w > 180 or not math.isfinite(w) for w in widths):
                raise ValueError(f'{loc}.widths_mm must contain positive finite numbers up to 180')
            if not math.isclose(sum(widths), 180, rel_tol=0, abs_tol=0.000001):
                raise ValueError(f'{loc}.widths_mm must sum to 180')
    return data


def _element(parent, tag, **attributes):
    node = OxmlElement('w:' + tag)
    for key, value in attributes.items():
        node.set(qn('w:' + key), str(value))
    # Preserve schema child order, not just namespace qualification.
    orders = {
        'tcPr': ('tcW', 'gridSpan', 'hMerge', 'vMerge', 'tcBorders', 'shd', 'noWrap',
                 'tcMar', 'textDirection', 'tcFitText', 'vAlign', 'hideMark'),
        'rPr': ('rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps',
                'strike', 'dstrike', 'outline', 'shadow', 'emboss', 'imprint',
                'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
                'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect',
                'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang',
                'eastAsianLayout', 'specVanish', 'oMath'),
    }
    order = orders.get(parent.tag.rsplit('}', 1)[-1])
    if order and tag in order:
        parent.insert_element_before(node, *('w:' + t for t in order[order.index(tag) + 1:]))
    else:
        parent.append(node)
    return node


def _font(run, size, bold=False, underline=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.underline = underline
    props = run._r.get_or_add_rPr()
    fonts = props.get_or_add_rFonts()
    for slot in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        fonts.set(qn('w:' + slot), FONT)
    _element(props, 'szCs', val=int(size * 2))
    _element(props, 'lang', val='en-US', eastAsia='ko-KR')
    return run


NUMBERED_ITEM = re.compile(r'^(\d+(?:\.\d+)*)\.\s')


def _paragraph(doc, text, size=12, bold=False, after=5, line=1.08):
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    match = NUMBERED_ITEM.match(text) if not bold else None
    if match:
        # Hanging indent: the number sits at the level margin and wrapped
        # lines align under the item text. Each nesting level adds 10 mm.
        depth = match.group(1).count('.') + 1
        fmt.left_indent = Mm(10 * depth)
        fmt.first_line_indent = Mm(-10)
        # Tab from the number to the text column so the first line text
        # aligns with wrapped lines instead of hugging the number.
        fmt.tab_stops.add_tab_stop(Mm(10 * depth))
        text = match.group(1) + '.\t' + text[match.end():]
    if not bold:
        # Allow breaks inside long dotted identifiers and URLs so justified
        # lines do not stretch word spacing into rivers.
        text = re.sub(r'\S{15,}',
                      lambda m: m.group(0).replace('.', '.\u200b').replace('/', '/\u200b').replace('-', '-\u200b').replace('_', '_\u200b'),
                      text)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line
    if not bold:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    # Body paragraphs may split across pages (widow control still applies);
    # keeping every paragraph whole strands large blank gaps at page bottoms.
    fmt.keep_together = bold
    fmt.widow_control = True
    _font(paragraph.add_run(text), size, bold)
    return paragraph


def _configure(doc, data):
    section = doc.sections[0]
    for key, mm in [('page_width', 210), ('page_height', 297), ('top_margin', 20),
                    ('bottom_margin', 20), ('left_margin', 15), ('right_margin', 15),
                    ('header_distance', 1), ('footer_distance', 6)]:
        setattr(section, key, Mm(mm))
    style = doc.styles['Normal']
    style.font.name = FONT
    style.font.size = Pt(12)
    for slot in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:' + slot), FONT)
    defaults = doc.styles.element.find(qn('w:docDefaults')).find(qn('w:rPrDefault')).find(qn('w:rPr'))
    fonts = defaults.find(qn('w:rFonts'))
    for key in list(fonts.attrib):
        del fonts.attrib[key]
    for slot in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        fonts.set(qn('w:' + slot), FONT)
    # python-docx's generic blank package includes a bibliography customXml part.
    # Drop its relationship rather than inheriting unrelated template payloads.
    for rid, relation in list(doc.part.rels.items()):
        if relation.reltype.endswith('/customXml'):
            doc.part.drop_rel(rid)
    props = doc.core_properties
    props.author = TEAM
    props.last_modified_by = TEAM
    props.title = data['title']
    props.subject = data['title']
    props.comments = ''
    props.keywords = ''
    props.category = ''
    props.identifier = ''
    props.language = 'ko-KR'
    props.revision = 1
    stamp = datetime.combine(date.fromisoformat(data['date']), datetime.min.time(), tzinfo=timezone.utc)
    props.created = props.modified = stamp
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.paragraph_format.space_after = Pt(0)
    header.paragraph_format.line_spacing = 1
    # Header footer placeholder: organisation tag omitted for logo-neutral output
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.space_after = Pt(0)
    footer.paragraph_format.line_spacing = 1
    _font(footer.add_run('- '), 10)
    _element(_font(footer.add_run(), 10)._r, 'fldChar', fldCharType='begin')
    instruction = _element(_font(footer.add_run(), 10)._r, 'instrText')
    instruction.set(qn('xml:space'), 'preserve')
    instruction.text = ' PAGE '
    _element(_font(footer.add_run(), 10)._r, 'fldChar', fldCharType='separate')
    _font(footer.add_run('1'), 10)
    _element(_font(footer.add_run(), 10)._r, 'fldChar', fldCharType='end')
    _font(footer.add_run(' -'), 10)
    _element(doc.settings.element, 'updateFields', val='true')


def _table(doc, data):
    if data.get('caption'):
        caption = _paragraph(doc, data['caption'], 12, bold=True, after=4, line=1)
        caption.paragraph_format.space_before = Pt(10)
        caption.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1 + len(data['rows']), cols=len(data['headers']))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    width = table._tbl.tblPr.find(qn('w:tblW'))
    width.set(qn('w:type'), 'dxa')
    width.set(qn('w:w'), str(Mm(180).twips))
    # Individual rounded column widths may differ from total by one twip.
    widths = [Mm(mm).twips for mm in data['widths_mm']]
    widths[-1] = Mm(180).twips - sum(widths[:-1])
    for column, twips in zip(table.columns, widths):
        column.width = Pt(twips / 20)
    for i, (row, values) in enumerate(zip(table.rows, [data['headers']] + data['rows'])):
        trpr = row._tr.get_or_add_trPr()
        # Command rows never split: blocks are chunked into one row per
        # blank-line-separated block, so the table flows chunk by chunk
        # instead of stranding one line. Other rows may split so a tall
        # row does not strand a large blank gap at a page bottom.
        if data['headers'] == ['명령어']:
            _element(trpr, 'cantSplit')
        if i == 0:
            _element(trpr, 'tblHeader')
        for j, (cell, text) in enumerate(zip(row.cells, values)):
            cell.width = Pt(widths[j] / 20)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr()
            margins = _element(tcpr, 'tcMar')
            for edge, val in [('top', 140), ('bottom', 140), ('left', 110), ('right', 110)]:
                _element(margins, edge, w=val, type='dxa')
            if i == 0:
                _element(tcpr, 'shd', val='clear', color='auto', fill='D9D9D9')
            borders = _element(tcpr, 'tcBorders')
            for edge in ('top', 'bottom', 'left', 'right'):
                outside = (edge == 'left' and j == 0) or (edge == 'right' and j == len(values) - 1)
                kind, size = 'single', 4
                if i == 0 and edge == 'top':
                    size = 8
                if (i == 0 and edge == 'bottom') or (i == 1 and edge == 'top'):
                    kind, size = 'double', 6
                if outside:
                    kind = 'nil'
                _element(borders, edge, val=kind, sz=size, color='000000')
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            fmt = paragraph.paragraph_format
            fmt.space_after = Pt(0)
            fmt.line_spacing = 254 / 240
            fmt.widow_control = True
            _font(paragraph.add_run(text), 11.5, bold=(i == 0))
    return table


def build_report(input_path, output_path):
    """Read JSON, validate fully, build in memory, then exclusively create output."""
    source = Path(input_path).expanduser()
    target = Path(output_path).expanduser()
    if source.resolve() == target.resolve() or (source.exists() and target.exists() and source.samefile(target)):
        raise ValueError('input and output resolve to the same file')
    if target.exists() or target.is_symlink():
        raise ValueError('output already exists; choose a new path')
    try:
        data = json.loads(source.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        raise ValueError('input must be valid UTF-8 JSON') from None
    validate_report(data)
    doc = Document()
    _configure(doc, data)
    title = _paragraph(doc, data['title'], 18, bold=True, after=10, line=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].underline = True
    title.paragraph_format.keep_with_next = True
    report_date = date.fromisoformat(data['date'])
    weekday = '월화수목금토일'[report_date.weekday()]
    label = f'{report_date.year:04d}. {report_date.month:02d}. {report_date.day:02d}.({weekday})'
    org = _paragraph(doc, label, 13, after=8, line=1)
    org.alignment = WD_ALIGN_PARAGRAPH.LEFT
    org.paragraph_format.tab_stops.add_tab_stop(Mm(180), WD_TAB_ALIGNMENT.RIGHT)
    _paragraph(doc, data['intro'], 13, after=8)
    for section in data['sections']:
        heading = _paragraph(doc, section['heading'], 13, bold=True, after=6)
        heading.paragraph_format.space_before = Pt(10)
        heading.paragraph_format.keep_with_next = True
        paragraphs = section.get('paragraphs', [])
        made = [_paragraph(doc, text) for text in paragraphs]
        # Keep short numbered lists on one page: chain keep_with_next so a
        # list does not strand its first item at a page bottom.
        i = 0
        while i < len(paragraphs):
            if NUMBERED_ITEM.match(paragraphs[i]):
                j = i
                while j < len(paragraphs) and NUMBERED_ITEM.match(paragraphs[j]):
                    j += 1
                # Keep only the lead-in and first item with what follows,
                # so one item never strands at a page bottom while the
                # rest of the list may still flow across pages.
                made[i].paragraph_format.keep_with_next = True
                i = j
            else:
                i += 1
        for table in section.get('tables', []):
            _table(doc, table)
    buffer = BytesIO()
    doc.save(buffer)
    # O_EXCL rejects even a path created after the initial checks.
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(buffer.getvalue())
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='UTF-8 report JSON')
    parser.add_argument('--output', required=True, type=Path, help='new DOCX path (never overwritten)')
    args = parser.parse_args(argv)
    try:
        result = build_report(args.input, args.output)
    except (OSError, ValueError, UnrecognizedImageError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    print(f'Created {result}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
