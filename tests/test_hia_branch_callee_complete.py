"""Original selected branch events and bounded finite certificate generation."""
from copy import deepcopy
import unittest
from tools.hia_capability_trace import ROOT
from tools import hia_counted_vm_observation as vm
from tools.hia_branch_callee_call_cfg import capture
from tools.hia_branch_callee_observed_complete import export, render
from tools.hia_branch_callee_qualification_controls import edge_negatives, branch_negatives


class BranchCalleeCompleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "tests/fixtures/hia_call_cfg/branch_callee_returned_loans.hepta").read_bytes()
        cls.source = capture(cls.raw)
        cls.observations = [vm.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 25 * count)
                            for count in (0, 1, 3, 17)]
        cls.proof, cls.manifest = render(cls.source, cls.observations)

    def test_every_original_event_and_frame_is_consumed_once(self):
        for sample, observed, count in zip(self.manifest["samples"], self.observations, (0, 1, 3, 17), strict=True):
            with self.subTest(count=count):
                self.assertEqual((sample["actual_ticks"], sample["actual_frames"], sample["complete_cycles"]),
                                 (15 + 25 * count, 1 + 2 * count, count))
                self.assertEqual([row["event"] for row in sample["coverage"]], list(range(len(observed["events"]))))
                self.assertEqual({row["frame"] for row in sample["coverage"]}, set(range(1 + 2 * count)))

    def test_original_calls_keep_entry_all_blocks_and_return_ticks(self):
        sample, observed = self.manifest["samples"][1], self.observations[1]
        calls = [row for row in sample["operations"] if row["call"] is not None]
        self.assertEqual(len(calls), 2)
        for row in calls:
            call = row["call"]; frame = observed["frames"][call["frame"]]
            cost = self.source["callee_costs"][frame["function"]]
            self.assertEqual(frame["call_event"], row["event"])
            self.assertEqual(call["entry_event"], row["event"] + 1)
            self.assertEqual(call["return_event"] + 1, row["next_event"])
            self.assertEqual(call["frame_ticks"], cost["frame_ticks"])
            self.assertEqual(row["ticks"], 2 + call["frame_ticks"])
            self.assertEqual(len(call["original_branch_events"]), len(cost["branch_balances"]))

    def test_each_selected_edge_binds_actual_nonzero_total_environment_tail(self):
        for sample, count in zip(self.manifest["samples"], (0, 1, 3, 17), strict=True):
            states = {state["name"]: state for state in sample["states"]}
            edges = [edge for edge in sample["bindings"] if edge["role"] == "callee_edge"]
            self.assertEqual(len(edges), count)
            self.assertEqual([edge["source_slot_zero"] for edge in edges], list(range(count, 0, -1)))
            for edge in edges:
                self.assertEqual(states[edge["after"]]["fallback"], edge["source_slot_zero"])
                self.assertEqual(states[edge["after"]]["event"], states[edge["before"]]["event"] + 1)

    def test_guards_are_explicit_for_both_actual_arms(self):
        sample = self.manifest["samples"][2]
        branches = [segment for op in sample["operations"] if op["call"] is not None
                    for segment in op["call"]["segments"] if segment["terminator"] == "branch"]
        self.assertEqual([row["guard_value"] for row in branches], [0, 0, 1])
        self.assertEqual([row["selected_branch"] for row in branches], ["else", "else", "then"])
        for row in branches:
            self.assertIn("theorem " + row["guard_proof"] + " :", self.proof)
            self.assertIn("theorem " + row["balance_proof"] + " :", self.proof)

    def test_wrong_prepared_frame_path_is_rechecked_against_source(self):
        bad = deepcopy(self.source)
        call = next(row for row in bad["metered_projection"]["program"]["body"] if row["kind"] == "call")
        del call["frame"]["when_false"]
        with self.assertRaisesRegex(ValueError, "differ from the original checker"):
            export(bad, self.observations)

    def test_missing_original_frame_is_refused_before_emission(self):
        bad = deepcopy(self.observations); bad[1]["frames"].pop()
        with self.assertRaises(ValueError):
            export(self.source, bad)

    def test_all_four_original_normal_sample_counts_remain_required(self):
        with self.assertRaisesRegex(ValueError, "four original normal sample counts"):
            export(self.source, self.observations[:3])

    def test_edge_controls_keep_exact_positive_prefix_and_failure_ranges(self):
        controls = edge_negatives(self.proof, self.manifest)
        self.assertEqual({row["label"] for row in controls}, {
            "missing-original-callee-branch-tick", "changed-original-callee-edge-argument",
            "zeroed-original-callee-edge-tail"})
        for row in controls:
            self.assertLess(row["declaration_start"], row["declaration_stop_exclusive"])
            self.assertTrue(row["source"].endswith("end HiaBranchCalleeObservedVmComplete\n"))
            self.assertNotIn("sorry", row["source"])

    def test_branch_controls_cover_each_guard_edge_and_unselected_arm(self):
        controls = branch_negatives(self.proof, self.manifest, self.source)
        self.assertEqual({row["label"] for row in controls}, {
            "changed-callee-guard-then", "changed-callee-guard-else",
            "wrong-selected-callee-edge-then", "wrong-selected-callee-edge-else",
            "unbalanced-unselected-callee-arm"})
        for row in controls:
            self.assertLess(row["declaration_start"], row["declaration_stop_exclusive"])
            self.assertTrue(row["source"].endswith("end HiaBranchCalleeObservedVmComplete\n"))
            self.assertNotIn("sorry", row["source"])
        mutation = next(row["mutation"] for row in controls if row["label"] == "unbalanced-unselected-callee-arm")
        self.assertEqual((mutation["selected_arm"], mutation["changed_arm"]), ("then", "else"))
        self.assertEqual(mutation["changed_unselected_arm_ticks"], mutation["original_unselected_arm_ticks"] + 1)

    def test_scope_and_original_bounds_are_explicit(self):
        for key in ("kernel_checked", "general_evaluator_refinement_proved", "heap_refinement_proved",
                    "static_resource_walk_kernel_checked", "receipt_authorizes_execution"):
            self.assertFalse(self.manifest[key])
        self.assertTrue(self.manifest["all_original_call_entry_branch_jump_and_return_ticks_retained"])
        self.assertTrue(self.manifest["all_original_callee_block_transfers_explicit"])
        self.assertLessEqual(len(self.proof.encode()), 2 << 20)
        self.assertEqual(self.manifest["original_case_deadline_seconds"], 60)
        self.assertEqual(self.manifest["output_limit_bytes"], 1 << 20)
        self.assertEqual((len(self.manifest["models"]), len(self.manifest["axiom_queries"])), (10, 153))
        self.assertIn("HiaBranchCalleeMeteredControl.FrameRun", self.proof)
        self.assertNotIn("sorry", self.proof)


if __name__ == "__main__":
    unittest.main()
