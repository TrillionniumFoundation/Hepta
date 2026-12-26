"""Original Hepta 13e440159 generation tests, plus external v97 identity checks.

Optional --baseline-root exercises the frozen checkout without native calls.
"""
from copy import deepcopy
import importlib.util
import os
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory

import ast
from hashlib import sha256
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "hia_v9_generation_experiment",
    ROOT / "run_v97.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


class GenerationProtocolTests(unittest.TestCase):
    def owner(self, interrupted=False):
        return {"status": "QUALIFICATION_FAILED" if interrupted else "OWNED_PROCESS_COMPLETED",
                "returncode": -15 if interrupted else 0, "supervisor_returncode": 1 if interrupted else 0,
                "timed_out": False, "exit_observed_before_deadline": True,
                "qualification_seconds": 20, "cleanup_seconds": 3, "event_overflow": False,
                "interrupted_signals": [], "cleanup": {"complete": True, "observed_echild": True,
                    "leader_reaped": True, "remaining_direct_children": [], "errors": []}}

    def test_owner_needs_actual_cleanup_and_original_budget(self):
        for field, value in (("timed_out", True), ("exit_observed_before_deadline", False),
                             ("qualification_seconds", 21), ("cleanup_seconds", 4),
                             ("returncode", False), ("supervisor_returncode", False),
                             ("interrupted_signals", [15])):
            owner = self.owner()
            owner[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                run.validate_owner(owner)
        for field, value in (("complete", False), ("observed_echild", False),
                             ("leader_reaped", False), ("remaining_direct_children", [123]),
                             ("errors", ["unreaped"])):
            owner = self.owner()
            owner["cleanup"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                run.validate_owner(owner)

    def test_deliberate_interruption_is_separate_from_success(self):
        run.validate_owner(self.owner())
        run.validate_owner(self.owner(True), interrupted=True)
        with self.assertRaises(ValueError):
            run.validate_owner(self.owner(True))
        with self.assertRaises(ValueError):
            run.validate_owner(self.owner(), interrupted=True)
        owner = self.owner(True)
        owner["returncode"] = -9
        with self.assertRaises(ValueError):
            run.validate_owner(owner, interrupted=True)

    def test_complete_buffers_are_compared_beyond_product_prefix(self):
        row = {"C_status": 0, "core_u32": 2}
        out, work = b"OK\xa5\xa5", b"\0\0"
        run.compare_pair(row, row, out, out, work, work, "positive")
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, out, b"OK\xa5\x00", work, work, "positive")
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, out, out, work, b"\0\1", "positive")

    def test_equal_but_dirty_positive_tail_is_refused(self):
        row = {"C_status": 0, "core_u32": 2}
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, b"OKxx", b"OKxx", b"", b"", "positive")

    def test_invalid_result_and_boolean_aliases_are_refused(self):
        good = {"C_status": 0, "core_u32": 1}
        for field, value in (("C_status", False), ("C_status", 1),
                             ("core_u32", True), ("core_u32", -1), ("core_u32", 1 << 32)):
            bad = {**good, field: value}
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                run.compare_pair(bad, good, b"x", b"x", b"", b"", "positive")

    def test_positive_size_cannot_exceed_complete_output(self):
        row = {"C_status": 0, "core_u32": 3}
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, b"xx", b"xx", b"", b"", "positive")

    def test_negative_calls_need_exact_return_and_all_buffer_bytes(self):
        row = {"C_status": 0, "core_u32": 0xfffffffe}
        run.compare_pair(row, row, b"", b"", b"\0", b"\0", 0xfffffffe)
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, b"", b"", b"\0", b"\0", 0xffffffff)
        with self.assertRaises(ValueError):
            run.compare_pair(row, row, b"\xa5", b"\x00", b"\0", b"\0", 0xfffffffe)

    def test_relative_baseline_cannot_admit_output_inside_its_ignored_directory(self):
        with TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            baseline = parent / "baseline"
            baseline.mkdir()
            destination = baseline / ".ignored-output" / "generation"
            previous = Path.cwd()
            try:
                os.chdir(parent)
                with self.assertRaises(ValueError):
                    run.validate_external_paths(Path("baseline"), destination)
            finally:
                os.chdir(previous)
            self.assertFalse(destination.exists())
            self.assertFalse(destination.parent.exists())

    def test_canonical_root_rejects_descendant_output_and_noncanonical_alias(self):
        with TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            baseline = parent / "baseline"
            baseline.mkdir()
            outside = parent / "new-output"
            self.assertEqual(run.validate_external_paths(baseline, outside), (baseline, outside))
            with self.assertRaises(ValueError):
                run.validate_external_paths(baseline, baseline / ".ignored-output")
            with self.assertRaises(ValueError):
                run.validate_external_paths(baseline / ".." / "baseline", outside)
            self.assertFalse(outside.exists())

    def test_symlink_baseline_is_rejected_before_output_creation(self):
        with TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            baseline = parent / "baseline"
            baseline.mkdir()
            alias = parent / "source-alias"
            alias.symlink_to(baseline, target_is_directory=True)
            destination = baseline / ".ignored-output"
            with self.assertRaises(ValueError):
                run.validate_external_paths(alias, destination)
            self.assertFalse(destination.exists())

    def test_actual_m0_call_remains_visible_when_a_later_stage_holds(self):
        report = {"status": "HOLD", "stages": [],
                  "scope": {"installed_module_compiler_actually_executed": False}}
        run.update_actual_counts(report)
        self.assertEqual(report["completed_native_calls"], 0)
        report["stages"].extend([
            {"stage": "m0-interruption", "status": "INTERRUPTION_OBSERVED_NOT_ADMITTED",
             "native_calls": 1, "native_calls_reconciled": True},
            {"stage": "m0-slot", "status": "HOLD"}])
        run.update_actual_counts(report)
        self.assertEqual(report["status"], "HOLD")
        self.assertTrue(report["scope"]["installed_module_compiler_actually_executed"])
        self.assertEqual(report["completed_native_calls"], 1)
        self.assertEqual(report["controlled_interruption_invocations"], 1)
        self.assertEqual(report["candidate_compiler_invocations"], 0)
        report["stages"][1].update(native_calls=14, native_calls_reconciled=True)
        report["stages"].append({"stage": "m1-modules", "status": "HOLD",
                                "native_calls": 10, "native_calls_reconciled": False})
        run.update_actual_counts(report)
        self.assertEqual(report["completed_native_calls"], 15)
        self.assertEqual(report["candidate_compiler_invocations"], 7)
        self.assertEqual(report["reference_compiler_invocations"], 7)
        self.assertEqual(report["actual_owner_invocations"], 0)
        self.assertEqual(report["status"], "HOLD")
        self.assertNotIn("all_published_products_reconciled_after_ECHILD", report)

    def test_owner_calls_alone_do_not_claim_installed_compiler_execution(self):
        report = {"status": "HOLD", "stages": [
            {"stage": "m1-modules", "native_calls": 10, "native_calls_reconciled": True}], "scope": {}}
        run.update_actual_counts(report)
        self.assertEqual(report["completed_native_calls"], 10)
        self.assertEqual(report["actual_owner_invocations"], 10)
        self.assertFalse(report["scope"]["installed_module_compiler_actually_executed"])

    def test_counter_refuses_an_unreconciled_or_wrong_closed_count(self):
        report = {"status": "HOLD", "stages": [
            {"stage": "m0-slot", "native_calls": 14}], "scope": {}}
        run.update_actual_counts(report)
        self.assertEqual(report["completed_native_calls"], 0)
        report["stages"][0].update(native_calls=True, native_calls_reconciled=True)
        with self.assertRaises(ValueError):
            run.update_actual_counts(report)
        report["stages"][0]["native_calls"] = 15
        with self.assertRaises(ValueError):
            run.update_actual_counts(report)

    def request(self, stage):
        return {"schema": run.SCHEMA, "profile": run.PROFILE, "stage": stage,
                "inputs_sha256": "1" * 64,
                "prior": {name: "2" * 64 for name in run.BY_STAGE[stage]["dependencies"]}}

    def test_new_owner_cannot_skip_previous_actual_generation(self):
        request = self.request("m2-owners")
        spec = run.validate_stage_request(request, "1" * 64)
        self.assertEqual(spec["predecessor"], "m1-modules")
        self.assertIn("m1-flat-2", spec["dependencies"])
        for dependency in spec["dependencies"]:
            changed = deepcopy(request)
            del changed["prior"][dependency]
            with self.assertRaises(ValueError):
                run.validate_stage_request(changed, "1" * 64)

    def test_unbounded_or_traversal_stage_and_extra_authority_are_refused(self):
        for stage in ("m4-owners", "../m0-slot", "m1-worker-object", True):
            request = self.request("m1-owners")
            request["stage"] = stage
            with self.assertRaises(ValueError):
                run.validate_stage_request(request, "1" * 64)
        request = self.request("m1-owners")
        request["skip_cleanup"] = True
        with self.assertRaises(ValueError):
            run.validate_stage_request(request, "1" * 64)

    def test_changed_input_identity_and_missing_prior_pin_are_refused(self):
        request = self.request("m1-modules")
        with self.assertRaises(ValueError):
            run.validate_stage_request(request, "3" * 64)
        request["prior"]["m1-owners"] = "partial"
        with self.assertRaises(ValueError):
            run.validate_stage_request(request, "1" * 64)

    def test_interrupted_stage_has_no_eligible_compiler_artifact(self):
        self.assertEqual(run.artifact_names("interruption"), ())
        self.assertEqual(run.BY_STAGE["m0-slot"]["predecessor"], None)
        self.assertEqual(run.BY_STAGE["m1-owners"]["predecessor"], None)
        self.assertEqual(run.BY_STAGE["m3-owners"]["predecessor"], "m2-modules")


