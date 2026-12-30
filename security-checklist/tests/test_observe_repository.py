import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluator'))
import observe_repository


@unittest.skipUnless(os.name == 'posix', 'POSIX permissions')
class PrivateOutput(unittest.TestCase):
    def test_private_from_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'private'
            previous = os.umask(0)
            try:
                observe_repository.prepare_output(target)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
                for name in ('results.json', 'gate.json'):
                    path = target / name
                    with patch('json.dump') as dump:
                        dump.side_effect = lambda data, stream, **kw: self.assertEqual(
                            stat.S_IMODE(os.fstat(stream.fileno()).st_mode), 0o600)
                        observe_repository.write_private(path, None)
                        dump.assert_called_once()
                    with self.assertRaises(FileExistsError):
                        observe_repository.write_private(path, None)
            finally:
                os.umask(previous)

    def test_reject_shared_output_without_chmod(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'shared'
            target.mkdir()
            target.chmod(0o755)
            with self.assertRaises(ValueError):
                observe_repository.prepare_output(target)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o755)
