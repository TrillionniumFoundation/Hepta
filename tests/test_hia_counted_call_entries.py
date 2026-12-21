"""Call entry must use the original event and complete physical action prefix."""
from copy import deepcopy
from pathlib import Path
import re
import sys
import unittest

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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

    def test_direct_constructor_output_uses_original_module_replay_grammar(self):
        from tools import hia_lean_module_replay as modules
        from tools.hia_capability_trace import ROOT
        raw_model = (ROOT / entries.MODEL_PATH).read_bytes()
        plan = modules.plan_case(self.proof.encode(), {"HiaObservedCallEntries": raw_model})
        self.assertTrue(plan["all_original_bytes_accounted_for"])
        self.assertEqual(len(plan["queries"]), len(entries.MODEL_THEOREMS) + len(entries.THEOREMS))
        self.assertNotIn("macro ", self.proof)
        self.assertNotIn("hia_memory_batch", self.proof)
        for row in self.manifest["samples"]:
            for call in row["calls"]:
                self.assertEqual(self.proof.count(entries.entry_term(call)), 1)

    def test_location_tables_retain_every_original_memory_chunk_in_order(self):
        tables = {int(index): values.split(", ") for index, values in re.findall(
            r"^def a(\d+) : List \(List HiaObservedMemoryEvents.Anchor\) := \[(.*)\]$",
            self.proof, re.M)}
        expected_indices = {row["index"] for row in self.manifest["samples"] if row["calls"]}
        self.assertEqual(set(tables), expected_indices)
        for row in self.memory["samples"]:
            index = row["index"]
            if index not in expected_indices:
                continue
            composition = row["checked_list_composition"]
            self.assertEqual(sum(composition["event_chunks"]),
                             self.manifest["samples"][index]["original_event_count"])
            self.assertEqual(sum(composition["physical_effect_chunks"]),
                             self.manifest["samples"][index]["original_action_count"])
            self.assertEqual(tables[index], [f"sample_{index}_anchors_chunk_{chunk}"
                for chunk in range(len(composition["physical_effect_chunks"]))])
            self.assertIn(f"theorem a{index}_eq : sample_{index}_anchors = a{index}.flatten", self.proof)

    def test_original_call_and_callee_entry_cross_a_memory_chunk_boundary(self):
        crossed = []
        for row in self.manifest["samples"]:
            size = self.memory["samples"][row["index"]]["checked_list_composition"]["event_chunk_size"]
            for call in row["calls"]:
                chunk, offset = divmod(call["event"], size)
                if offset + 1 != size:
                    continue
                crossed.append((row["index"], call["ordinal"]))
                proof = "\n".join(entries.location_terms(row))
                self.assertIn(f"sample_{row['index']}_events_prefix_{chunk + 1}_lookup_right (index := {offset}) rfl", proof)
                self.assertIn(f"sample_{row['index']}_events_prefix_{chunk + 2}_lookup_right (index := 0) rfl", proof)
        self.assertEqual(crossed, [(2, 1), (3, 1)])

    def test_anchor_chunk_refusals_keep_the_entire_checked_positive_prefix(self):
        from tools.qualify_hia_call_entries import negative_controls
        controls = negative_controls(self.proof, {"sample": self.manifest["samples"][1],
            "binding_basis": {"endpoint_basis": {"physical_sample": self.heap["samples"][1]}}})
        self.assertEqual([row["label"] for row in controls], [
            "changed-entry-event-index", "changed-entry-action-cut", "changed-before-heap-with-valid-binding",
            "omitted-original-call-entry", "omitted-original-anchor-chunk", "reordered-original-anchor-chunks"])
        for control, indices in zip(controls[-2:], ([1], [1, 0]), strict=True):
            self.assertTrue(control["source"].startswith(self.proof))
            self.assertEqual(control["mutation"]["original_chunk_indices"], [0, 1])
            self.assertEqual(control["mutation"]["changed_chunk_indices"], indices)
            target = "\n".join(control["source"].splitlines()[
                control["declaration_start"] - 1:control["declaration_stop_exclusive"] - 1])
            self.assertTrue(target.startswith("example : sample_1_anchors ="))
            self.assertEqual(len(target.splitlines()), 2)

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


class EntryReplayDiagnosticTests(unittest.TestCase):
    def fixture(self, line):
        from tools import hia_lean_module_replay as modules
        raw = b"namespace HiaTest\ntheorem prior : True := True.intro\ntheorem changed : True := False.elim False.intro\nend HiaTest\n"
        start = raw.index(b"theorem changed")
        stop = raw.index(b"end HiaTest")
        context = ((None, ()), ("HiaTest", ()))
        unit = {"name": "HiaReplayUnit0", "audit": False, "start": start, "stop": stop,
            "before": context, "original_sha256": modules.digest(raw[start:stop]),
            "process": {"stdout": "HiaReplayUnit0.lean:" + str(line) + ":7: error: type mismatch\n", "stderr": ""}}
        return raw, {"source_sha256": modules.digest(raw), "model_regions": [{"name": "Model"}], "units": [unit]}

    def test_original_line_is_recovered_after_restored_import_and_namespace(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        raw, process = self.fixture(3)
        errors, locations = original_module_error_lines(process, raw)
        self.assertEqual(errors, [3])
        self.assertEqual(locations[0]["restored_header_lines"], 2)

    def test_restored_header_and_closer_errors_cannot_satisfy_original_boundary(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        for line in (1, 2, 4):
            raw, process = self.fixture(line)
            with self.assertRaisesRegex(ValueError, "outside the original source region"):
                original_module_error_lines(process, raw)

    def test_changed_complete_source_cannot_reuse_original_error_mapping(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        raw, process = self.fixture(3)
        with self.assertRaisesRegex(ValueError, "source identity changed"):
            original_module_error_lines(process, raw + b"\n")


if __name__ == "__main__":
    unittest.main()
