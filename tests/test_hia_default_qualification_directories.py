"""Actual wheel publication through the default qualifier's directory observer."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_wheel_backend as backend
from tools import qualify_hia_native_default_distribution as qualification


class DefaultQualificationDirectoryControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.case = Path(self.temporary.name)
        self.wheels = self.case / "wheels"
        self.wheels.mkdir()
        self.paths = []
        self.directory = qualification.retained_backend_directories(
            self.case, self.paths, self.wheels, tempfile.TemporaryDirectory)

    def source_wheel(self):
        with self.directory(prefix="hia-wheel-") as directory:
            source = Path(directory) / "native-control.whl"
            source.write_bytes(b"complete independent wheel publication control\n")
        self.assertTrue(source.is_file())
        self.assertEqual(self.paths, [source.parent])
        return source

    def test_actual_publisher_retains_build_and_cleans_its_same_filesystem_stage(self):
        source = self.source_wheel()
        target = self.wheels / source.name
        with patch.object(backend, "TemporaryDirectory", self.directory):
            backend._publish_wheel(source, target)
        self.assertEqual(target.read_bytes(), source.read_bytes())
        self.assertEqual(target.stat().st_nlink, 1)
        self.assertTrue(source.exists())
        self.assertEqual(self.paths, [source.parent])
        self.assertEqual(list(self.wheels.iterdir()), [target])

    def test_actual_publisher_cannot_replace_a_concurrent_target(self):
        source = self.source_wheel()
        target = self.wheels / source.name
        target.write_bytes(b"concurrent writer")
        identity = target.stat().st_ino
        with patch.object(backend, "TemporaryDirectory", self.directory), self.assertRaises(FileExistsError):
            backend._publish_wheel(source, target)
        self.assertEqual(target.read_bytes(), b"concurrent writer")
        self.assertEqual(target.stat().st_ino, identity)
        self.assertEqual(list(self.wheels.iterdir()), [target])
        self.assertEqual(self.paths, [source.parent])

    def test_original_publication_context_cleans_on_exception(self):
        with self.assertRaisesRegex(RuntimeError, "actual publication failure"):
            with self.directory(prefix=".hia-wheel-publish-", dir=self.wheels) as directory:
                stage = Path(directory)
                self.assertEqual(stage.parent, self.wheels)
                (stage / "partial.whl").write_bytes(b"partial")
                raise RuntimeError("actual publication failure")
        self.assertFalse(stage.exists())
        self.assertEqual(self.paths, [])
        self.assertEqual(list(self.wheels.iterdir()), [])

    def test_unknown_prefix_and_changed_parents_refuse_before_directory_creation(self):
        for arguments in (
            {"prefix": "unknown"},
            {"prefix": "hia-wheel-", "dir": self.wheels},
            {"prefix": ".hia-wheel-publish-"},
            {"prefix": ".hia-wheel-publish-", "dir": self.case},
        ):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                self.directory(**arguments)
        self.assertEqual(self.paths, [])
        self.assertEqual(list(self.case.iterdir()), [self.wheels])


if __name__ == "__main__":
    unittest.main()
