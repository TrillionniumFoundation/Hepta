"""Pure refusal tests for the explicit generation experiment; no native selector."""
from copy import deepcopy
import importlib.util
import os
import subprocess
import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "hia_v9_generation_experiment",
    ROOT / "experiments/hia_compiler_modules_v9_generations/run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


class SupervisorEnvironmentTests(unittest.TestCase):
    """Real entry-point refusals keep custody checks before any native dispatch."""

    def test_only_exact_supervisor_metadata_is_not_hia_selection(self):
        environment = {"PATH": "/usr/bin:/bin", "HEPTA_RUNTIME_JOB_ID": "audit-fixture"}
        original = dict(environment)
        self.assertFalse(run.ambient_selectors_present(environment))
        self.assertEqual(environment, original)
        for name in ("HEPTA_HIA_ASSEMBLY_V2_DEVELOPMENT_COMPILER",
                     "HIA_UNKNOWN_SELECTOR", "HEPTA_UNKNOWN_SELECTOR",
                     "HEPTA_RUNTIME_JOB_ID_EXTRA", "HIA_RUNTIME_JOB_ID"):
            with self.subTest(name=name):
                selected = {**environment, name: ""}
                self.assertTrue(run.ambient_selectors_present(selected))
                self.assertEqual(selected["HEPTA_RUNTIME_JOB_ID"], "audit-fixture")

    def entry_points(self):
        native = ["-I", "-S", "-B"]
        observer = ["-I", "-B"]
        manifest = ["--manifest", "relative.json", "--manifest-sha256", "b" * 64]
        folder = "experiments/hia_compiler_modules_v9_generations/"
        rows = (
            ("run.py", native, ["--baseline-root", "relative"],
             "absolute original baseline source root required"),
            ("build_installation.py", native, [],
             "exact frozen expected-head required"),
            ("build_core_profile.py", native, [],
             "exact frozen expected-head and actual M3 manifest pin required"),
            ("build_json_core_profile.py", native, [],
             "exact frozen HEAD and original M3 Core pin required"),
            ("run_core_controls.py", native, manifest + ["--expected-head", "a" * 40],
             "canonical original Core control manifest required"),
            ("run_json_core_controls.py", native, manifest + ["--expected-head", "a" * 40],
             "canonical original JSON/Core manifest required"),
            ("run_worker_qualification.py", observer, manifest,
             "canonical selected manifest and fresh external observer output required"),
            ("run_core_worker_qualification.py", observer, manifest,
             "canonical selected M3 Core manifest and fresh external observer output required"),
            ("run_json_core_worker_qualification.py", observer, manifest,
             "canonical selected M3 JSON/Core manifest and fresh external observer output required"),
        )
        return tuple((folder + name, flags, args, refusal)
                     for name, flags, args, refusal in rows) + (
            ("tools/qualify_hia_m3_chain.py", observer,
             ["--root", "relative", "--expected-head", "a" * 40],
             "canonical source root required"),
            ("tools/qualify_hia_compiler_object_service.py", observer,
             ["--expected-commit", "invalid", "--operator-profile",
              "hepta.hia.operator.fixed-current-compiler-object-service.v1",
              "--module-manifest", "relative.json", "--module-manifest-sha256", "b" * 64,
              "--issuer-report", "relative.json", "--issuer-report-sha256", "b" * 64],
             "exact source and original pins required"),
        )

    def fixture_environment(self):
        # Isolate selector inputs while retaining the actual supervisor ownership label.
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(("HEPTA_", "HIA_"))
                       or key == "HEPTA_RUNTIME_JOB_ID"}
        environment.setdefault("HEPTA_RUNTIME_JOB_ID", "audit-fixture")
        return environment

    def invoke_entry(self, folder, name, flags, arguments, environment):
        output = folder / Path(name).stem
        result = subprocess.run(
            [sys.executable, *flags, str(ROOT / name),
             *arguments, "--output", str(output)],
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=20)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists(), result.stderr.decode())
        return result.stderr.decode()

    def test_all_entry_points_retain_argument_refusals_with_supervisor_metadata(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory).resolve()
            environment = self.fixture_environment()
            for name, flags, arguments, refusal in self.entry_points():
                with self.subTest(entry=name):
                    stderr = self.invoke_entry(folder, name, flags, arguments, environment)
                    self.assertIn(refusal, stderr)
                    self.assertNotIn("ambient", stderr)

    def test_real_and_unknown_selectors_are_refused_at_every_entry_point(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory).resolve()
            environment = self.fixture_environment()
            for selector in ("HEPTA_HIA_ASSEMBLY_V2_DEVELOPMENT_COMPILER",
                             "HIA_UNKNOWN_SELECTOR", "HEPTA_RUNTIME_JOB_ID_EXTRA"):
                for name, flags, arguments, refusal in self.entry_points():
                    with self.subTest(selector=selector, entry=name):
                        stderr = self.invoke_entry(
                            folder, name, flags, arguments, {**environment, selector: ""})
                        self.assertIn("ambient", stderr)
                        self.assertNotIn(refusal, stderr)

    def test_chain_keeps_its_original_unknown_git_selector_refusal(self):
        with TemporaryDirectory() as directory:
            environment = {**self.fixture_environment(), "GIT_UNKNOWN_SELECTION": ""}
            stderr = self.invoke_entry(
                Path(directory).resolve(), "tools/qualify_hia_m3_chain.py", ["-I", "-B"],
                ["--root", "relative", "--expected-head", "a" * 40], environment)
            self.assertIn("ambient selector", stderr)
            self.assertNotIn("canonical source root required", stderr)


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


if __name__ == "__main__":
    unittest.main()
