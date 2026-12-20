"""Source and report-contract checks; never compile, solve, load or time native code.

When reviewing this patch outside a Hepta checkout, set
HEPTA_SCALAR_TIMING_SOURCE to the read-only source export.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import ctypes
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("HEPTA_SCALAR_TIMING_SOURCE", str(ROOT))).resolve()
spec = importlib.util.spec_from_file_location(
    "hia_scalar_abi_timing_under_test", ROOT / "tools/qualify_hia_scalar_abi_timing.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def measurement(planned, pointer=4096, elapsed=200):
    return {"calls": planned["calls"], "warmup_calls": planned["warmup_calls"],
            "elapsed_ns": elapsed, "result": runner.expected_result(planned["initial"], planned["calls"]),
            "warmup_result": runner.expected_result(17, planned["warmup_calls"]),
            "entry_address": pointer}


def observed(planned, *, elapsed=200):
    return {**planned, "status": "observed", "entry_address": 4096,
            "timing_call_requested": True, "timing_result_observed": True,
            "pre_binding": {"test_mapping": "same-owner"}, "post_binding": {"test_mapping": "same-owner"},
            "measurement": measurement(planned, elapsed=elapsed)}


class ScalarABITimingSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guards = ExitStack()
        cls.addClassCleanup(cls.guards.close)
        for target in ("ctypes.CDLL", "subprocess.Popen"):
            cls.guards.enter_context(patch(target, side_effect=AssertionError("source tests must not start native work")))
        cls.api = runner.product_api(SOURCE)
        from hepta.hia_program_runtime import execute_program
        cls.execute_program = staticmethod(execute_program)
        for owner, name in ((cls.api.safe, "validate_safe_core_artifact"),
                            (cls.api.native, "compile_program_machine"),
                            (cls.api.leaf, "build_verified_scalar_leaf")):
            cls.guards.enter_context(patch.object(owner, name,
                side_effect=AssertionError("source tests must not invoke a compiler or proof solver")))

    def setUp(self):
        self.configuration = runner.protocol()
        self.planned = runner.schedule(self.configuration)

    def test_actual_core_forms_match_every_u8_input(self):
        for kind in ("add", "mul"):
            checked = self.api.program.verify_program(runner.core_document(kind))
            for value in range(256):
                result = self.execute_program(checked, "affine", [value])
                self.assertEqual(result["status"], "returned")
                self.assertEqual(result["result"], (3 * value + 1) & 255)

    def test_every_hia_plan_is_consumed_by_existing_source_emitter(self):
        sizes = {}
        for name, kind in runner.ARM_KINDS.items():
            if kind in {"rust", "cpp"}:
                continue
            checked = self.api.program.verify_program(runner.core_document(kind))
            plan = runner.plan_for(kind, checked, self.api)
            if kind.startswith("leaf"):
                image = self.api.leaf.emit_scalar_leaf(checked, machine_plan=plan)
                self.assertEqual(image.scalar_instruction_profile,
                    self.api.leaf.INSTRUCTION_PROFILE_V2 if kind == "leaf2" else None)
            else:
                if plan is not None:
                    self.api.plans.validate_plan(checked, plan)
                image = self.api.native.emit_program_machine(checked, machine_plan=plan)
            self.assertEqual(image.core_sha256, checked.sha256)
            self.assertTrue(image.object_bytes.startswith(b"\x7fELF"))
            self.assertGreater(len(image.text_bytes), 0)
            sizes[name] = len(image.text_bytes)
        self.assertEqual(len(sizes), 6)

    def test_cycle_oracle_matches_independent_repeated_evaluation(self):
        for initial in range(256):
            value = initial
            for _ in range(256):
                value = (3 * value + 1) & 255
            self.assertEqual(value, initial)
            for calls in (0, 1, 7, 255, 256, 257, 513):
                expected = initial
                for _ in range(calls):
                    expected = (3 * expected + 1) & 255
                self.assertEqual(runner.expected_result(initial, calls), expected)

    def test_frozen_schedule_contains_all_paired_arms(self):
        self.assertEqual(len(self.planned), 248)
        self.assertEqual([row["index"] for row in self.planned], list(range(248)))
        for trial in range(self.configuration["rounds"]):
            rows = self.planned[trial * 8:(trial + 1) * 8]
            self.assertEqual({row["arm"] for row in rows}, set(runner.ARM_KINDS))
            self.assertEqual([row["position"] for row in rows], list(range(8)))
            self.assertEqual({row["initial"] for row in rows}, {(trial * 7 + 5) & 255})
            self.assertEqual({row["calls"] for row in rows}, {2000000})
        self.assertEqual([row["arm"] for row in self.planned[:8]], list(runner.ARM_KINDS))
        arms = list(runner.ARM_KINDS)
        self.assertEqual([row["arm"] for row in self.planned[8:16]], (arms[1:] + arms[:1])[::-1])
        self.assertEqual(self.planned, runner.schedule(deepcopy(self.configuration)))

    def test_same_pointer_transaction_orders_both_observations(self):
        events, item = [], self.planned[0]

        def bind():
            events.append("bind")
            return {"owned_mapping": 73}

        def invoke(address, warmup, calls, initial):
            events.append(("call", address, warmup, calls, initial))
            return measurement(item, pointer=address)

        clock = iter((10, 50))
        row = runner.observe_sample(item, 8192, bind, invoke, clock=lambda: next(clock))
        self.assertEqual(events, ["bind", ("call", 8192, item["warmup_calls"], item["calls"], item["initial"]), "bind"])
        self.assertEqual(row["status"], "observed")
        self.assertEqual(row["sample_wall_ns"], 40)
        self.assertEqual(row["pre_binding"], row["post_binding"])
        self.assertTrue(row["timing_result_observed"])

    def test_failed_pre_observation_never_requests_timing(self):
        events = []

        def bind():
            events.append("bind")
            raise ValueError("fixture pre-observation unavailable")

        def invoke(*args):
            self.fail("a missing pre-observation must not request timing")

        row = runner.observe_sample(self.planned[0], 4096, bind, invoke)
        self.assertEqual(row["status"], "failed")
        self.assertEqual(events, ["bind", "bind"])
        self.assertFalse(row["timing_call_requested"])
        self.assertFalse(row["timing_result_observed"])
        self.assertIn("post_binding_error", row)

    def test_timing_exception_retains_post_observation_without_claiming_return(self):
        events = []

        def bind():
            events.append("bind")
            return {"owned_mapping": 73}

        def invoke(*args):
            events.append("call")
            raise RuntimeError("fixture timing return unavailable")

        row = runner.observe_sample(self.planned[0], 4096, bind, invoke)
        self.assertEqual(events, ["bind", "call", "bind"])
        self.assertEqual(row["status"], "failed")
        self.assertTrue(row["timing_call_requested"])
        self.assertFalse(row["timing_result_observed"])
        self.assertEqual(row["pre_binding"], row["post_binding"])

    def test_failed_post_observation_retains_returned_measurement(self):
        values, item = iter(({"owned_mapping": 73}, {"owned_mapping": 74})), self.planned[0]
        row = runner.observe_sample(item, 4096, lambda: next(values), lambda *args: measurement(item))
        self.assertEqual(row["status"], "failed")
        self.assertEqual(row["measurement"], measurement(item))
        self.assertTrue(row["timing_result_observed"])
        self.assertIn("post_binding_error", row)

    def test_pointer_or_result_mismatch_cannot_be_observed_sample(self):
        item = self.planned[0]
        for key, value in (("entry_address", 8192), ("result", 256), ("elapsed_ns", 0),
                           ("calls", item["calls"] - 1), ("warmup_result", True)):
            bad = measurement(item)
            bad[key] = value
            with self.subTest(key=key):
                row = runner.observe_sample(item, 4096, lambda: {"owned_mapping": 73}, lambda *args: bad)
                self.assertEqual(row["status"], "failed")
                self.assertEqual(row["measurement"], bad)
                self.assertEqual(row["pre_binding"], row["post_binding"])

    def test_collector_retains_missing_failed_and_invalid_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory)
            runner.save(checkpoint / "sample-0000.json", observed(self.planned[0]))
            runner.save(checkpoint / "sample-0001.json", {**self.planned[1], "status": "failed", "error": {"fixture": True}})
            wrong = observed(self.planned[2])
            wrong["initial"] += 1
            runner.save(checkpoint / "sample-0002.json", wrong)
            (checkpoint / "sample-0003.json").write_text("incomplete checkpoint")
            rows = runner.collect_samples(self.planned, checkpoint)
            self.assertEqual(len(rows), 248)
            self.assertEqual([row["status"] for row in rows[:5]],
                             ["observed", "failed", "invalid_record", "invalid_record", "not_run"])
            self.assertEqual(rows[1]["error"], {"fixture": True})
            result = runner.summarize(rows, self.configuration)
            self.assertFalse(result["complete"])
            self.assertEqual(result["planned_samples"], 248)
            self.assertEqual(result["observed_samples"], 1)
            self.assertIsNone(result["statistics"])
            self.assertFalse(result["performance_advantage_established"])

    def test_only_complete_ordered_valid_samples_produce_paired_statistics(self):
        rows = [observed(item, elapsed=1000 + list(runner.ARM_KINDS).index(item["arm"]) * 100)
                for item in self.planned]
        result = runner.summarize(rows, self.configuration)
        self.assertTrue(result["complete"])
        self.assertFalse(result["performance_advantage_established"])
        for arm in self.configuration["arms"]:
            for control, ratios in result["statistics"][arm]["ratios"].items():
                self.assertEqual(len(ratios["paired_round_ratios"]), 31)
                self.assertFalse(ratios["range_is_confidence_interval"])
                if arm == control:
                    self.assertEqual(ratios["median"], 1.0)
        variants = [rows[:-1], rows[::-1], [rows[0]] * len(rows), deepcopy(rows), deepcopy(rows)]
        variants[3][0]["measurement"]["calls"] -= 1
        variants[4][0]["post_binding"] = None
        for variant in variants:
            self.assertFalse(runner.summarize(variant, self.configuration)["complete"])
            self.assertIsNone(runner.summarize(variant, self.configuration)["statistics"])

    def test_preparation_freshly_checks_before_owning_callable(self):
        events, calls = [], []
        binding = {"object": "fixture-object", "final": "fixture-final"}
        proof = {"ok": True, "complete": True, "status": "smt_validated", "image_binding": binding,
                 "obligations": [{"name": name, "result": outcome, "expected": outcome}
                                 for name, outcome in self.api.safe.ARTIFACT_OBLIGATIONS]}

        class Function:
            def __call__(self, value):
                calls.append(value)
                return (3 * (value & 255) + 1) & 255

        function = Function()

        def validate(core, obj, final, **options):
            events.append("fresh-proof")
            self.assertEqual((obj, final), (b"fixture-object", b"fixture-final"))
            self.assertEqual(options["scalar_instruction_profile"], "fixture-explicit-leaf-policy")
            return proof

        @contextmanager
        def load(api, path, digest, symbol):
            events.append("load")
            self.assertEqual(symbol, "affine")
            try:
                yield b"fixture-final", 123, function
            finally:
                events.append("release")

        def bind(obj, final, symbol, descriptor, entry, **options):
            self.assertEqual(descriptor, 123)
            self.assertIs(entry, function)
            events.append("bind")
            return {"image_binding": binding, "owned_mapping": 123}

        api = SimpleNamespace(safe=SimpleNamespace(validate_safe_core_artifact=validate,
            ARTIFACT_OBLIGATIONS=self.api.safe.ARTIFACT_OBLIGATIONS),
            loaded=SimpleNamespace(bind_loaded_safe_core_artifact=bind))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            folder, checkpoint = output / "arms/hia_leaf_v2", output / "child"
            folder.mkdir(parents=True)
            checkpoint.mkdir()
            (folder / "final.so").write_bytes(b"fixture-final")
            (folder / "object.o").write_bytes(b"fixture-object")
            runner.save(folder / "core.json", runner.core_document("leaf2"))
            arm = {"arm": "hia_leaf_v2", "kind": "leaf2", "artifact_sha256": runner.file_hash(folder / "final.so"),
                   "object_sha256": runner.file_hash(folder / "object.o"),
                   "proof_options": {"artifact_layout": "fixture-leaf-layout",
                                     "scalar_instruction_profile": "fixture-explicit-leaf-policy"}}
            with patch.object(runner, "loaded_library", load), patch.object(ctypes, "cast", return_value=SimpleNamespace(value=4096)):
                with ExitStack() as stack:
                    owner = runner.prepare_loaded_arm(api, stack, output, arm, self.configuration, checkpoint)
                    self.assertIs(owner["function"], function)
                    self.assertEqual(events, ["fresh-proof", "load", "bind", "bind"])
                    self.assertEqual(len(calls), 1024)
                    self.assertEqual(len({value & 255 for value in calls}), 256)
                    self.assertEqual(owner["bind"]()["image_binding"], proof["image_binding"])
                self.assertEqual(events[-1], "release")
            record = json.loads((checkpoint / "hia_leaf_v2.preparation.json").read_bytes())
            self.assertEqual(record["status"], "prepared")
            self.assertTrue(record["fresh_proof_requested"])
            self.assertTrue(record["fresh_proof_validated"])
            self.assertEqual(record["proof_sha256"], runner.file_hash(checkpoint / "hia_leaf_v2.proof.json"))

    def test_incomplete_proof_prevents_loading_and_retains_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            folder, checkpoint = output / "arms/hia_mul_canonical", output / "child"
            folder.mkdir(parents=True)
            checkpoint.mkdir()
            (folder / "final.so").write_bytes(b"fixture-final")
            (folder / "object.o").write_bytes(b"fixture-object")
            runner.save(folder / "core.json", runner.core_document("mul"))
            arm = {"arm": "hia_mul_canonical", "kind": "mul", "artifact_sha256": runner.file_hash(folder / "final.so"),
                   "object_sha256": runner.file_hash(folder / "object.o"), "proof_options": {}}
            api = SimpleNamespace(safe=SimpleNamespace(ARTIFACT_OBLIGATIONS=self.api.safe.ARTIFACT_OBLIGATIONS,
                validate_safe_core_artifact=lambda *args, **kwargs: {"ok": False, "complete": False, "status": "unknown"}))
            with patch.object(runner, "loaded_library", side_effect=AssertionError("incomplete proof must never load")):
                with ExitStack() as stack, self.assertRaisesRegex(ValueError, "complete fresh"):
                    runner.prepare_loaded_arm(api, stack, output, arm, self.configuration, checkpoint)
            record = json.loads((checkpoint / "hia_mul_canonical.preparation.json").read_bytes())
            self.assertEqual(record["status"], "failed")
            self.assertTrue(record["fresh_proof_requested"])
            self.assertFalse(record["fresh_proof_validated"])
            self.assertIn("proof_wall_ns", record)
            self.assertTrue((checkpoint / "hia_mul_canonical.proof.json").is_file())

    def test_rust_and_cpp_controls_keep_their_finite_check_scope(self):
        for name, kind in (("rust_o3_lto", "rust"), ("cpp_gcc_o3_lto", "cpp")):
            calls = []

            class Function:
                def __call__(self, value):
                    calls.append(value)
                    return (3 * value + 1) & 255

            function = Function()

            @contextmanager
            def load(api, path, digest, symbol):
                yield b"fixture-control", 123, function

            def mapping(descriptor, symbols):
                self.assertEqual(descriptor, 123)
                self.assertIs(symbols["affine"], function)
                return {"owned_mapping": 123}

            api = SimpleNamespace(mapping=SimpleNamespace(verify_loaded_symbols=mapping))
            with self.subTest(arm=name), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                folder, checkpoint = output / "arms" / name, output / "child"
                folder.mkdir(parents=True)
                checkpoint.mkdir()
                (folder / "final.so").write_bytes(b"fixture-control")
                arm = {"arm": name, "kind": kind, "artifact_sha256": runner.file_hash(folder / "final.so")}
                with patch.object(runner, "loaded_library", load), patch.object(ctypes, "cast", return_value=SimpleNamespace(value=4096)):
                    with ExitStack() as stack:
                        owner = runner.prepare_loaded_arm(api, stack, output, arm, self.configuration, checkpoint)
                        bound = owner["bind"]()
                        self.assertFalse(bound["semantic_proof_performed"])
                        self.assertFalse(bound["complete_live_segment_observed"])
                        self.assertEqual(function.argtypes, [ctypes.c_uint8])
                        self.assertEqual(function.restype, ctypes.c_uint8)
                self.assertEqual(calls, list(range(256)))
                record = json.loads((checkpoint / (name + ".preparation.json")).read_bytes())
                self.assertFalse(record["fresh_proof_requested"])
                self.assertFalse(record["fresh_proof_validated"])
                self.assertEqual(record["correctness_cases"], 256)
                self.assertFalse((checkpoint / (name + ".proof.json")).exists())

    def test_parent_preflight_failure_preserves_all_build_and_sample_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            with patch.object(runner, "require_host", side_effect=ValueError("fixture unsupported host")):
                result = runner.run(SOURCE, output)
            self.assertEqual(result["status"], "failed")
            self.assertFalse(result["measurement_child_requested"])
            self.assertFalse(result["native_timing_return_observed"])
            self.assertFalse(result["functional_acceptance"])
            self.assertEqual(len(result["build_attempts"]), 8)
            self.assertEqual({row["status"] for row in result["build_attempts"]}, {"not_run"})
            self.assertEqual(len(result["samples"]), 248)
            self.assertEqual({row["status"] for row in result["samples"]}, {"not_run"})
            self.assertEqual(json.loads((output / "RESULT.json").read_bytes()), result)
            self.assertEqual(json.loads((output / "PLAN.json").read_bytes())["schedule"], self.planned)

    def test_evidence_output_must_be_new_and_outside_source_exports(self):
        with self.assertRaisesRegex(ValueError, "outside both"):
            runner.run(SOURCE, SOURCE / "not-created-timing-evidence")
        self.assertFalse((SOURCE / "not-created-timing-evidence").exists())
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileExistsError):
                runner.run(SOURCE, Path(directory))


if __name__ == "__main__":
    unittest.main()
