"""Explicit Agent choices through the independent final ELF proof."""
import ctypes
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_optimization as opt
from hepta import hia_program_native as backend
from hepta import hia_safe_core as safe
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_direct

FIXTURE = Path(__file__).resolve().parents[1] / "benchmarks/hia_checked_plan"
AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") and importlib.util.find_spec("z3"))


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and the pinned solver required")
class CheckedPlanTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.dest = Path(root.name) / "program.so"
        source = (FIXTURE / "minimum.hepta").read_bytes()
        self.candidate = assemble_program(source)
        self.base = assemble_program(source.replace(b"compare.lt(x,y)", b"compare.gt(y,x)"))
        self.plan = json.loads((FIXTURE / "plan.json").read_bytes())

    def build(self, **kw):
        options = dict(kind="shared", machine_validation="safe-core", machine_plan=self.plan)
        return build_optimized_core_direct(self.base, self.candidate, self.dest, **{**options, **kw})

    def assert_clean(self):
        self.assertEqual(list(self.dest.parent.iterdir()), [])

    def test_rewrite_and_explicit_choices_prove_exact_bytes_after_caller_mutation(self):
        expected = backend.emit_program_machine(self.candidate, machine_plan=self.plan)
        self.assertNotEqual(expected.text_bytes, backend.emit_program_machine(self.candidate).text_bytes)
        original = opt.require_verified

        def prove(*args):
            self.plan["value_registers"]["calculate"]["x"] = "r9"
            return original(*args)

        with patch.object(opt, "require_verified", side_effect=prove):
            result = self.build()
        binding = result["binding"]
        self.assertNotEqual(binding["base_core_sha256"], binding["candidate_core_sha256"])
        self.assertEqual(binding["machine_plan_sha256"], expected.machine_plan_sha256)
        self.assertEqual(binding["machine_plan_schema"], self.plan["schema"])
        self.assertEqual(binding["object_sha256"], expected.sha256)
        self.assertEqual(result["binding_sha256"], opt._digest(binding))
        self.assertEqual(result["native"]["machine_plan_sha256"], expected.machine_plan_sha256)
        proof = result["machine_validation"]
        self.assertEqual(proof["subject"]["final_image_sha256"], sha256(self.dest.read_bytes()).hexdigest())
        self.assertEqual(proof["subject"]["object_sha256"], expected.sha256)
        self.assertEqual([(row["name"], row["result"]) for row in proof["obligations"]],
                         list(safe.ARTIFACT_OBLIGATIONS))
        self.assertFalse(proof["checker"]["producer_reemission_used"])
        self.assertFalse(result["claims"]["performance_qualified"])
        function = ctypes.CDLL(str(self.dest)).calculate
        function.argtypes, function.restype = [ctypes.c_uint32] * 2, ctypes.c_uint32
        for x, y in [(0, 2**32 - 1), (2**32 - 1, 0), (9, 9), (2**31, 2**31 + 1)]:
            self.assertEqual(function(x, y), min(x, y))

    def test_no_implicit_downgrade_or_cross_core_plan(self):
        for options in ({"machine_validation": "none"}, {"kind": "object"},
                        {"machine_plan": {**self.plan, "core_sha256": self.base.sha256}},
                        {"machine_plan": {**self.plan, "value_registers": {"calculate": {"x": "r8", "y": "r8"}}}}):
            with self.subTest(options=options), self.assertRaises(opt.OptimizationRejected):
                self.build(**options)
            self.assert_clean()

    def test_unproved_rewrite_cannot_be_rescued_by_valid_plan(self):
        self.base = assemble_program((FIXTURE / "minimum.hepta").read_bytes().replace(b"compare.lt", b"compare.gt"))
        with self.assertRaisesRegex(opt.OptimizationRejected, "NOT_VERIFIED"):
            self.build()
        self.assert_clean()

    def test_missing_plan_binding_rejects_even_if_emitter_returns_valid_canonical_image(self):
        image = backend.emit_program_machine(self.candidate)
        with patch.object(backend, "emit_program_machine", return_value=image):
            with self.assertRaisesRegex(opt.OptimizationRejected, "DIRECT_BINDING"):
                self.build()
        self.assert_clean()

    def test_missing_compilation_plan_and_unknown_machine_result_do_not_publish(self):
        compile_image = backend.compile_program_machine

        def dropped(*args, **kwargs):
            return {**compile_image(*args, **kwargs), "machine_plan_sha256": None}

        with patch.object(backend, "compile_program_machine", side_effect=dropped):
            with self.assertRaisesRegex(opt.OptimizationRejected, "DIRECT_BINDING"):
                self.build()
        self.assert_clean()
        with patch.object(safe, "validate_safe_core_artifact", return_value={"status": "unknown"}):
            with self.assertRaisesRegex(opt.OptimizationRejected, "DIRECT_PROOF"):
                self.build()
        self.assert_clean()

    def test_no_plan_preserves_unplanned_receipt(self):
        result = self.build(machine_plan=None)
        self.assertIsNone(result["native"]["machine_plan_sha256"])
        self.assertNotIn("machine_plan_sha256", result["binding"])
        self.assertNotIn("machine_plan_schema", result["binding"])
