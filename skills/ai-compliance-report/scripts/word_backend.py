"""Local Microsoft Word PDF export; no renderer fallback or remote execution.

The caller prepares a DOCX's font slots, supplies font files with
``temporary_word_fonts``, and verifies PDF fonts independently with Poppler.
Only standard-library modules and the installed commercial Word are used.
An installation probe is not a promise that Office is licensed or automation
is authorized. Those errors are surfaced by export_word, never hidden.
"""
from contextlib import contextmanager
import base64
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import uuid
import warnings

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe_output  # noqa: E402
ROOT = Path(__file__).resolve().parents[1]
MAC_SCRIPT = ROOT / 'assets' / 'render' / 'word-export-macos.applescript'
WORD_TIMEOUT = 180

WINDOWS_PROBE = """$ErrorActionPreference = 'Stop'
if ([type]::GetTypeFromProgID('Word.Application')) { 'available'; exit 0 }
exit 1
"""
WINDOWS_EXPORT = r"""$ErrorActionPreference = 'Stop'
$word = $null
$doc = $null
try {
    # A new automation instance only; never attach to the user's instance.
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $doc = $word.Documents.Open(__SOURCE__, $false, $true, $false)
    $doc.ExportAsFixedFormat(__PDF__, 17)
    'exported'
} finally {
    try {
        if ($null -ne $doc) {
            try { $doc.Close(0) } finally {
                [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc)
            }
        }
    } finally {
        if ($null -ne $word) {
            try { $word.Quit(0) } finally {
                [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
            }
        }
    }
}
"""


def _sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _powershell():
    return shutil.which('powershell.exe') or shutil.which('pwsh.exe')