HEAD = "13e44015971731d0e0e2efe6ef74fc8e868eb507"
TREE = "eb5ba2c844f8ee01aa6085cbf9ed750fbce771a2"
DRIVER_SHA = "b8cd8587edbf61ce2ca77ff3142e0a91e18f0c322a19dfe28bf8ac3665cd675a"
BASELINE = None


class CapacityV97ProtocolTests(unittest.TestCase):
    def test_exact_driver_and_commit(self):
        self.assertEqual(sha256(run.DRIVER.read_bytes()).hexdigest(), DRIVER_SHA)
        self.assertEqual(run.CHECKOUT["head"], HEAD)
        self.assertEqual(run.CHECKOUT["tree"], TREE)

    def test_closed_v97_protocol(self):
        self.assertEqual(len(run.PLAN), 19)
        self.assertEqual(sum(row["native_calls"] for row in run.PLAN), 175)
        self.assertEqual([sum(row["native_calls"] for row in run.PLAN if row["generation"] == i)
                          for i in range(4)], [31, 48, 48, 48])
        for generation in (1, 2, 3):
            prefix = f"m{generation}-"
            self.assertEqual(run.BY_STAGE[prefix + "owners"]["predecessor"],
                             None if generation == 1 else f"m{generation-1}-modules")
            for step, previous in (("modules", "owners"), ("slot", "modules"),
                                   ("flat-1", "slot"), ("flat-2", "flat-1")):
                self.assertEqual(run.BY_STAGE[prefix + step]["predecessor"], prefix + previous)

    def test_distinct_schema_and_profile(self):
        request = {"stage": "m0-interruption", "schema": run.SCHEMA,
                   "profile": run.PROFILE, "inputs_sha256": "0"*64, "prior": {}}
        for key, value in (("schema", "hepta.audit.installed-v9-generations.v2"),
                           ("profile", "hia.experimental-installed-v9-generations.v2")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                run.validate_stage_request({**request, key: value}, request["inputs_sha256"])

    def test_output_outside_driver(self):
        with TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                run.validate_external_paths(Path(root).resolve(), ROOT / "new-output")


class CapacityV97SourceTests(unittest.TestCase):
    def setUp(self):
        if BASELINE is None:
            self.skipTest("supply --baseline-root with a canonical original 13e440159 checkout")
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name).resolve()
        self.output = self.tmp / "output"

    def invoke(self, *more, head=HEAD, pin=DRIVER_SHA):
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(run.DRIVER),
             "--driver-sha256", pin, "--expected-baseline-head", head,
             "--baseline-root", str(BASELINE), "--output", str(self.output), *more],
            cwd=self.tmp, env=run.CLEAN_ENV, text=True, capture_output=True, timeout=60)

    def test_unchanged_stage_semantics(self):
        def functions(path):
            return {node.name: ast.dump(node) for node in ast.parse(path.read_bytes()).body
                    if isinstance(node, ast.FunctionDef)}
        old = functions(BASELINE / run.IMPLEMENTATION_FILES[0])
        new = functions(run.DRIVER)
        for name in ("stage_plan", "validate_stage_request", "validate_owner", "compare_pair",
                     "update_actual_counts", "artifact_names", "load_admission", "cases_for",
                     "reconcile_pairs"):
            with self.subTest(name=name):
                self.assertEqual(new[name], old[name])

    def test_original_source_preflight_only(self):
        proc = self.invoke("--check-source")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads((self.output / "preflight.json").read_bytes())
        self.assertEqual(result["status"], "SOURCE_VERIFIED")
        self.assertEqual(result["checkout"], run.CHECKOUT)
        self.assertEqual(result["source_map_files"], 1140)
        self.assertEqual(result["source_map_sha256"], run.SOURCE_MAP_SHA256)
        self.assertEqual(result["workspace_sha256"],
                         "dbcf894020b14c15ab49bcafa41882e3e5d26e3514659c0f3fcc6ae1b146c210")
        self.assertEqual(result["driver_sha256"], DRIVER_SHA)
        self.assertEqual(result["native_calls"], 0)
        self.assertIs(result["generation_qualified"], False)
        self.assertIs(result["m0_checked"], False)
        self.assertEqual(list(self.output.iterdir()), [self.output / "preflight.json"])

    def test_pin_and_head_required_before_preflight(self):
        for options in ({"pin": "0"*64}, {"head": "0"*40}):
            with self.subTest(options=options):
                proc = self.invoke("--check-source", **options)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("exact frozen v97 HEAD", proc.stderr)
                self.assertFalse(self.output.exists())

    def test_missing_m0_is_not_a_source_only_pass(self):
        proc = self.invoke("--check-m0")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("explicit v97 M0 manifest", proc.stderr)
        self.assertFalse(self.output.exists())

    def test_source_receipt_cannot_replace_m0_manifest(self):
        empty = self.tmp / "empty.json"
        empty.write_bytes(b"{}\n")
        proc = self.invoke("--check-m0", "--module-manifest", str(empty),
                           "--module-manifest-sha256", sha256(empty.read_bytes()).hexdigest())
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("closed v9 module installation required", proc.stderr)
        self.assertFalse((self.output / "preflight.json").exists())
        self.assertFalse((self.output / "result.json").exists())


if __name__ == "__main__":
    if "--baseline-root" in sys.argv:
        i = sys.argv.index("--baseline-root")
        BASELINE = Path(sys.argv[i + 1])
        del sys.argv[i:i+2]
    unittest.main()
