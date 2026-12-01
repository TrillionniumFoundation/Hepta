"""Physical source-staging controls; these do not qualify a native build."""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import shutil
import stat
import tempfile
import unittest

from tools import hia_native_sdist as staging


class NativeSourceStagingModeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.source, self.target = self.base / "source", self.base / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.mode = {}
        for name in staging.REQUIRED:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((name + "\n").encode())
            mode = 0o755 if name.startswith("native/bootstrap/") and "/bin/" in name else (
                0o500 if name.startswith("native/frontend/") and "/bin/" in name else 0o644)
            path.chmod(mode)
            self.mode[name] = mode
        self.executable = staging.BOOTSTRAP_RESOURCES[0]

    def copy_all(self, mode):
        for name in staging.REQUIRED:
            path = self.target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source / name, path)
            path.chmod(mode)

    def assert_complete(self):
        for name in staging.REQUIRED:
            self.assertEqual((self.target / name).read_bytes(),
                             (self.source / name).read_bytes(), name)
            self.assertEqual(stat.S_IMODE((self.target / name).stat().st_mode),
                             self.mode[name], name)
            self.assertEqual(stat.S_IMODE((self.source / name).stat().st_mode),
                             self.mode[name], name)

    def test_new_staged_inputs_preserve_all_declared_modes(self):
        pins = staging.stage_frontend_sources(self.target, root=self.source)
        self.assertEqual(set(pins), set(staging.REQUIRED))
        self.assert_complete()

    def test_existing_byte_identical_copies_restore_bootstrap_execute_bits(self):
        self.copy_all(0o600)
        original = {name: (self.source / name).stat() for name in staging.REQUIRED}
        pins = staging.stage_frontend_sources(self.target, root=self.source)
        self.assert_complete()
        for name, before in original.items():
            self.assertEqual((self.source / name).stat(), before, name)
            raw = (self.source / name).read_bytes()
            self.assertEqual(pins[name], {"bytes": len(raw), "sha256": sha256(raw).hexdigest()})

    def test_changed_bytes_are_refused_without_repairing_their_mode(self):
        self.copy_all(0o600)
        target = self.target / self.executable
        target.write_bytes(b"changed bootstrap")
        with self.assertRaisesRegex(ValueError, "changed a frontend input"):
            staging.stage_frontend_sources(self.target, root=self.source)
        self.assertEqual(target.read_bytes(), b"changed bootstrap")
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_mode_repair_cannot_change_an_external_hard_link(self):
        self.copy_all(0o600)
        target = self.target / self.executable
        outside = self.base / "outside-copy"
        target.rename(outside)
        os.link(outside, target)
        with self.assertRaisesRegex(ValueError, "hard link"):
            staging.stage_frontend_sources(self.target, root=self.source)
        self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o600)
        self.assertEqual(outside.stat().st_ino, target.stat().st_ino)

    def test_redirected_destination_is_refused(self):
        name = staging.REQUIRED[0]
        target = self.target / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(self.source / name)
        with self.assertRaisesRegex(ValueError, "target is redirected"):
            staging.stage_frontend_sources(self.target, root=self.source)
        self.assertTrue(target.is_symlink())

    def test_existing_fifo_is_refused_before_read(self):
        name = staging.REQUIRED[0]
        target = self.target / name
        target.parent.mkdir(parents=True, exist_ok=True)
        os.mkfifo(target, 0o600)
        with self.assertRaisesRegex(ValueError, "changed a frontend input"):
            staging.stage_frontend_sources(self.target, root=self.source)
        self.assertTrue(stat.S_ISFIFO(target.stat().st_mode))


if __name__ == "__main__":
    unittest.main()
