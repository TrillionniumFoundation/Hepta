"""Bounded source transport controls; no native image is executed."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from . import source_admission as admission


class PreliminarySourceControls(unittest.TestCase):
    def test_regular_snapshot_preserves_bytes_and_zero_length(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            for raw in (b"", b"full\x00binary\xff"):
                path.write_bytes(raw)
                self.assertEqual(admission.read_regular(path, max_bytes=len(raw)), raw)
            with self.assertRaises(admission.SourceRefused):
                admission.read_regular(path, max_bytes=len(raw) - 1)
        for value in (-1, True, None):
            with self.subTest(value=value), self.assertRaises(admission.SourceRefused):
                admission.read_regular("unused", max_bytes=value)

    def test_links_and_nonregular_inputs_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "input"
            path.write_bytes(b"source")
            os.link(path, root / "hardlink")
            with self.assertRaises(admission.SourceRefused):
                admission.read_regular(path)
            (root / "hardlink").unlink()
            (root / "link").symlink_to(path)
            os.mkfifo(root / "fifo")
            (root / "directory").mkdir()
            for name in ("link", "fifo", "directory"):
                with self.subTest(name=name), self.assertRaises(admission.SourceRefused):
                    admission.read_regular(root / name)

    def test_change_after_descriptor_read_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"source")
            original_read = os.read
            changed = False
            def mutate(descriptor, count):
                nonlocal changed
                data = original_read(descriptor, count)
                if not changed:
                    changed = True
                    before = path.stat()
                    path.write_bytes(b"mutate")
                    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1000000))
                return data
            with mock.patch.object(admission.os, "read", side_effect=mutate):
                with self.assertRaises(admission.SourceRefused):
                    admission.read_regular(path)

    def test_leaf_replacement_before_open_is_bounded(self):
        script = r'''
import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from experiments.hia_native_worker_release_recovery_v1 import source_admission as a
root=Path(sys.argv[2]);path=root/"input";path.write_bytes(b"")
original=os.open
def opened(name,flags,*args,**kw):
    if name=="input":
        path.unlink();os.mkfifo(path)
    return original(name,flags,*args,**kw)
a.os.open=opened
try:a.read_regular(path)
except a.SourceRefused:print("REFUSED")
else:raise AssertionError("nonregular input accepted")
'''
        self.run_control(script)

    def test_manifest_and_author_preliminary_fifo_reads_are_bounded(self):
        script = r'''
import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from experiments.hia_native_worker_release_recovery_v1 import source_admission as a
from experiments.hia_native_worker_release_recovery_v1 import qualify_collection as q
root=Path(sys.argv[2]);q.HERE=root;q.AUTHOR_FILES=("author.py",)
os.mkfifo(root/"author.py");os.mkfifo(root/"SOURCE_PINS.json")
for call in (q.capture_author,lambda:a.load_manifest(root/"SOURCE_PINS.json")):
    try:call()
    except a.SourceRefused:pass
    else:raise AssertionError("nonregular source accepted")
print("REFUSED")
'''
        self.run_control(script)

    def run_control(self, script):
        root = Path(admission.__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(prefix="hia-preliminary-source-") as directory:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                     str(root), directory],
                                    capture_output=True, text=True, timeout=2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "REFUSED\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
