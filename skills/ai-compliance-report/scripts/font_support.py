"""Glyph preflight and pinned-font fallback for AI compliance report DOCX files.

Creates a NEW derivative DOCX; the source file is only read.

  python font_support.py --input report.docx --output new-prepared.docx
  python font_support.py --inventory

Public API
----------
prepare_docx(source: Path, dest: Path) -> dict
    Validate the bundled fonts, check real cmap coverage for every visible
    grapheme in text-bearing parts (body incl. tables/text boxes, headers,
    footers, footnotes, endnotes, comments), then write ``dest`` as a fresh
    ZIP. Only those XML parts change, and only by splitting ``w:r`` elements
    at font boundaries and setting all four ``w:rFonts`` slots (ascii, hAnsi,
    eastAsia, cs) to one bundled family per run. Run properties, text,
    whitespace, tabs/breaks, field characters/instructions, drawings,
    styles.xml and every other ZIP member are preserved. Raises ValueError
    with ``U+XXXX`` plus part/XPath before ``dest`` is created when any
    visible character has no bundled glyph. ``dest`` must not exist.
get_allowed_families() -> tuple[str, ...]
    Font family names in priority order (primary first).
get_pdf_font_tokens() -> tuple[str, ...]
    The same families without spaces, for embedded PDF font-name gates.
font_dirs() -> tuple[Path, ...]
    Directories to list in a task-private fontconfig file (primary first).
font_paths() -> tuple[Path, ...]
    The five validated TTF files (same order), e.g. for temporary Word fonts.
validate_assets() -> list[dict]
    Verify every bundled font directory against its ``source.json`` (exact
    sizes/SHA-256, no extra files, OFL, family name) and return the inventory.

Requirements: fonttools==4.60.1 (MIT) for cmap reading, regex==2025.11.3
(Apache-2.0 AND CNRI-Python) for extended grapheme clusters, lxml (BSD,
via python-docx). Missing packages fail loudly; nothing degrades silently.

Limits: cmap coverage does not prove complex emoji sequence shaping (ZWJ,
modifiers, flags, keycaps). The receipt lists such sequences and sets
``shaping_verified`` false; verify them in a real render plus PDF text and
visual review. Noto Emoji is the intentional monochrome OFL emoji font.
"""
import argparse
import copy
import functools
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FONT_ROOT = ROOT / 'assets' / 'fonts'
GOOGLE_FONTS_COMMIT = '2fe1e8c6b137fb13041a7cfca6fdcd8a910ea4dc'
# (directory, font file) in priority order. The primary must stay first.
FONT_SPECS = (
    ('noto-serif-kr', 'NotoSerifKR-wght.ttf'),
    ('notosansmath', 'NotoSansMath-Regular.ttf'),
    ('notosanssymbols', 'NotoSansSymbols[wght].ttf'),
    ('notosanssymbols2', 'NotoSansSymbols2-Regular.ttf'),
    ('notoemoji', 'NotoEmoji[wght].ttf'),
)
EMOJI_DIR = 'notoemoji'
MAX_TOTAL_BYTES = 50 * 1024 * 1024
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
W = '{%s}' % W_NS
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
SLOTS = ('ascii', 'hAnsi', 'eastAsia', 'cs')
THEME_ATTRS = ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme')
TEXT_TAGS = (W + 't', W + 'delText')
TEXT_PART_TYPES = (
    'document.main+xml', 'template.main+xml', 'document.macroEnabled.main+xml',
    'template.macroEnabledTemplate.main+xml', 'header+xml', 'footer+xml',
    'footnotes+xml', 'endnotes+xml', 'comments+xml',
)
SHAPING_NOTE = ('cmap coverage does not prove ZWJ/modifier/flag/keycap shaping; '
                'pair a real Office render with PDF text and visual review')


