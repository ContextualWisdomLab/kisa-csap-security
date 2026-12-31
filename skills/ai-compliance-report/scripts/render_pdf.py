"""Render or verify report PDFs with bundled OFL Noto fonts.

Render (glyph preflight + fallback, then a real Office renderer):
  python render_pdf.py --input report.docx --output-dir new-directory [--renderer auto|libreoffice|word]

Verify a PDF exported elsewhere:
  python render_pdf.py --verify-pdf report.pdf --output-dir new-directory
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import font_support  # noqa: E402
import safe_output  # noqa: E402
import word_backend  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / 'assets' / 'fonts' / 'noto-serif-kr'
FONT = FONT_DIR / 'NotoSerifKR-wght.ttf'
TEMPLATE = ROOT / 'assets' / 'render' / 'fontconfig.conf.template'
FONT_SHA256 = '11f8d5de6f1b79195efba3828aaa2ec95c1178f5ae976fb23c8d53250a9938f3'
FONT_POLICIES = {
    'noto': tuple(font_support.get_pdf_font_tokens()),
    'batang-or-noto': tuple(font_support.get_pdf_font_tokens()) + ('Batang',),
}
NO_OFFICE = (
    'No supported Office renderer was found. The DOCX is still usable. Choose one: '
    '(1) install LibreOffice and rerun; (2) install/license Microsoft Word and rerun with '
    '--renderer word; or (3) export with another real Office, then run '
    '--verify-pdf report.pdf --output-dir new-directory. See references/fonts.md.'
)
NO_CHECKER = (
    'No PDF font checker was found. Install Poppler (pdffonts). '
    'AGPL PDF libraries are not used by this skill.'
)


def _sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def parse_pdffonts(output):
    """Return name and embedded flag using pdffonts fixed column positions."""
    lines = output.splitlines()
    if len(lines) < 2 or 'emb' not in lines[0]:
        raise ValueError('unexpected pdffonts output')
    emb_at = lines[0].index('emb')
    rows = []
    for line in lines[2:]:
        if line.strip():
            rows.append({'name': line.split()[0], 'emb': line[emb_at:emb_at + 3].strip()})
    return rows


def _fonts_with_pdffonts(pdf, executable):
    result = subprocess.run([executable, str(pdf)], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError('pdffonts failed: ' + result.stderr.strip())
    return parse_pdffonts(result.stdout)


def _font_checker():
    """Pick an available checker before any output directory is created."""
    pdffonts = shutil.which('pdffonts')
    if pdffonts:
        return 'pdffonts', lambda pdf: _fonts_with_pdffonts(pdf, pdffonts)
    raise ValueError(NO_CHECKER)


def _docx_font_request(docx_path):
    """Extract the DOCX font request from the document's default font style."""
    try:
        from docx import Document
        doc = Document(str(docx_path))
        return doc.styles['Normal'].font.name or '바탕'
    except Exception:
        return '바탕'


def check_fonts(rows, policy):
    allowed = FONT_POLICIES[policy]
    names = [row['name'] for row in rows]
    bad = [row['name'] for row in rows
           if row['emb'] != 'yes' or not any(token in row['name'] for token in allowed)]
    if not rows or bad:
        raise ValueError('PDF fonts violate policy ' + policy + ': ' + (', '.join(bad or names) or 'no fonts'))
    return names


def _office(required=True):
    for name in ('soffice', 'libreoffice'):
        found = shutil.which(name)
        if found:
            return found
    if required:
        raise ValueError(NO_OFFICE)
    return None


def _new_output(output_dir):
    target = Path(output_dir).expanduser()
    if target.exists():
        raise ValueError('output directory already exists; choose a new path')
    return target


