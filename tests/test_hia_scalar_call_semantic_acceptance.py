"""Pure-Core semantic gate controls; fixture receipts are not native proofs."""
from copy import deepcopy
from types import MethodType, SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService, _signatures
from hepta.hia_agent_store import AgentRejected
from hepta.hia_program import execute_program, verify_program
from hepta.hia_scalar_call_execution_scope import PROFILE
from hepta.hia_compiler_producer import (
    SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION,
    SELFHOST_SCALAR_LEAF_DELIVERY, SELFHOST_SCALAR_LEAF_EXECUTION,
    SELFHOST_SCALAR_LEAF_IMMEDIATES_DELIVERY, SELFHOST_SCALAR_LEAF_IMMEDIATES_EXECUTION)

CHECKED_MODES = ("scalar-call", "selfhost-shared", "selfhost-leaf", "selfhost-leaf-immediates")


def programs():
    params = [{"name": "value", "type": "u8"}]
    def fn(name, ops, returned):
        return {"name": name, "params": deepcopy(params), "returns": ["u8"],
            "effects": [], "entry": "entry", "blocks": [{"id": "entry",
            "params": deepcopy(params), "ops": ops, "term": {"op": "ret", "values": [returned]}}]}
    left = {"schema": "hepta.hia.program.v8", "module": "semantic_gate", "exports": ["identity"],
        "functions": [fn("helper", [], "value"), fn("identity", [
            {"op": "call", "args": ["value"], "out": [{"name": "result", "type": "u8"}],
             "attrs": {"function": "helper"}}], "result")]}
    right = deepcopy(left)
    block = right["functions"][0]["blocks"][0]
    block["ops"] = [
        {"op": "const", "args": [], "out": [{"name": "mask", "type": "u8"}], "attrs": {"value": 127}},
        {"op": "bit.and", "args": ["value", "mask"], "out": [{"name": "masked", "type": "u8"}], "attrs": {}}]
    block["term"]["values"] = ["masked"]
    return verify_program(left), verify_program(right)


def leaf_programs():
    result = []
    for program in programs():
        document = program.as_dict()
        function = document["functions"][0]
        function["name"] = "identity"
        document["functions"] = [function]
        checked = verify_program(document)
        # These are admitted pure-u8 Core programs for both original modes.
        from hepta.hia_selfhost_scalar_shared import _admit
        from hepta.hia_scalar_leaf import _scope
        _admit(checked)
        _scope(checked)
        result.append(checked)
    return tuple(result)


