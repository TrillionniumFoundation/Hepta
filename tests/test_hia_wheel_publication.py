"""Real filesystem races at the public PEP 517 wheel publication boundary.

The builder is a selection fixture. These controls exercise publication only;
they do not qualify native construction, a wheel archive, or installation.
"""
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import build_hia_native_distribution as native
from tools import hia_wheel_backend as backend


class WheelPublicationTests(unittest.TestCase):
    @contextmanager
    def fixture(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "fixture.whl"
            source.write_bytes(b"publication control; not a qualified wheel\n")
            output = root / "output"
            output.mkdir()
            with patch.object(backend, "_select_cold_inputs", return_value=(root / "B3", root / "cold")), \
                    patch.object(native, "build", return_value=source):
                yield source, output, output / source.name

    def test_success_preserves_exact_bytes_and_leaves_only_the_wheel(self):
        with self.fixture() as (source, output, target):
            self.assertEqual(backend.build_wheel(output), source.name)
            self.assertEqual(target.read_bytes(), source.read_bytes())
            self.assertEqual(list(output.iterdir()), [target])

    def test_existing_destination_is_not_replaced(self):
        with self.fixture() as (source, output, target):
            target.write_bytes(b"previous wheel")
            with self.assertRaises(FileExistsError):
                backend.build_wheel(output)
            self.assertEqual(target.read_bytes(), b"previous wheel")

    def test_competing_regular_file_after_preflight_is_preserved(self):
        with self.fixture() as (source, output, target):
            original = Path.is_symlink
            inserted = []
            def compete(path):
                result = original(path)
                if path == target and not inserted:
                    target.write_bytes(b"competing wheel")
                    inserted.append(True)
                return result
            with patch.object(Path, "is_symlink", compete):
                with self.assertRaises(FileExistsError):
                    backend.build_wheel(output)
            self.assertEqual(inserted, [True])
            self.assertEqual(target.read_bytes(), b"competing wheel")

    def test_competing_symlink_after_preflight_cannot_overwrite_its_target(self):
        with self.fixture() as (source, output, target):
            victim = output.parent / "unrelated-file"
            victim.write_bytes(b"must survive")
            original = Path.is_symlink
            inserted = []
            def compete(path):
                result = original(path)
                if path == target and not inserted:
                    target.symlink_to(victim)
                    inserted.append(True)
                return result
            with patch.object(Path, "is_symlink", compete):
                with self.assertRaises(FileExistsError):
                    backend.build_wheel(output)
            self.assertEqual(inserted, [True])
            self.assertTrue(target.is_symlink())
            self.assertEqual(victim.read_bytes(), b"must survive")

    def test_failed_copy_never_exposes_a_partial_wheel(self):
        with self.fixture() as (source, output, target):
            def fail(source_path, destination_path):
                Path(destination_path).write_bytes(b"partial")
                raise OSError("injected disk write failure")
            with patch.object(backend, "copyfile", fail):
                with self.assertRaisesRegex(OSError, "injected disk write failure"):
                    backend.build_wheel(output)
            self.assertFalse(target.exists())
            self.assertEqual(list(output.iterdir()), [])

    def test_readback_rejects_a_replaced_inode_and_preserves_competing_file(self):
        with self.fixture() as (source, output, target):
            link = os.link
            def replace(stage, destination, **options):
                link(stage, destination, **options)
                Path(destination).unlink()
                Path(destination).write_bytes(b"competing publication")
            with patch.object(backend.os, "link", replace):
                with self.assertRaisesRegex(ValueError, "inode changed"):
                    backend.build_wheel(output)
            self.assertEqual(target.read_bytes(), b"competing publication")
            self.assertEqual(list(output.iterdir()), [target])

    def test_readback_does_not_follow_a_replacement_symlink(self):
        with self.fixture() as (source, output, target):
            victim = output.parent / "unrelated-file"
            victim.write_bytes(b"must survive")
            link = os.link
            def replace(stage, destination, **options):
                link(stage, destination, **options)
                Path(destination).unlink()
                Path(destination).symlink_to(victim)
            with patch.object(backend.os, "link", replace):
                with self.assertRaises(OSError):
                    backend.build_wheel(output)
            self.assertTrue(target.is_symlink())
            self.assertEqual(victim.read_bytes(), b"must survive")

    def test_readback_rejects_a_replacement_fifo_without_reading_it(self):
        with self.fixture() as (source, output, target):
            link = os.link
            def replace(stage, destination, **options):
                link(stage, destination, **options)
                Path(destination).unlink()
                os.mkfifo(destination)
            with patch.object(backend.os, "link", replace):
                with self.assertRaisesRegex(ValueError, "inode changed"):
                    backend.build_wheel(output)
            self.assertTrue(target.exists())

    def test_failed_byte_readback_withdraws_only_our_publication(self):
        with self.fixture() as (source, output, target):
            link = os.link
            def corrupt(stage, destination, **options):
                link(stage, destination, **options)
                Path(destination).write_bytes(b"corrupted wheel")
            with patch.object(backend.os, "link", corrupt):
                with self.assertRaisesRegex(ValueError, "changed after native construction"):
                    backend.build_wheel(output)
            self.assertFalse(target.exists())
            self.assertEqual(list(output.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

