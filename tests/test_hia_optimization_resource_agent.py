"""Modern resource proofs through actual Agent storage and receipt consumers.

Corrupt private records model producer/storage mistakes, not write authority
available to an ordinary artifact client.
"""
from copy import deepcopy
import importlib.util
import unittest

from hepta.hia_agent_store import AgentRejected
from hepta.hia_optimization import RESOURCE_V89_PROFILE
from hepta.hia_optimization_models import word_model_obligation_names
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_optimization_v89 import equivalent_literal
from tests.test_hia_returned_loan_interfaces import choose_loan
from tests.test_hia_returned_loans import loan_program
from tools.hia_word_memory_cases import owned_program


@unittest.skipUnless(importlib.util.find_spec("z3"), "pinned Z3 is required")
class ModernResourceAgentTests(AgentToolCase):
    def prove(self, document, *, function, arguments):
        workload = {"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": function, "arguments": arguments}],
                    "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(workload)
        base = self.session.import_program(document)
        candidate = self.session.import_program(equivalent_literal(document))
        result = self.session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        self.assertEqual(check["status"], "proved", check)
        self.assertEqual(check["checker"]["method"], "compositional_scalar_effect")
        self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
        self.assertIn("v8/v9", check["domain"])
        structural = next(row["statement"] for row in check["assumptions"]
                          if row["id"] == "structural_correspondence")
        self.assertIn("formal returned-loan origins", structural)
        self.assertIn("closed ordered resource/call", structural)
        self.assertTrue({"resource_model_implementation", "resource_cfg_termination",
                         "vm_tick_preservation", "core_to_machine_refinement",
                         "whole_language_soundness"} <=
                        {row["id"] for row in check["unproved_obligations"]})
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], RESOURCE_V89_PROFILE)
        self.assertEqual(evidence["candidate_sha256"], candidate["sha256"])
        self.assertEqual(evidence["base_sha256"], base["sha256"])
        self.assertNotEqual(candidate["sha256"], base["sha256"])
        self.assertTrue(evidence["claims"]["returned_loan_contracts_preserved"])
        self.assertFalse(evidence["claims"]["backend_refinement_proved"])
        self.assertFalse(check["execution_authority_granted"])
        self.assertFalse(check["global_safety_proved"])
        self.service._verification(result["verification_receipt"], self.session.context, candidate)
        return result, candidate, evidence

    def reject_evidence(self, result, candidate, evidence):
        record = self.session.read_json(result["verification_receipt"])
        record["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        receipt = self.service.store.json(record, "verification-receipt")
        with self.assertRaises(AgentRejected) as caught:
            self.service._verification(receipt, self.session.context, candidate)
        self.assertEqual(caught.exception.code, "E_HIA_PROOF_SCOPE")

    def test_returned_read_and_mutable_recursive_loans_are_consumed(self):
        for mode in ("read", "mut"):
            document = loan_program(mode, "recursive")
            _result, _candidate, evidence = self.prove(
                document, function=document["exports"][0], arguments=[3, 253])
            contracts = evidence["resource_model"]["returned_loan_contracts"]
            self.assertTrue(any(any(origin is not None for origin in row["return_loans"])
                                for row in contracts))
            self.assertEqual(evidence["model_obligations"], [])

    def test_word_evidence_and_its_discovery_keep_the_separate_scope(self):
        _result, _candidate, evidence = self.prove(
            owned_program(), function="load_le", arguments=[17, 1, 42, 8])
        self.assertEqual([row["model"] for row in evidence["model_obligations"]],
                         word_model_obligation_names(evidence["resource_model"]["word_operations"]))
        self.assertEqual(len(evidence["model_obligations"]), 7)
        guide = self.session.read(self.session.manifest["resources"]["resource_cfg_optimization_guide"]).decode()
        self.assertIn(RESOURCE_V89_PROFILE, guide)
        self.assertIn("backend_refinement_proved", guide)
        registry = self.session.read_json(self.session.manifest["resources"]["language_registry"])
        self.assertIn(RESOURCE_V89_PROFILE, str(registry))
        described = self.service.call("hia_describe", {"section": "language"})
        self.assertIn(self.service.resources["resource_cfg_optimization_guide"],
                      described["result"]["resources"])

    def test_missing_renamed_unknown_queries_and_escalated_claims_are_rejected(self):
        result, candidate, evidence = self.prove(
            owned_program(), function="store_be", arguments=[17, 1, 42, 8])
        changes = []
        missing = deepcopy(evidence)
        missing["model_obligations"].pop()
        changes.append(missing)
        renamed = deepcopy(evidence)
        renamed["model_obligations"][0]["model"] = "unrelated-model"
        changes.append(renamed)
        unknown = deepcopy(evidence)
        unknown["model_obligations"][0]["result"] = "unknown"
        changes.append(unknown)
        unbounded = deepcopy(evidence)
        unbounded["domain"] = "all Core and native executions without premises"
        changes.append(unbounded)
        for claim in ("backend_refinement_proved", "native_execution_qualified",
                      "whole_language_soundness_proved", "resource_operation_rewrites_proved",
                      "termination_proved"):
            escalated = deepcopy(evidence)
            escalated["claims"][claim] = True
            changes.append(escalated)
        for changed in changes:
            with self.subTest(change=changes.index(changed)):
                self.reject_evidence(result, candidate, changed)

    def test_self_consistent_forged_origin_is_rebound_to_actual_core(self):
        result, candidate, evidence = self.prove(choose_loan(), function="entrypoint", arguments=[])
        changed = deepcopy(evidence)
        for model in (changed["resource_model"],
                      changed["core_profile_selection"]["base"]["resource_model"],
                      changed["core_profile_selection"]["candidate"]["resource_model"]):
            model["returned_loan_contracts"][1]["return_loans"] = ["right"]
        self.reject_evidence(result, candidate, changed)

    def test_self_consistent_erased_word_model_is_rebound_to_actual_core(self):
        result, candidate, evidence = self.prove(
            owned_program(), function="load_be", arguments=[17, 1, 42, 8])
        changed = deepcopy(evidence)
        for model in (changed["resource_model"],
                      changed["core_profile_selection"]["base"]["resource_model"],
                      changed["core_profile_selection"]["candidate"]["resource_model"]):
            for operation in model["word_operations"]:
                del model["barriers"][operation]
            model["word_operations"] = []
        changed["model_obligations"] = []
        changed["claims"]["word_memory_model_relations_checked"] = False
        self.reject_evidence(result, candidate, changed)


if __name__ == "__main__":
    unittest.main()
