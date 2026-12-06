"""Production history registration and independent goal/retain controls.

The checked-in gzip is the complete unmodified cli_format.hepta Git blob from
a7710b5727cca43875357f92c6b83308046deb6e; the production registry verifies both
its Git blob identity and SHA-256 before projecting f51. No model is invoked.
"""
import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_store import wire
from hepta.hia_program import execute_program, verify_program
from tools.hia_production_maintenance_tasks import (CASES, GOAL, ROOT, SOURCES,
    _registered_task, assess_choice_count_candidate, assess_goal, register_choice_count_history, source_projection)


NATIVE = platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"} and shutil.which("ld")


class ProductionTaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior_raw = gzip.decompress((ROOT / "tests/fixtures/hia_production_cli_a7710.hepta.gz").read_bytes())
        cls.current_raw = (ROOT / "examples/hia_bootstrap/cli_format.hepta").read_bytes()
        cls.prior = source_projection(cls.prior_raw, "prior")
        cls.current = source_projection(cls.current_raw, "current")

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-production-maintenance-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.history = self.root / "prior.hepta"
        self.history.write_bytes(self.prior_raw)

    def registration(self):
        root = self.root / "registration"
        registered = register_choice_count_history(root, self.history)
        return root, registered

    def test_registers_exact_sources_and_keeps_goal_and_reference_private(self):
        root, registered = self.registration()
        self.assertEqual(registered["source_identities"], SOURCES)
        self.assertFalse(registered["globally_unseen_claimed"])
        self.assertFalse(registered["synthetic_v2_matrix_eligible"])
        for task in registered["tasks"]:
            with self.subTest(task=task["id"]):
                self.assertEqual(task["purpose"], "calibration")
                public = json.loads((root / task["public"]["path"]).read_bytes())
                hidden = json.loads((root / task["hidden"]["path"]).read_bytes())
                self.assertNotIn("reference_core", public)
                self.assertNotIn("oracle", public)
                self.assertFalse(hidden["model_input"])
                source = self.prior_raw if task["source_label"] == "prior" else self.current_raw
                full = assemble_program(source).as_dict()
                leaf = next(f for f in full["functions"] if f["name"] == "f51")
                self.assertEqual(public["baseline"]["functions"], [leaf])
                self.assertEqual(public["baseline"]["schema"], full["schema"])
                self.assertEqual(public["baseline"]["module"], full["module"])
        self.history.write_bytes(self.prior_raw + b"\n")
        with self.assertRaisesRegex(ValueError, "source identity"):
            register_choice_count_history(self.root / "changed", self.history)
        self.assertFalse((self.root / "changed").exists())

    def test_independent_all_u64_goal_distinguishes_real_history(self):
        old, current = (assess_goal(core) for core in (self.prior, self.current))
        self.assertEqual(old["status"], "refuted")
        self.assertEqual(current["status"], "proved")
        argument = old["counterexample"]["arguments"][0]
        self.assertIn(argument, (2, 4, 5, 19))
        self.assertEqual(old["counterexample"]["expected"], GOAL[argument])
        self.assertNotEqual(old["counterexample"]["actual"], GOAL[argument])
        unsupported = self.current.as_dict()
        unsupported["schema"] = "hepta.hia.program.v9"
        unproved = assess_goal(unsupported)
        self.assertEqual(unproved["status"], "unknown")
        self.assertIn("Safe Core", unproved["reason"])

    def test_finite_native_case_overfit_does_not_satisfy_independent_goal(self):
        # A wrong answer outside all 34 runtime samples must still be refuted.
        document = self.current.as_dict()
        tail = document["functions"][0]["blocks"][-1]
        argument = (1 << 63) + 1
        original_result = tail["term"]["values"][0]
        tail["ops"].extend([
            {"op": "const", "args": [], "attrs": {"value": argument}, "out": [{"name": "rare", "type": "u64"}]},
            {"op": "compare.eq", "args": [tail["params"][0]["name"], "rare"], "attrs": {}, "out": [{"name": "at_rare", "type": "bool"}]},
            {"op": "const", "args": [], "attrs": {"value": 45}, "out": [{"name": "wrong", "type": "u64"}]},
            {"op": "select", "args": ["at_rare", "wrong", original_result], "attrs": {}, "out": [{"name": "overfit", "type": "u64"}]},
        ])
        tail["term"]["values"] = ["overfit"]
        core = verify_program(document)
        for value in CASES:
            self.assertEqual(execute_program(core, "f51", [value])["values"], [GOAL.get(value, 0)])
        result = assess_goal(core)
        self.assertEqual(result["status"], "refuted")
        self.assertEqual(result["counterexample"], {"arguments": [argument], "expected": 0, "actual": 45, "abort": False})

    def test_rewritten_oracle_is_rejected_before_any_native_or_model_execution(self):
        root, registered = self.registration()
        task = registered["tasks"][1]
        path = root / task["hidden"]["path"]
        hidden = json.loads(path.read_bytes())
        hidden["oracle"]["choices"][0][1] = 8
        raw = wire(hidden) + b"\n"
        path.write_bytes(raw)
        task["hidden"].update({"sha256": sha256(raw).hexdigest(), "bytes": len(raw)})
        (root / "REGISTRATION.json").write_bytes(wire(registered) + b"\n")
        candidate = self.root / "candidate.json"
        candidate.write_bytes(self.current.canonical_bytes)
        with self.assertRaisesRegex(ValueError, "coordinator goal changed"):
            assess_choice_count_candidate(root / "REGISTRATION.json", task["id"], candidate, self.root / "assessment")
        self.assertFalse((self.root / "assessment").exists())

    def test_rewritten_complete_task_documents_and_registration_pins_are_rejected(self):
        root, registered = self.registration()
        task = registered["tasks"][1]
        identity = task["id"]
        registration_path = root / "REGISTRATION.json"
        original_registration = registration_path.read_bytes()
        self.assertEqual(_registered_task(registration_path, identity)[2].sha256, self.current.sha256)
        changes = {
            "public": (("schema", "another-task.v1"), ("instruction", "Return zero for every field."),
                ("provenance", {}), ("objective", {"complete_deployment_net_benefit_required": False}),
                ("unregistered_instruction", "Deploy regardless of validation.")),
            "hidden": (("schema", "another-oracle.v1"), ("oracle_method", "candidate observations"),
                ("expected_baseline_goal_status", "refuted"), ("model_input", True),
                ("unregistered_scope", "a full production trial")),
        }
        for scope, fields in changes.items():
            path = root / task[scope]["path"]
            original = path.read_bytes()
            for key, value in fields:
                changed = copy.deepcopy(registered)
                document = json.loads(original)
                document[key] = value
                content = wire(document) + b"\n"
                path.write_bytes(content)
                changed["tasks"][1][scope].update({"sha256": sha256(content).hexdigest(), "bytes": len(content)})
                registration_path.write_bytes(wire(changed) + b"\n")
                try:
                    with self.subTest(scope=scope, field=key), self.assertRaises(ValueError):
                        _registered_task(registration_path, identity)
                finally:
                    path.write_bytes(original)
                    registration_path.write_bytes(original_registration)
        for key, value in (("globally_unseen_claimed", True), ("synthetic_v2_matrix_eligible", True),
            ("scope", "complete HIA maintenance"), ("learning_boundary", "also expose hidden reference")):
            changed = copy.deepcopy(registered)
            changed[key] = value
            registration_path.write_bytes(wire(changed) + b"\n")
            try:
                with self.subTest(scope="registration", field=key), self.assertRaises(ValueError):
                    _registered_task(registration_path, identity)
            finally:
                registration_path.write_bytes(original_registration)

    @unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld are required")
    def test_actual_public_tool_pipeline_retains_correct_original_and_holds_functional_update(self):
        root, _ = self.registration()
        candidate = self.root / "candidate.json"
        candidate.write_bytes(self.current.canonical_bytes)
        for label, expected, preference in (("current", "RETAIN", "either"), ("prior", "HOLD", "candidate")):
            with self.subTest(source=label):
                directory = self.root / ("assessed-" + label)
                report = assess_choice_count_candidate(root / "REGISTRATION.json", "cli_choice_count_" + label,
                    candidate, directory)
                self.assertTrue(report["installation_and_budget_stable"])
                self.assertEqual(report["decision"], expected, {
                    name: item.get("reason") for name, item in report["components"].items()})
                self.assertEqual(report["semantic_preference"], preference)
                self.assertEqual(report["p1_acceptance"], "HOLD")
                self.assertEqual(report["native_calls"], 136)
                self.assertEqual(report["model_calls"], 0)
                self.assertEqual(report["adoption_calls"], 0)
                self.assertIsNone(report["cost"]["candidate_origin_and_model_cost"])
                self.assertIsNone(report["cost"]["deployment_and_future_use_cost"])
                self.assertFalse(report["cost"]["complete_net_benefit_established"])
                for name, component in report["components"].items():
                    self.assertTrue(component["native_qualified"], component.get("reason"))
                    self.assertEqual(component["native_calls"], 68)
                    self.assertEqual([row["status"] for row in component["refinement"]["checks"]], ["proved"])
                    self.assertEqual(component["evaluation"]["outcome"], "unchanged")
                    calls = [json.loads(line) for line in (directory / name / "public-tool-calls.jsonl").read_bytes().splitlines()]
                    self.assertNotIn("hia_adopt", [row["tool"] for row in calls])
                if label == "prior":
                    self.assertEqual(report["components"]["baseline"]["goal"]["status"], "refuted")
                    self.assertIn("functional update", report["reason"])


class DirectoryAlnumTaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_production_maintenance_tasks as tasks
        cls.tasks = tasks
        cls.source = tasks.ROOT / tasks.DIRECTORY_ALNUM_SOURCE["path"]
        cls.raw = cls.source.read_bytes()
        cls.baseline = tasks.directory_alnum_projection(cls.raw)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-production-alnum-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def registration(self):
        root = self.root / "registration"
        value = self.tasks.register_directory_alnum_task(root, self.source)
        return root, value

    def test_exact_production_leaf_and_independent_membership_are_calibration_only(self):
        root, registered = self.registration()
        task = self.tasks.load_directory_alnum_task(root / "REGISTRATION.json")
        full = assemble_program(self.raw).as_dict()
        leaf = next(fn for fn in full["functions"] if fn["name"] == "f13")
        self.assertEqual(task["public"]["baseline"]["functions"], [leaf])
        self.assertEqual(task["baseline"].sha256, self.baseline.sha256)
        self.assertEqual(registered["purpose"], "calibration")
        self.assertFalse(registered["heldout_eligible"])
        self.assertFalse(registered["globally_unseen_claimed"])
        self.assertFalse(registered["synthetic_v2_matrix_eligible"])
        self.assertTrue(task["public"]["specification"]["baseline_eligible"])
        self.assertNotIn("reference_core", task["public"])
        self.assertNotIn("workload", task["public"])
        self.assertFalse(task["hidden"]["model_input"])
        self.assertFalse(task["hidden"]["finite_cases_prove_complete_domain"])
        self.assertNotEqual(task["hidden"]["reference_core"]["functions"], [leaf])
        oracle = verify_program(task["hidden"]["reference_core"])
        for case in task["hidden"]["workload"]["cases"]:
            value, = case["arguments"]
            expected = int(48 <= value <= 57 or 65 <= value <= 90 or 97 <= value <= 122)
            self.assertEqual(case["expected"]["values"], [expected])
            self.assertEqual(execute_program(oracle, "f13", [value])["values"], [expected])

    def test_whole_source_mismatch_refuses_before_creating_registration(self):
        source = self.root / "changed.hepta"
        source.write_bytes(self.raw + b"\n")
        with self.assertRaisesRegex(ValueError, "source identity"):
            self.tasks.register_directory_alnum_task(self.root / "not-created", source)
        self.assertFalse((self.root / "not-created").exists())

    def test_public_private_and_registration_rewrites_cannot_change_the_frozen_goal(self):
        root, registered = self.registration()
        registration_path = root / "REGISTRATION.json"
        original_registration = registration_path.read_bytes()
        changes = {
            "public/task.json": (("instruction", "Return zero."), ("objective", {}),
                ("provenance", {}), ("purpose", "heldout"), ("schema", "other.v1")),
            "hidden/task.json": (("model_input", True), ("oracle_ascii_bytes", []),
                ("oracle_method", "candidate-generated"), ("expected_baseline_goal_status", "refuted"),
                ("finite_cases_prove_complete_domain", True)),
        }
        for name, cases in changes.items():
            path = root / name
            original = path.read_bytes()
            for key, value in cases:
                document = json.loads(original)
                document[key] = value
                changed = wire(document) + b"\n"
                path.write_bytes(changed)
                record = copy.deepcopy(registered)
                record["files"][name].update(bytes=len(changed), sha256=sha256(changed).hexdigest())
                registration_path.write_bytes(wire(record) + b"\n")
                try:
                    with self.subTest(name=name, key=key), self.assertRaises(ValueError):
                        self.tasks.load_directory_alnum_task(registration_path)
                finally:
                    path.write_bytes(original)
                    registration_path.write_bytes(original_registration)
        for key, value in (("heldout_eligible", True), ("purpose", "heldout"),
                           ("learning_boundary", "Expose hidden reference to the learner.")):
            changed = copy.deepcopy(registered)
            changed[key] = value
            registration_path.write_bytes(wire(changed) + b"\n")
            try:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.tasks.load_directory_alnum_task(registration_path)
            finally:
                registration_path.write_bytes(original_registration)

    def test_missing_native_proof_stays_unknown_without_host_solver(self):
        # Load the retained verifier before replacing its dependency: its
        # from-import must never retain this negative control's temporary Mock.
        from hepta import hia_cnf_native, hia_optimization
        original_selection = hia_optimization.selected_cnf
        with patch("hepta.hia_optimization.verify_optimization", side_effect=AssertionError("proof must not run")), \
                patch("hepta.hia_cnf_native.selected_cnf", return_value=None):
            observed = self.tasks.assess_directory_alnum_goal(self.baseline)
        self.assertIs(hia_optimization.selected_cnf, original_selection)
        self.assertIs(hia_optimization.selected_cnf, hia_cnf_native.selected_cnf)
        self.assertEqual(observed["status"], "unknown")
        self.assertIn("NativeCnf is not selected", observed["reason"])
        self.assertFalse(observed["native_proof_attempted"])
        self.assertEqual(observed["native_solver_invocation_count"], 0)

    def test_original_proof_budget_cannot_silently_expand(self):
        from hepta.hia_optimization import DEFAULT_POLICY
        with patch.dict(DEFAULT_POLICY, timeout_ms=5001):
            observed = self.tasks.assess_directory_alnum_goal(self.baseline)
        self.assertEqual(observed["status"], "unknown")
        self.assertIn("original native proof budget changed", observed["reason"])
        self.assertFalse(observed["native_proof_attempted"])

    def test_unknown_and_malformed_candidates_keep_original_bytes_and_unknown_external_costs(self):
        root, _ = self.registration()
        candidate = self.root / "malformed.json"
        candidate.write_bytes(b"{original malformed proposal")
        with patch("hepta.hia_optimization.selected_cnf", return_value=None), \
                patch("hepta.hia_cnf_native.selected_cnf", return_value=None):
            observed = self.tasks.assess_directory_alnum_candidate(root / "REGISTRATION.json", candidate,
                                                                    self.root / "assessed")
        self.assertEqual((self.root / "assessed/candidate.input.json").read_bytes(), candidate.read_bytes())
        self.assertEqual(observed["semantic_eligible"], {"baseline": False, "candidate": False})
        self.assertEqual(observed["decision"], "HOLD")
        self.assertEqual(observed["model_calls"], 0)
        self.assertEqual(observed["formal_mcp_calls"], 0)
        self.assertFalse(observed["cost"]["complete_net_benefit_established"])
        for key in ("candidate_origin_and_model_cost", "native_artifact_measurement_cost",
                    "deployment_and_future_use_cost"):
            self.assertIsNone(observed["cost"][key])
        self.assertGreater(observed["cost"]["measured_coordinator_wall_ns"], 0)