def _require(name):
    try:
        if name == 'fontTools':
            from fontTools.ttLib import TTFont
            return TTFont
        if name == 'regex':
            import regex
            return regex
        from lxml import etree
        return etree
    except ImportError as exc:
        pins = {'fontTools': 'fonttools==4.60.1', 'regex': 'regex==2025.11.3', 'lxml': 'python-docx==1.2.0'}
        raise RuntimeError('missing dependency %s; install %s' % (name, pins[name])) from exc


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _u(cp):
    return 'U+%04X' % cp


def font_dirs():
    return tuple(FONT_ROOT / directory for directory, _ in FONT_SPECS)


def font_paths():
    """Return the five TTF Paths for temporary Word-font installation."""
    validate_assets()
    return tuple(FONT_ROOT / directory / filename for directory, filename in FONT_SPECS)


def _validate_dir(directory, filename):
    folder = FONT_ROOT / directory
    manifest_path = folder / 'source.json'
    if not manifest_path.is_file():
        raise ValueError('font manifest missing: ' + str(manifest_path))
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    listed = manifest.get('files', {})
    actual = {p.name for p in folder.iterdir() if p.name != 'source.json'}
    if actual != set(listed):
        raise ValueError('font directory %s files differ from source.json: %s' % (directory, sorted(actual ^ set(listed))))
    if filename not in listed or 'OFL.txt' not in listed or 'METADATA.pb' not in listed:
        raise ValueError('font directory %s lacks font, OFL.txt or METADATA.pb' % directory)
    for name, record in listed.items():
        path = folder / name
        if not path.is_file() or path.is_symlink():
            raise ValueError('font asset is not a regular file: ' + str(path))
        if 'bytes' in record and path.stat().st_size != record['bytes']:
            raise ValueError('font asset size mismatch: ' + str(path))
        if _sha256(path) != record['sha256']:
            raise ValueError('font asset hash mismatch: ' + str(path))
    if manifest.get('license') != 'OFL-1.1' or 'SIL Open Font License' not in (folder / 'OFL.txt').read_text(encoding='utf-8'):
        raise ValueError('font directory %s is not OFL-1.1' % directory)
    if manifest.get('google_fonts_commit') != GOOGLE_FONTS_COMMIT:
        raise ValueError('font directory %s is not pinned to google/fonts %s' % (directory, GOOGLE_FONTS_COMMIT))
    return folder, manifest


@functools.lru_cache(maxsize=4)
def _load(font_root, signature):
    """Inventory plus cmap per font; cache keyed by root and file hashes."""
    TTFont = _require('fontTools')
    inventory, cmaps = [], []
    for directory, filename in FONT_SPECS:
        folder, manifest = _validate_dir(directory, filename)
        path = folder / filename
        font = TTFont(str(path), lazy=True)
        try:
            cmap = frozenset(font.getBestCmap() or ())
            names = {n.toUnicode() for n in font['name'].names if n.nameID in (1, 16)}
        finally:
            font.close()
        family = manifest['family']
        if family not in names:
            raise ValueError('font %s name table lacks family %r' % (path, family))
        record = manifest['files'][filename]
        inventory.append({
            'family': family, 'role': 'primary' if not inventory else 'fallback', 'directory': directory,
            'path': str(path), 'file': filename, 'bytes': path.stat().st_size, 'sha256': record['sha256'],
            'license': manifest['license'], 'license_sha256': manifest['files']['OFL.txt']['sha256'],
            'metadata_sha256': manifest['files']['METADATA.pb']['sha256'],
            'google_fonts_commit': manifest['google_fonts_commit'], 'google_fonts_path': manifest.get('google_fonts_path'),
            'cmap_codepoints': len(cmap),
        })
        cmaps.append(cmap)
    total = sum(p.stat().st_size for d in font_dirs() for p in d.iterdir() if p.is_file())
    if total >= MAX_TOTAL_BYTES:
        raise ValueError('bundled fonts exceed 50 MiB: %d bytes' % total)
    return tuple(inventory), tuple(cmaps)


