"""Real bounded release acceptance through tools, plus retention omission controls.

Only ordinary scalar programs execute. Altered metadata is never native input.
This in-process transport does not qualify an external Runtime MCP adapter.
"""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import OBJECTIVE_SCHEMA, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_assurance_profile import REQUIRED_CLAIMS, release_objective
from hepta.hia_scalar_call_execution_scope import PROFILE, scalar_call_execution_scope
from tools.hia_agent_native_qualification import Session, ToolClient


def masked(document, mask):
    result = deepcopy(document)
    block = result["functions"][0]["blocks"][0]
    block["ops"] = [
        {"op": "const", "args": [], "out": [{"name": "mask", "type": "u8"}], "attrs": {"value": mask}},
        {"op": "bit.and", "args": ["value", "mask"], "out": [{"name": "masked", "type": "u8"}], "attrs": {}}]
    block["term"]["values"] = ["masked"]
    return result


class DiscoveryTests(unittest.TestCase):
    def test_unselected_worker_does_not_advertise_release_authority(self):
        with tempfile.TemporaryDirectory(prefix="hia-release-discovery-") as directory:
            service = HIAAgentService(directory)
            try:
                session = Session(ToolClient(service.call, validate=False))
                description = session.read_json(session.manifest["resources"]["checked_release"])
                self.assertFalse(description["available"])
                self.assertIsNone(description["execution_profile"])
                self.assertNotIn("checked_release", session.profiles)
                self.assertNotIn("checked_release_objective", session.manifest["resources"])
                self.assertFalse(description["claims"]["absolute_safety_proved"])
            finally:
                service.close()

    def test_selection_uses_existing_objective_schema(self):
        objective = release_objective()
        validate(objective, OBJECTIVE_SCHEMA)
        self.assertEqual(objective["required_claims"], list(REQUIRED_CLAIMS))
        objective["required_claims"].clear()
        self.assertEqual(release_objective()["required_claims"], list(REQUIRED_CLAIMS))

    def test_conditional_plan_preservation_is_not_final_byte_proof(self):
        # A scoped acceptance-method control, not a fabricated native proof.
        from tests.test_hia_scalar_call_semantic_acceptance import Fixture, leaf_programs
        program, _ = leaf_programs()
        fixture = Fixture(program, program, mode="selfhost-leaf", behavior={
            "checks": [{"claim": "behavior_equivalence", "status": "proved"}],
            "subject": {"kind": "core"}, "base_core_sha256": program.sha256})
        fixture.objective["required_claims"] = list(REQUIRED_CLAIMS)
        plan = {"id": "conditional-plan"}
        fixture.receipts["machine"]["subject"] = {"kind": "agent_machine_plan", "plan": plan}
        native = fixture._native
        def planned(artifact, context):
            data, metadata, core = native(artifact, context)
            metadata.update(machine_plan={"conditional": True}, codegen={"plan": plan})
            return data, metadata, core
        fixture._native = planned
        # Preserve the old conditional profile; the explicit release gate
        # requires an exact independent native-artifact proof instead.
        fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, program.sha256)
        fixture.context["acceptance_profile"] = {"id": "hia-checked-release-v1"}
        from hepta.hia_agent_store import AgentRejected
        with self.assertRaises(AgentRejected) as caught:
            fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, program.sha256)
        self.assertEqual(caught.exception.code, "E_HIA_CLAIM_REQUIRED")
        self.assertIn("lowering_refinement", str(caught.exception))


class ActualReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-checked-release-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.selection = scalar_call_execution_scope(PROFILE)
        cls.selection.__enter__()
        cls.addClassCleanup(cls.selection.__exit__, None, None, None)
        cls.service = HIAAgentService(Path(cls.temporary.name) / "state")
        cls.addClassCleanup(cls.service.close)
        # The service validates its exact catalog; keep this gate independent
        # of the optional third-party jsonschema qualification client.
        cls.client = ToolClient(cls.service.call, validate=False)
        cls.session = Session(cls.client, prefix="checked-release")
        cls.resources = cls.session.manifest["resources"]
        cls.example = cls.session.read_json(cls.resources["examples"])
        cls.source = cls.example["core"]
        baseline_source = cls.session.artifact(masked(cls.source, 255))
        cls.context_result = cls.client.result("hia_context", cls.session.arguments(context=False,
            compiler_profile=cls.session.profiles["compiler"], target_profile=cls.session.profiles["target"],
            baseline_program=baseline_source, workload=cls.session.artifact(cls.example["workload"]),
            objective=cls.resources["checked_release_objective"], budget={
                "max_candidates": 32, "max_model_tokens": 0, "max_total_wall_ms": 600000,
                "max_native_wall_ms": 60000, "max_memory_bytes": "536870912",
                "cost_policy": cls.session.artifact(cls.example["cost_policy"])}))
        cls.session.context = cls.context_result["context"]
        cls.baseline = cls.session.import_program(masked(cls.source, 255))
        cls.candidate = cls.session.import_program(cls.source)
        baseline_core = cls.session.verify(cls.baseline)
        cls.core = cls.session.verify(cls.candidate)
        cls.behavior = cls.session.verify(cls.candidate, base=cls.baseline, claims=["behavior_equivalence"])
        cls.baseline_build = cls.session.emit(cls.baseline, receipts=[baseline_core["verification_receipt"]])
        cls.build = cls.session.emit(cls.candidate, receipts=[cls.core["verification_receipt"]])
        cls.machine = cls.native_proof(cls.candidate, cls.build)
        cls.receipts = [result["verification_receipt"] for result in (cls.core, cls.behavior, cls.machine)]
        for result in (cls.core, cls.behavior, cls.machine):
            if any(check["status"] != "proved" for check in result["checks"]):
                raise AssertionError("actual release proof incomplete: " + str(result["checks"]))
        cls.evaluation = cls.session.evaluate(cls.baseline_build, cls.build, receipts=cls.receipts)
        cls.evaluation_record = cls.session.read_json(cls.evaluation["evaluation_receipt"])
        cls.measurements = cls.session.read_json(cls.evaluation["measurements"])

    @classmethod
    def native_proof(cls, candidate, build):
        return cls.client.result("hia_verify", cls.session.arguments(candidate=candidate, base_program=None,
            validation_profile=cls.session.profiles["validation_scalar_calls"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": cls.session.backend,
                "native_artifact": build["native_artifact"], "build_receipt": build["build_receipt"]}))

    def adopt_arguments(self, slot, *, receipts=None, evaluation=None):
        return self.session.arguments(target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=self.build["native_artifact"],
            evaluation_receipt=evaluation or self.evaluation["evaluation_receipt"],
            verification_receipts=self.receipts if receipts is None else receipts)

    def assert_no_slot(self, slot):
        self.assertIsNone(self.service.store.db.execute("SELECT name FROM slots WHERE name=?", (slot,)).fetchone())

    def test_discovered_objective_selects_the_recorded_release_profile(self):
        description = self.session.read_json(self.resources["checked_release"])
        self.assertTrue(description["available"])
        self.assertEqual(description["execution_profile"], PROFILE)
        self.assertEqual(description["required_claims"], list(REQUIRED_CLAIMS))
        self.assertEqual(description["native_validation_profile"], self.session.profiles["validation_scalar_calls"])
        self.assertEqual(self.example["objective"], release_objective())
        context = self.session.read_json(self.context_result["manifest"])
        self.assertEqual(context["acceptance_profile"], self.session.profiles["checked_release"])
        self.assertEqual(context["objective"], self.resources["checked_release_objective"])
        self.assertFalse(context["context_is_execution_authority"])
        for section in ("backend", "examples"):
            resources = self.client.result("hia_describe", {"section": section})["resources"]
            self.assertIn(self.resources["checked_release"], resources)
            self.assertIn(self.resources["checked_release_objective"], resources)

    def test_all_three_relations_and_two_owned_loaded_observations_adopt(self):
        self.assertTrue(self.evaluation["planned_workload_complete"])
        self.assertIn(self.evaluation["outcome"], ("improved", "unchanged"))
        normal = [self.measurements["native_runs"][label]["normal"] for label in ("baseline", "candidate")]
        self.assertEqual(len({row["report"]["worker_pid"] for row in normal}), 2)
        for row in normal:
            self.assertEqual(len(row["execution_queries"]), 15)
            self.assertIn("loaded_before", row["report"])
            self.assertIn("loaded_after", row["report"])
        result = self.client.result("hia_adopt", self.adopt_arguments("checked-release-positive"))
        self.assertEqual(result["current"], {"generation": "1", "epoch": "1"})
        self.assertEqual(result["active_artifact"], self.build["native_artifact"])

    def test_omitting_any_required_receipt_refuses_evaluation_and_adoption(self):
        for index, claim in enumerate(REQUIRED_CLAIMS):
            receipts = self.receipts[:index] + self.receipts[index + 1:]
            slot = "checked-release-missing-" + claim
            evaluate = self.session.arguments(baseline_artifact=self.baseline_build["native_artifact"],
                candidate_artifact=self.build["native_artifact"], build_receipt=self.build["build_receipt"],
                verification_receipts=receipts)
            for tool, arguments in (("hia_evaluate", evaluate),
                    ("hia_adopt", self.adopt_arguments(slot, receipts=receipts))):
                with self.subTest(tool=tool, claim=claim), patch("subprocess.Popen",
                        side_effect=AssertionError("omitted proof started a child")):
                    response = self.client.call(tool, arguments, expected_status="rejected")
                    self.assertEqual(response["error"]["code"], "E_HIA_CLAIM_REQUIRED")
                    self.assertIn(claim, response["error"]["message"])
            self.assert_no_slot(slot)

    def test_incomplete_original_execution_evidence_cannot_adopt(self):
        for omitted in ("query", "process", "loaded_before", "loaded_after"):
            measurements = deepcopy(self.measurements)
            normal = measurements["native_runs"]["candidate"]["normal"]
            if omitted == "query":
                normal["execution_queries"].pop()
            elif omitted == "process":
                del normal["execution_process_output"]
            else:
                del normal["report"][omitted]
            # Public hia_artifact inputs cannot issue these private receipt kinds.
            evaluation = deepcopy(self.evaluation_record)
            evaluation["measurements"] = self.service.store.json(measurements, "measurements")
            evaluation_ref = self.service.store.json(evaluation, "evaluation-receipt")
            slot = "checked-release-incomplete-" + omitted
            with self.subTest(omitted=omitted):
                response = self.client.call("hia_adopt",
                    self.adopt_arguments(slot, evaluation=evaluation_ref), expected_status="rejected")
                self.assertIn(response["error"]["code"], ("E_HIA_EXECUTION_BINDING", "E_HIA_PROOF_SCOPE"))
                self.assert_no_slot(slot)

    def test_incomplete_live_mapping_cannot_adopt_even_with_rebound_private_stream(self):
        from hashlib import sha256
        from hepta.hia_agent_store import wire
        from tests.test_hia_safe_core_loaded import incomplete_loaded_observations
        original = self.measurements["native_runs"]["candidate"]["normal"]["report"]
        for name, binding in incomplete_loaded_observations(original["loaded_before"]["loaded_binding"]):
            measurements = deepcopy(self.measurements)
            normal = measurements["native_runs"]["candidate"]["normal"]
            for phase in ("loaded_before", "loaded_after"):
                normal["report"][phase]["loaded_binding"] = deepcopy(binding)
            # Deliberately rebind the private stdout artifact as well, so the
            # existing stream/hash check cannot mask a missing RX consumer.
            # Public hia_artifact cannot issue either private receipt kind.
            raw = wire(normal["report"]) + b"\n"
            normal["stdout_sha256"] = sha256(raw).hexdigest()
            normal["execution_process_output"]["stdout"] = self.service.store.put(
                raw, "execution-process-stdout")
            evaluation = deepcopy(self.evaluation_record)
            evaluation["measurements"] = self.service.store.json(measurements, "measurements")
            ref = self.service.store.json(evaluation, "evaluation-receipt")
            slot = "checked-release-rx-" + name
            with self.subTest(corruption=name), patch("subprocess.Popen",
                    side_effect=AssertionError("metadata refusal started a child")):
                response = self.client.call("hia_adopt",
                    self.adopt_arguments(slot, evaluation=ref), expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_EXECUTION_BINDING")
                self.assert_no_slot(slot)

    def test_real_counterexample_cannot_be_replaced_by_sample_agreement(self):
        candidate = self.session.import_program(masked(self.source, 127))
        admitted = self.session.verify(candidate)
        behavior = self.session.verify(candidate, base=self.baseline, claims=["behavior_equivalence"])
        self.assertEqual(behavior["checks"][0]["status"], "refuted")
        build = self.session.emit(candidate, receipts=[admitted["verification_receipt"]])
        machine = self.native_proof(candidate, build)
        self.assertEqual(machine["checks"][0]["status"], "proved")
        from hepta.hia_program import execute_program, verify_program
        for source in (masked(self.source, 255), masked(self.source, 127)):
            self.assertEqual(execute_program(verify_program(source), "identity", [23])["values"], [23])
        response = self.client.call("hia_evaluate", self.session.arguments(
            baseline_artifact=self.baseline_build["native_artifact"], candidate_artifact=build["native_artifact"],
            build_receipt=build["build_receipt"], verification_receipts=[result["verification_receipt"]
                for result in (admitted, behavior, machine)]), expected_status="rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_CLAIM_REQUIRED")
        self.assertIn("behavior_equivalence", response["error"]["message"])


if __name__ == "__main__":
    unittest.main()
