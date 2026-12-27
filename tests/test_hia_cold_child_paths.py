"""Check the cold loader's fast file path against its pathlib behavior."""
from pathlib import Path
import os
import tempfile
import unittest

from tools import hia_selfhost_child as child


class LoaderPaths(unittest.TestCase):
    def test_plain_and_normalized_reads_and_writes_match(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "dir").mkdir()
            target = root / "entry-α"
            for suffix, direct in (("/entry-α", True), ("/./entry-α", False),
                                   ("//entry-α", False), ("/dir/../entry-α", False),
                                   ("/entry-α/", False)):
                with self.subTest(suffix=suffix):
                    name = str(root) + suffix
                    self.assertIs(child._plain_path(name), direct)
                    content = b"first\r\nsecond\n"
                    target.write_bytes(b"seed")
                    self.assertEqual(child._write_bytes(name, content), len(content))
                    self.assertEqual(target.read_bytes(), content)
                    self.assertEqual(child._read_text(name), Path(name).read_text())
                    self.assertEqual(child._read_bytes(name), Path(name).read_bytes())

    def test_file_descriptor_is_never_a_path(self):
        with tempfile.TemporaryFile() as file:
            file.write(b"unchanged")
            file.flush()
            fd = file.fileno()
            for operation, args in ((child._read_text, ()), (child._read_bytes, ()),
                                    (child._write_bytes, (b"data",))):
                with self.assertRaises(TypeError):
                    operation(fd, *args)
            self.assertEqual(os.pread(fd, 16, 0), b"unchanged")

    def test_invalid_contents_do_not_open_or_truncate_target(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve() / "result"
            path.write_bytes(b"previous")
            for name in (str(path), path):
                with self.assertRaises(TypeError):
                    child._write_bytes(name, "string")
                self.assertEqual(path.read_bytes(), b"previous")