class Fixture:
    """Exercise the real acceptance methods without constructing native bytes."""
    def __init__(self, left, right, *, scalar=True, mode=None, behavior=None):
        self.left, self.right = left, right
        self.mode = mode if mode is not None else ("scalar-call" if scalar else "default")
        self.scalar_call_execution = PROFILE if self.mode == "scalar-call" else None
        profiles = {
            "selfhost-shared": (SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION),
            "selfhost-leaf": (SELFHOST_SCALAR_LEAF_DELIVERY, SELFHOST_SCALAR_LEAF_EXECUTION),
            "selfhost-leaf-immediates": (SELFHOST_SCALAR_LEAF_IMMEDIATES_DELIVERY,
                                         SELFHOST_SCALAR_LEAF_IMMEDIATES_EXECUTION)}
        self.producer = (SimpleNamespace(delivery_profile=profiles[self.mode][0],
            execution_profile=profiles[self.mode][1]) if self.mode in profiles else None)
        self.identities = {"fixture": "source-only"}
        self.context = {"ref": {"id": "context"}, "objective": {"id": "objective"},
                        "baseline_core_sha256": left.sha256}
        self.objective = {"required_claims": ["core_admission", "lowering_refinement"]}
        self.baseline, self.candidate, self.core, self.build = ({"id": x} for x in ("base", "candidate", "core", "build"))
        self.receipts = {
            "core": {"checks": [{"claim": "core_admission", "status": "proved"}],
                     "subject": {"kind": "core"}, "base_core_sha256": None},
            "machine": {"checks": [{"claim": "lowering_refinement", "status": "proved"}],
                "subject": {"kind": "native_artifact", "native_artifact": self.candidate,
                            "build_receipt": self.build}, "base_core_sha256": None}}
        if behavior is not None:
            self.receipts["behavior"] = behavior
        self.refs = [{"id": key} for key in self.receipts]
        self.evaluation = {"context": self.context["ref"], "candidate_artifact": self.candidate,
            "baseline_artifact": self.baseline, "installation": self.identities,
            "build_receipt": self.build, "baseline_core_sha256": left.sha256}
        self.store = SimpleNamespace(get_json=lambda ref, **kw: (
            self.objective if ref == self.context["objective"] else self.evaluation, None))
        self._required_claims = MethodType(HIAAgentService._required_claims, self)

    def _native(self, artifact, context):
        assert context == self.context["ref"] and artifact in (self.baseline, self.candidate)
        program = self.left if artifact == self.baseline else self.right
        return b"", {"candidate": self.core, "machine_plan": None, "output_kind": "shared",
                     "signatures": _signatures(program)}, program

    def _verification(self, ref, context, candidate):
        assert context == self.context["ref"] and candidate == self.core
        return self.receipts[ref["id"]]

    def _build_receipt(self, ref, context, artifact):
        assert ref == self.build and context == self.context["ref"] and artifact == self.candidate
        return {}

    def _context(self, ref):
        assert ref == self.context["ref"]
        return self.context

    def _reject_hosted_execution(self): pass
    _selfhost_shared = HIAAgentService._selfhost_shared
    _selfhost_leaf = HIAAgentService._selfhost_leaf
    _selfhost_leaf_immediates = HIAAgentService._selfhost_leaf_immediates
    _leaf_delivery = HIAAgentService._leaf_delivery
    _scalar_delivery = HIAAgentService._scalar_delivery
    _selfhost_execution = HIAAgentService._selfhost_execution
    _checked_execution = HIAAgentService._checked_execution
    def _execution_inputs(self, artifact, context): return {"subject_ref": artifact}
    _execution_field = HIAAgentService._execution_field
    _execution_profile = HIAAgentService._execution_profile
    def _check_execution_evaluation(self, evaluation, context):
        assert evaluation == self.evaluation and context == self.context

    def _conditional_slot(self, _):
        raise AssertionError("semantic refusal must precede slot mutation")


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.left, self.right = programs()
        self.leaves = leaf_programs()

    def fixtures(self, *, same=False, status=None, wrong_base=False):
        for mode in CHECKED_MODES:
            left, right = (self.left, self.right) if mode == "scalar-call" else self.leaves
            if same:
                right = left
            behavior = None if status is None else {
                "checks": [{"claim": "behavior_equivalence", "status": status}],
                "subject": {"kind": "core"},
                "base_core_sha256": right.sha256 if wrong_base else left.sha256}
            yield Fixture(left, right, mode=mode, behavior=behavior)

    def refuse(self, fixture):
        before = deepcopy(fixture.objective)
        with self.assertRaises(AgentRejected) as caught:
            fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, fixture.left.sha256)
        self.assertEqual(caught.exception.code, "E_HIA_CLAIM_REQUIRED")
        self.assertIn("behavior_equivalence", str(caught.exception))
        self.assertEqual(fixture.objective, before)

    def test_actual_core_sample_agreement_is_not_equivalence(self):
        from hepta.hia_agent_scalar_call_execution import admit_program
        admit_program(self.left)
        admit_program(self.right)
        self.assertEqual(_signatures(self.left), _signatures(self.right))
        self.assertNotEqual(self.left.sha256, self.right.sha256)
        self.assertEqual(execute_program(self.left, "identity", [23])["values"],
                         execute_program(self.right, "identity", [23])["values"])
        self.assertEqual(execute_program(self.left, "identity", [128])["values"], [128])
        self.assertEqual(execute_program(self.right, "identity", [128])["values"], [0])

    def test_machine_proof_cannot_replace_core_equivalence(self):
        for fixture in self.fixtures():
            with self.subTest(mode=fixture.mode):
                self.assertTrue(fixture._checked_execution())
                self.refuse(fixture)

    def test_same_core_original_claims_remain_sufficient(self):
        for fixture in self.fixtures(same=True):
            with self.subTest(mode=fixture.mode):
                self.assertIs(fixture._required_claims(fixture.context, fixture.candidate,
                    fixture.refs, fixture.left.sha256), fixture.objective)

    def test_default_profile_acceptance_is_unchanged(self):
        fixture = Fixture(self.left, self.right, scalar=False)
        self.assertFalse(fixture._checked_execution())
        self.assertIs(fixture._required_claims(fixture.context, fixture.candidate, fixture.refs,
                                              self.left.sha256), fixture.objective)

    def test_behavior_receipt_for_another_baseline_refuses(self):
        for fixture in self.fixtures(status="proved", wrong_base=True):
            with self.subTest(mode=fixture.mode):
                self.refuse(fixture)

    def test_unproved_behavior_receipts_refuse(self):
        for status in ("unknown", "unsupported", "refuted"):
            for fixture in self.fixtures(status=status):
                with self.subTest(mode=fixture.mode, status=status):
                    self.refuse(fixture)

    def test_evaluate_and_adopt_reach_the_same_gate_before_effects(self):
        for fixture in self.fixtures():
            evaluate = {"context": fixture.context["ref"], "baseline_artifact": fixture.baseline,
                "candidate_artifact": fixture.candidate, "build_receipt": fixture.build,
                "verification_receipts": fixture.refs}
            adopt = {"context": fixture.context["ref"], "candidate_artifact": fixture.candidate,
                "evaluation_receipt": {"id": "evaluation"}, "verification_receipts": fixture.refs}
            for method, args in ((HIAAgentService._hia_evaluate, evaluate), (HIAAgentService._hia_adopt, adopt)):
                with self.subTest(mode=fixture.mode, entry=method.__name__), patch("subprocess.Popen",
                        side_effect=AssertionError("native child started")) as process:
                    with self.assertRaises(AgentRejected) as caught:
                        method(fixture, args)
                    self.assertEqual(caught.exception.code, "E_HIA_CLAIM_REQUIRED")
                    self.assertIn("behavior_equivalence", str(caught.exception))
                    process.assert_not_called()

    def test_original_leaf_modes_keep_actual_finite_equivalence(self):
        left, different = self.leaves
        document = different.as_dict()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 255
        equivalent = verify_program(document)
        for mode in CHECKED_MODES[1:]:
            fixture = Fixture(left, equivalent, mode=mode)
            with self.subTest(mode=mode):
                status, _domain, evidence = HIAAgentService._behavior_equivalence(
                    fixture, left, equivalent, 10000)
                self.assertEqual(status, "proved", evidence)
                self.assertEqual(evidence["method"], "finite_domain")
                fixture.receipts["behavior"] = {
                    "checks": [{"claim": "behavior_equivalence", "status": status}],
                    "subject": {"kind": "core"}, "base_core_sha256": left.sha256}
                fixture.refs.append({"id": "behavior"})
                self.assertIs(fixture._required_claims(fixture.context, fixture.candidate,
                    fixture.refs, left.sha256), fixture.objective)



if __name__ == "__main__":
    unittest.main()