def _assets():
    signature = tuple((FONT_ROOT / d / f).stat().st_mtime_ns for d, f in FONT_SPECS
                      if (FONT_ROOT / d / f).exists())
    # Hashes are always rechecked: the cache key alone is not trusted.
    for directory, filename in FONT_SPECS:
        _validate_dir(directory, filename)
    inventory, cmaps = _load(str(FONT_ROOT), signature)
    return [dict(item) for item in inventory], cmaps


def validate_assets():
    return _assets()[0]


def get_allowed_families():
    return tuple(item['family'] for item in validate_assets())


def get_pdf_font_tokens():
    return tuple(name.replace(' ', '') for name in get_allowed_families())


class _Classifier:
    def __init__(self):
        self.regex = _require('regex')
        self.inventory, self.cmaps = _assets()
        self.families = [item['family'] for item in self.inventory]
        self.emoji = [item['directory'] for item in self.inventory].index(EMOJI_DIR)
        rx = self.regex
        self.ignorable = rx.compile(r'\p{Default_Ignorable_Code_Point}')
        self.emojiish = rx.compile(r'[\p{Emoji_Presentation}\p{Emoji_Modifier}\p{Regional_Indicator}'
                                   r'\uFE0F\u20E3\U000E0020-\U000E007F]|\p{Extended_Pictographic}\u200D')
        self.complex = rx.compile(r'[\u200D\uFE0E\uFE0F\u20E3\p{Emoji_Modifier}\p{Regional_Indicator}\U000E0020-\U000E007F]')

    def clusters(self, text):
        return self.regex.findall(r'\X', text)

    def choose(self, cluster):
        """Return font index, or None for an ignorable-only cluster; raise on gap."""
        visible = [ord(ch) for ch in cluster if not self.ignorable.match(ch)]
        if not visible:
            return None
        order = list(range(len(self.cmaps)))
        if self.emojiish.search(cluster):
            order.remove(self.emoji)
            order.insert(0, self.emoji)
        for index in order:
            if all(cp in self.cmaps[index] for cp in visible):
                return index
        missing = [cp for cp in visible if not any(cp in cmap for cmap in self.cmaps)]
        raise LookupError(missing or visible)


def _location(root, element):
    return root.getroottree().getpath(element)


def _text_parts(archive):
    etree = _require('lxml')
    types = etree.fromstring(archive.read('[Content_Types].xml'))
    ct = '{http://schemas.openxmlformats.org/package/2006/content-types}'
    overrides = {e.get('PartName').lstrip('/'): e.get('ContentType', '') for e in types.iter(ct + 'Override')}
    return [name for name in archive.namelist()
            if any(overrides.get(name, '').endswith('wordprocessingml.' + kind) for kind in TEXT_PART_TYPES)]


def _fail(cps, part, where, detail=''):
    raise ValueError('unsupported visible character %s in %s at %s%s; no bundled font has a glyph, '
                     'refusing to render tofu' % (', '.join(_u(cp) for cp in cps), part, where, detail))


