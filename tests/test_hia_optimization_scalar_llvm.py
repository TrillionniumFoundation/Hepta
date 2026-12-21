"""Exercise the existing LLVM consumer of the v8/v9 scalar proof profile.

The tests keep original schema bytes, require a fresh optimization check, and
compare actual compiled results with Core execution. Cross-target objects are
built but never claimed to have executed. No returned-loan, word-memory or
whole-backend proof scope is added by these functional checks.

Native cases require an actual Clang 20+ GNU/Linux driver matching the measured
Linux x86-64 host. The availability guard below does not replace the backend's
version/target admission: an installed incompatible compiler fails that gate.
"""
from copy import deepcopy
import ctypes
from hashlib import sha256
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from hepta.hia_optimization import (
    DEFAULT_POLICY, SCALAR_CFG_PROFILE, build_optimized_native, fold_constants,
)
from hepta.hia_program import verify_program
from hepta.hia_program_llvm import emit_program_llvm
from hepta.hia_program_runtime import execute_program
from tests.test_hia_optimization_scalar_cfg import affine, scalar_calls, swapping_loop

try:
    import z3
except ImportError:
    z3 = None

CLANG = os.environ.get("CLANG", "clang")
TARGETS = ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
           "riscv64-unknown-linux-gnu")


class ModernLLVMEmissionTests(unittest.TestCase):
    def test_v8_v9_core_and_target_remain_bound_to_emitted_ir(self):
        for version in (8, 9):
            program = verify_program(scalar_calls(version))
            for target in TARGETS:
                with self.subTest(version=version, target=target):
                    ir = emit_program_llvm(program, target=target)
                    self.assertEqual(ir.core_sha256, program.sha256)
                    self.assertEqual(ir.input_sha256, program.input_sha256)
                    self.assertEqual(ir.target, target)
                    self.assertTrue(ir.profile.endswith(".v" + str(version)))


@unittest.skipUnless(z3 is not None and shutil.which(CLANG)
                     and platform.system() == "Linux"
                     and platform.machine().lower() in {"x86_64", "amd64"},
                     "Linux x86-64, pinned Z3 and actual Clang 20+ GNU/Linux are required")
class ModernLLVMConsumerTests(unittest.TestCase):
    def assert_bound(self, original, candidate, path, report, target):
        before, after = verify_program(original), verify_program(candidate)
        expected_ir = emit_program_llvm(after, target=target)
        proof, native = report["verification"], report["native"]
        self.assertEqual(proof["status"], "verified")
        self.assertEqual(proof["profile"], SCALAR_CFG_PROFILE)
        self.assertEqual(proof["base_sha256"], before.sha256)
        self.assertEqual(proof["candidate_sha256"], after.sha256)
        self.assertEqual(native["core_sha256"], after.sha256)
        self.assertEqual(native["input_sha256"], after.input_sha256)
        self.assertEqual(native["profile"], expected_ir.profile)
        self.assertEqual(native["llvm_ir_sha256"], expected_ir.sha256)
        self.assertEqual(native["target"], target)
        self.assertEqual(native["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertTrue(report["claims"]["final_artifact_bound"])
        self.assertFalse(report["claims"]["backend_refinement_proved"])
        self.assertFalse(native["claims"]["cross_target_execution_qualified"])

    def test_signed_unsigned_and_call_dag_shared_objects_execute(self):
        for version in (8, 9):
            cases = [
                (affine(version, "i32"), [ctypes.c_int32], ctypes.c_int32,
                 [[-(1 << 31)], [-42], [0], [(1 << 31) - 1]]),
                (affine(version, "u64"), [ctypes.c_uint64], ctypes.c_uint64,
                 [[0], [1], [(1 << 64) - 43], [(1 << 64) - 1]]),
                (scalar_calls(version), [ctypes.c_uint32, ctypes.c_uint32],
                 ctypes.c_uint32, [[0, 0], [17, 29], [123456, 7]]),
            ]
            for original, parameters, result, arguments in cases:
                candidate, _ = fold_constants(original)
                with self.subTest(version=version, parameters=parameters), \
                        tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "candidate.so"
                    report = build_optimized_native(original, candidate, path, clang=CLANG)
                    self.assert_bound(original, candidate, path, report, TARGETS[0])
                    fn = ctypes.CDLL(str(path)).calculate
                    fn.argtypes, fn.restype = parameters, result
                    for args in arguments:
                        expected = execute_program(original, "calculate", args)["result"]
                        self.assertEqual(fn(*args), expected)

    def test_loop_edge_values_survive_actual_llvm_phi_lowering(self):
        for version in (8, 9):
            original = swapping_loop(version)
            fn = original["functions"][0]
            fn["returns"], fn["return_loans"] = ["u32"], [None]
            fn["blocks"][-1]["term"]["values"] = ["answer_left"]
            candidate = deepcopy(original)
            candidate["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "loop.so"
                report = build_optimized_native(original, candidate, path, clang=CLANG)
                self.assert_bound(original, candidate, path, report, TARGETS[0])
                function = ctypes.CDLL(str(path)).swap
                function.argtypes, function.restype = [ctypes.c_uint32] * 3, ctypes.c_uint32
                for count in (0, 1, 2, 7):
                    args = [count, 17, 29]
                    self.assertEqual(function(*args), execute_program(original, "swap", args)["result"])

    def test_aarch64_and_riscv_objects_bind_the_modern_proved_core(self):
        for version in (8, 9):
            original = affine(version)
            candidate, _ = fold_constants(original)
            for target in TARGETS[1:]:
                with self.subTest(version=version, target=target), \
                        tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "candidate.o"
                    report = build_optimized_native(original, candidate, path, clang=CLANG,
                        kind="object", policy={**DEFAULT_POLICY, "target": target})
                    self.assert_bound(original, candidate, path, report, target)
                    self.assertEqual(path.read_bytes()[:4], b"\x7fELF")
                    self.assertTrue(report["native"]["cross_target_compilation"])


if __name__ == "__main__":
    unittest.main()
