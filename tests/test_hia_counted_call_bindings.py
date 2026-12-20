"""Resource slots retain accepted names and actual checkpoint identities."""
from copy import deepcopy
import unittest

from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returned
from tools import hia_counted_return_contracts as contracts
from tools import hia_counted_call_endpoints as endpoints
from tools import hia_counted_call_bindings as bindings


class CallResourceBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observations = [physical.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 19 * count)
                            for count in (0, 1, 3, 17)]
        _, cls.complete = complete.export(cls.source, [row["original_scalar_observation"] for row in cls.observations])
        _, cls.heap = heap.export(cls.source, cls.observations, complete_manifest=cls.complete)
        _, cls.memory = memory.export(cls.source, cls.observations, cls.complete, cls.heap)
        _, cls.returned = returned.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory)
        _, cls.contracts = contracts.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory, cls.returned)
        _, cls.endpoints = endpoints.export(cls.source, cls.observations, cls.complete, cls.heap,
                                           cls.memory, cls.returned, cls.contracts)
        cls.proof, cls.manifest = bindings.export(cls.source, cls.observations, cls.complete, cls.heap,
            cls.memory, cls.returned, cls.contracts, cls.endpoints)

    def sample(self, physical_sample=None, returned_sample=None):
        return bindings._Bindings(self.source, self.contracts["layouts"]).sample(self.observations[1],
            self.heap["samples"][1] if physical_sample is None else physical_sample,
            self.returned["samples"][1] if returned_sample is None else returned_sample,
            self.contracts["samples"][1], self.endpoints["samples"][1])

    def test_original_aliases_distinct_results_scalar_holes_and_call_inventory(self):
        self.assertEqual([len(s["calls"]) for s in self.manifest["samples"]], [0, 1, 3, 17])
        first = self.manifest["samples"][1]["calls"][0]
        self.assertEqual(first["parameter_resource_ids"], [1, 1, None])
        self.assertEqual(first["result_resource_ids"], [4, 3])
        self.assertEqual(sum(s["resource_parameter_slots"] for s in self.manifest["samples"]), 42)
        self.assertEqual(sum(s["resource_return_slots"] for s in self.manifest["samples"]), 42)
        self.assertFalse(self.manifest["general_checker_or_exporter_refinement_proved"])

    def test_one_static_frame_bridge_retains_every_actual_name_pair(self):
        self.assertEqual(self.proof.count("theorem declared_2_0_frame_names_equal "), 1)
        self.assertIn("(same : [inputNames 5, inputNames 4] = [outputNames 5, outputNames 4])", self.proof)
        for sample in self.manifest["samples"]:
            for call in sample["calls"]:
                self.assertIn(call["layout"] + "_frame_names_equal " + call["input_names"] + " "
                              + call["output_names"] + " (by decide), " + call["source_body_proof"] + "⟩",
                              self.proof)

    def test_empty_call_sample_does_not_add_a_frame_obligation(self):
        binding = bindings._Bindings(self.source, self.contracts["layouts"])
        sample = binding.sample(self.observations[0], self.heap["samples"][0], self.returned["samples"][0],
                                self.contracts["samples"][0], self.endpoints["samples"][0])
        self.assertEqual(sample["calls"], [])
        self.assertEqual(binding.frame_proofs, {})
        self.assertFalse(any("_frame_names_equal" in line for line in binding.lines))

    def test_permuting_equal_permission_results_does_not_permute_their_slots(self):
        changed = deepcopy(self.heap["samples"][1]); call = self.manifest["samples"][1]["calls"][0]
        after = next(row for row in changed["checkpoints"] if row["proof"] == call["after_checkpoint"]["proof"])
        first, second = call["result_resource_ids"]
        after["name_map"] = [(name, second if actual == first else first if actual == second else actual)
                             for name, actual in after["name_map"]]
        with self.assertRaisesRegex(ValueError, "result names do not match"):
            self.sample(physical_sample=changed)

    def test_parameter_resource_id_must_match_the_original_input_names(self):
        changed = deepcopy(self.heap["samples"][1])
        changed["call_bindings"][0]["callee_arguments"][0] = {"resource": 4}
        with self.assertRaisesRegex(ValueError, "parameter names do not match"):
            self.sample(physical_sample=changed)

    def test_unreturned_caller_frame_identity_cannot_change_between_maps(self):
        changed = deepcopy(self.heap["samples"][1]); call = self.manifest["samples"][1]["calls"][0]
        after = next(row for row in changed["checkpoints"] if row["proof"] == call["after_checkpoint"]["proof"])
        layout = self.contracts["layouts"][0]
        context = self.source["resource_trace"]["blocks"][layout["block_index"]]["contexts"][layout["context_index"]]
        owner = next(cap["name"] for cap in context["frame"] if cap["kind"] == 0)
        after["name_map"] = [(name, 1000 if name == owner else actual) for name, actual in after["name_map"]]
        with self.assertRaisesRegex(ValueError, "preserved caller-frame identity"):
            self.sample(physical_sample=changed)

    def test_checkpoint_must_belong_to_the_original_event_and_snapshot(self):
        changed = deepcopy(self.heap["samples"][1]); call = self.manifest["samples"][1]["calls"][0]
        before = next(row for row in changed["checkpoints"] if row["proof"] == call["before_checkpoint"]["proof"])
        before["observed_anchors"] = []
        with self.assertRaisesRegex(ValueError, "one original checkpoint"):
            self.sample(physical_sample=changed)

    def test_original_call_inventory_cannot_omit_a_binding(self):
        changed = deepcopy(self.returned["samples"][1]); changed["calls"] = []
        with self.assertRaisesRegex(ValueError, "call inventory changed"):
            self.sample(returned_sample=changed)


if __name__ == "__main__":
    unittest.main()
