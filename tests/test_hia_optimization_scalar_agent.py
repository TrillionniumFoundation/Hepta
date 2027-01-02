"""Modern scalar proofs through actual Agent discovery, storage and consumption."""
from copy import deepcopy
import importlib.util
import unittest

from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_optimization_scalar_cfg import affine, scalar_calls, swapping_loop


@unittest.skipUnless(importlib.util.find_spec("z3"), "pinned Z3 is required")
class ModernScalarAgentTests(AgentToolCase):
    def prove(self, document, changed, *, function="calculate", arguments=None):
        workload = {"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": function, "arguments": arguments or [0]}],
                    "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(workload)
        base = self.session.import_program(document)
        candidate = self.session.import_program(changed)
        result = self.session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        self.assertEqual(check["status"], "proved", check)
        self.assertEqual(check["checker"]["method"], "compositional_scalar_effect")
        self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
        self.assertIn("v8/v9", check["domain"])
        structural = next(row["statement"] for row in check["assumptions"]
                          if row["id"] == "structural_correspondence")
        self.assertIn("null returned-loan contracts", structural)
        self.assertIn("acyclic call graph", structural)
        obligations = {row["id"] for row in check["unproved_obligations"]}
        self.assertTrue({"scalar_cfg_termination", "vm_tick_preservation",
                         "core_to_machine_refinement", "whole_language_soundness"} <= obligations)
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], SCALAR_CFG_PROFILE)
        self.assertEqual(evidence["candidate_sha256"], candidate["sha256"])
        self.assertEqual(evidence["base_sha256"], base["sha256"])
        self.assertFalse(check["execution_authority_granted"])
        self.assertFalse(check["global_safety_proved"])
        self.service._verification(result["verification_receipt"], self.session.context, candidate)
        return evidence

    def test_changed_v8_and_v9_core_proofs_are_consumed_with_the_actual_scope(self):
        for version in (8, 9):
            with self.subTest(version=version):
                document = affine(version)
                candidate, _ = fold_constants(document)
                self.prove(document, candidate.as_dict())

    def test_all_callee_bodies_are_retained_in_agent_evidence(self):
        document = scalar_calls(9)
        candidate = deepcopy(document)
        candidate["functions"][2]["blocks"][0]["ops"][0]["args"].reverse()
        evidence = self.prove(document, candidate, arguments=[17, 29])
        self.assertEqual(evidence["core_profile_selection"]["candidate"]["callee_order"],
                         ["mix", "pair", "calculate"])
        self.assertEqual({row["function"] for row in evidence["obligations"]},
                         {"mix", "pair", "calculate"})

    def test_loop_proof_retains_open_termination_and_vm_budget_obligations(self):
        document = swapping_loop(8)
        candidate = deepcopy(document)
        candidate["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
        evidence = self.prove(document, candidate, function="swap", arguments=[4, 17, 29])
        self.assertEqual(len(evidence["obligations"]), 4)
        self.assertFalse(evidence["claims"]["termination_proved"])

    def _retained_structural_proof(self, document, changed, *, function, arguments, profile):
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": function, "arguments": arguments}],
            "warmup_iterations": 0, "repetitions": 1})
        base = self.session.import_program(document)
        candidate = self.session.import_program(changed)
        result = self.session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        self.assertEqual(check["status"], "proved", check)
        self.assertEqual(check["checker"]["method"], "compositional_scalar_effect")
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], profile)
        self.assertNotEqual(base["sha256"], candidate["sha256"])
        retained = self.service._verification(
            result["verification_receipt"], self.session.context, candidate)
        self.assertEqual(retained["checks"], result["checks"])
        self.assertFalse(check["execution_authority_granted"])
        return result, candidate, evidence

    def _retained_scalar_call_proof(self, version, *, repeated_arguments=False):
        document = scalar_calls(version)
        if repeated_arguments:
            document["functions"][0]["blocks"][0]["ops"][0]["args"] = ["a", "a"]
        changed = deepcopy(document)
        changed["functions"][2]["blocks"][0]["ops"][0]["args"].reverse()
        result, candidate, evidence = self._retained_structural_proof(
            document, changed, function="calculate", arguments=[17, 29],
            profile=SCALAR_CFG_PROFILE)
        self.assertEqual(evidence["core_profile_selection"]["candidate"]["callee_order"],
                         ["mix", "pair", "calculate"])
        self.assertGreater(len(evidence["obligations"]), 2)
        return result, candidate, evidence

    def _reject_retained_scalar_evidence(self, result, candidate, changed):
        # Model an internal producer/storage error, not client write authority.
        # Keep an internally consistent report digest so inventory rebinding,
        # rather than a stale checksum, must reject the incorrect metadata.
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_optimization import _digest
        changed["verification_sha256"] = _digest({
            key: value for key, value in changed.items()
            if key not in {"verification_sha256", "proof_binding"}})
        record = self.session.read_json(result["verification_receipt"])
        record["checks"][0]["evidence_artifact"] = self.service.store.json(changed, "verification-evidence")
        receipt = self.service.store.json(record, "verification-receipt")
        with self.assertRaises(AgentRejected) as caught:
            self.service._verification(receipt, self.session.context, candidate)
        self.assertEqual(caught.exception.code, "E_HIA_PROOF_SCOPE")

    def test_retained_scalar_profile_is_rebound_to_actual_call_graph_and_effects(self):
        for version in (8, 9):
            with self.subTest(version=version):
                result, candidate, evidence = self._retained_scalar_call_proof(version)
                changes = {}
                changed = deepcopy(evidence)
                for side in ("base", "candidate"):
                    profile = changed["core_profile_selection"][side]
                    self.assertTrue(any(profile["call_graph"].values()))
                    profile["call_graph"] = {name: [] for name in profile["call_graph"]}
                changes["erased_call_edges"] = changed
                changed = deepcopy(evidence)
                for side in ("base", "candidate"):
                    changed["core_profile_selection"][side]["callee_order"].reverse()
                changes["reversed_callee_order"] = changed
                changed = deepcopy(evidence)
                for side in ("base", "candidate"):
                    changed["core_profile_selection"][side]["effects"] = ["write"]
                changes["unrelated_effects"] = changed
                changed = deepcopy(evidence)
                for side in ("base", "candidate"):
                    profile = changed["core_profile_selection"][side]
                    self.assertIs(type(profile["functions"]), int)
                    profile["functions"] = float(profile["functions"])
                changes["float_function_count"] = changed
                for label, changed in changes.items():
                    with self.subTest(corruption=label):
                        self.assertEqual(changed["proof_binding"], evidence["proof_binding"])
                        self._reject_retained_scalar_evidence(result, candidate, changed)

    def test_retained_scalar_obligations_cover_every_actual_segment_in_order(self):
        result, candidate, evidence = self._retained_scalar_call_proof(9)
        changes = {}
        changed = deepcopy(evidence)
        changed["obligations"].pop()
        changes["missing_segment"] = changed
        changed = deepcopy(evidence)
        index = next(index for index, row in enumerate(changed["obligations"])
                     if row["function"] == "pair" and row["segment"] == 2)
        self.assertEqual(changed["obligations"][index]["observed"], ["first", "second"])
        changed["obligations"].pop(index)
        changes["missing_empty_final_segment"] = changed
        changed = deepcopy(evidence)
        changed["obligations"].reverse()
        changes["reversed_order"] = changed
        changed = deepcopy(evidence)
        changed["obligations"][-1] = deepcopy(changed["obligations"][0])
        changes["duplicate_segment"] = changed
        changed = deepcopy(evidence)
        changed["obligations"][0]["observed"] = ["unrelated_value"]
        changes["wrong_observed_value"] = changed
        for label, replacement in (("boolean_segment", False), ("float_segment", 0.0)):
            changed = deepcopy(evidence)
            self.assertIs(type(changed["obligations"][0]["segment"]), int)
            self.assertEqual(changed["obligations"][0]["segment"], 0)
            changed["obligations"][0]["segment"] = replacement
            changes[label] = changed
        for label, changed in changes.items():
            with self.subTest(corruption=label):
                self.assertEqual(changed["proof_binding"], evidence["proof_binding"])
                self._reject_retained_scalar_evidence(result, candidate, changed)

    def test_retained_observed_arguments_preserve_repetition_and_branch_order(self):
        result, candidate, evidence = self._retained_scalar_call_proof(9, repeated_arguments=True)
        changed = deepcopy(evidence)
        index = next(index for index, row in enumerate(changed["obligations"])
                     if row["function"] == "calculate" and row["segment"] == 0)
        self.assertEqual(changed["obligations"][index]["observed"], ["a", "a"])
        changed["obligations"][index]["observed"] = ["a"]
        self._reject_retained_scalar_evidence(result, candidate, changed)

        document = swapping_loop(8)
        proposal = deepcopy(document)
        proposal["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
        result, candidate, evidence = self._retained_structural_proof(
            document, proposal, function="swap", arguments=[4, 17, 29],
            profile=SCALAR_CFG_PROFILE)
        index = next(index for index, row in enumerate(evidence["obligations"])
                     if row["function"] == "swap" and row["block"] == "head")
        expected = ["more", "count", "left", "right", "left", "right"]
        self.assertEqual(evidence["obligations"][index]["observed"], expected)
        for label, observed in (
                ("deduplicated_branch_values", list(dict.fromkeys(expected))),
                ("reordered_branch_values", list(reversed(expected)))):
            with self.subTest(corruption=label):
                changed = deepcopy(evidence)
                changed["obligations"][index]["observed"] = observed
                self._reject_retained_scalar_evidence(result, candidate, changed)

    def test_retained_legacy_profiles_keep_normal_consumption(self):
        from hepta.hia_optimization import RESOURCE_CFG_PROFILE
        from tests.test_hia_program import arithmetic
        for version in range(1, 8):
            with self.subTest(version=version):
                document = arithmetic(typ="i32")
                document["schema"] = "hepta.hia.program.v" + str(version)
                changed = deepcopy(document)
                changed["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
                _result, _candidate, evidence = self._retained_structural_proof(
                    document, changed, function="calculate", arguments=[17, 29],
                    profile=RESOURCE_CFG_PROFILE)
                self.assertEqual(evidence["model_obligations"], [])
                self.assertEqual([(row["function"], row["block"], row["segment"], row["observed"])
                                  for row in evidence["obligations"]],
                                 [("calculate", "entry", 0, ["r"])])




    def test_retained_resource_counts_bind_calls_and_empty_legacy_inventory(self):
        from unittest.mock import patch
        from hepta.hia_optimization import RESOURCE_CFG_PROFILE
        from tests.test_hia_program import arithmetic

        for kind in ("calls", "legacy"):
            with self.subTest(profile=kind):
                if kind == "calls":
                    result, candidate, evidence = self._retained_scalar_call_proof(9)
                    expected = {"call": 3}
                else:
                    document = arithmetic(typ="i32")
                    changed = deepcopy(document)
                    changed["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
                    result, candidate, evidence = self._retained_structural_proof(
                        document, changed, function="calculate", arguments=[17, 29],
                        profile=RESOURCE_CFG_PROFILE)
                    expected = {}
                for side in ("before", "after"):
                    self.assertEqual(evidence["resource_delta"][side], expected)
                with patch("hepta.hia_optimization.verify_optimization",
                           side_effect=AssertionError("retained consumption restarted SMT verification")):
                    retained = self.service._verification(
                        result["verification_receipt"], self.session.context, candidate)
                    self.assertEqual(retained["checks"], result["checks"])
                    for side in ("before", "after"):
                        changes = {}
                        changed = deepcopy(evidence)
                        del changed["resource_delta"][side]
                        changes["missing_inventory"] = changed
                        for label, replacement in (("null_inventory", None), ("list_inventory", [])):
                            changed = deepcopy(evidence)
                            changed["resource_delta"][side] = replacement
                            changes[label] = changed
                        changed = deepcopy(evidence)
                        changed["resource_delta"][side]["unrelated.operation"] = 0
                        changes["extra_opcode"] = changed
                        if expected:
                            changed = deepcopy(evidence)
                            del changed["resource_delta"][side]["call"]
                            changes["missing_opcode"] = changed
                            for label, value in (("wrong_count", 4), ("float_count", 3.0),
                                                 ("bool_count", True), ("string_count", "3")):
                                changed = deepcopy(evidence)
                                changed["resource_delta"][side]["call"] = value
                                changes[label] = changed
                        for label, changed in changes.items():
                            with self.subTest(side=side, corruption=label):
                                self._reject_retained_scalar_evidence(result, candidate, changed)

if __name__ == "__main__":
    unittest.main()
