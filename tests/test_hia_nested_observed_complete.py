"""Original nested-frame intervals and fail-closed finite proof preparation."""
from copy import deepcopy
import unittest

from tools.hia_capability_trace import ROOT
from tools import hia_counted_vm_observation as vm
from tools.hia_nested_counted_call_cfg import capture
from tools.hia_nested_observed_complete import export, render


class NestedObservedCompleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "tests/fixtures/hia_call_cfg/nested_returned_loans.hepta").read_bytes()
        cls.source = capture(cls.raw)
        cls.observations = [vm.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 22 * count)
                            for count in (0, 1, 3, 17)]
        cls.proof, cls.manifest = render(cls.source, cls.observations)

    def test_original_sample_events_and_frames_are_consumed_exactly_once(self):
        for sample, observation, count in zip(self.manifest["samples"], self.observations, (0, 1, 3, 17)):
            with self.subTest(count=count):
                self.assertEqual(sample["actual_ticks"], 15 + 22 * count)
                self.assertEqual(sample["actual_frames"], 1 + 2 * count)
                self.assertEqual(sample["complete_cycles"], count)
                self.assertEqual([row["event"] for row in sample["coverage"]],
                                 list(range(len(observation["events"]))))
                self.assertEqual({row["frame"] for row in sample["coverage"]},
                                 set(range(1 + 2 * count)))

    def test_each_original_call_keeps_its_recursive_body_and_return_cost(self):
        sample, observation = self.manifest["samples"][1], self.observations[1]
        calls = [row for row in sample["operations"] if row["call"] is not None]
        self.assertEqual(len(calls), 2)
        seen = set()
        for row in calls:
            call = row["call"]
            frame = observation["frames"][call["frame"]]
            seen.add(frame["function"])
            self.assertEqual(frame["call_event"], row["event"])
            self.assertEqual(call["entry_event"], row["event"] + 1)
            self.assertEqual(call["return_event"] + 1, row["next_event"])
            self.assertEqual(call["body_ticks"], self.source["callee_costs"][frame["function"]]["body"])
            self.assertEqual(row["ticks"], 3 + call["body_ticks"])
        self.assertEqual(seen, {"pair", "pair_leaf"})
        outer = next(row for row in calls if observation["frames"][row["call"]["frame"]]["function"] == "pair")
        inner = next(row for row in calls if row is not outer)
        self.assertLess(outer["event"], inner["event"])
        self.assertLess(inner["next_event"], outer["next_event"])

    def test_wrong_prepared_nested_body_is_rechecked_against_original_source(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        call["body"].clear()
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            export(bad, self.observations)

    def test_omitted_nested_original_frame_is_rejected_before_emission(self):
        bad = deepcopy(self.observations)
        bad[1]["frames"].pop()
        with self.assertRaises(ValueError):
            export(self.source, bad)

    def test_the_four_original_normal_sample_counts_are_required(self):
        with self.assertRaisesRegex(ValueError, "four original normal sample counts"):
            export(self.source, self.observations[:3])

    def test_generated_declarations_keep_their_actual_scope_and_fixed_source_bound(self):
        self.assertFalse(self.manifest["kernel_checked"])
        self.assertFalse(self.manifest["general_evaluator_refinement_proved"])
        self.assertFalse(self.manifest["heap_refinement_proved"])
        self.assertFalse(self.manifest["static_resource_walk_kernel_checked"])
        self.assertTrue(self.manifest["all_original_call_entry_and_return_ticks_retained"])
        self.assertLessEqual(len(self.proof.encode()), 2 << 20)
        self.assertEqual(self.manifest["original_case_deadline_seconds"], 60)
        self.assertEqual(self.manifest["output_limit_bytes"], 1 << 20)
        self.assertEqual(len(self.manifest["models"]), 10)
        self.assertEqual(len(self.manifest["axiom_queries"]), 152)
        self.assertIn("HiaNestedCountedMeteredControl.Complete", self.proof)
        self.assertNotIn("sorry", self.proof)


if __name__ == "__main__":
    unittest.main()
