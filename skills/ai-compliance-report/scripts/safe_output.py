"""Publish complete new files without replacing or deleting foreign entries.

A file is first written and fsynced under a private ``mkstemp`` name, then
hard-linked to the final name, which fails if anything already exists there.
Cleanup removes a pathname only when it still refers to the exact inode this
process created. An inode check followed by unlink is not atomic, so a
concurrent writer can still win that narrow window, but no name is removed
after it is seen to point at another file. If another writer swaps the private
name in the inode-check/link window, publication raises and leaves the foreign
entry untouched for a person to inspect.
"""
import os
from pathlib import Path
import shutil
import tempfile


def same_file(a, b):
    return a is not None and b is not None and (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def remove_if_owned(path, owned):
    """Unlink ``path`` only if it still names the ``owned`` inode."""
    try:
        current = os.lstat(path)
    except FileNotFoundError:
        return False
    if not same_file(current, owned):
        return False
    os.unlink(path)
    return True


def publish_new(dest, *, data=None, source=None):
    """Atomically create ``dest`` from bytes or a file; return its stat.

    Raises FileExistsError if ``dest`` exists; never overwrites. On any
    failure no partial file is left under ``dest`` or the private name.
    """
    if (data is None) == (source is None):
        raise ValueError('pass exactly one of data or source')
    dest = Path(dest)
    fd, temporary = tempfile.mkstemp(prefix='.ai-compliance-partial-', dir=dest.parent)
    temporary = Path(temporary)
    owned = None
    try:
        try:
            owned = os.fstat(fd)
            output = os.fdopen(fd, 'wb')
        except BaseException:
            os.close(fd)
            raise
        with output:
            if source is not None:
                with Path(source).open('rb') as handle:
                    shutil.copyfileobj(handle, output)
            else:
                output.write(data)
            output.flush()
            os.fsync(output.fileno())
            if not same_file(os.lstat(temporary), owned):
                raise RuntimeError('private output file was replaced before publication; nothing published')
            os.link(temporary, dest)
            linked = os.lstat(dest)
            if not same_file(linked, owned):
                # Never remove foreign bytes, even if a hostile writer swaps
                # the source in the narrow check/link window. Fail closed.
                raise RuntimeError('output ownership changed during publication')
            return owned
    finally:
        if owned is not None:
            remove_if_owned(temporary, owned)
