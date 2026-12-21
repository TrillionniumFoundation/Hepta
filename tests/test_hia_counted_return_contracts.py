"""Accepted formal origin positions remain distinct despite actual aliasing."""
from copy import deepcopy
import unittest

from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools.qualify_hia_observed_complete import SCALAR_RETURN_CASE
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returned
from tools import hia_counted_return_contracts as contracts


class AcceptedReturnContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observations = [physical.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 19 * count)
                            for count in (0, 1, 3, 17)]
        _, cls.complete = complete.export(cls.source, [row["original_scalar_observation"] for row in cls.observations])
        _, cls.heap = heap.export(cls.source, cls.observations, complete_manifest=cls.complete)
        _, cls.memory = memory.export(cls.source, cls.observations, cls.complete, cls.heap)
        _, cls.returned = returned.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory)
        cls.proof, cls.manifest = contracts.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory, cls.returned)

    def test_aliased_arguments_keep_two_accepted_formal_origins(self):
        self.assertEqual(self.heap["samples"][1]["call_bindings"][0]["callee_arguments"][:2], [{"resource": 1}] * 2)
        self.assertEqual([s["resource_return_slots"] for s in self.manifest["samples"]], [0, 2, 6, 34])
        layout = self.manifest["layouts"][0]
        self.assertEqual(layout["parameter_slots"], [0, 1, None])
        self.assertEqual([c["origin_slot"] for c in layout["contracts"]], [0, 1])
        self.assertFalse(self.manifest["general_checker_or_exporter_refinement_proved"])
        self.assertFalse(self.manifest["generic_call_after_prefix_equality_proved"])

    def test_alias_equality_cannot_permute_accepted_formal_bindings(self):
        changed = deepcopy(self.source)
        bindings = changed["resource_trace"]["blocks"][2]["contexts"][0]["bindings"]
        self.assertEqual(bindings[0]["actual"], bindings[1]["actual"])
        bindings[0], bindings[1] = bindings[1], bindings[0]
        with self.assertRaisesRegex(ValueError, "accepted formal parameter order"):
            contracts._Reflection(changed).layout(2, 0)

    def test_alias_equality_cannot_replace_the_accepted_return_origin(self):
        changed = deepcopy(self.source)
        changed["resource_trace"]["blocks"][2]["contexts"][0]["returns"][0]["formal"] = 1
        with self.assertRaisesRegex(ValueError, "accepted return slot, origin or permission"):
            contracts._Reflection(changed).layout(2, 0)

    def test_scalar_return_hole_preserves_original_result_arity(self):
        source = capture(SCALAR_RETURN_CASE.read_bytes())
        layout = contracts._Reflection(source).layout(2, 0)
        self.assertEqual(layout["result_slots"], [0, 1, None])
        self.assertEqual([c["result_slot"] for c in layout["contracts"]], [0, 1])

    def test_mutable_returns_retain_the_original_swapped_origins(self):
        source = capture(CASES[1].read_bytes())
        layout = contracts._Reflection(source).layout(2, 0)
        self.assertEqual(layout["parameter_slots"], [0, 1, None, None])
        self.assertEqual([(c["origin_slot"], c["mutable"]) for c in layout["contracts"]], [(1, True), (0, True)])

    def test_replaced_return_manifest_cannot_select_a_different_original_call(self):
        changed = deepcopy(self.returned)
        changed["samples"][1]["calls"][0]["existing_call_binding"] = "sample_1_call_1"
        with self.assertRaisesRegex(ValueError, "accepted-return coupling input manifest changed"):
            contracts.export(self.source, self.observations, self.complete, self.heap, self.memory, changed)


if __name__ == "__main__":
    unittest.main()
