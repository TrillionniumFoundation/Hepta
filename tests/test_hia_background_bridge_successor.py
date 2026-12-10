"""Current bridge binding and refusal controls; historical tests stay intact."""
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_background_bridge_successor as binding
from tools import hia_background_bridge_prepare as preparation
from tools import hia_background_bridge_native_prepare as native

ROOT = Path(__file__).resolve().parents[1]


class BackgroundBridgeSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = binding.load_profile(ROOT)

    def test_two_complete_graph_inverses_preserve_every_guard_and_publication(self):
        for stage, row in self.profile['graphs'].items():
            current = (ROOT / row['path']).read_bytes()
            old = binding.retained_graph(current, stage, profile=self.profile)
            self.assertEqual(binding.pin(old), row['previous'])
            self.assertEqual(binding.bind_graph(old, stage, profile=self.profile), current)
            self.assertEqual(binding.bind_graph(current, stage, profile=self.profile), current)
            _, a = binding.graph.parse_graph(old)
            _, b = binding.graph.parse_graph(current)
            self.assertEqual(len(a), len(b))
            self.assertEqual([n[:3] for n in a if n[0] == 8], [n[:3] for n in b if n[0] == 8])
            self.assertEqual([n for n in a if n[0] == 7], [n for n in b if n[0] == 7])

    def test_only_two_full_error_image_projections_replace_status_concatenations(self):
        row = self.profile['graphs']['background_core']
        current = (ROOT / row['path']).read_bytes()
        old = binding.retained_graph(current, 'background_core', profile=self.profile)
        _, before = binding.graph.parse_graph(old)
        _, after = binding.graph.parse_graph(current)
        structural = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a[:3] != b[:3]]
        self.assertEqual(structural, [237, 672])
        self.assertEqual([after[i] for i in structural], [(4, 229, (211, 5, 1), b''), (4, 463, (445, 5, 1), b'')])

    def test_all_source_relations_recover_complete_predecessors(self):
        old = binding.predecessors(lambda name: (ROOT / name).read_bytes(), profile=self.profile)
        self.assertEqual(len(old), 9)
        for name, row in self.profile['source_relations'].items():
            self.assertEqual(binding.pin(old[name]), row['before'])
            self.assertEqual(binding.pin((ROOT / name).read_bytes()), row['after'])

    def test_graph_truncation_addition_and_changed_execution_refuse(self):
        for stage, row in self.profile['graphs'].items():
            raw = (ROOT / row['path']).read_bytes()
            count, nodes = binding.graph.parse_graph(raw)
            changed = list(nodes)
            at = next(i for i, node in enumerate(nodes) if node[0] == 6)
            op, handle, args, payload = changed[at]
            changed[at] = op, handle, (args[0], 1, args[2]), payload
            for bad in (raw[:-1], raw + b'\0', binding.graph.encode_graph(count, changed)):
                with self.assertRaises(ValueError):
                    binding.retained_graph(bad, stage, profile=self.profile)

    def test_frozen_relation_rejects_extra_claim_and_changed_identity(self):
        for key in binding.FALSE_CLAIMS:
            changed = deepcopy(self.profile)
            changed[key] = True
            with self.assertRaises(ValueError):
                binding.checked_profile(changed)
        changed = deepcopy(self.profile)
        changed['graphs']['background_core']['edits'][0]['after_hex'] = '00' * 8
        with self.assertRaises(ValueError):
            binding.checked_profile(changed)

    def test_physical_source_mutations_cannot_be_historical_captures(self):
        for selected in (*binding.NATIVE_SOURCES, *binding.AUTHORS, binding.CATALOG, binding.CATALOG_SOURCE):
            def changed(name):
                raw = (ROOT / name).read_bytes()
                return raw + b'\n' if name == selected else raw
            with self.assertRaises((ValueError, AssertionError)):
                binding.load_profile(ROOT, read=changed)

    def test_native_evidence_and_immutable_predecessor_cannot_drift(self):
        for selected in (binding.EVIDENCE, binding.OBSERVER, binding.previous.SELF, binding.previous.PROFILE):
            def changed(name):
                raw = (ROOT / name).read_bytes()
                return raw[:-1] if name == selected else raw
            with self.assertRaises((ValueError, AssertionError)):
                binding.load_profile(ROOT, read=changed)

    def test_complete_generation_preparation_body_is_recovered(self):
        raw = (ROOT / preparation.previous.status.SELF).read_bytes()
        for name in ('prepare', 'retained_graph'):
            self.assertTrue(preparation.selected_function(raw, name).body)
        with self.assertRaises(ValueError):
            preparation.selected_function(raw + b'\n', 'prepare')

    def test_all_fourteen_original_preparation_bindings_still_replay(self):
        result = preparation.prepare(ROOT)
        self.assertEqual(result['retained_preparation']['retained_graphs_replayed'], 14)
        self.assertTrue(result['complete_original_function_inverse_verified'])
        self.assertFalse(result['physical_capture_rewritten'])

    def test_complete_native_main_keeps_original_budget_and_producer(self):
        raw = Path(native.previous.current.borrowed.retained.__file__).read_bytes()
        selected = native.select_main(raw)
        self.assertTrue(selected.body)
        with self.assertRaises(ValueError):
            native.select_main(raw.replace(b'"cleanup_wall_limit_seconds": 3', b'"cleanup_wall_limit_seconds": 4'))

    def test_physical_selection_binds_all_five_changed_sources(self):
        record = native.capture_selection(ROOT)
        self.assertTrue(set(binding.NATIVE_SOURCES + binding.AUTHORS) <= set(record['selection_sources']))
        native.unchanged(ROOT, record)
        for key in ('native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'):
            changed = deepcopy(record)
            changed[key] = True
            with self.assertRaises(ValueError):
                native.validate_record(changed, lambda name: (ROOT / name).read_bytes())

    def test_retained_generation_record_describes_current_physical_sources(self):
        record = native.capture_retained_generation(ROOT)
        native.previous.validate_record(record, lambda name: (ROOT / name).read_bytes())
        native.unchanged_retained_generation(ROOT, record)


if __name__ == '__main__':
    unittest.main()
