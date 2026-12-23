"""Exercise explicit machine plans through the unchanged eleven-tool boundary."""
from __future__ import annotations

import json
import unittest

from tests import test_hia_agent_native_tools as existing


class ExplicitMachineChoicesTests(existing.MachinePlanTests):
    def prepare(self):
        program, plan = super().prepare()
        plan.update(schema="hepta.hia.agent.machine-plan.v2",
                    function_order=["select_value"],
                    scratch_registers={"r10": "r11", "r11": "r10"},
                    instruction_selection={"move_immediate": "mov32_if_exact", "alu_immediate": "imm8_if_exact"},
                    function_alignment=32)
        return program, plan

    def test_separate_checks_and_assumptions_remain_in_verification_receipt(self):
        program, plan = self.prepare()
        _ref, result = self.plan_verify(program, plan)
        check = result["checks"][0]
        evidence = json.loads(self.session.read(check["evidence_artifact"]))
        assumptions = json.loads(self.session.read(check["assumptions_artifact"]))
        self.assertEqual({item["choice"] for item in evidence["choice_checks"]},
                         {"block_layout", "scratch_registers", "instruction_selection", "function_layout"})
        self.assertTrue(evidence["same_slots"])
        self.assertFalse(evidence["implicit_optimizer_used"])
        self.assertFalse(assumptions["assumptions_proved_here"])
        self.assertFalse(assumptions["universal_core_to_machine_refinement_proved"])


class ScalarRegisterChoicesTests(existing.MachinePlanTests):
    def prepare(self):
        program, plan = super().prepare()
        plan.update(schema="hepta.hia.agent.machine-plan.v3",
                    function_order=["select_value"],
                    scratch_registers={"r10": "r11", "r11": "r10"},
                    instruction_selection={"move_immediate": "mov32_if_exact", "alu_immediate": "imm8_if_exact",
                                           "scalar_select": "cmov_scalar"},
                    function_alignment=32,
                    value_registers={"select_value": {"choose": "r12", "yes_value": "r12", "no_value": "r12"}})
        return program, plan

    def test_register_lifetimes_are_retained_without_claiming_identical_slots(self):
        program, plan = self.prepare()
        _ref, result = self.plan_verify(program, plan)
        check = result["checks"][0]
        evidence = json.loads(self.session.read(check["evidence_artifact"]))
        checks = {item["choice"]: item for item in evidence["choice_checks"]}
        self.assertEqual(set(checks), {"block_layout", "scratch_registers", "instruction_selection",
                                      "function_layout", "value_registers", "scalar_select"})
        self.assertEqual(checks["value_registers"]["witness"]["functions"]["select_value"]["callee_saved_registers"], ["r12"])
        self.assertFalse(evidence["same_slots"])
        self.assertFalse(evidence["implicit_optimizer_used"])
        assumptions = json.loads(self.session.read(check["assumptions_artifact"]))
        self.assertFalse(assumptions["universal_core_to_machine_refinement_proved"])

    def test_unknown_value_register_assignment_is_refused_through_domain_tools(self):
        program, plan = self.prepare()
        plan["value_registers"]["select_value"]["missing"] = "r13"
        plan_ref = self.session.artifact(plan)
        self.reject("hia_verify", self.session.arguments(candidate=program, base_program=None,
            validation_profile=self.session.profiles["validation"],
            subject={"kind": "agent_machine_plan", "backend_profile": self.session.backend,
                     "plan_profile": self.session.profiles["plan"], "plan": plan_ref}, claims=["lowering_refinement"]))


