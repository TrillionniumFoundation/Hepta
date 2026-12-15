"""The experimental low-level plans must bind the complete approved body."""
import ctypes
import ctypes.util
import platform
from pathlib import Path
import tempfile
import unittest

from tools.hia_add_kernel import build, emit, CHOICES, SOURCE, can_execute
from tools.hia_add_kernel_check import check, decode


class KernelTests(unittest.TestCase):
    def test_reject_unmatched_source_and_choice(self):
        with self.assertRaises(ValueError):
            emit(SOURCE.read_bytes().replace(b"int.add.wrap(l", b"int.sub.wrap(l").replace(
                b"int.add.wrap(a,b)", b"int.sub.wrap(a,b)"), "call")
        with self.assertRaises(ValueError):
            emit(SOURCE.read_bytes(), "unsupported")

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64"
                         and ctypes.util.find_library("z3"), "requires GNU ld, x86-64 Linux and Z3")
    def test_closed_images_and_every_byte_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "out"
            result = build(root)
            for choice in CHOICES:
                record = result[choice]
                self.assertFalse(record["production_authority"])
                self.assertTrue(all(r["result"] == "unsat" for r in record["step_checks"].values()))
                for prefix in ("register-step-", "memory-step-", "frame-"):
                    self.assertIn(prefix+"1", record["step_checks"])
                    if choice == "avx2x4":
                        self.assertIn(prefix+"128", record["step_checks"])
                if choice == "overlap":
                    for width in (8, 16, 32):
                        self.assertIn(f"overlap-result-{width}", record["step_checks"])
                linked = (root / (choice+".so")).read_bytes()
                offset = record["binding"]["linked_text_file_offset"]
                body = linked[offset:offset + record["size"]]
                for i in range(len(body)):
                    changed = bytearray(body)
                    changed[i] ^= 1
                    with self.assertRaises(ValueError):
                        decode(bytes(changed), choice)
                obj = (root / (choice+".o")).read_bytes()
                corrupted = bytearray(linked)
                corrupted[offset] ^= 1
                with self.assertRaises(ValueError):
                    check(SOURCE.read_bytes(),obj,bytes(corrupted),choice)
                if not can_execute(choice):
                    continue
                fn = ctypes.CDLL(str(root / (choice+".so"))).add_bytes
                fn.argtypes = [ctypes.c_void_p]*3 + [ctypes.c_size_t]
                fn.restype = ctypes.c_size_t
                a = (ctypes.c_ubyte*256)(*range(256))
                b = (ctypes.c_ubyte*256)()
                out = (ctypes.c_ubyte*256)()
                for n in (0, 1, 15, 16, 31, 32, 63, 64, 95, 96, 127, 128, 129, 191, 223, 255):
                    ctypes.memset(out, 0x55, 256)
                    self.assertEqual(fn(a,a,out,n), n)
                    self.assertEqual(bytes(out), bytes(x*2 & 255 for x in range(n)) + b"U"*(256-n))
                for y in range(256):
                    ctypes.memset(b, y, 256)
                    self.assertEqual(fn(a,b,out,256),256)
                    self.assertEqual(bytes(out),bytes((x+y) & 255 for x in range(256)))