def _assign_text(classifier, root, part, sequences):
    """Shape-safe font boundaries across adjacent text nodes and styled runs."""
    assignments, pending = {}, []
    paragraph = None
    def flush():
        if not pending:
            return
        text = ''.join(node.text or '' for node in pending)
        cursor, spans = 0, []
        for node in pending:
            length = len(node.text or '')
            spans.append((cursor, cursor + length, node))
            assignments[node] = []
            cursor += length
        offset, previous = 0, None
        choices = []
        for cluster in classifier.clusters(text):
            try:
                index = classifier.choose(cluster)
            except LookupError as gap:
                owner = next(node for start, end, node in spans if start <= offset < end)
                _fail(gap.args[0], part, _location(root, owner.getparent()), ' (text %r)' % cluster)
            choices.append([offset, offset + len(cluster), index, cluster])
            offset += len(cluster)
        next_font = next((item[2] for item in choices if item[2] is not None), 0)
        for start, end, index, cluster in choices:
            index = index if index is not None else previous if previous is not None else next_font
            previous = index
            if len(cluster) > 1 and classifier.complex.search(cluster):
                sequences.append({'sequence': ' '.join(_u(ord(c)) for c in cluster), 'text': cluster,
                                  'family': classifier.families[index], 'part': part})
            for left, right, node in spans:
                lo, hi = max(start, left), min(end, right)
                if lo < hi:
                    chunk = text[lo:hi]
                    assigned = assignments[node]
                    if assigned and assigned[-1][0] == index:
                        assigned[-1][1] += chunk
                    else:
                        assigned.append([index, chunk])
        pending.clear()
    for run in root.iter(W + 'r'):
        ancestors = list(run.iterancestors(W + 'p'))
        owner = ancestors[0] if ancestors else None
        if owner is not paragraph:
            flush()
            paragraph = owner
        for child in run:
            if child.tag in TEXT_TAGS:
                pending.append(child)
            elif child.tag != W + 'rPr':
                flush()  # tabs, breaks, fields and drawing boundaries are not text
    flush()
    return assignments


def _segments(classifier, run_children, assignments):
    items, current, pending = [], None, []
    for child in run_children:
        if child.tag in TEXT_TAGS:
            slices = assignments.get(child, [])
            if not slices:  # retain an empty text element
                slices = [[current if current is not None else 0, child.text or '']]
            for index, text in slices:
                for p_child in pending:
                    items.append([index, p_child, None])
                pending = []
                items.append([index, child, text])
                current = index
        elif current is None:
            pending.append(child)
        else:
            items.append([current, child, None])
    for child in pending:
        items.append([current if current is not None else 0, child, None])
    return items


def _set_fonts(rpr, family):
    fonts = rpr.find(W + 'rFonts')
    if fonts is None:
        fonts = rpr.makeelement(W + 'rFonts', nsmap=None)
        style = rpr.find(W + 'rStyle')
        rpr.insert(1 if style is not None else 0, fonts)
    for attr in THEME_ATTRS:
        fonts.attrib.pop(W + attr, None)
    for slot in SLOTS:
        fonts.set(W + slot, family)


def _rewrite_run(classifier, run, assignments, used, fallback):
    rpr = run.find(W + 'rPr')
    children = [c for c in run if c is not rpr]
    items = _segments(classifier, children, assignments)
    for index, child, text in items:
        if text is None:
            continue
        family = classifier.families[index]
        used.add(family)
        if index:
            for ch in text:
                if not classifier.ignorable.match(ch):
                    fallback.setdefault(family, {}).setdefault(_u(ord(ch)), ch)
    groups = []
    previous_field = False
    for index, child, text in items:
        field = child.tag in (W + 'fldChar', W + 'instrText', W + 'delInstrText')
        # LO imports a multi-child field run using the theme font for its
        # generated result. One field token per explicitly-fonted run avoids
        # that real-render regression without changing the field content.
        if not groups or groups[-1][0] != index or field or previous_field:
            groups.append([index, []])
        groups[-1][1].append((child, text))
        previous_field = field
    if not groups:  # rPr-only run: still make all four slots explicit
        groups = [[0, []]]
        used.add(classifier.families[0])
    parent, position = run.getparent(), run.getparent().index(run)
    new_runs = []
    for index, members in groups:
        new = run.makeelement(run.tag, dict(run.attrib), nsmap=None)
        props = copy.deepcopy(rpr) if rpr is not None else new.makeelement(W + 'rPr', nsmap=None)
        _set_fonts(props, classifier.families[index])
        new.append(props)
        for child, text in members:
            if text is None:
                new.append(copy.deepcopy(child))
                continue
            piece = new.makeelement(child.tag, dict(child.attrib), nsmap=None)
            piece.text = text
            if text != text.strip() or '  ' in text:
                piece.set(XML_SPACE, 'preserve')
            new.append(piece)
        new_runs.append(new)
    parent.remove(run)
    for offset, new in enumerate(new_runs):
        parent.insert(position + offset, new)
    return len(new_runs) - 1


