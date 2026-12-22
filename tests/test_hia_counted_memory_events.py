"""Source/observation binding controls for finite byte-event certificates."""
from copy import deepcopy
import unittest

from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory


class ObservedMemoryEventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observations = [physical.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 19 * count)
                            for count in (0, 1, 3, 17)]
        scalar = [row["original_scalar_observation"] for row in cls.observations]
        _, cls.complete = complete.export(cls.source, scalar)
        _, cls.heap = heap.export(cls.source, cls.observations, complete_manifest=cls.complete)
        cls.proof, cls.manifest = memory.export(cls.source, cls.observations, cls.complete, cls.heap)

    def test_leaf_aliases_use_actual_identity_and_not_opaque_scalar_zero(self):
        sample = self.manifest["samples"][1]
        leaf = [row for row in sample["memory"] if row["frame"] == 1]
        self.assertEqual([row["physical_action"]["value"] for row in leaf], [19, 19, 19])
        self.assertEqual([row["source_byte_operation"]["view"] for row in leaf[:2]], [0, 1])
        self.assertEqual(leaf[0]["before_resource_slots"], [1, 1, None])
        states = {row["name"]: row for row in self.complete["samples"][1]["states"]}
        self.assertEqual(states[leaf[0]["before_complete_state"]]["values"][:2], [0, 0])
        self.assertEqual(leaf[0]["physical_action"]["source"], 1)

    def test_original_return_construction_has_its_own_event_anchor(self):
        sample = self.manifest["samples"][1]
        forwarded = [(i, row) for i, row in enumerate(sample["anchors"])
                     if row["phase_lean"].startswith("(.returnedLoan ")]
        self.assertEqual(len(forwarded), 1)
        index, row = forwarded[0]
        self.assertEqual(row["frame"], 1)
        self.assertTrue(sample["events"][row["event"]]["role_lean"].startswith("(.returned "))
        self.assertNotIn(index, [memory["effect"] for memory in sample["memory"]])
        self.assertEqual([len(sample["memory"]) for sample in self.manifest["samples"]], [1, 6, 16, 86])

    def test_complete_manifest_cannot_substitute_a_scalar_environment(self):
        changed = deepcopy(self.complete)
        changed["samples"][1]["states"][0]["values"][1] += 1
        with self.assertRaisesRegex(ValueError, "Complete memory input manifest changed"):
            memory.export(self.source, self.observations, changed, self.heap)

    def test_heap_manifest_cannot_substitute_an_effect_or_another_run(self):
        for change in ("value", "sample"):
            with self.subTest(change=change):
                changed = deepcopy(self.heap)
                if change == "value":
                    row = next(r for r in changed["samples"][1]["effects"] if r["action"]["kind"] == "read")
                    row["action"]["value"] += 1
                else:
                    changed["samples"][0] = changed["samples"][1]
                with self.assertRaisesRegex(ValueError, "physical memory input manifest changed"):
                    memory.export(self.source, self.observations, self.complete, changed)


class MemoryChunkCompositionTests(unittest.TestCase):
    def test_explicit_lookup_preparation_and_later_consumers_share_one_bridge(self):
        lines = []
        chunks = memory._Chunks(lines, "events", "E.Event",
            [["⟨0, .entry⟩"], ["⟨0, .primitive 0 0 none⟩"]])
        chunks._prepare_lookups()
        prepared = list(lines)
        chunks._prepare_lookups()
        self.assertEqual(lines, prepared)
        self.assertEqual(chunks.at(1), "events_at_1")
        self.assertEqual(lines[:len(prepared)], prepared)
        self.assertEqual(sum(line.startswith("theorem events_prefix_1_lookup_right ")
                             for line in lines), 1)
        self.assertEqual(sum(line.startswith("theorem events_prefix_2_lookup_right ")
                             for line in lines), 1)
        self.assertEqual(sum(line.startswith("theorem events_lookup ")
                             for line in lines), 1)
        emitted = list(lines)
        self.assertEqual(chunks.at(1), "events_at_1")
        self.assertEqual(lines, emitted)


if __name__ == "__main__":
    unittest.main()
