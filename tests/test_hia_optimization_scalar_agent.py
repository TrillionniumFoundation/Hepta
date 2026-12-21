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


if __name__ == "__main__":
    unittest.main()