class DirectoryAlnumNativeGoalTests(unittest.TestCase):
    setUp = DirectoryAlnumTaskTests.setUp
    registration = DirectoryAlnumTaskTests.registration

    @classmethod
    def setUpClass(cls):
        DirectoryAlnumTaskTests.setUpClass.__func__(cls)
        from hepta.hia_cnf_native import selected_cnf
        cls.native = selected_cnf()
        if cls.native is None:
            raise unittest.SkipTest("actual source-bound NativeCnf is required for these native goal controls")

    def test_original_all_u64_goal_is_proved_by_the_actual_native_image(self):
        with patch("hepta.hia_solver_environment.load_pinned_solver_with_identity",
                   side_effect=AssertionError("host solver fallback is forbidden")):
            observed = self.tasks.assess_directory_alnum_goal(self.baseline)
        self.native_goal_observations = [observed]
        self.assertEqual(observed["status"], "proved", observed)
        self.assertTrue(observed["native_proof_attempted"])
        self.assertEqual(observed["native_identity"]["image_sha256"], self.native.image_sha256)
        self.assertEqual(observed["verification"]["policy"], self.tasks.DIRECTORY_ALNUM_POLICY)
        self.assertTrue(observed["verification"]["claims"]["all_scalar_inputs_in_declared_widths"])
        changed = self.baseline.as_dict()
        changed["schema"] = "hepta.hia.program.v9"
        unsupported = self.tasks.assess_directory_alnum_goal(changed)
        self.native_goal_observations.append(unsupported)
        self.assertEqual(unsupported["status"], "unknown")

    def test_native_counterexample_outside_every_finite_case_is_retained(self):
        # This is an adversarial proposal control, never an injected task fault.
        candidate = self.baseline.as_dict()
        block = candidate["functions"][0]["blocks"][0]
        block["ops"][-1]["out"][0]["name"] = "correct"
        rare = (1 << 63) + 3
        self.assertNotIn(rare, self.tasks.DIRECTORY_ALNUM_CASES)
        block["ops"].extend([
            {"op": "const", "args": [], "attrs": {"value": rare}, "out": [{"name": "rare", "type": "u64"}]},
            {"op": "compare.eq", "args": ["v0", "rare"], "attrs": {}, "out": [{"name": "at_rare", "type": "bool"}]},
            {"op": "const", "args": [], "attrs": {"value": 1}, "out": [{"name": "wrong", "type": "u64"}]},
            {"op": "select", "args": ["at_rare", "wrong", "correct"], "attrs": {}, "out": [{"name": "v20", "type": "u64"}]},
        ])
        checked = verify_program(candidate)
        for value in self.tasks.DIRECTORY_ALNUM_CASES:
            self.assertEqual(execute_program(checked, "f13", [value])["values"],
                             execute_program(self.baseline, "f13", [value])["values"])
        observed = self.tasks.assess_directory_alnum_goal(checked)
        self.native_goal_observations = [observed]
        self.assertEqual(observed["status"], "refuted", observed)
        self.assertEqual(observed["counterexample"]["arguments"], [rare])
        self.assertEqual(observed["counterexample"]["base_values"], [1])
        self.assertEqual(observed["counterexample"]["candidate_values"], [0])

    def test_proved_original_remains_eligible_without_fabricated_adoption_or_model_cost(self):
        root, _ = self.registration()
        candidate = self.root / "unchanged.json"
        candidate.write_bytes(self.baseline.canonical_bytes)
        observed = self.tasks.assess_directory_alnum_candidate(root / "REGISTRATION.json", candidate,
                                                               self.root / "assessed")
        self.native_goal_observations = list(observed["goals"].values())
        self.native_assessment_observation = observed
        self.assertEqual(observed["semantic_eligible"], {"baseline": True, "candidate": True}, observed)
        self.assertTrue(observed["baseline_may_be_retained"])
        self.assertEqual(observed["decision"], "HOLD")
        self.assertFalse(observed["adoption_authorized"])
        self.assertEqual(observed["adoption_calls"], 0)
        self.assertIsNone(observed["cost"]["candidate_origin_and_model_cost"])
        self.assertIsNone(observed["cost"]["deployment_and_future_use_cost"])
        self.assertFalse(observed["heldout_eligible"])


if __name__ == "__main__":
    unittest.main()
