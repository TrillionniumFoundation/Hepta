"""Finite policy-boundary controls, never actual native-NDU qualification."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_production_policy as policy
from tools.qualify_hia_macro_campaign import Evidence


def state(*, baseline=100_000_000, plans=(), ledger=()):
    return policy.state_from_observations(context_sha256="1"*64, objective_sha256="2"*64,
        agent_sha256="3"*64, installation={"worker_sha256":"4"*64,
            "backend_sha256":"5"*64,"catalog_sha256":"6"*64}, generation=1,
        ledger=list(ledger), stop_remaining_ns=baseline, plans=list(plans))


def plan(name, cost, *, uncertainty=0, tokens=0):
    return {"id": name, "actions": ["verify", "emit", "evaluate", "stop"],
        "remaining_cost_ns": cost, "uncertainty_ns": uncertainty,
        "model_tokens": tokens, "support_sha256": "7"*64}


def entry(*, wall=0, tokens=0, status="completed"):
    return {"id": "model.0", "phase": "model", "status": status,
        "wall_ns": wall, "model_tokens": tokens, "receipt_sha256": "8"*64}


class ProductionPolicyControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.evidence = Evidence(Path(self.temp.name)/"evidence")

    def tearDown(self):
        self.temp.cleanup()

    def observe(self, raw, arm="ordinary", bridge=None):
        return policy.advise(raw, arm, bridge=bridge, evidence=self.evidence)

    def test_original_stays_eligible_when_every_plan_is_worse(self):
        value = self.observe(state(plans=[plan("expensive", 100_000_001)]))
        self.assertEqual((value["selected_id"], value["next_action"]), ("abstain", "stop"))
        self.assertTrue(value["baseline_eligible"])
        self.assertFalse(value["decision_authorizes_adoption"])

    def test_equal_cost_keeps_original(self):
        value = self.observe(state(plans=[plan("tie", 100_000_000)]))
        self.assertEqual(value["selected_id"], "abstain")

    def test_strong_ordinary_compares_every_complete_plan(self):
        value = self.observe(state(plans=[plan("first", 90_000_000), plan("full", 10_000_000),
                                         plan("last", 80_000_000)]))
        self.assertEqual(value["selected_id"], "full")
        self.assertEqual(len(value["advice"]["considered_plans"]), 3)

    def test_uncertainty_is_part_of_ordinary_choice(self):
        value = self.observe(state(plans=[plan("cheap_point", 1, uncertainty=100_000_001),
                                         plan("robust", 20_000_000)]))
        self.assertEqual(value["selected_id"], "robust")

    def test_known_failed_costs_reduce_future_allowance(self):
        spent = entry(wall=179_900_000_000, tokens=32760, status="failed")
        value = self.observe(state(baseline=1_000_000_000,
            plans=[plan("too_many_tokens", 1, tokens=9), plan("fits", 20_000_000, tokens=8)], ledger=[spent]))
        self.assertEqual(value["selected_id"], "fits")
        self.assertEqual(value["advice"]["remaining_model_tokens"], 8)

    def test_unknown_model_cost_blocks_both_arms(self):
        raw = state(plans=[plan("cheap", 1)], ledger=[entry(tokens=None, status="unknown")])
        for arm in policy.ARMS:
            value = self.observe(raw, arm=arm)
            self.assertEqual(value["status"], "BLOCKED")
            self.assertEqual(value["native_attempts"], 0)
            self.assertFalse(value["economic_benefit_established"])

    def test_positive_plan_requires_real_native_bridge(self):
        value = self.observe(state(plans=[plan("cheap", 1)]), arm="ndu")
        self.assertEqual(value["status"], "BLOCKED")
        self.assertEqual(value["advice"]["reason"], "native_bridge_unavailable")
        self.assertFalse(value["native_ndu_evaluated"])

    def test_stopping_guard_cannot_replace_missing_native_arithmetic(self):
        from hepta import hia_ndu_native_policy
        before = policy.original._native_rank
        with patch.object(hia_ndu_native_policy, "_roles", side_effect=RuntimeError("native arithmetic unavailable")):
            with self.assertRaisesRegex(RuntimeError, "native arithmetic unavailable"):
                self.observe(state(baseline=0, plans=[plan("worse", 1)]), arm="ndu",
                    bridge={"binary": "/unopened-control-binary", "build_receipt": "/unopened-control-receipt"})
        self.assertIs(policy.original._native_rank, before)

    def test_original_function_and_global_bindings_are_not_mutated(self):
        function = policy.original.advise_macro
        bindings = function.__globals__.copy()
        self.observe(state(), arm="ndu")
        self.assertIs(policy.original.advise_macro, function)
        self.assertEqual(set(bindings), set(function.__globals__))
        self.assertTrue(all(function.__globals__[key] is value for key,value in bindings.items()))

    def test_source_snapshot_stays_the_exact_original(self):
        before = policy.source_identity()
        value = self.observe(state(plans=[plan("cheap", 1)]))
        self.assertEqual(value["original_sources"], policy.SOURCE_PINS)
        self.assertEqual(policy.source_identity(), before)

    def test_budget_cannot_be_enlarged_for_one_arm(self):
        decoded = policy.original._decode(state())
        decoded["budget"]["wall_ns"] += 1
        with self.assertRaises(ValueError):
            self.observe(policy.original.wire(decoded))

    def test_duplicate_or_undisclosed_actions_refuse_before_execution(self):
        for plans in ([plan("same", 1), plan("same", 2)],
                      [dict(plan("escape", 1), actions=["shell", "stop"])],
                      [dict(plan("mixed", 1), actions=["keep_existing", "adopt", "stop"])]):
            with self.subTest(plans=plans), self.assertRaises(ValueError):
                state(plans=plans)

    def test_recording_preserves_failed_original_streams_and_input(self):
        observation = {"schema":"hepta.hia.ndu-native-observation.v1", "stdin":b"original request",
            "native_identity":None, "pump":{"stdout":b"partial output", "stderr":b"retained error",
                "terminal_echild":False}, "response_admitted":False,
            "error":{"type":"ControlledFailure","message":"unit control, not an actual process"}}
        original = deepcopy(observation)
        saved = policy.retain_native_observation(observation,self.evidence)
        record = policy.original._decode((self.evidence.root/"objects"/saved).read_bytes())
        self.assertEqual(observation,original)
        self.assertFalse(record["response_admitted"])
        self.assertEqual((self.evidence.root/"objects"/record["stdin_sha256"]).read_bytes(),b"original request")
        self.assertEqual((self.evidence.root/"objects"/record["stdout_sha256"]).read_bytes(),b"partial output")
        self.assertEqual((self.evidence.root/"objects"/record["stderr_sha256"]).read_bytes(),b"retained error")


if __name__ == "__main__":
    unittest.main()
