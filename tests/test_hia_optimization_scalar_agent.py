"""Modern scalar proofs through actual Agent discovery, storage and consumption."""
from copy import deepcopy
import importlib.util
import unittest

from hepta.hia_agent_store import AgentRejected
from hepta.hia_optimization import SCALAR_CFG_PROFILE, _digest, fold_constants
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_optimization_scalar_cfg import affine, modern, scalar_calls, swapping_loop
from tests.test_hia_program import b, f, i, m, ret


class ScalarAgentCase(AgentToolCase):
    def verify_pair(self, document, changed, *, function="calculate", arguments=None):
        workload = {"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": function, "arguments": [0] if arguments is None else arguments}],
                    "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(workload)
        base = self.session.import_program(document)
        candidate = self.session.import_program(changed)
        result = self.session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        evidence = self.session.read_json(check["evidence_artifact"])
        if evidence.get("method") != "finite_domain" or check["status"] == "proved":
            self.assertEqual(evidence["candidate_sha256"], candidate["sha256"])
            self.assertEqual(evidence["base_sha256"], base["sha256"])
        self.assertFalse(check["execution_authority_granted"])
        self.assertFalse(check["global_safety_proved"])
        self.service._verification(result["verification_receipt"], self.session.context, candidate)
        return result, candidate, evidence

    def reject_evidence(self, result, candidate, evidence):
        # Model a producer mistake in private storage, including a fresh report digest.
        if "verification_sha256" in evidence:
            evidence["verification_sha256"] = _digest({
                k: v for k, v in evidence.items()
                if k not in {"proof_binding", "verification_sha256", "vm_counterexample"}})
        record = self.session.read_json(result["verification_receipt"])
        record["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        receipt = self.service.store.json(record, "verification-receipt")
        with self.assertRaises(AgentRejected) as caught:
            self.service._verification(receipt, self.session.context, candidate)
        self.assertEqual(caught.exception.code, "E_HIA_PROOF_SCOPE")


class FiniteScalarAgentTests(ScalarAgentCase):
    def test_unit_and_multiple_results_have_exact_entry_counts(self):
        one = f("one", [("x", "bool")], ["bool"], [], [b("entry", [("x", "bool")], [], ret("x"))])
        args = [("u", "unit")]
        pair = f("pair", args, ["unit", "unit"], [], [b("entry", args, [], ret("u", "u"))])
        for version in (8, 9):
            with self.subTest(version=version):
                original = modern(m(one, pair), version)
                if version == 9:
                    original["exports"] = ["one", "pair"]
                changed = deepcopy(original)
                block = changed["functions"][0]["blocks"][0]
                block["ops"] = [i("bool.not", ["x"], [("nx", "bool")]),
                                i("bool.not", ["nx"], [("xx", "bool")])]
                block["term"] = ret("xx")
                result, candidate, evidence = self.verify_pair(original, changed, function="one", arguments=[False])
                self.assertEqual(result["checks"][0]["status"], "proved")
                self.assertEqual(evidence["method"], "finite_domain")
                self.assertEqual(evidence["entry_cases"], {"one": 2, "pair": 1})
                self.assertEqual((evidence["checked"], evidence["required"]), (3, 3))
                for counts in ({"one": 3}, {"one": 1, "pair": 2},
                               {"one": 2, "other": 1}, {"one": 2, "pair": True}):
                    with self.subTest(counts=counts):
                        self.reject_evidence(result, candidate, dict(evidence, entry_cases=counts))
                # Keep the altered total internally consistent while omitting the pair.
                self.reject_evidence(result, candidate, dict(evidence, checked=2, required=2,
                                                             entry_cases={"one": 2}))

    def test_unit_input_can_expose_a_finite_counterexample(self):
        args = [("u", "unit"), ("x", "bool")]
        original = modern(m(f("calculate", args, ["bool", "unit"], [], [
            b("entry", args, [], ret("x", "u"))])), 9)
        changed = deepcopy(original)
        block = changed["functions"][0]["blocks"][0]
        block["ops"] = [i("bool.not", ["x"], [("nx", "bool")])]
        block["term"] = ret("nx", "u")
        result, _, evidence = self.verify_pair(original, changed, arguments=[None, False])
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.assertEqual(evidence["method"], "finite_domain")
        self.assertEqual(evidence["required"], 2)
        self.assertEqual(evidence["counterexample"]["arguments"], [None, False])
        self.assertEqual(evidence["before"]["values"], [False, None])
        self.assertEqual(evidence["after"]["values"], [True, None])


@unittest.skipUnless(importlib.util.find_spec("z3"), "pinned Z3 is required")
class ModernScalarAgentTests(ScalarAgentCase):
    def prove(self, document, changed, **kwargs):
        result, _, evidence = self.verify_pair(document, changed, **kwargs)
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
        self.assertEqual(evidence["profile"], SCALAR_CFG_PROFILE)
        return evidence

    def test_finite_enumeration_cannot_omit_a_public_multiple_result_entry(self):
        args = [("x", "u8"), ("y", "u8")]
        one = f("one", args[:1], ["u8"], [], [b("entry", args[:1], [], ret("x"))])
        pair = f("pair", args, ["u8", "u8"], [], [b("entry", args, [], ret("x", "y"))])
        for version in (8, 9):
            with self.subTest(version=version):
                original = modern(m(one, pair), version)
                if version == 9:
                    original["exports"] = ["one", "pair"]
                changed = deepcopy(original)
                changed["functions"][1]["blocks"][0]["term"] = ret("y", "x")
                result, _, evidence = self.verify_pair(original, changed, function="one")
                self.assertEqual(result["checks"][0]["status"], "refuted")
                replay = evidence["vm_counterexample"]
                self.assertEqual(replay["case"]["function"], "pair")
                x, y = replay["case"]["arguments"]
                self.assertNotEqual(x, y)
                self.assertEqual(replay["before"]["values"], [x, y])
                self.assertEqual(replay["after"]["values"], [y, x])

    def test_distinct_scalar_return_has_a_replayable_counterexample(self):
        args = [("x", "u32"), ("y", "u32")]
        original = modern(m(f("calculate", args, ["u32"], [], [b("entry", args, [], ret("x"))])), 9)
        changed = deepcopy(original)
        changed["functions"][0]["blocks"][0]["term"] = ret("y")
        result, candidate, evidence = self.verify_pair(original, changed, arguments=[0, 0])
        self.assertEqual(result["checks"][0]["status"], "refuted")
        replay = evidence["vm_counterexample"]
        x, y = replay["case"]["arguments"]
        self.assertNotEqual(x, y)
        self.assertEqual(replay["before"]["values"], [x])
        self.assertEqual(replay["after"]["values"], [y])
        for key, field, replacement in (("case", "arguments", [y, x]),
                                        ("before", "values", [x ^ 1]),
                                        ("after", "values", [y ^ 1])):
            with self.subTest(key=key):
                stale = deepcopy(evidence)
                stale["vm_counterexample"][key][field] = replacement
                self.reject_evidence(result, candidate, stale)

    def test_symbolic_call_result_is_not_a_public_input(self):
        args = [("x", "u32"), ("y", "u32")]
        inner = f("inner", args, ["u32"], [], [b("entry", args, [], ret("x"))])
        call = i("call", ["x", "y"], [("called", "u32")], function="inner")
        outer = f("calculate", args, ["u32"], [], [b("entry", args, [call], ret("called"))])
        original = modern(m(outer, inner), 9)
        original["exports"] = ["calculate"]
        changed = deepcopy(original)
        changed["functions"][0]["blocks"][0]["term"] = ret("x")
        result, _, evidence = self.verify_pair(original, changed, arguments=[17, 29])
        self.assertEqual(evidence["obligations"][-1]["result"], "sat")
        self.assertEqual(result["checks"][0]["status"], "unknown")
        self.assertNotIn("vm_counterexample", evidence)

    def test_unreachable_loop_state_cannot_refute_the_entry(self):
        original = swapping_loop(8)
        changed = deepcopy(original)
        # The body only runs when remaining != 0. Its local model permits 0.
        changed["functions"][0]["blocks"][2]["ops"][2]["op"] = "int.sub.wrap"
        result, _, evidence = self.verify_pair(original, changed, function="swap", arguments=[0, 17, 29])
        last = evidence["obligations"][-1]
        self.assertEqual((last["block"], last["result"]), ("body", "sat"))
        self.assertEqual(result["checks"][0]["status"], "unknown")
        self.assertNotIn("vm_counterexample", evidence)

    def test_scalar_receipt_binds_repeated_results_and_call_segments(self):
        args = [("x", "u32"), ("y", "u32")]
        inner = f("inner", args, ["u32"], [], [b("entry", args, [], ret("x"))])
        ops = [i("call", ["x", "y"], [("called", "u32")], function="inner"),
               i("bit.or", ["called", "called"], [("alias", "u32")])]
        outer = f("calculate", args, ["u32"] * 3, [], [
            b("entry", args, ops, ret("called", "y", "called"))])
        original = modern(m(outer, inner), 9)
        original["exports"] = ["calculate"]
        changed = deepcopy(original)
        changed["functions"][0]["blocks"][0]["term"] = ret("alias", "y", "alias")
        result, candidate, evidence = self.verify_pair(original, changed, arguments=[17, 29])
        self.assertEqual(result["checks"][0]["status"], "proved")
        rows = evidence["obligations"]
        self.assertEqual([(r["function"], r["segment"]) for r in rows],
                         [("inner", 0), ("calculate", 0), ("calculate", 1)])
        self.assertEqual(rows[-1]["observed"], ["called", "y", "called"])
        self.assertEqual(rows[-1]["candidate_observed"], ["alias", "y", "alias"])
        for label, change in (
            ("missing", lambda r: r[-1].pop("candidate_observed")),
            ("base order", lambda r: r[-1].update(observed=["y", "called", "called"])),
            ("candidate repeats", lambda r: r[-1].update(candidate_observed=["alias", "y", "y"])),
            ("block", lambda r: r[-1].update(block="other")),
            ("segment", lambda r: r[-1].update(segment=0)),
            ("call", lambda r: r[1].update(candidate_observed=["x", "y"])),
            ("duplicate", lambda r: r.append(deepcopy(r[-1]))),
            ("incomplete", lambda r: r.pop()),
            ("order", lambda r: r.reverse()),
        ):
            with self.subTest(change=label):
                altered = deepcopy(evidence)
                change(altered["obligations"])
                self.reject_evidence(result, candidate, altered)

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
