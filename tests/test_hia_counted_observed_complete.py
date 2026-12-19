"""Original VM observations, finite Complete export and boundary-control data."""
import copy
import unittest

from tools.hia_counted_call_cfg import capture, render
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_vm_observation as vm
from tools.qualify_hia_capability_call_cfg_trace import CASES
from tools.qualify_hia_counted_call_cfg import SOURCE_FILES, vm_observations
from tools.qualify_hia_observed_complete import SCALAR_RETURN_CASE, negative_controls


class CountedObservedCompleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = []
        for path in (*CASES, SCALAR_RETURN_CASE):
            source = capture(path.read_bytes())
            samples = vm_observations(path.read_bytes(), source)
            observations = [row["original_frame_observation"] for row in samples]
            added, manifest = complete.export(source, observations)
            proof = render(source) + "\n" + vm.render(source, observations) + "\n" + added
            cls.cases.append((source, observations, proof, manifest))

    def test_original_entries_operations_terminators_and_frames_are_accounted_once(self):
        for _, observations, proof, manifest in self.cases:
            self.assertEqual([row["complete_cycles"] for row in manifest["samples"]], [0, 1, 3, 17])
            self.assertLessEqual(len(proof.encode()), 2 << 20)
            for observed, sample in zip(observations, manifest["samples"], strict=True):
                self.assertEqual([row["event"] for row in sample["coverage"]], list(range(len(observed["events"]))))
                self.assertEqual(sample["actual_ticks"], observed["result"]["steps"])
                self.assertEqual(sum(row["meaning"] == "root_entry" for row in sample["coverage"]), 1)
                for role in ("leaf_entry", "leaf_return"):
                    self.assertEqual(sum(row["meaning"] == role for row in sample["coverage"]),
                                     len(observed["frames"]) - 1)
                for operation in sample["operations"]:
                    if operation["call"]:
                        call = operation["call"]
                        self.assertEqual(operation["ticks"], 1 + 1 + len(call["body_events"]) + 1)
                        self.assertEqual(operation["next_event"], call["return_event"] + 1)

    def test_defined_scalar_prefixes_match_actual_values_and_nonzero_tails_transfer(self):
        for _, observations, _, manifest in self.cases:
            for observed, sample in zip(observations, manifest["samples"], strict=True):
                states = {state["name"]: state for state in sample["states"]}
                for state in states.values():
                    scalars = observed["events"][state["event"]]["scalars"]
                    self.assertEqual({value["name"]: state["values"][i]
                        for i, value in enumerate(state["defined"]) if value["name"] in scalars},
                        {name: int(value) for name, value in scalars.items()})
                header = next(row for row in sample["visits"] if row["role"] == "header")
                self.assertEqual(states[header["before"]]["fallback"], sample["arguments"][0])
                for edge in sample["bindings"]:
                    before, after = states[edge["before"]], states[edge["after"]]
                    self.assertEqual(after["fallback"], before["values"][0])
                    self.assertEqual(after["values"], [before["values"][i] for i in edge["arguments"]])

    def test_nonzero_scalar_return_is_observed_with_both_borrow_results(self):
        source, observed, _, manifest = self.cases[2]
        sample = manifest["samples"][1]
        states = {state["name"]: state for state in sample["states"]}
        call = next(row for row in sample["operations"] if row["call"])
        after = states[call["after"]]
        self.assertEqual([value["type"] for value in after["defined"][-3:]], ["readbuf", "readbuf", "u8"])
        self.assertEqual(after["values"][-3:], [0, 0, 19])
        self.assertEqual(observed[1]["result"]["result"], 38)
        self.assertEqual((source["ticks"]["base"], source["ticks"]["period"]), (15, 19))

    def test_changed_original_callee_state_is_refused_before_witness_export(self):
        source, original, _, _ = self.cases[0]
        observed = copy.deepcopy(original)
        row = next(row for row in observed[1]["events"] if row["frame"] == 1 and row["role"] == "operation")
        row["scalars"]["index"] = 1
        with self.assertRaisesRegex(ValueError, "entry scalar arguments"):
            complete.export(source, observed)

    def test_source_projection_and_exact_four_sample_order_are_mandatory(self):
        source, observations, _, _ = self.cases[0]
        changed = copy.deepcopy(source)
        call = next(row for row in changed["metered_projection"]["program"]["body"] if row["kind"] == "call")
        call["arguments"].reverse()
        with self.assertRaisesRegex(ValueError, "source observations"):
            complete.export(changed, observations)
        with self.assertRaisesRegex(ValueError, "four normal VM samples"):
            complete.export(source, observations[:2])
        with self.assertRaisesRegex(ValueError, "counts or order"):
            complete.export(source, list(reversed(observations)))

    def test_six_negative_boundaries_keep_precise_declaration_ranges(self):
        controls = negative_controls(self.cases[0][2], self.cases[0][3], self.cases[2][2], self.cases[2][3])
        self.assertEqual({row["label"] for row in controls}, {
            "missing-leaf-entry-or-return-tick", "changed-observed-leaf-argument",
            "zeroed-unbound-transfer-tail", "changed-observed-subtraction",
            "changed-observed-scalar-return", "missing-root-entry-tick"})
        for control in controls:
            self.assertLess(control["declaration_start"], control["declaration_stop_exclusive"])
            self.assertEqual(control["source"].splitlines()[-1], "end HiaObservedVmComplete")
            self.assertTrue(control["source"].splitlines()[control["declaration_start"] - 1].startswith("theorem "))

    def test_scope_and_current_qualifier_source_set_include_new_bridge(self):
        for name in (complete.MODEL_PATH, "tools/hia_counted_observed_complete.py",
                     "tools/qualify_hia_observed_complete.py", "tests/test_hia_counted_observed_complete.py"):
            self.assertIn(name, SOURCE_FILES)
        for _, _, _, manifest in self.cases:
            for key in ("general_evaluator_refinement_proved", "heap_refinement_proved",
                        "receipt_authorizes_execution", "kernel_checked"):
                self.assertFalse(manifest[key])
            self.assertTrue(all(row["resource_slots_are_opaque_zero_projection"] for row in manifest["samples"]))


if __name__ == "__main__":
    unittest.main()
