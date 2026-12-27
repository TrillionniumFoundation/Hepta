"""Static controls. Never map or invoke a candidate during negative checks."""
from pathlib import Path
import json
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_linux as n


class LoaderControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj, cls.rows = n.inputs()
        cls.shared = n.link(cls.obj)

    def test_default_never_loads(self):
        with patch.object(n.c, "CDLL", side_effect=AssertionError("unexpected load")):
            static = n.run()
        reference = json.loads((n.HERE / "linux.json").read_bytes())
        reference.update(native_execution=False, execution=None)
        self.assertEqual(json.loads(json.dumps(static)), reference)

    def test_same_row_order_and_integer_oracle(self):
        data = b"".join(struct.pack("<5Q", x, g, b, f, (x*g + b - f) & n.MASK)
                        for x, g, b, f in self.rows)
        self.assertEqual(n.digest(data), n.WINDOWS_ROWS)
        self.assertEqual((len(self.rows), len(set(self.rows))), (4139, 4128))

    def test_wrong_object_denied_before_link(self):
        with patch.object(n.subprocess, "run", side_effect=AssertionError("unexpected link")):
            with self.assertRaisesRegex(ValueError, "pinned"):
                n.link(self.obj[:-1])

    def test_changed_image_never_loaded(self):
        for at, failure in ((64+56+4, "permissions"), (0x220+8, "export"),
                            (0x298, "JUMP_SLOT"), (0x1020, "linked body"),
                            (0x10d8, "linked body"), (0x1128, "linked body"),
                            (0x1000, "unreviewed"), (0x2e80, "unreviewed")):
            with self.subTest(offset=at):
                image = self.shared[:at] + bytes([self.shared[at] ^ 1]) + self.shared[at+1:]
                with self.assertRaisesRegex(ValueError, failure):
                    n.inspect(self.obj, image)
                with patch.object(n.c, "CDLL", side_effect=AssertionError("unexpected load")):
                    with self.assertRaisesRegex(ValueError, "refuses"):
                        n._native(image, self.rows)

    def test_live_permissions_checked_before_memory_reads(self):
        wrong = ((0,4096,"r--p",0), (4096,4096,"rwxp",4096), (8192,4096,"r--p",8192))
        with patch.object(n.fcntl, "fcntl", return_value=n.SEALS), \
             patch.object(n.os, "pread", return_value=self.shared), \
             patch.object(n, "mappings", return_value=wrong), \
             patch.object(n.c, "string_at", side_effect=AssertionError("unexpected read")):
            with self.assertRaisesRegex(ValueError, "runtime permissions"):
                n.check_live(-1, 0, self.shared)


if __name__ == "__main__":
    unittest.main()
