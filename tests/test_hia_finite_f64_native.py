"""Actual Linux x86-64 finite-F64 lowering, separate from VM/source tests."""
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
from tests.test_hia_finite_f64 import (ADD_CASES, MUL_CASES, MAX_FINITE,
    readout_fixtures, scalar_program)
from tools.generate_hia_f64_readout import document as readout_document

ROOT = Path(__file__).resolve().parents[1]
SUPPORTED = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("cc") is not None and shutil.which("ld") is not None)
# This independent C helper only observes/restores the hardware control word.
# It contains no floating calculation, expected result or HIA opcode lowering.
MXCSR_SOURCE = r"""
#include <stdint.h>
#include <xmmintrin.h>
typedef uint64_t (*binary_bits)(uint64_t,uint64_t);
uint64_t invoke_controlled(binary_bits fn, uint64_t a, uint64_t b,
                           uint32_t requested, uint32_t *after) {
    uint32_t saved = _mm_getcsr();
    _mm_setcsr(requested);
    uint64_t result = fn(a,b);
    *after = _mm_getcsr();
    _mm_setcsr(saved);
    return result;
}
"""
TRAP_CHILD = r"""
import ctypes,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
library=ctypes.CDLL(sys.argv[1]); control=ctypes.CDLL(sys.argv[2])
fn=getattr(library,sys.argv[3])
fn.argtypes=[ctypes.c_uint64,ctypes.c_uint64];fn.restype=ctypes.c_uint64
invoke=control.invoke_controlled
invoke.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,
                 ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
invoke.restype=ctypes.c_uint64
after=ctypes.c_uint32()
invoke(ctypes.cast(fn,ctypes.c_void_p),int(sys.argv[4]),int(sys.argv[5]),
       int(sys.argv[6]),ctypes.byref(after))
raise SystemExit("expected native rejection did not occur")
"""


@unittest.skipUnless(SUPPORTED, "Linux x86-64, cc and ld required; skip is not native qualification")
class FiniteF64NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-finite-f64-native-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.scalar_path = cls.directory / "scalar.so"
        cls.scalar_receipt = build_program_machine(scalar_program(), cls.scalar_path, linker="ld")
        cls.scalar = ctypes.CDLL(str(cls.scalar_path))
        cls.readout_path = cls.directory / "readout.so"
        cls.readout_receipt = build_program_machine(readout_document(), cls.readout_path,
            linker="ld", foreign_buffer_exports=(("f0", 1424),))
        cls.readout = ctypes.CDLL(str(cls.readout_path))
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

    def test_native_known_bits_gradual_underflow_and_exact_mxcsr_preservation(self):
        self.assertEqual(self.scalar_receipt["profile"],
                         "hepta.hia.program.direct-linux-x86_64-finite-f64-rne.v10")
        for mode in (0x1f80, 0x1f95, 0x1fbf):
            for name, cases in (("add", ADD_CASES), ("mul", MUL_CASES)):
                for a, z, expected in cases:
                    with self.subTest(mode=hex(mode), op=name, a=hex(a), z=hex(z)):
                        self.assertEqual(self.call(name, a, z, mode), expected)

    def test_native_nonfinite_overflow_and_incompatible_control_refuse_without_fallback(self):
        cases = [("copy", 0x7ff8000000000001, 0, 0x1f80),
                 ("add", MAX_FINITE, MAX_FINITE, 0x1f80),
                 ("mul", MAX_FINITE, 0x4000000000000000, 0x1f80)]
        cases += [("add", 0x3ff0000000000000, 0x3ff0000000000000, value)
                  for value in (0x3f80, 0x9f80, 0x1fc0, 0x1f00)]
        for index, (name, a, z, control) in enumerate(cases):
            result = subprocess.run([sys.executable, "-B", "-E", "-s", "-c", TRAP_CHILD,
                str(self.scalar_path), str(self.control_path), name, str(a), str(z), str(control)],
                cwd=ROOT, capture_output=True, timeout=10)
            with self.subTest(case=index):
                self.assertEqual(result.returncode, -signal.SIGABRT, result.stdout + result.stderr)

    def test_native_bias_first_feature_major_readout_and_size_refusal_keep_canaries(self):
        self.assertEqual(self.readout_receipt["profile"],
                         "hepta.hia.program.direct-linux-x86_64-borrowed-finite-f64-rne.v10")
        fn = self.readout.f0
        fn.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 3
        fn.restype = ctypes.c_uint64
        for name, payload, expected in readout_fixtures():
            source = ctypes.create_string_buffer(b"S" + payload + b"s", len(payload) + 2)
            output = ctypes.create_string_buffer(b"O" + b"\xa5" * 80 + b"o", 82)
            scratch = ctypes.create_string_buffer(b"Ww", 2)
            observed = fn(ctypes.addressof(source) + 1, len(payload),
                          ctypes.addressof(output) + 1, 80, ctypes.addressof(scratch) + 1, 0)
            with self.subTest(case=name):
                self.assertEqual(observed, 0)
                self.assertEqual(source.raw, b"S" + payload + b"s")
                self.assertEqual(output.raw, b"O" + b"".join(x.to_bytes(8, "little") for x in expected) + b"o")
                self.assertEqual(scratch.raw, b"Ww")
        payload = readout_fixtures()[0][1]
        source = ctypes.create_string_buffer(payload, len(payload))
        output = ctypes.create_string_buffer(b"\xa5" * 80, 80)
        scratch = ctypes.create_string_buffer(b"x", 1)
        observed = fn(source, len(payload) - 1, output, 80, scratch, 0)
        self.assertEqual(observed, 1)
        self.assertEqual(output.raw, b"\xa5" * 80)


if __name__ == "__main__":
    unittest.main()
