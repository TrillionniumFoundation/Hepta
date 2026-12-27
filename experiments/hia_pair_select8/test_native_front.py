"""Controls for the fixed two-architecture assembly experiment, without execution."""
from pathlib import Path
from subprocess import CompletedProcess
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_front as f


class FrontendTest(unittest.TestCase):
    @staticmethod
    def child(size=3, out=b"abc\xa5", **changes):
        data = b"HIAOBR02" + struct.pack("<QQ", size, 7) + b"input" + out + bytes(12)
        fields = dict(args=[], returncode=0, stdout=data, stderr=b"")
        return CompletedProcess(**{**fields, **changes})

    def test_exact_extent(self):
        self.assertEqual(f.response(self.child(), b"input", 4, 12), (3, b"abc"))
        data = self.child().stdout
        for child in (self.child(size=0), self.child(size=5), self.child(size=0xfffffffd),
                      self.child(out=b"abc!"), self.child(returncode=2), self.child(stderr=b"error"),
                      self.child(stdout=data[:-1]), self.child(stdout=data + b"x"),
                      self.child(stdout=b"X" + data[1:]), self.child(stdout=data.replace(b"input", b"other"))):
            with self.assertRaises(ValueError):
                f.response(child, b"input", 4, 12)

    def test_refusal_discards_partial_output(self):
        for code in (f.BUDGET, f.SYNTAX):
            self.assertEqual(f.response(self.child(code, b"data"), b"input", 4, 12), (code, None))

    def test_wrong_frontend_never_runs(self):
        with patch.object(f.cold, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "frontend image"):
                f.parse(None, bytes(303074), bytes(1107), b"input")
            execute.assert_not_called()

    def test_three_formats_and_exact_descriptor(self):
        source = (f.cold.ROOT / f.cold.BASE).read_bytes()
        subjects = set()
        for request in f.arm.REQUESTS:
            variants = f.spellings(source, request)
            self.assertEqual(len(set(variants.values())), 3)
            cores = [f.cold.assemble_program(s) for s in variants.values()]
            self.assertEqual(len({c.canonical_bytes for c in cores}), 1)
            original = cores[0]
            subjects.add(original.sha256)
            expected = dict(core_sha256=original.sha256, input_sha256=original.input_sha256)
            other = bytes((request[0], request[1] ^ 1))
            with patch.object(f.select, "_execute", return_value=request):
                args = None, None, original.canonical_bytes, variants["v2"]
                observed, derived = f.admit(*args, expected, request)
                self.assertEqual((observed.sha256, derived), (original.sha256, request))
                with self.assertRaisesRegex(ValueError, "unexpected pair subject"):
                    f.admit(*args, dict(expected, core_sha256="0" * 64), request)
                with self.assertRaisesRegex(ValueError, "unexpected pair subject"):
                    f.admit(*args, expected, other)
            with patch.object(f.select, "_execute", return_value=other):
                with self.assertRaisesRegex(ValueError, "descriptor disagreement"):
                    f.admit(*args, expected, other)
        self.assertEqual(len(subjects), 12)


if __name__ == "__main__":
    unittest.main()