def _publish(target, staged, pdf_name, receipt_name, receipt):
    """Create a new directory and publish complete files; never delete foreign entries."""
    target.mkdir(parents=True)  # FileExistsError if anything appeared meanwhile.
    owned = []
    try:
        if staged is not None:
            owned.append((target / pdf_name, safe_output.publish_new(target / pdf_name, source=staged)))
        data = (json.dumps(receipt, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        owned.append((target / receipt_name, safe_output.publish_new(target / receipt_name, data=data)))
    except BaseException:
        for path, stat in reversed(owned):
            safe_output.remove_if_owned(path, stat)
        try:
            target.rmdir()  # Succeeds only when no foreign entry remains.
        except OSError:
            pass
        raise


def _choose_renderer(requested):
    if requested == 'libreoffice':
        return 'libreoffice', _office()
    if requested == 'word':
        if not word_backend.available_word():
            raise ValueError('Microsoft Word is not available locally; no fallback was run. ' + NO_OFFICE)
        return 'word', None
    office = _office(required=False)
    if office:
        return 'libreoffice', office
    if word_backend.available_word():
        return 'word', None
    raise ValueError(NO_OFFICE)


def _libreoffice(office, prepared, target, work):
    config = work / 'fonts.conf'
    dirs = '\n'.join('  <dir>' + escape(str(d)) + '</dir>' for d in font_support.font_dirs())
    text = TEMPLATE.read_text(encoding='utf-8')
    text = text.replace('{{FONT_DIRS}}', dirs).replace('{{CACHE_DIR}}', escape(str(work / 'cache')))
    config.write_text(text, encoding='utf-8')
    env = dict(os.environ, FONTCONFIG_FILE=str(config), TMPDIR=str(work))
    command = [office, '-env:UserInstallation=' + (work / 'profile').as_uri(),
               '--headless', '--convert-to', 'pdf', '--outdir', str(work / 'lo-out'), str(prepared)]
    result = subprocess.run(command, capture_output=True, text=True, env=env, timeout=180)
    pdf = work / 'lo-out' / (prepared.stem + '.pdf')
    if result.returncode or not pdf.is_file():
        raise ValueError('LibreOffice rendering failed: ' + (result.stderr or result.stdout).strip())
    return pdf, {'office_exit': result.returncode}


def _word(prepared, work):
    pdf = work / 'word-out.pdf'
    with word_backend.temporary_word_fonts(font_support.font_paths()):
        meta = word_backend.export_word(prepared, pdf)
    return pdf, {'office_exit': meta['office_exit'], 'word_platform': meta['platform']}


def render(input_path, output_dir, renderer='auto'):
    source = Path(input_path).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != '.docx':
        raise ValueError('input must be an existing .docx file')
    target = _new_output(output_dir)
    if _sha256(FONT) != FONT_SHA256:
        raise ValueError('bundled Noto Serif KR font hash mismatch')
    font_support.validate_assets()
    chosen, office = _choose_renderer(renderer)
    checker_name, checker = _font_checker()
    before = _sha256(source)
    work = Path(tempfile.mkdtemp(prefix='ai-compliance-render-'))
    try:
        prepared = work / (source.stem + '.docx')
        prep = font_support.prepare_docx(source, prepared)
        if chosen == 'libreoffice':
            staged, meta = _libreoffice(office, prepared, target, work)
        else:
            staged, meta = _word(prepared, work)
        if _sha256(source) != before:
            raise ValueError('input DOCX changed during rendering')
        names = check_fonts(checker(staged), 'noto')
        pdf = target / (source.stem + '.pdf')
        receipt = {
            'mode': 'render', 'renderer': chosen, 'input_sha256': before,
            'prepared_docx_sha256': prep['prepared_sha256'], 'pdf': pdf.name, 'pdf_sha256': _sha256(staged),
            'font_file_sha256': FONT_SHA256, 'docx_font_request': _docx_font_request(source),
            'primary_family': prep['primary_family'], 'used_families': prep['used_families'],
            'fallbacks': prep['fallbacks'], 'complex_sequences': prep['complex_sequences'],
            'shaping_verified': prep['shaping_verified'], 'preflight_warnings': prep['warnings'],
            'font_policy': 'noto', 'font_checker': checker_name, 'embedded_pdf_fonts': names, **meta,
        }
        _publish(target, staged, pdf.name, 'render-receipt.json', receipt)
        return receipt
    finally:
        shutil.rmtree(work, ignore_errors=True)


def verify_pdf(pdf_path, output_dir, policy='noto'):
    """Check an externally exported PDF without changing it; write a receipt."""
    pdf = Path(pdf_path).expanduser().resolve()
    if not pdf.is_file() or pdf.suffix.lower() != '.pdf':
        raise ValueError('verify input must be an existing .pdf file')
    if policy not in FONT_POLICIES:
        raise ValueError('unknown font policy')
    target = _new_output(output_dir)
    checker_name, checker = _font_checker()
    before = _sha256(pdf)
    names = check_fonts(checker(pdf), policy)
    if _sha256(pdf) != before:
        raise ValueError('PDF changed during verification')
    receipt = {
        'mode': 'verify-existing-pdf', 'pdf': pdf.name, 'pdf_sha256': before,
        'font_policy': policy, 'font_checker': checker_name, 'embedded_pdf_fonts': names,
        'renderer': 'external; not executed by this command',
    }
    _publish(target, None, None, 'verify-receipt.json', receipt)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--input', type=Path, help='DOCX to preflight and render')
    source.add_argument('--verify-pdf', type=Path, help='existing PDF to verify')
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--renderer', choices=('auto', 'libreoffice', 'word'), default=None,
                        help='render only; auto prefers LibreOffice, then local Microsoft Word')
    parser.add_argument('--font-policy', choices=sorted(FONT_POLICIES), default=None,
                        help='verify-pdf only; batang-or-noto accepts an installed Batang')
    args = parser.parse_args(argv)
    if args.input and args.font_policy is not None:
        parser.error('--font-policy applies only to --verify-pdf')
    if args.verify_pdf and args.renderer is not None:
        parser.error('--renderer applies only to --input')
    try:
        if args.input:
            receipt = render(args.input, args.output_dir, args.renderer or 'auto')
        else:
            receipt = verify_pdf(args.verify_pdf, args.output_dir, args.font_policy or 'noto')
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(receipt, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