def _powershell_command(script):
    # Paths never become command-line switches or executable shell fragments.
    encoded = base64.b64encode(script.encode('utf-16le')).decode('ascii')
    return [_powershell(), '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]


def available_word():
    """Detect a local installation without opening/closing any user document."""
    system = platform.system()
    if system == 'Darwin':
        return any(p.is_dir() for p in (
            Path('/Applications/Microsoft Word.app'), Path.home() / 'Applications/Microsoft Word.app'))
    if system == 'Windows' and _powershell():
        try:
            result = subprocess.run(_powershell_command(WINDOWS_PROBE), capture_output=True, text=True, timeout=15)
            return result.returncode == 0 and 'available' in result.stdout
        except (OSError, subprocess.TimeoutExpired):
            return False
    return False


def _export_macos(source, pdf):
    result = subprocess.run(['/usr/bin/osascript', str(MAC_SCRIPT), str(source), str(pdf)],
                            capture_output=True, text=True, timeout=WORD_TIMEOUT + 30)
    if result.returncode:
        raise RuntimeError('Microsoft Word macOS automation failed: ' + (result.stderr or result.stdout).strip())
    return result.stdout.strip()


def _export_windows(source, pdf):
    def literal(path):
        return "'" + str(path).replace("'", "''") + "'"
    script = WINDOWS_EXPORT.replace('__SOURCE__', literal(source)).replace('__PDF__', literal(pdf))
    result = subprocess.run(_powershell_command(script), capture_output=True, text=True, timeout=WORD_TIMEOUT + 30)
    if result.returncode:
        raise RuntimeError('Microsoft Word Windows COM export failed: ' + (result.stderr or result.stdout).strip())
    return result.stdout.strip()


def _work_parent():
    # Word's sandbox already has access here. Do not grant arbitrary folders,
    # modify its preferences, or reuse a document opened by a person.
    if platform.system() == 'Darwin':
        data = Path.home() / 'Library/Containers/com.microsoft.Word/Data'
        if data.is_dir():
            return data
    return None


def export_word(source: Path, pdf: Path):
    """Export a private copy, close only that document, publish a new PDF.

    Return hash/renderer metadata. A UI prompt, Apple-event denial or timeout
    is an explicit error. On a timeout Word may still be processing the owned
    copy; no global kill, quit, or risky document-index cleanup is attempted.
    """
    source = Path(source).expanduser().resolve()
    pdf = Path(pdf).expanduser().absolute()
    if not source.is_file() or source.suffix.lower() != '.docx':
        raise ValueError('Word input must be an existing .docx file')
    if pdf.suffix.lower() != '.pdf' or pdf.exists() or pdf.is_symlink():
        raise ValueError('Word output must be a new .pdf path; existing files are never overwritten')
    if not pdf.parent.is_dir():
        raise ValueError('Word output parent directory does not exist')
    if not available_word():
        raise RuntimeError('Microsoft Word is not available locally. Install/license Word or explicitly choose LibreOffice; no automatic fallback was run.')
    before = _sha256(source)
    parent = _work_parent()
    with tempfile.TemporaryDirectory(prefix='ai-compliance-word-', dir=parent) as temporary:
        work = Path(temporary)
        copy = work / ('input-' + uuid.uuid4().hex + '.docx')
        staged_pdf = work / 'export.pdf'
        shutil.copyfile(source, copy)
        # Re-hash source after copy to detect TOCTOU race between initial hash and copy
        after_copy = _sha256(source)
        if after_copy != before:
            raise RuntimeError('Word source DOCX changed between hash and copy; PDF not published')
        try:
            if platform.system() == 'Darwin':
                result = _export_macos(copy, staged_pdf)
            else:
                result = _export_windows(copy, staged_pdf)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError('Microsoft Word export failed or timed out; check licensing, UI prompts and automation permissions. No fallback was run. ' + str(exc)) from exc
        after = _sha256(source)
        if after != before:
            raise RuntimeError('Word source DOCX changed during export; PDF not published')
        if not staged_pdf.is_file():
            raise RuntimeError('Microsoft Word returned without producing a PDF: ' + str(result))
        with staged_pdf.open('rb') as handle:
            if handle.read(5) != b'%PDF-':
                raise RuntimeError('Microsoft Word output is not a PDF')
        pdf_sha = _sha256(staged_pdf)
        try:
            safe_output.publish_new(pdf, source=staged_pdf)
        except FileExistsError:
            raise ValueError('Word output appeared during export; refusing to overwrite it')
        return {'renderer': 'word', 'platform': platform.system(),
                'input_sha256': before, 'source_sha256_after': after,
                'pdf_sha256': pdf_sha, 'office_exit': 0,
                'automation_result': result, 'font_verification': 'caller must verify with Poppler pdffonts'}


def _mac_register(path, register):
    """Notify CoreText of this exact file, session-wide, without killing caches.

    A duplicate font (error 105) belongs to another registration; never claim
    or unregister it. Return whether this invocation acquired a registration.
    """
    cf = ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    ct = ctypes.CDLL('/System/Library/Frameworks/CoreText.framework/CoreText')
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
    cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    cf.CFErrorGetCode.argtypes = [ctypes.c_void_p]
    cf.CFErrorGetCode.restype = ctypes.c_long
    function = ct.CTFontManagerRegisterFontsForURL if register else ct.CTFontManagerUnregisterFontsForURL
    function.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    function.restype = ctypes.c_bool
    raw = os.fsencode(path)
    url = cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
    if not url:
        raise RuntimeError('CoreText could not create font file URL')
    error = ctypes.c_void_p()
    try:
        ok = function(url, 3, ctypes.byref(error))  # kCTFontManagerScopeSession
        code = cf.CFErrorGetCode(error) if error.value else None
        if ok:
            return True
        if register and code == 105:  # kCTFontManagerErrorAlreadyRegistered
            return False
        raise RuntimeError(f'CoreText font {"registration" if register else "unregistration"} failed (code {code})')
    finally:
        if error.value:
            cf.CFRelease(error)
        cf.CFRelease(url)


def _windows_font(path, register):
    """Register session-visible font; persist only a unique HKCU value we own."""
    import winreg
    key_name = r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
    value = path.parent.name + '-' + path.name
    gdi = ctypes.WinDLL('gdi32', use_last_error=True)
    user = ctypes.WinDLL('user32', use_last_error=True)
    add = gdi.AddFontResourceExW
    remove = gdi.RemoveFontResourceExW
    add.argtypes = remove.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p]
    add.restype = ctypes.c_int
    remove.restype = ctypes.c_bool
    broadcast = user.SendMessageTimeoutW
    broadcast.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
                          ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
    broadcast.restype = ctypes.c_ssize_t
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_name, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        if register:
            try:
                winreg.QueryValueEx(key, value)
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError('Refusing to replace an existing per-user font registry value')
            if not add(str(path), 0, None):
                raise RuntimeError('Windows AddFontResourceExW failed')
            try:
                winreg.SetValueEx(key, value, 0, winreg.REG_SZ, str(path))
            except Exception:
                remove(str(path), 0, None)
                raise
        else:
            # Delete only the exact UUID value if its data is still ours.
            try:
                current, _kind = winreg.QueryValueEx(key, value)
                if current == str(path):
                    winreg.DeleteValue(key, value)
            except FileNotFoundError:
                pass
            if not remove(str(path), 0, None):
                raise RuntimeError('Windows RemoveFontResourceExW failed')
    result = ctypes.c_size_t()
    broadcast(0xffff, 0x001D, 0, 0, 2, 5000, ctypes.byref(result))  # WM_FONTCHANGE, no process restart
    return True


