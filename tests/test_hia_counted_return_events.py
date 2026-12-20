"""Actual forwarded-return observation and contract binding controls."""
from copy import deepcopy
import unittest

from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returns


class ObservedReturnedLoanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observations = [physical.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 19 * count)
                            for count in (0, 1, 3, 17)]
        _, cls.complete = complete.export(cls.source, [row["original_scalar_observation"] for row in cls.observations])
        _, cls.heap = heap.export(cls.source, cls.observations, complete_manifest=cls.complete)
        _, cls.memory = memory.export(cls.source, cls.observations, cls.complete, cls.heap)
        cls.proof, cls.manifest = returns.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory)

    def test_forwarded_slots_keep_accepted_origins_even_when_arguments_alias(self):
        self.assertEqual([len(s["forwarded_effects"]) for s in self.manifest["samples"]], [0, 1, 3, 17])
        call = self.manifest["samples"][1]["calls"][0]
        actual = self.heap["samples"][1]["call_bindings"][0]
        self.assertEqual(actual["callee_arguments"][:2], [{"resource": 1}, {"resource": 1}])
        self.assertEqual([c["origin_slot"] for c in actual["contracts"]], [0, 1])
        forward = call["forwards"][0]
        self.assertEqual(forward["contract"], {"result_slot": 0, "origin_slot": 0, "mutable": False})
        self.assertEqual(forward["before_values"], [{"resource": 1}, {"resource": 3}])
        self.assertEqual(forward["after_values"], [{"resource": 4}, {"resource": 3}])
        self.assertEqual(forward["after_values"], actual["callee_returns"])
        self.assertEqual(call["existing_result_equality"], actual["name"] + "_results")
        self.assertFalse(self.manifest["kernel_checked"])
        self.assertFalse(self.manifest["general_evaluator_or_checker_refinement_proved"])

    def test_a_replaced_anchor_manifest_cannot_select_another_contract_slot(self):
        changed = deepcopy(self.memory)
        effect = self.manifest["samples"][1]["forwarded_effects"][0]
        changed["samples"][1]["anchors"][effect]["phase_lean"] = "(.returnedLoan 1)"
        with self.assertRaisesRegex(ValueError, "returned-loan memory input manifest changed"):
            returns.export(self.source, self.observations, self.complete, self.heap, changed)

    def test_an_observation_cannot_change_an_unrelated_slot_during_forwarding(self):
        changed = deepcopy(self.observations)
        forward = next(row for row in changed[1]["effects"] if row["kind"] == "forwarded_return")
        forward["return_values_before"][1] = {"resource": 1}
        with self.assertRaises(ValueError):
            returns.export(self.source, changed, self.complete, self.heap, self.memory)

    def test_zero_cycle_or_small_prefix_cannot_replace_the_original_samples(self):
        for observations in (self.observations[:1], self.observations[:3]):
            with self.subTest(count=len(observations)):
                with self.assertRaisesRegex(ValueError, "all four original observations"):
                    returns.export(self.source, observations, self.complete, self.heap, self.memory)


if __name__ == "__main__":
    unittest.main()
