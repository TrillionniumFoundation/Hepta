"""Typed workload expectations through the original Agent tool fixture."""
from __future__ import annotations

import unittest

from tests.test_hia_agent_native_tools import AgentToolCase


class ExpectedScalarTypeTests(AgentToolCase):
    @staticmethod
    def identity_program(typ):
        params = [{"name": "value", "type": typ}]
        return {"schema": "hepta.hia.program.v2", "module": "expected_scalar_" + typ,
            "functions": [{"name": "identity", "params": params, "returns": [typ],
                "effects": [], "entry": "entry", "blocks": [{
                    "id": "entry", "params": params, "ops": [],
                    "term": {"op": "ret", "values": ["value"]}}]}]}

    def check_expectation(self, typ, argument, declared, *, reject_expected=False):
        document = self.identity_program(typ)
        work = {"schema": "hepta.hia.agent.workload.v1", "cases": [{
            "function": "identity", "arguments": [argument],
            "expected": {"status": "returned", "values": [declared]}}],
            "warmup_iterations": 0, "repetitions": 1}
        _base, _candidate, baseline, build, receipts = self.build_pair(
            document=document, candidate=document, workload=work)
        if reject_expected:
            # Inspect status explicitly so an unfixed server prints its actual
            # completed response. ToolClient schema validation stays enabled.
            rejected = self.client.call("hia_evaluate", self.session.arguments(
                baseline_artifact=baseline["native_artifact"],
                candidate_artifact=build["native_artifact"],
                build_receipt=build["build_receipt"],
                verification_receipts=receipts), expected_status=None)
            self.assertEqual(rejected["status"], "rejected", rejected)
            self.assertEqual(rejected["error"]["code"], "E_HIA_WORKLOAD_EXPECTATION")
            self.assertEqual(rejected["error"]["phase"], "execution")
            return
        evaluated = self.session.evaluate(baseline, build, receipts=receipts)
        self.assertEqual(evaluated["outcome"], "unchanged")
        self.assertTrue(evaluated["planned_workload_complete"])
        self.assertTrue(evaluated["termination_confirmed"])
        measured = self.session.read_json(evaluated["measurements"])
        self.assertEqual(measured["planned_cases"], 1)
        self.assertEqual(len(measured["observations"]), 1)
        row = measured["observations"][0]
        self.assertEqual(row["index"], 0)
        for label in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            observed = row[label]
            self.assertEqual(observed["status"], "returned")
            self.assertEqual(len(observed["values"]), 1)
            self.assertIs(type(observed["values"][0]), type(argument))
            self.assertEqual(observed["values"], [argument])

    def test_u8_zero_accepts_integer_zero(self):
        self.check_expectation("u8", 0, 0)

    def test_u8_one_accepts_integer_one(self):
        self.check_expectation("u8", 1, 1)

    def test_bool_false_accepts_boolean_false(self):
        self.check_expectation("bool", False, False)

    def test_bool_true_accepts_boolean_true(self):
        self.check_expectation("bool", True, True)

    def test_u8_zero_rejects_boolean_false(self):
        self.check_expectation("u8", 0, False, reject_expected=True)

    def test_u8_one_rejects_boolean_true(self):
        self.check_expectation("u8", 1, True, reject_expected=True)

    def test_bool_false_rejects_integer_zero(self):
        self.check_expectation("bool", False, 0, reject_expected=True)

    def test_bool_true_rejects_integer_one(self):
        self.check_expectation("bool", True, 1, reject_expected=True)


if __name__ == "__main__":
    unittest.main()