def _signature(data):
    """Native content stream ignoring only run wrappers/rPr; used as a self-check."""
    etree = _require('lxml')
    root = etree.fromstring(data)
    for run in list(root.iter(W + 'r')):
        parent, index = run.getparent(), run.getparent().index(run)
        for child in list(run):
            if child.tag != W + 'rPr':
                child.attrib.pop(XML_SPACE, None) if child.tag in TEXT_TAGS else None
                parent.insert(index, child)
                index += 1
        parent.remove(run)
    for parent in root.iter():
        for child in list(parent):
            prev = child.getprevious()
            if prev is not None and child.tag in TEXT_TAGS and prev.tag == child.tag and prev.attrib == child.attrib:
                prev.text = (prev.text or '') + (child.text or '')
                parent.remove(child)
    return etree.tostring(root, method='c14n')


def _check_extra(classifier, archive, part, root):
    """Fail closed on glyph sources this module cannot redirect."""
    for sym in root.iter(W + 'sym'):
        _fail([int(sym.get(W + 'char', '0'), 16)], part, _location(root, sym),
              ' (w:sym requests font %r)' % sym.get(W + 'font'))
    warnings = []
    for mt in root.iter('{%s}t' % M_NS):
        for cluster in classifier.clusters(mt.text or ''):
            try:
                classifier.choose(cluster)
            except LookupError as gap:
                _fail(gap.args[0], part, _location(root, mt))
        warnings.append('OMML math present at %s %s; Office may render it with its own math font' % (part, _location(root, mt)))
    return warnings[:1]


def _check_numbering(classifier, archive, parts):
    """Do not reject unused template bullets (python-docx ships Wingdings PUA)."""
    etree = _require('lxml')
    if 'word/numbering.xml' not in archive.namelist():
        return
    styles = {}
    if 'word/styles.xml' in archive.namelist():
        style_root = etree.fromstring(archive.read('word/styles.xml'))
        styles = {s.get(W + 'styleId'): s for s in style_root.iter(W + 'style')}
    active = set()
    def number_id(node):
        value = node.find('.//' + W + 'numPr/' + W + 'numId')
        return value.get(W + 'val') if value is not None else None
    for part in parts:
        doc = etree.fromstring(archive.read(part))
        for paragraph in doc.iter(W + 'p'):
            props = paragraph.find(W + 'pPr')
            if props is None:
                continue
            num = number_id(props)
            style = props.find(W + 'pStyle')
            sid = style.get(W + 'val') if style is not None else None
            seen = set()
            while num is None and sid in styles and sid not in seen:
                seen.add(sid)
                num = number_id(styles[sid])
                base = styles[sid].find(W + 'basedOn')
                sid = base.get(W + 'val') if base is not None else None
            if num and num != '0':
                active.add(num)
    root = etree.fromstring(archive.read('word/numbering.xml'))
    abstract = set()
    for num in root.iter(W + 'num'):
        if num.get(W + 'numId') in active:
            reference = num.find(W + 'abstractNumId')
            if reference is not None:
                abstract.add(reference.get(W + 'val'))
    for definition in root.iter(W + 'abstractNum'):
        if definition.get(W + 'abstractNumId') not in abstract:
            continue
        for level in definition.iter(W + 'lvlText'):
            label = re.sub(r'%\d', '', level.get(W + 'val', ''))
            for cluster in classifier.clusters(label):
                try:
                    classifier.choose(cluster)
                except LookupError as gap:
                    _fail(gap.args[0], 'word/numbering.xml', _location(root, level), ' (active list label)')


def _open_source(source):
    source = Path(source)
    if not source.is_file() or source.suffix.lower() != '.docx':
        raise ValueError('source must be an existing .docx file')
    return source.read_bytes()


