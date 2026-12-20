"""Source controls for the separately registered four-arm reuse experiment."""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_scalar_abi_reuse_timing as runner


class ScalarABIReuseTimingSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guards = ExitStack()
        cls.addClassCleanup(cls.guards.close)
        for target in ("ctypes.CDLL", "subprocess.Popen"):
            cls.guards.enter_context(patch(target, side_effect=AssertionError("source control requested native work")))
        cls.api = runner.common.product_api(runner.ROOT)
        for owner, name in ((cls.api.safe, "validate_safe_core_artifact"),
                            (cls.api.leaf, "build_verified_scalar_leaf")):
            cls.guards.enter_context(patch.object(owner, name,
                side_effect=AssertionError("source control requested compiler or solver")))

    def test_original_protocol_runner_and_loop_are_unchanged(self):
        expected = {
            "tools/qualify_hia_scalar_abi_timing.py": "2b467368875b0741095b0ea7f2d8123f292674aa6fb3a2deb93b65edf4f57b7a",
            "benchmarks/hia_scalar_abi_timing/PROTOCOL.json": "1d9b20c4b67a0a214d5a74fbd94c2107c27dde2edb36a1cfb13db71b1ebd8b4a",
            "benchmarks/hia_scalar_abi_timing/driver.c": "db25a9bfc68c971e1ec6cd6235659e1efa2056181da767cd257e35a8fc7f2ff3",
        }
        for name, digest in expected.items():
            self.assertEqual(runner.common.file_hash(runner.ROOT / name), digest)
        self.assertEqual(runner.common.file_hash(runner.ASSETS / "driver.c"),
                         expected["benchmarks/hia_scalar_abi_timing/driver.c"])
        identity = runner.implementation_identity()
        self.assertEqual(identity["common_runner_sha256"], expected["tools/qualify_hia_scalar_abi_timing.py"])
        self.assertEqual(identity["runner_sha256"], runner.common.file_hash(runner.__file__))
        with patch.object(runner.common, "__file__", str(runner.ROOT / "unregistered-common.py")):
            with self.assertRaisesRegex(ValueError, "mixed common"):
                runner.implementation_identity()

    def test_distinct_protocol_has_all_124_fixed_slots(self):
        configuration = runner.protocol()
        rows = runner.common.schedule(configuration)
        self.assertEqual(len(rows), 124)
        self.assertEqual([row["index"] for row in rows], list(range(124)))
        self.assertNotEqual(configuration["schema"], runner.common.protocol()["schema"])
        for trial in range(31):
            group = rows[trial * 4:(trial + 1) * 4]
            self.assertEqual({row["arm"] for row in group}, set(runner.ARM_KINDS))
            self.assertEqual({row["initial"] for row in group}, {(trial * 7 + 5) & 255})
            self.assertEqual({row["calls"] for row in group}, {2000000})

    def test_plans_only_change_explicit_reuse_and_abi_placement(self):
        checked = self.api.program.verify_program(runner.common.core_document("leaf2"))
        v2 = runner.leaf_plan("leaf2", checked, self.api)
        v3 = runner.leaf_plan("leaf3", checked, self.api)
        self.assertEqual(v2["constant_forms"], v3["constant_forms"])
        self.assertEqual(v2["operation_forms"], v3["operation_forms"])
        self.assertEqual(v2["core_sha256"], v3["core_sha256"])
        self.assertEqual(v3["operand_reuse"], {"product": "copy_lhs", "answer": "reuse_dying_lhs"})
        images = [self.api.leaf.emit_scalar_leaf(checked, machine_plan=plan) for plan in (v2, v3)]
        self.assertEqual([len(image.text_bytes) for image in images], [38, 29])
        self.assertEqual(images[0].scalar_instruction_profile, self.api.leaf.INSTRUCTION_PROFILE_V2)
        self.assertEqual(images[1].scalar_instruction_profile, self.api.leaf.INSTRUCTION_PROFILE_V3)

    def test_primary_paired_result_requires_complete_registered_samples(self):
        configuration = runner.protocol()
        rows = []
        for planned in runner.common.schedule(configuration):
            elapsed = 100 if planned["arm"] == "hia_leaf_v3" else 200
            rows.append({**planned, "status": "observed", "entry_address": 4096,
                         "timing_call_requested": True, "timing_result_observed": True,
                         "pre_binding": {"fixture_owner": 1}, "post_binding": {"fixture_owner": 1},
                         "measurement": {"calls": planned["calls"], "warmup_calls": planned["warmup_calls"],
                            "elapsed_ns": elapsed, "entry_address": 4096,
                            "result": runner.common.expected_result(planned["initial"], planned["calls"]),
                            "warmup_result": runner.common.expected_result(17, planned["warmup_calls"])}})
        result = runner.summarize(rows, configuration)
        self.assertTrue(result["complete"])
        self.assertEqual(result["reuse_vs_baseline"]["paired_round_ratios"], [0.5] * 31)
        self.assertEqual(result["reuse_vs_baseline"]["median"], 0.5)
        self.assertFalse(result["performance_advantage_established"])
        self.assertFalse(result["reuse_vs_baseline"]["range_is_confidence_interval"])
        changed = deepcopy(rows); changed[0]["measurement"]["entry_address"] = 8192
        for invalid in (rows[:-1], rows[::-1], changed):
            self.assertFalse(runner.summarize(invalid, configuration)["complete"])
            self.assertIsNone(runner.summarize(invalid, configuration)["reuse_vs_baseline"])

    def test_preparation_failure_keeps_every_arm_and_sample_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "new-evidence"
            with patch.object(runner.common, "require_host", side_effect=ValueError("fixture preflight failure")):
                result = runner.run(runner.ROOT, output)
            self.assertEqual(result["status"], "failed")
            self.assertFalse(result["functional_acceptance"])
            self.assertFalse(result["measurement_child_requested"])
            self.assertFalse(result["native_timing_return_observed"])
            self.assertEqual(len(result["build_attempts"]), 4)
            self.assertEqual(len(result["samples"]), 124)
            self.assertEqual({row["status"] for row in result["samples"]}, {"not_run"})
            self.assertIsNone(result["summary"]["reuse_vs_baseline"])
            self.assertEqual(json.loads((output / "RESULT.json").read_bytes()), result)


if __name__ == "__main__":
    unittest.main()
