"""Neutral complete-file controls; never execute a compiler, linker or parent."""
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tools/qualify_hia_installed_workspace_toolchain.py'
spec = importlib.util.spec_from_file_location('workspace_toolchain_control_subject', SOURCE)
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


class InstalledPairControls(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory)
        generated = root / 'generated'
        installed = root / 'installed'
        generated.mkdir(mode=0o700)
        installed.mkdir(mode=0o700)
        # These nonexecuted 64-byte files are ordinary admission fixtures.
        # They are not a complete ELF, package, parent or compiler capability.
        raw = b'\x7fELF\x02\x01\x01' + bytes(56)
        for name, suffix in (('hia-workspace-compile', b'c'),
                             ('hia-elf-link-direct-shared', b'l')):
            for base, mode in ((generated, 0o700), (installed, 0o500)):
                path = base / name
                path.write_bytes(raw + suffix)
                path.chmod(mode)
        class Neutral:
            setups = 0
            @classmethod
            def setUpClass(cls):
                cls.setups += 1
                cls.executable = generated / 'hia-workspace-compile'
                cls.shared_executable = generated / 'hia-elf-link-direct-shared'
        return Neutral, generated, installed

    def test_mismatched_installed_shared_linker_is_refused_before_binding(self):
        with tempfile.TemporaryDirectory(prefix='workspace-pair-neutral-') as folder:
            cls, generated, installed = self.fixture(folder)
            linker = installed / 'hia-elf-link-direct-shared'
            linker.chmod(0o600)
            linker.write_bytes(linker.read_bytes()[:-1] + b'X')
            linker.chmod(0o500)
            rows = []
            q.bind_pipeline_class(cls, installed / 'hia-workspace-compile', q.Captures(), rows)
            with self.assertRaisesRegex(ValueError, 'differs from installed'):
                cls.setUpClass()
            self.assertEqual(cls.executable, generated / 'hia-workspace-compile')
            self.assertEqual(cls.shared_executable, generated / 'hia-elf-link-direct-shared')
            self.assertEqual(rows, [])


if __name__ == '__main__':
    unittest.main()