class LeafRegisterDiscoveryTests(existing.AgentToolCase):
    def test_discovered_v4_plan_emits_a_checked_scalar_leaf(self):
        session = self.session
        discovery = self.client.result("hia_describe", {"section": "plans"})
        profile = session.read_json(discovery["resources"][0])
        schema = session.read_json(discovery["resources"][1])
        advertised = [item["properties"]["schema"]["const"] for item in schema["oneOf"]]
        self.assertEqual(profile["supported_schemas"], advertised)
        self.assertEqual(profile["plan_schema"], schema)
        self.assertIn("hepta.hia.agent.machine-plan.v4", advertised)
        self.assertIn("v4", profile["choices"])
        self.assertIn("r8/r9", profile["choices"])
        self.assertIn("leaf", profile["choices"])
        self.assertFalse(profile["unchecked_bytes"])
        self.assertFalse(profile["automatic_layout_search"])

        session.freeze(existing.exhaustive_u8_workload())
        program = session.import_program(existing.add_program(optimized=True))
        plan = {"schema": "hepta.hia.agent.machine-plan.v4", "core_sha256": program["sha256"],
                "block_order": {}, "function_order": ["transform"],
                "scratch_registers": {"r10": "r10", "r11": "r11"},
                "instruction_selection": {"move_immediate": "movabs", "alu_immediate": "imm32",
                                          "scalar_select": "branch"},
                "function_alignment": 1,
                "value_registers": {"transform": {"x": "r8", "increment": "r9"}}}
        plan_ref = session.artifact(plan)
        checked = session.verify(program, claims=["lowering_refinement"], subject={
            "kind": "agent_machine_plan", "backend_profile": session.backend,
            "plan_profile": session.profiles["plan"], "plan": plan_ref})
        self.assertEqual(checked["checks"][0]["status"], "proved")
        evidence = session.read_json(checked["checks"][0]["evidence_artifact"])
        choices = {item["choice"]: item for item in evidence["choice_checks"]}
        witness = choices["value_registers"]["witness"]["functions"]["transform"]
        self.assertEqual(witness["caller_clobbered_leaf_registers"], ["r8", "r9"])
        self.assertEqual(witness["leaf_opcode_inventory"], ["const", "int.add.wrap"])
        self.assertTrue(choices["caller_clobbered_leaf_values"]["checked"])
        assumptions = session.read_json(checked["checks"][0]["assumptions_artifact"])
        self.assertFalse(assumptions["universal_core_to_machine_refinement_proved"])

        build = session.emit(program, kind="object", codegen={"kind": "agent_plan",
            "plan_profile": session.profiles["plan"], "plan": plan_ref,
            "verification_receipt": checked["verification_receipt"]})
        self.assertEqual(build["candidate"], program)
        self.assertFalse(build["native_execution_observed"])
        self.assertFalse(build["linker_used"])
        self.assertFalse(build["llvm_codegen_used"])
        self.assertFalse(build["external_assembler_used"])
        self.assertTrue(session.read(build["native_artifact"]).startswith(b"\x7fELF\x02\x01"))


class CompactFrameChoicesTests(existing.MachinePlanTests):
    """Use the original candidate/verify/emit/evaluate and receipt-refusal path."""

    def prepare(self):
        program, plan = super().prepare()
        plan.update(schema="hepta.hia.agent.machine-plan.v5",
                    function_order=["select_value"],
                    scratch_registers={"r10": "r10", "r11": "r11"},
                    instruction_selection={"move_immediate": "movabs", "alu_immediate": "imm32",
                                           "scalar_select": "branch"},
                    function_alignment=1,
                    value_registers={"select_value": {"choose": "r12", "yes_value": "r12", "no_value": "r12"}})
        return program, plan

    def test_discovery_and_original_receipt_bind_compacted_frames(self):
        discovery = self.client.result("hia_describe", {"section": "plans"})
        profile = self.session.read_json(discovery["resources"][0])
        self.assertIn("hepta.hia.agent.machine-plan.v5", profile["supported_schemas"])
        self.assertIn("v5", profile["choices"])
        program, plan = self.prepare()
        _ref, checked = self.plan_verify(program, plan)
        evidence = self.session.read_json(checked["checks"][0]["evidence_artifact"])
        choices = {row["choice"]: row for row in evidence["choice_checks"]}
        row = choices["register_slot_compaction"]["witness"]["functions"]["select_value"]
        self.assertEqual(row["omitted_scalar_slots"], ["choose", "no_value", "yes_value"])
        self.assertEqual(evidence["planned_frame_bytes"]["select_value"], row["planned_frame_bytes"])
        self.assertLess(row["planned_frame_bytes"], row["reserved_frame_bytes"])
        self.assertFalse(evidence["same_slots"])
        self.assertFalse(evidence["same_frame_sizes"])
        self.assertFalse(evidence["implicit_optimizer_used"])
        assumptions = self.session.read_json(checked["checks"][0]["assumptions_artifact"])
        self.assertFalse(assumptions["universal_core_to_machine_refinement_proved"])


if __name__ == "__main__":
    unittest.main()
