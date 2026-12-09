"""Strict native binding release identities retain all original DAG controls."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_background_error_status as status
from tools import hia_borrowed_u64_preparation_receipt as selection
from tools import hia_ndu_binding_release_successor as strict
from tools.hia_native_toolchain_binding import encode_graph, parse_graph

ROOT = Path(__file__).resolve().parents[1]


class StrictBindingReleaseSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = strict.load_profile(ROOT)
        cls.current = {stage: (ROOT / row['path']).read_bytes()
                       for stage, row in cls.profile['graphs'].items()}

    def test_both_complete_graphs_recover_exact_predecessors_and_replay(self):
        self.assertEqual(set(self.current), {'background_rank', 'generation_root'})
        for stage, raw in self.current.items():
            previous = strict.predecessor(raw, stage, profile=self.profile)
            self.assertEqual(strict.pin(previous), strict.PREVIOUS_GRAPHS[stage])
            replay, edits = strict.rewrite(previous, stage, strict.PREVIOUS, strict.CURRENT)
            self.assertEqual(replay, raw)
            self.assertEqual(edits, self.profile['graphs'][stage]['edits'])
            self.assertEqual(strict.bind_graph(raw, stage, profile=self.profile), raw)
            self.assertEqual(strict.bind_graph(previous, stage, profile=self.profile), raw)

    def test_only_eight_rank_and_two_generation_identity_literals_change(self):
        for stage, raw in self.current.items():
            previous = strict.predecessor(raw, stage, profile=self.profile)
            published, old = parse_graph(previous)
            new_published, new = parse_graph(raw)
            edits = self.profile['graphs'][stage]['edits']
            selected = {row['node'] for row in edits}
            self.assertEqual(published, new_published)
            self.assertEqual(len(previous), len(raw))
            self.assertEqual(len(old), len(new))
            self.assertEqual(len(selected), 8 if stage == 'background_rank' else 2)
            for index, (one, two) in enumerate(zip(old, new, strict=True)):
                self.assertEqual(one[:3], two[:3])
                if index in selected:
                    self.assertEqual(one[0], 12)
                    self.assertNotEqual(one[3], two[3])
                else:
                    self.assertEqual(one, two)
            for operation in (1, 2, 3, 4, 6, 7, 8, 11, 15, 16):
                self.assertEqual([n for n in old if n[0] == operation],
                                 [n for n in new if n[0] == operation])

    def test_native_evidence_reconstructs_old_products_before_admitting_current_products(self):
        raw = (ROOT / strict.CONSTRUCTION).read_bytes()
        self.assertEqual(strict.pin(raw), self.profile['native_construction'])
        evidence = json.loads(raw)
        self.assertTrue(evidence['passed'])
        self.assertTrue(evidence['source_unchanged'])
        self.assertEqual(len(evidence['native_compiles']), 72)
        self.assertEqual(len(evidence['native_pack_and_link']), 16)
        for name, identities in (('previous', strict.PREVIOUS), ('strict', strict.CURRENT)):
            self.assertEqual(evidence['products'][name]['engine_object'], identities['engine_object'])
            self.assertEqual(evidence['products'][name]['background_rank'], identities['component'])
        self.assertFalse(evidence['whole_cold_qualified'])
        self.assertFalse(evidence['whole_release_qualified'])

    def test_generation_root_only_admits_component_identity_without_embedding_it(self):
        nodes = parse_graph(self.current['generation_root'])[1]
        uses = [(op, handle, args) for op, handle, args, _ in nodes if 295 in args]
        self.assertEqual(uses, [(13, 296, (295,)), (17, 298, (295,))])
        self.assertFalse(self.profile['generation_root_product_changed'])
        previous = strict.predecessor(self.current['generation_root'], 'generation_root', profile=self.profile)
        self.assertEqual([n for n in nodes if n[0] == 7],
                         [n for n in parse_graph(previous)[1] if n[0] == 7])

    def test_native_component_size_alignment_uses_actual_linker_output(self):
        self.assertEqual(strict.CURRENT['source']['bytes'] - strict.PREVIOUS['source']['bytes'], 12451)
        self.assertEqual(strict.CURRENT['flat']['bytes'] - strict.PREVIOUS['flat']['bytes'], 17076)
        self.assertEqual(strict.CURRENT['engine_object']['bytes'] - strict.PREVIOUS['engine_object']['bytes'], 17088)
        self.assertEqual(strict.CURRENT['component']['bytes'] - strict.PREVIOUS['component']['bytes'], 16384)

    def test_unknown_graphs_truncation_and_extra_bytes_are_refused(self):
        for stage, raw in self.current.items():
            for changed in (raw[:-1], raw + b'\0', bytearray(raw), b'BADMAGIC' + raw[8:]):
                with self.subTest(stage=stage), self.assertRaises(ValueError):
                    strict.predecessor(changed, stage, profile=self.profile)
        with self.assertRaises(ValueError):
            strict.predecessor(self.current['background_rank'], 'unknown', profile=self.profile)

    def test_comparison_removal_or_publication_bypass_cannot_enter_current_graph(self):
        for stage, raw in self.current.items():
            published, nodes = parse_graph(raw)
            altered = list(nodes)
            at = next(i for i, node in enumerate(altered) if node[0] == 7)
            op, handle, args, payload = altered[at]
            altered[at] = op, handle, (args[0], 0), payload
            compare = next(i for i, node in enumerate(nodes) if node[0] == 8)
            for changed in (altered, nodes[:compare] + nodes[compare + 1:]):
                with self.subTest(stage=stage), self.assertRaises(ValueError):
                    strict.predecessor(encode_graph(published, changed), stage, profile=self.profile)

    def test_current_source_profile_evidence_and_observer_are_not_replaceable(self):
        original_read = Path.read_bytes
        for name in (strict.SELF, strict.PROFILE, strict.SOURCE, strict.CONSTRUCTION, strict.OBSERVER):
            def read(path):
                raw = original_read(path)
                return raw + b'\n' if path == ROOT / name else raw
            with self.subTest(path=name), patch.object(Path, 'read_bytes', read), self.assertRaises(ValueError):
                strict.load_profile(ROOT)

    def test_complete_preparation_replays_all_fourteen_and_preserves_physical_graphs(self):
        before = {stage: raw for stage, raw in self.current.items()}
        result = status.prepare(ROOT)
        self.assertEqual(result['retained_graphs_replayed'], 14)
        self.assertEqual(result['strict_binding_graphs'],
                         {stage: strict.pin(raw) for stage, raw in self.current.items()})
        self.assertEqual({stage: (ROOT / self.profile['graphs'][stage]['path']).read_bytes()
                          for stage in self.current}, before)

    def test_preparation_v4_captures_new_release_reader_and_rejects_v3(self):
        record = selection.capture_selection(ROOT)
        self.assertEqual(record['schema'], 'hepta.hia.borrowed-u64-preparation-selection.v4')
        self.assertEqual(len(record['selection_sources']), 17)
        names = (strict.SELF, strict.PROFILE, 'tests/test_hia_ndu_binding_release_successor.py')
        self.assertTrue(set(names) <= set(record['selection_sources']))
        previous = deepcopy(record)
        previous['schema'] = 'hepta.hia.borrowed-u64-preparation-selection.v3'
        for name in names:
            del previous['selection_sources'][name]
        with self.assertRaises(ValueError):
            selection.validate_record(previous)


if __name__ == '__main__':
    unittest.main()
