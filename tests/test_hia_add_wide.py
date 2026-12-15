from pathlib import Path
from tempfile import TemporaryDirectory
import ctypes as c
import unittest

from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact
from tools.hia_add_kernel_check import LAYOUT
from tools.hia_add_wide import available, build, decode_wide


class WideTests(unittest.TestCase):
    def test_bound_object_and_mutations(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"build"
            result = build(path)
            self.assertIs(result["production_authority"], False)
            self.assertTrue(all(x["result"] == "unsat" for x in result["step_checks"].values()))
            image = _bind_zero_import_scalar_artifact(
                (path/"wide512.o").read_bytes(), (path/"wide512.so").read_bytes(),
                "add_bytes", layout=LAYOUT)
            text = image["text"]
            self.assertEqual(len(text), 318)
            for i in range(len(text)):
                body = bytearray(text)
                body[i] ^= 1
                with self.subTest(byte=i), self.assertRaises(ValueError):
                    decode_wide(body)

    def test_actual_avx512bw_and_tail(self):
        if not available():
            self.skipTest("AVX512F, AVX512BW and AVX2 required for this execution test")
        with TemporaryDirectory() as d:
            path = Path(d)/"build"
            build(path)
            add = c.CDLL(str(path/"wide512.so")).add_bytes
            add.argtypes = [c.c_void_p]*3 + [c.c_size_t]
            add.restype = c.c_size_t
            for n in (*range(514), 4095, 4096, 4097, 65535, 65536, 65537):
                data = bytes((253*k+17) & 255 for k in range(n+100))
                left = c.create_string_buffer(data, len(data))
                snapshot = left.raw
                for start in (3, 11):
                    # Same input allocation, either identical or partially overlapping.
                    out = c.create_string_buffer(b"Z"*(n+100), n+100)
                    i = n % 64
                    self.assertEqual(add(c.byref(left,3), c.byref(left,start), c.byref(out,i), n), n)
                    expected = bytes((data[3+k]+data[start+k]) & 255 for k in range(n))
                    self.assertEqual(out.raw, b"Z"*i + expected + b"Z"*(100-i))
                    self.assertEqual(snapshot, left.raw)
