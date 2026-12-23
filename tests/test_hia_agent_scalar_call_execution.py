"""Normal owned execution and metadata/selection boundary controls.

Only accepted normal programs execute. Altered report metadata is consumed by
the checker and never loaded or supplied as candidate machine code.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest, catalog, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_scalar_call_execution_scope import PROFILE, scalar_call_execution_scope, selected_scalar_call_execution
from hepta import hia_agent_scalar_call_execution as execution
from tools.qualify_hia_agent_scalar_call_execution import run_case


class SelectionTests(unittest.TestCase):
    def test_explicit_scope_binds_backend_and_restores_default(self):
        before = installation_manifest()
        with scalar_call_execution_scope(PROFILE):
            selected = installation_manifest()
            self.assertEqual(selected_scalar_call_execution(), PROFILE)
            self.assertNotEqual(selected["backend_sha256"], before["backend_sha256"])
            self.assertEqual(selected["worker_sha256"], before["worker_sha256"])
            with self.assertRaises(ValueError):
                with scalar_call_execution_scope(PROFILE):
                    self.fail("nested selection entered")
        self.assertIsNone(selected_scalar_call_execution())
        self.assertEqual(installation_manifest(), before)

    def test_manifest_presence_including_empty_and_unknown_profile_refuse(self):
        for value in ("", "/unused/manifest"):
            with self.subTest(value=value), patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": value}):
                with self.assertRaises(ValueError):
                    with scalar_call_execution_scope(PROFILE):
                        self.fail("mixed selection entered")
        with self.assertRaises(ValueError):
            with scalar_call_execution_scope("unissued-profile"):
                self.fail("unknown selection entered")

    def test_agent_cannot_select_profile_as_tool_argument(self):
        tool = next(row for row in catalog()[0]["tools"] if row["name"] == "hia_describe")
        arguments = {"section": "manifest"}
        validate(arguments, tool["inputSchema"])
        arguments["scalar_call_execution_profile"] = PROFILE
        with self.assertRaises(AgentRejected):
            validate(arguments, tool["inputSchema"])

    def test_worker_exclusive_selection_precedes_store_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "absent-state"
            process = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                "--scalar-call-execution-profile", PROFILE, "--selfhost-execution-profile", "unused",
                "--state-root", str(state), "--installation-manifest"], capture_output=True, timeout=30)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stdout, b"")
            self.assertIn(b"exclusive", process.stderr)
            self.assertFalse(state.exists())

    def test_selected_discovery_example_is_in_actual_domain(self):
        from hepta.hia_agent_scalar_call_service import discovery_examples
        from hepta.hia_program import execute_program
        sample = discovery_examples()
        program = execution.admit_program(sample["core"])
        case = sample["workload"]["cases"][0]
        self.assertEqual(execute_program(program, case["function"], case["arguments"])["values"], case["expected"]["values"])
        with tempfile.TemporaryDirectory() as directory, scalar_call_execution_scope(PROFILE):
            service = HIAAgentService(directory)
            try:
                examples, _ = service.store.get_json(service.resources["verification_examples"])
                arguments = examples["examples"]["scalar_call_refinement"]["arguments"]
                self.assertEqual(arguments["validation_profile"], service.profiles["validation_scalar_calls"])
                self.assertEqual(arguments["claims"], ["lowering_refinement"])
            finally:
                service.close()

    def test_original_no_budget_gate_starts_no_child(self):
        from hepta.hia_agent_runner import run_native_batch
        with patch("hepta.hia_agent_runner.subprocess.Popen", side_effect=AssertionError("child started")):
            result = run_native_batch(b"", {}, [], timeout_ms=0, _mode=execution.MODE, _execution_inputs={})
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertFalse(result["started"])
        self.assertTrue(result["termination_confirmed"])

    def test_explicit_execution_domain_remains_nontrapping(self):
        source = Path(__file__).resolve().parents[1] / "examples/hia_safe_core/scalar_calls_repeated.core.hepta"
        document = json.loads(source.read_text())
        execution.admit_program(document)
        for function in document["functions"]:
            function["effects"] = ["trap"]
        from hepta.hia_program import verify_program
        verify_program(document)
        with self.assertRaises(AgentRejected):
            execution.admit_program(document)


class ActualObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-call-execution-controls-")
        cls.root = Path(cls.temporary.name)
        cls.result = run_case(cls.root, "repeated", transport="direct")
        measurements = json.loads((cls.root / "measurements.json").read_text())
        cls.outcome = measurements["native_runs"]["baseline"]["normal"]
        with scalar_call_execution_scope(PROFILE):
            service = HIAAgentService(cls.root / "state")
            try:
                artifact = cls.result["evaluation"]["baseline_artifact"]
                cls.inputs = service._execution_inputs(artifact)
                cls.final, _, cls.program = service._native(artifact)
                cls.object = bytes.fromhex(cls.inputs["object_bytes_hex"])
                context = service._context(cls.inputs["subject"]["context"])
                workload, _ = service.store.get_json(context["workload"])
                cls.cases = workload["cases"]
                cls.queries = [{"name": row["name"], "sha256": row["sha256"],
                    "data": service.store.get(row["artifact"], kind="machine-validation-query")[0]}
                    for row in cls.outcome["execution_queries"]]
            finally:
                service.close()

    @classmethod
    def tearDownClass(cls):
        destination = os.environ.get("HIA_SCALAR_CALL_CONTROL_EVIDENCE")
        if destination:
            import shutil
            shutil.copytree(cls.root, destination)
        cls.temporary.cleanup()

    def consume(self, report=None, queries=None, *, deadline_met=True):
        return execution.check_report(self.outcome["report"] if report is None else report,
            self.inputs, self.object, self.final, self.program, self.cases,
            self.queries if queries is None else queries, deadline_met=deadline_met)

    def test_actual_complete_report_and_queries_are_accepted(self):
        self.assertTrue(self.result["complete"])
        self.assertFalse(self.result["runtime_mcp_qualified"])
        self.assertTrue(self.consume())

    def test_original_deadline_and_missing_query_refuse(self):
        with self.assertRaises(AgentRejected):
            self.consume(deadline_met=False)
        with self.assertRaises(AgentRejected):
            self.consume(queries=self.queries[:-1])

    def test_query_bytes_and_order_are_bound(self):
        queries = deepcopy(self.queries)
        queries[0]["data"] += b"\n; metadata-only control\n"
        with self.assertRaises(AgentRejected):
            self.consume(queries=queries)
        with self.assertRaises(AgentRejected):
            self.consume(queries=list(reversed(self.queries)))

    def test_changed_model_and_observer_claims_refuse(self):
        for path in (("validation", "claims"), ("loaded_before", "claims")):
            report = deepcopy(self.outcome["report"])
            report[path[0]][path[1]]["whole_language_soundness_proved"] = True
            with self.subTest(path=path), self.assertRaises(AgentRejected):
                self.consume(report)

    def test_changed_subject_source_and_mapping_refuse(self):
        variants = []
        report = deepcopy(self.outcome["report"])
        report["execution_subject"]["sha256"] = "0" * 64
        variants.append(report)
        report = deepcopy(self.outcome["report"])
        report["source_identity"]["worker_sha256"] = "0" * 64
        variants.append(report)
        report = deepcopy(self.outcome["report"])
        report["loaded_after"]["loaded_binding"]["loaded_executable_bytes"] += 1
        variants.append(report)
        for index, value in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(AgentRejected):
                self.consume(value)

    def test_both_retained_live_observations_require_complete_original_fields(self):
        from tests.test_hia_safe_core_loaded import incomplete_loaded_observations
        original = self.outcome["report"]
        self.assertTrue(self.consume(original))
        for name, binding in incomplete_loaded_observations(original["loaded_before"]["loaded_binding"]):
            report = deepcopy(original)
            for phase in ("loaded_before", "loaded_after"):
                report[phase]["loaded_binding"] = deepcopy(binding)
            with self.subTest(corruption=name), self.assertRaises(AgentRejected) as caught:
                self.consume(report)
            self.assertEqual(caught.exception.code, "E_HIA_EXECUTION_BINDING")

    def test_each_phase_refuses_equal_but_differently_typed_mapping_fields(self):
        paths = (("entry_file_offset",), ("loaded_mapping", "file_bytes"),
                 ("exact_live_executable_bytes_observed",),
                 ("executable_ranges", 0, "start_offset"))
        for phase in ("loaded_before", "loaded_after"):
            for path in paths:
                report = deepcopy(self.outcome["report"])
                cursor = report[phase]["loaded_binding"]
                for key in path[:-1]:
                    cursor = cursor[key]
                value = cursor[path[-1]]
                cursor[path[-1]] = (1 if type(value) is bool else
                                   False if path[-1] == "start_offset" else float(value))
                with self.subTest(phase=phase, path=path), self.assertRaises(AgentRejected):
                    self.consume(report)

    def test_full_rax_and_probe_inventory_are_consumed(self):
        report = deepcopy(self.outcome["report"])
        report["observations"][0]["full_rax"] = str(1 << 32)
        with self.assertRaises(execution.ExecutionResultRejected):
            self.consume(report)
        report = deepcopy(self.outcome["report"])
        report["observations"][0]["abi_probe_rax"].pop()
        with self.assertRaises(AgentRejected):
            self.consume(report)


if __name__ == "__main__":
    unittest.main()
