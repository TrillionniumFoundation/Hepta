"""Source controls for the separately registered actual-producer experiment.

Fixture builders below test routing and fail-closed bookkeeping only. They are
never accepted as native execution, timing or profitability evidence.
"""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import qualify_hia_native_leaf_reuse_timing as runner


class NativeLeafReuseTimingSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guards = ExitStack()
        cls.addClassCleanup(cls.guards.close)
        for target in ("ctypes.CDLL", "subprocess.Popen"):
            cls.guards.enter_context(patch(target, side_effect=AssertionError("source control requested native work")))
        cls.api = runner.common.product_api(runner.ROOT)
        cls.guards.enter_context(patch.object(cls.api.safe, "validate_safe_core_artifact",
            side_effect=AssertionError("source control requested a solver")))

    def test_original_experiments_and_common_loop_are_unchanged(self):
        expected = {
            "tools/qualify_hia_scalar_abi_reuse_timing.py": "893b2dfeed61c8ca54f76dcdc32d40bd51c1940f19a57840a91d8cf2bfef0079",
            "benchmarks/hia_scalar_abi_reuse/PROTOCOL.json": "0667ca0b06cbc21ff4e34995a98611872ddb911e7598e6aabcc75c6910317109",
            "tools/qualify_hia_scalar_abi_timing.py": "2b467368875b0741095b0ea7f2d8123f292674aa6fb3a2deb93b65edf4f57b7a",
            "benchmarks/hia_scalar_abi_timing/PROTOCOL.json": "1d9b20c4b67a0a214d5a74fbd94c2107c27dde2edb36a1cfb13db71b1ebd8b4a",
            "benchmarks/hia_scalar_abi_timing/driver.c": "db25a9bfc68c971e1ec6cd6235659e1efa2056181da767cd257e35a8fc7f2ff3",
        }
        for name, digest in expected.items():
            self.assertEqual(runner.common.file_hash(runner.ROOT / name), digest)
        identity = runner.implementation_identity()
        self.assertEqual(identity["driver_sha256"], expected["benchmarks/hia_scalar_abi_timing/driver.c"])
        self.assertIn("tools/build_hia_scalar_leaf_reuse_native.py", identity["files"])
        with patch.object(runner.retained, "__file__", str(runner.ROOT / "unregistered.py")):
            with self.assertRaisesRegex(ValueError, "mixed timing helper"):
                runner.implementation_identity()

    def test_fixed_schedule_retains_all_155_slots_and_original_budgets(self):
        configuration = runner.protocol()
        rows = runner.common.schedule(configuration)
        self.assertEqual(len(rows), 155)
        self.assertEqual([row["index"] for row in rows], list(range(155)))
        self.assertEqual(configuration["producer_build_timeout_seconds"], 60)
        for trial in range(31):
            group = rows[trial * 5:(trial + 1) * 5]
            self.assertEqual({row["arm"] for row in group}, set(runner.ARM_KINDS))
            self.assertEqual({row["initial"] for row in group}, {(trial * 7 + 5) & 255})
            self.assertEqual({row["calls"] for row in group}, {2000000})
        original = runner.retained.protocol()
        for key in ("build_timeout_seconds", "proof_timeout_ms", "child_timeout_seconds",
                    "total_timeout_seconds", "cpp_flags", "rust_flags", "loop_flags"):
            self.assertEqual(configuration[key], original[key])

    def test_native_and_hosted_v3_share_explicit_primitive_v8_core_and_plan(self):
        checked = self.api.program.verify_program(runner.core_document())
        self.assertEqual(checked.as_dict()["schema"], "hepta.hia.program.v8")
        native = runner.leaf_plan("leaf3_native", checked, self.api)
        hosted = runner.leaf_plan("leaf3", checked, self.api)
        self.assertEqual(native, hosted)
        self.assertEqual(native["operand_reuse"], {"product": "copy_lhs", "answer": "reuse_dying_lhs"})
        with self.assertRaisesRegex(ValueError, "unknown native timing"):
            runner.leaf_plan("unselected", checked, self.api)

    def test_both_selection_entries_call_actual_constructor_with_explicit_delivery(self):
        preflight, producer_module, _ = runner.native_modules()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); output = root / "evidence"
            output.mkdir(); (output / "commands").mkdir()
            compiler, cold = root / "compiler.bin", root / "cold.json"
            compiler.write_bytes(b"source-control compiler; never executed")
            cold.write_bytes(b"source-control cold; not qualification evidence")
            source_map = {"source-control-only": "a" * 64}
            constructor_calls = []

            def selection_fixture(manifest, pin):
                self.assertEqual(runner.common.file_hash(manifest), pin)
                constructor_calls.append((str(manifest), pin))
                return SimpleNamespace(sha256=pin, check=lambda: None, value={
                    "executable_sha256": "b" * 64, "image_sha256": "c" * 64,
                    "source_sha256": source_map, "compiler_sha256": runner.common.file_hash(compiler),
                    "cold_report_sha256": runner.common.file_hash(cold)})

            def build_fixture(api, argv, command_directory, name, timeout, deadline):
                self.assertEqual(name, "native-producer-build")
                self.assertEqual(timeout, 60)
                self.assertIn(str(runner.ROOT / "tools/build_hia_scalar_leaf_reuse_native.py"), argv)
                producer_dir = output / "producer"; producer_dir.mkdir()
                manifest = producer_dir / "producer-manifest.json"
                manifest.write_bytes(b"source-control selection; never native")
                runner.common.save(producer_dir / "build.json", {
                    "schema": "hepta.hia.native-scalar-leaf-producer-build.v3",
                    "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
                    "compiler_sha256": runner.common.file_hash(compiler),
                    "cold_report_sha256": runner.common.file_hash(cold),
                    "producer_manifest_sha256": runner.common.file_hash(manifest),
                    "claims": {"native_instruction_and_elf_producer": True, "python_emitter_used": False,
                        "python_register_allocator_used": False, "external_linker_used": False}})

            # Keep the real class and its keyword-only API. Only external bytes
            # and native construction are fixtures, so omitting DELIVERY fails.
            with patch.object(preflight, "admit_cold_build", return_value=source_map), \
                 patch.object(producer_module, "_Selection", side_effect=selection_fixture), \
                 patch.object(runner.common, "command", side_effect=build_fixture):
                selected = runner.prepare_native_producer(self.api, output, runner.protocol(),
                    compiler, cold, time.monotonic() + 60)
                actual = runner.check_native_selection(selected)
                self.assertIs(type(actual), producer_module.SelfhostLeafReuseProducer)
                self.assertEqual(actual.delivery_profile, producer_module.DELIVERY)
                self.assertIsNone(actual.execution_profile)
                self.assertEqual(selected["description"]["delivery_profile"], producer_module.DELIVERY)
                self.assertEqual(len(constructor_calls), 3)

    def _native_fixture(self, *, rejected_claim=None, failure=None):
        selection = {"manifest": {"path": "/source-control-only/manifest.json", "sha256": "a" * 64},
                     "description": {"source_control_fixture": True}}
        calls = []

        def build(document, output, **kwargs):
            calls.append((document, output, kwargs))
            if failure:
                raise failure
            Path(output).write_bytes(b"source-control linked bytes; never executed")
            obj = b"source-control object bytes; never executed"
            claims = {"native_compiler_executed": True, "python_emitter_used": False,
                      "python_register_allocator_used": False, "fallback_used": False}
            if rejected_claim:
                claims[rejected_claim] = True
            return {"claims": claims, "producer": selection["description"],
                    "object_bytes_hex": obj.hex(), "object_sha256": runner.common.digest_bytes(obj),
                    "artifact_sha256": runner.common.file_hash(output), "machine_text_bytes": 29,
                    "machine_text_sha256": "b" * 64,
                    "scalar_instruction_profile": self.api.leaf.INSTRUCTION_PROFILE_V3}

        return selection, SimpleNamespace(build_verified_native_scalar_leaf_reuse=build), calls

    def _run_fixture(self, folder, selection, builder):
        with patch.object(runner, "check_native_selection"), \
             patch.object(runner, "native_modules", return_value=(None, None, builder)), \
             patch.object(self.api.leaf, "emit_scalar_leaf", side_effect=AssertionError("native arm used hosted emitter")), \
             patch.object(self.api.leaf, "build_verified_scalar_leaf", side_effect=AssertionError("native arm used hosted builder")):
            return runner.build_leaf("hia_native_leaf_v3", self.api, folder, runner.protocol(),
                                     {"linker": {"path": "/source-control-only/ld"}},
                                     time.monotonic() + 60, native_selection=selection)

    def test_native_routing_preserves_captured_object_and_has_no_hosted_call(self):
        selection, builder, calls = self._native_fixture()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory); (folder / "arms").mkdir()
            result = self._run_fixture(folder, selection, builder)
            self.assertEqual(result["producer_mode"], "actual_hia_native_v3")
            self.assertEqual(len(calls), 1)
            document, _, options = calls[0]
            self.assertEqual(document["schema"], "hepta.hia.program.v8")
            self.assertEqual(options["manifest_sha256"], selection["manifest"]["sha256"])
            self.assertEqual(options["timeout_ms"], 15000)
            self.assertLessEqual(options["timeout_seconds"], 60)
            self.assertEqual(result["object_sha256"], runner.common.file_hash(folder / "arms/hia_native_leaf_v3/object.o"))

    def test_native_failure_and_contradictory_ownership_do_not_fall_back(self):
        for changed in (None, "python_emitter_used", "python_register_allocator_used", "fallback_used"):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as directory:
                folder = Path(directory); (folder / "arms").mkdir()
                selection, builder, calls = self._native_fixture(
                    rejected_claim=changed, failure=ValueError("original native failure") if changed is None else None)
                with self.assertRaises(ValueError):
                    self._run_fixture(folder, selection, builder)
                self.assertEqual(len(calls), 1)
                record = json.loads((folder / "arms/hia_native_leaf_v3/BUILD.json").read_text())
                self.assertEqual(record["status"], "failed")
                self.assertFalse((folder / "arms/hia_native_leaf_v3/object.o").exists())

    def test_paired_comparisons_require_every_original_observation(self):
        configuration, rows = runner.protocol(), []
        for planned in runner.common.schedule(configuration):
            elapsed = 100 if planned["arm"] == "hia_native_leaf_v3" else 200
            rows.append({**planned, "status": "observed", "entry_address": 4096,
                         "timing_call_requested": True, "timing_result_observed": True,
                         "pre_binding": {"fixture_owner": 1}, "post_binding": {"fixture_owner": 1},
                         "measurement": {"calls": planned["calls"], "warmup_calls": planned["warmup_calls"],
                             "elapsed_ns": elapsed, "entry_address": 4096,
                             "result": runner.common.expected_result(planned["initial"], planned["calls"]),
                             "warmup_result": runner.common.expected_result(17, planned["warmup_calls"])}})
        result = runner.summarize(rows, configuration)
        self.assertTrue(result["complete"])
        self.assertEqual(set(result["native_comparisons"]), set(configuration["arms"][1:]))
        for value in result["native_comparisons"].values():
            self.assertEqual(value["paired_round_ratios"], [0.5] * 31)
            self.assertFalse(value["range_is_confidence_interval"])
        self.assertFalse(result["performance_advantage_established"])
        changed = deepcopy(rows); changed[0]["measurement"]["entry_address"] = 8192
        for incomplete in (rows[:-1], rows[::-1], changed):
            self.assertFalse(runner.summarize(incomplete, configuration)["complete"])
            self.assertIsNone(runner.summarize(incomplete, configuration)["native_comparisons"])

    def test_preflight_failure_preserves_all_unrun_arms_and_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            with patch.object(runner.common, "require_host", side_effect=ValueError("fixture preflight failure")):
                result = runner.run(runner.ROOT, output, compiler=Path(directory) / "absent.bin",
                                    cold_report=Path(directory) / "absent.json")
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["native_producer_build_attempt"], {"status": "not_run"})
            self.assertEqual(len(result["build_attempts"]), 5)
            self.assertEqual(len(result["samples"]), 155)
            self.assertEqual({row["status"] for row in result["samples"]}, {"not_run"})
            self.assertFalse(result["functional_acceptance"])
            self.assertFalse(result["measurement_child_requested"])
            self.assertFalse(result["native_timing_return_observed"])
            self.assertEqual(json.loads((output / "RESULT.json").read_text()), result)

    def test_complete_source_contract_includes_new_runner_protocol_and_controls(self):
        from tools.hia_selfhost_contract import bootstrap_source_files
        actual = set(bootstrap_source_files())
        self.assertTrue({"tools/qualify_hia_native_leaf_reuse_timing.py",
                         "tests/test_hia_native_leaf_reuse_timing.py",
                         "benchmarks/hia_native_leaf_reuse_timing/PROTOCOL.json",
                         "benchmarks/hia_native_leaf_reuse_timing/README.md"} <= actual)


if __name__ == "__main__":
    unittest.main()