@contextmanager
def temporary_word_fonts(font_paths):
    """Install task-owned copies for Word, then remove only those exact files.

    macOS: UUID subdirectory in ~/Library/Fonts plus CoreText session refresh.
    Windows: UUID subdirectory in LOCALAPPDATA/Microsoft/Windows/Fonts, HKCU
    values and GDI session registration. Never sudo, restart Word, modify an
    existing font, or recursively delete a directory. Actual Windows behavior
    requires Windows/Word acceptance; mocks cannot establish that.
    """
    paths = [Path(p).expanduser().resolve() for p in font_paths]
    if not paths or any(not p.is_file() or p.suffix.lower() not in ('.ttf', '.otf', '.ttc') for p in paths):
        raise ValueError('temporary Word fonts require existing .ttf, .otf or .ttc files')
    system = platform.system()
    if system == 'Darwin':
        parent = Path.home() / 'Library/Fonts'
        operation = _mac_register
    elif system == 'Windows':
        if not os.environ.get('LOCALAPPDATA'):
            raise RuntimeError('LOCALAPPDATA is required for temporary per-user Word fonts')
        parent = Path(os.environ['LOCALAPPDATA']) / 'Microsoft/Windows/Fonts'
        operation = _windows_font
    else:
        raise RuntimeError('Temporary Word fonts are supported only on macOS and Windows')
    parent.mkdir(parents=True, exist_ok=True)
    owner = parent / ('ai-compliance-' + uuid.uuid4().hex)
    owner.mkdir(mode=0o700)
    owned = []
    cleanup_errors = []
    try:
        for index, source in enumerate(paths):
            target = owner / (str(index) + '-' + source.name)
            try:
                shutil.copyfile(source, target)
            except Exception as exc:
                # partial/corrupt copy left behind — clean up
                if target.is_file():
                    target.unlink()
                raise RuntimeError(f'Font copy failed: {exc}') from exc
            state = {'path': target, 'inode': target.stat().st_ino, 'hash': _sha256(target), 'registered': False}
            owned.append(state)
            state['registered'] = operation(target, True)
        yield [s['path'] for s in owned]
    finally:
        for state in reversed(owned):
            target = state['path']
            if state['registered']:
                try:
                    operation(target, False)
                except Exception as exc:
                    cleanup_errors.append(str(exc))
            try:
                if not target.is_symlink() and target.is_file() and target.stat().st_ino == state['inode'] and _sha256(target) == state['hash']:
                    target.unlink()
                elif target.exists() or target.is_symlink():
                    cleanup_errors.append('Owned font was replaced/changed; left untouched: ' + str(target))
            except OSError as exc:
                cleanup_errors.append(str(exc))
        try:
            owner.rmdir()  # Deliberately not rmtree: unrelated additions survive.
        except OSError:
            if not owner.is_dir() or not any(owner.iterdir()):
                cleanup_errors.append('Could not remove owned font directory: ' + str(owner))
        if cleanup_errors:
            warnings.warn('Temporary Word font cleanup incomplete: ' + '; '.join(cleanup_errors), RuntimeWarning)
