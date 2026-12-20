"""Direct x86-64 v11 div/sqrt; skipped tests are not native qualification."""
from __future__ import annotations

import ctypes
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_program_native import build_program_machine
from tests.test_hia_finite_f64 import MAX_FINITE
from tests.test_hia_finite_f64_divsqrt import DIV_CASES, SQRT_CASES, scalar_program
from tests.test_hia_finite_f64_native import MXCSR_SOURCE, TRAP_CHILD

ROOT = Path(__file__).resolve().parents[1]
SUPPORTED = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("cc") is not None and shutil.which("ld") is not None)


@unittest.skipUnless(SUPPORTED, "Linux x86-64, cc and ld required; skip is not native qualification")
class FiniteF64DivSqrtNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-finite-f64-divsqrt-native-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.scalar_path = cls.directory / "scalar.so"
        cls.scalar_receipt = build_program_machine(scalar_program(), cls.scalar_path, linker="ld")
        cls.scalar = ctypes.CDLL(str(cls.scalar_path))
        helper = cls.directory / "mxcsr.c"
        helper.write_text(MXCSR_SOURCE)
        cls.control_path = cls.directory / "mxcsr.so"
        built = subprocess.run([shutil.which("cc"), "-std=c11", "-O2", "-shared", "-fPIC",
            str(helper), "-o", str(cls.control_path)], cwd=ROOT,
            capture_output=True, text=True, timeout=15)
        if built.returncode:
            raise RuntimeError(built.stdout + built.stderr)
        cls.control = ctypes.CDLL(str(cls.control_path))
        cls.invoke = cls.control.invoke_controlled
        cls.invoke.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64,
                              ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
        cls.invoke.restype = ctypes.c_uint64

    def call(self, name, a, z, control=0x1f80):
        fn = getattr(self.scalar, name)
        fn.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        fn.restype = ctypes.c_uint64
        after = ctypes.c_uint32()
        value = self.invoke(ctypes.cast(fn, ctypes.c_void_p), a, z, control, ctypes.byref(after))
        self.assertEqual(after.value, control, "caller MXCSR flags and controls must both survive")
        return value

    def test_native_bits_underflow_and_original_control_word_preserved(self):
        self.assertEqual(self.scalar_receipt["profile"],
                         "hepta.hia.program.direct-linux-x86_64-finite-f64-div-sqrt-rne.v11")
        for control in (0x1f80, 0x1f95, 0x1fbf):
            for a, z, expected in DIV_CASES:
                with self.subTest(control=hex(control), op="div", a=hex(a), z=hex(z)):
                    self.assertEqual(self.call("div", a, z, control), expected)
            for word, expected in SQRT_CASES:
                with self.subTest(control=hex(control), op="sqrt", word=hex(word)):
                    self.assertEqual(self.call("sqrt", word, 0, control), expected)

    def test_native_domains_and_incompatible_control_refuse(self):
        cases = [("div", 0x3ff0000000000000, 0, 0x1f80),
                 ("div", MAX_FINITE, 0x3fe0000000000000, 0x1f80),
                 ("sqrt", 0xbff0000000000000, 0, 0x1f80),
                 ("sqrt", 0x7ff8000000000001, 0, 0x1f80)]
        cases += [("div", 0x3ff0000000000000, 0x3ff0000000000000, value)
                  for value in (0x3f80, 0x9f80, 0x1fc0, 0x1f00)]
        for index, (name, a, z, control) in enumerate(cases):
            result = subprocess.run([sys.executable, "-B", "-E", "-s", "-c", TRAP_CHILD,
                str(self.scalar_path), str(self.control_path), name, str(a), str(z), str(control)],
                cwd=ROOT, capture_output=True, timeout=10)
            with self.subTest(case=index):
                self.assertEqual(result.returncode, -signal.SIGABRT, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
