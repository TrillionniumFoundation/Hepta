"""Call entry must use the original event and complete physical action prefix."""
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
from tools import hia_counted_call_entries as entries


class CallEntryTests(unittest.TestCase):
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
        _, cls.bindings = bindings.export(cls.source, cls.observations, cls.complete, cls.heap,
            cls.memory, cls.returned, cls.contracts, cls.endpoints)
        cls.proof, cls.manifest = entries.export(cls.source, cls.observations, cls.complete, cls.heap,
            cls.memory, cls.returned, cls.contracts, cls.endpoints, cls.bindings)

    def sample(self, observation=None, physical_sample=None, binding_sample=None):
        return entries.sample(self.observations[1] if observation is None else observation,
            self.heap["samples"][1] if physical_sample is None else physical_sample,
            self.returned["samples"][1], self.bindings["samples"][1] if binding_sample is None else binding_sample)

    def test_all_original_calls_have_event_cut_and_unchanged_whole_state_witnesses(self):
        self.assertEqual([len(s["calls"]) for s in self.manifest["samples"]], [0, 1, 3, 17])
        self.assertEqual([c["cut"] for c in self.manifest["samples"][2]["calls"]], [9, 24, 39])
        for sample in self.manifest["samples"]:
            for call in sample["calls"]:
                self.assertEqual(call["event"] + 1, call["callee_entry_event"])
                self.assertLess(call["cut"], call["return_prefix"])
        self.assertFalse(self.manifest["kernel_checked"])
        self.assertFalse(self.manifest["general_checker_or_exporter_refinement_proved"])

    def test_changed_entry_event_cannot_reuse_a_binding(self):
        changed = deepcopy(self.bindings["samples"][1]); changed["calls"][0]["event"] += 1
        with self.assertRaisesRegex(ValueError, "original caller event"):
            self.sample(binding_sample=changed)

    def test_equal_caps_with_changed_heap_are_not_the_same_prefix_state(self):
        changed = deepcopy(self.heap["samples"][1]); cut = self.manifest["samples"][1]["calls"][0]["cut"]
        changed["effects"][cut - 1]["after"]["heap"][0][1][0] += 1
        with self.assertRaisesRegex(ValueError, "complete original prefix State"):
            self.sample(physical_sample=changed)

    def test_all_original_anchors_must_respect_the_event_partition(self):
        observed = deepcopy(self.observations[1]); changed = deepcopy(self.heap["samples"][1])
        event = self.manifest["samples"][1]["calls"][0]["event"]
        observed["effects"][0]["event"] = event; changed["effects"][0]["event"] = event
        with self.assertRaisesRegex(ValueError, "partition all original action anchors"):
            self.sample(observation=observed, physical_sample=changed)

    def test_omitting_a_call_cannot_reduce_the_entry_inventory(self):
        changed = deepcopy(self.bindings["samples"][1]); changed["calls"] = []
        with self.assertRaisesRegex(ValueError, "call-entry inventory changed"):
            self.sample(binding_sample=changed)

    def test_export_reconstructs_original_binding_inputs(self):
        changed = deepcopy(self.bindings); changed["samples"][1]["calls"][0]["before_state"] = "other_state"
        with self.assertRaisesRegex(ValueError, "binding input manifest changed"):
            entries.export(self.source, self.observations, self.complete, self.heap, self.memory,
                self.returned, self.contracts, self.endpoints, changed)


if __name__ == "__main__":
    unittest.main()