def prepare_docx(source, dest):
    etree = _require('lxml')
    source, dest = Path(source), Path(dest)
    if os.path.lexists(dest):
        raise ValueError('destination already exists; choose a fresh path')
    if dest.resolve() == source.resolve():
        raise ValueError('destination must differ from source')
    original = _open_source(source)
    input_sha = hashlib.sha256(original).hexdigest()
    classifier = _Classifier()
    used, fallback, sequences, warnings, modified, splits = set(), {}, [], [], {}, 0
    with ZipFile(io.BytesIO(original)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('source ZIP has duplicate member names')
        parts = _text_parts(archive)
        if not parts:
            raise ValueError('no WordprocessingML text parts found')
        _check_numbering(classifier, archive, parts)
        for part in parts:
            data = archive.read(part)
            tree = etree.ElementTree(etree.fromstring(data))
            root = tree.getroot()
            warnings += _check_extra(classifier, archive, part, root)
            runs = list(root.iter(W + 'r'))
            if not runs:
                continue
            assignments = _assign_text(classifier, root, part, sequences)
            # Inner text-box runs must be repaired before their containing
            # drawing run is cloned, otherwise their edits become detached.
            for run in reversed(runs):
                splits += _rewrite_run(classifier, run, assignments, used, fallback)
            out = etree.tostring(tree, xml_declaration=True, encoding='UTF-8',
                                 standalone=tree.docinfo.standalone)
            if _signature(out) != _signature(data):
                raise RuntimeError('content self-check failed for ' + part)
            if out != data:
                modified[part] = out
        buffer = io.BytesIO()
        with ZipFile(buffer, 'w') as zout:
            for info in archive.infolist():
                clone = ZipInfo(info.filename, info.date_time)
                clone.compress_type, clone.external_attr = info.compress_type, info.external_attr
                clone.create_system, clone.comment = info.create_system, info.comment
                zout.writestr(clone, modified.get(info.filename, archive.read(info.filename)))
            zout.comment = archive.comment
    prepared = buffer.getvalue()
    if hashlib.sha256(source.read_bytes()).hexdigest() != input_sha:
        raise RuntimeError('source changed during preparation')
    # Atomic write: write to temp file, then rename to dest
    temp_fd, temp_path = tempfile.mkstemp(dir=dest.parent, prefix='.tmp-', suffix='.docx')
    try:
        with os.fdopen(temp_fd, 'wb') as handle:
            handle.write(prepared)
        if dest.exists():
            os.unlink(dest)
        os.rename(temp_path, dest)
    except Exception:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        raise
    families = [item['family'] for item in classifier.inventory]
    return {
        'mode': 'glyph-preflight-fallback',
        'input': str(source), 'input_sha256': input_sha,
        'input_sha256_after': _sha256(source),
        'prepared': str(dest), 'prepared_sha256': hashlib.sha256(prepared).hexdigest(),
        'primary_family': families[0], 'allowed_families': families,
        'used_families': [f for f in families if f in used],
        'unused_families': [f for f in families if f not in used],
        'fallbacks': [{'family': f, 'codepoints': sorted(chars), 'characters': [chars[c] for c in sorted(chars)]}
                      for f, chars in fallback.items()],
        'complex_sequences': sequences, 'shaping_verified': False, 'shaping_note': SHAPING_NOTE,
        'scanned_parts': parts, 'modified_parts': sorted(modified), 'run_splits': splits,
        'font_slots': list(SLOTS), 'font_inventory': classifier.inventory, 'warnings': warnings,
        'dependencies': _versions(),
    }


def _versions():
    import fontTools
    import regex
    return {'fonttools': fontTools.version, 'regex': regex.__version__}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--inventory', action='store_true', help='validate assets and print inventory')
    args = parser.parse_args(argv)
    if args.inventory == bool(args.input or args.output) or (not args.inventory and not (args.input and args.output)):
        parser.error('use --inventory, or both --input and --output')
    try:
        result = validate_assets() if args.inventory else prepare_docx(args.input, args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        print('error: %s' % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
