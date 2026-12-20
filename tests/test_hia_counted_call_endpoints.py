"""Return endpoints retain the original whole State and action boundary."""
from copy import deepcopy
import unittest

from tools.hia_capability_trace import canonical
from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_resource_witness as witness
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returned
from tools import hia_counted_return_contracts as contracts
from tools import hia_counted_call_endpoints as endpoints


class CallEndpointTests(unittest.TestCase):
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
        cls.proof, cls.manifest = endpoints.export(cls.source, cls.observations, cls.complete, cls.heap,
                                                 cls.memory, cls.returned, cls.contracts)

    def sample(self, observation=None, physical_sample=None, returned_sample=None):
        return endpoints._Endpoints().sample(self.observations[1] if observation is None else observation,
            self.heap["samples"][1] if physical_sample is None else physical_sample,
            self.returned["samples"][1] if returned_sample is None else returned_sample, self.contracts["samples"][1])

    def test_every_original_call_keeps_the_exact_last_action_endpoint(self):
        self.assertEqual([len(s["calls"]) for s in self.manifest["samples"]], [0, 1, 3, 17])
        for sample in self.manifest["samples"]:
            for call in sample["calls"]:
                self.assertEqual(call["prefix_length"], call["last_effect"] + 1)
                self.assertEqual(call["intervening_physical_actions"], 0)
        self.assertFalse(self.manifest["unconditional_generic_call_after_prefix_equality_proved"])

    def test_heap_change_is_refused_even_when_capabilities_match(self):
        observation = deepcopy(self.observations[1])
        after = self.heap["samples"][1]["call_bindings"][0]["caller_after"]
        original = witness.project(observation["snapshots"][after])
        owner = next(o for o in observation["snapshots"][after]["objects"] if o["kind"] == "owner")
        owner["data"][0] += 1
        self.assertEqual(witness.project(observation["snapshots"][after])["caps"], original["caps"])
        with self.assertRaisesRegex(ValueError, "full caller return State"):
            self.sample(observation=observation)

    def test_same_state_later_action_cannot_replace_the_original_return_cut(self):
        changed = deepcopy(self.returned["samples"][1])
        last = changed["calls"][0]["forwards"][-1]
        effects = self.heap["samples"][1]["effects"]
        original = effects[last["effect"]]
        later = next(i for i, row in enumerate(effects) if i > last["effect"] and row["kind"] != "forwarded_return"
                     and canonical(row["after"]) == canonical(original["after"]))
        last["effect"] = later
        with self.assertRaisesRegex(ValueError, "last original forwarded return boundary"):
            self.sample(returned_sample=changed)

    def test_state_preserving_intervening_action_is_not_hidden(self):
        observation = deepcopy(self.observations[1])
        call = self.returned["samples"][1]["calls"][0]
        last = call["forwards"][-1]
        caller_after = self.heap["samples"][1]["call_bindings"][0]["caller_after"]
        self.assertLess(last["after_snapshot"] + 1, caller_after)
        copied = deepcopy(observation["effects"][last["effect"] + 1])
        copied["before"], copied["after"] = last["after_snapshot"], last["after_snapshot"] + 1
        observation["effects"].append(copied)
        with self.assertRaisesRegex(ValueError, "physical action intervenes"):
            self.sample(observation=observation)

    def test_a_call_without_forwarding_is_not_silently_in_the_selected_profile(self):
        changed = deepcopy(self.returned["samples"][1]); changed["calls"][0]["forwards"] = []
        with self.assertRaisesRegex(ValueError, "requires an original forwarded return"):
            self.sample(returned_sample=changed)

    def test_accepted_call_inventory_cannot_omit_an_endpoint(self):
        changed = deepcopy(self.contracts); changed["samples"][1]["calls"] = []
        with self.assertRaisesRegex(ValueError, "accepted endpoint input manifest changed"):
            endpoints.export(self.source, self.observations, self.complete, self.heap, self.memory, self.returned, changed)


if __name__ == "__main__":
    unittest.main()
