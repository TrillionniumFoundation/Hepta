"""Background rank ABI regression controls, without claiming native execution."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import hia_background_error_status as status
from tools import hia_background_rank_status as rank
from tools import hia_borrowed_u64_preparation_receipt as selection
from tools import hia_borrowed_u64_release_binding as retained
from tools import hia_ndu_binding_release_successor as strict
from tools.hia_borrowed_u64_ndu import profile as ndu_profile, source_predecessor
from tools.hia_native_toolchain_binding import encode_graph, parse_graph, _capture_names

ROOT = Path(__file__).resolve().parents[1]


class BackgroundRankStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = rank.load_profile(ROOT)
        cls.current = strict.retained_graph((ROOT / rank.GRAPH).read_bytes(), 'background_rank',
                                           profile=strict.load_profile(ROOT))
        cls.previous = rank.predecessor(cls.current, profile=cls.profile)

    def test_current_public_NDU_sources_and_explicit_status_adapter_have_exact_lineage(self):
        selected = ndu_profile(lambda name: (ROOT / name).read_bytes())
        source = (ROOT / status.SOURCE).read_bytes()
        public = (ROOT / rank.PUBLIC_PACKER).read_bytes()
        adapter = (ROOT / rank.STATUS_PACKER).read_bytes()
        self.assertEqual(rank.pin(source), status.CURRENT_SOURCE)
        self.assertEqual(rank.pin(public), rank.PUBLIC_PACKER_SOURCE)
        self.assertEqual(rank.pin(adapter), rank.STATUS_PACKER_SOURCE)
        self.assertEqual(source_predecessor(public, selected['source_relations'][rank.PUBLIC_PACKER]), adapter)
        self.assertEqual(rank.pin(source_predecessor(source, selected['source_relations'][status.SOURCE])),
                         status.PREVIOUS_SOURCE)
        self.assertNotEqual(public, adapter)
        self.assertTrue(adapter.startswith(b'hia-asm.v1 '))

    def test_complete_rank_graph_and_its_retained_toolchain_lineage_roundtrip(self):
        self.assertEqual(rank.pin(self.previous), rank.PREVIOUS_GRAPH)
        current, changes = rank.authored_successor(self.previous)
        self.assertEqual(current, self.current)
        self.assertEqual(changes, self.profile['graph']['changes'])
        self.assertEqual(rank.bind_graph(self.previous, profile=self.profile), self.current)
        self.assertEqual(rank.bind_graph(self.current, profile=self.profile), self.current)
        prior = retained.load_profile(ROOT)
        self.assertEqual(retained.bind_graph(self.previous, 'background_rank', profile=prior), self.previous)
        older = retained.reverse(self.previous, 'background_rank', profile=prior)
        self.assertEqual(rank.pin(older), prior['graphs']['background_rank']['previous'])
        with self.assertRaises(ValueError):
            retained.bind_graph(self.current, 'background_rank', profile=prior)

    def test_every_original_business_node_and_publication_survives(self):
        old_nodes = parse_graph(self.previous)[1]
        new_nodes = parse_graph(self.current)[1]
        changed = {index for index, _ in rank.CAPTURES} | {row[0] for row in rank.SOURCE_LITERALS}
        picked = {row[0] for row in rank.PICKERS}
        at = 0
        for index, old in enumerate(old_nodes):
            if index in picked:
                at += 10
            else:
                if index in changed:
                    self.assertEqual(old[:3], new_nodes[at][:3], index)
                else:
                    self.assertEqual(old, new_nodes[at], index)
                at += 1
        self.assertEqual(at, len(new_nodes))
        for operation in (6, 7, 11):
            self.assertEqual([n for n in old_nodes if n[0] == operation],
                             [n for n in new_nodes if n[0] == operation])
        self.assertEqual(sum(n[0] == 8 for n in new_nodes), sum(n[0] == 8 for n in old_nodes) + 4)
        self.assertEqual(len(new_nodes), 954)
        self.assertEqual(max(n[1] for n in new_nodes), 606)

    def test_each_compile_pass_keeps_aliases_and_selects_only_the_explicit_HIA_packer(self):
        old_nodes = parse_graph(self.previous)[1]
        new_nodes = parse_graph(self.current)[1]
        for row in self.profile['graph']['changes']:
            if row['kind'] != 'explicit-HIA-status-packer':
                continue
            before = _capture_names(old_nodes[row['previous_node']][3])
            after = _capture_names(new_nodes[row['current_node']][3])
            self.assertEqual(len(before), 12)
            self.assertEqual(before[7], ('unit-7.hepta', rank.PUBLIC_PACKER))
            self.assertEqual(after[7], ('unit-7.hepta', rank.STATUS_PACKER))
            self.assertEqual(before[:7] + before[8:], after[:7] + after[8:])

    def test_both_complete_current_images_are_pinned_before_status_projection(self):
        nodes = parse_graph(self.current)[1]
        for row in self.profile['graph']['changes']:
            if row['kind'] != 'explicit-status-ABI-view':
                continue
            block = nodes[row['current_node']:row['current_node'] + 10]
            self.assertEqual([n[0] for n in block], [4, 17, 12, 8, 13, 12, 8, 15, 15, 16])
            self.assertEqual(block[1][2], (row['raw_handle'],))
            self.assertEqual(block[2][3], struct.pack('<Q', status.CURRENT_IMAGE['bytes']))
            self.assertEqual(block[4][2], (row['raw_handle'],))
            self.assertEqual(block[5][3], bytes.fromhex(status.CURRENT_IMAGE['sha256']))
            self.assertEqual(block[7][2], (row['raw_handle'], 0, 62))
            self.assertEqual(block[8][2], (row['raw_handle'], 535, 161777))
            self.assertEqual(block[9][1], row['status_handle'])

    def test_current_source_checks_and_old_packer_and_status_image_checks_coexist(self):
        definitions = {n[1]: n for n in parse_graph(self.current)[1] if n[1]}
        self.assertEqual(definitions[304][3], struct.pack('<Q', status.CURRENT_SOURCE['bytes']))
        self.assertEqual(definitions[306][3], sha256((ROOT / status.SOURCE).read_bytes()).digest())
        for size, digest, expected in ((308, 310, status.STATUS_IMAGE),
                                       (312, 314, rank.STATUS_PACKER_SOURCE),
                                       (316, 318, rank.STATUS_PACKER_IMAGE)):
            self.assertEqual(definitions[size][3], struct.pack('<Q', expected['bytes']))
            self.assertEqual(definitions[digest][3], bytes.fromhex(expected['sha256']))

    def test_graph_truncation_extra_nodes_and_changed_business_checks_are_rejected(self):
        published, nodes = parse_graph(self.current)
        changed = list(nodes)
        at = next(i for i, n in enumerate(changed) if n[0] == 7)
        op, handle, args, payload = changed[at]
        changed[at] = op, handle, (args[0], 0), payload
        variants = [self.previous, self.current[:-1], self.current + b'\0', bytearray(self.current),
                    encode_graph(published, changed),
                    encode_graph(published, nodes + [(16, 607, (593,), b'')])]
        for raw in variants:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                rank.predecessor(raw, profile=self.profile)

    def test_unreviewed_projection_extents_and_packer_paths_are_rejected(self):
        published, nodes = parse_graph(self.current)
        for row in self.profile['graph']['changes']:
            if row['kind'] == 'explicit-status-ABI-view':
                changed = list(nodes)
                at = row['current_node'] + 8
                op, handle, args, payload = changed[at]
                changed[at] = op, handle, (args[0], args[1] - 1, args[2]), payload
            elif row['kind'] == 'explicit-HIA-status-packer':
                changed = list(nodes)
                at = row['current_node']
                changed[at] = rank._capture_path(changed[at], row['handle'], rank.STATUS_PACKER, rank.PUBLIC_PACKER)
            else:
                continue
            with self.subTest(node=at), self.assertRaises(ValueError):
                rank.predecessor(encode_graph(published, changed), profile=self.profile)

    def test_historical_source_views_are_exact_and_do_not_modify_physical_inputs(self):
        physical = {name: (ROOT / name).read_bytes() for name in rank.HOST_SOURCES}
        for name, relation in self.profile['host_source_relations'].items():
            old = rank.retained_host_source(name, root=ROOT)
            self.assertEqual(rank.pin(old), relation['before'])
            self.assertEqual(rank.host_source_predecessor(physical[name], relation), old)
            with self.assertRaises(ValueError):
                rank.host_source_predecessor(physical[name] + b'\n', relation)
        self.assertEqual({name: (ROOT / name).read_bytes() for name in rank.HOST_SOURCES}, physical)

    def test_profile_refuses_changed_current_sources_author_or_retained_profile(self):
        original_read = Path.read_bytes
        paths = (rank.SELF, rank.PROFILE, rank.PUBLIC_PACKER, rank.STATUS_PACKER,
                 status.SOURCE, status.PROFILE, *rank.HOST_SOURCES)
        for name in paths:
            def read(path):
                raw = original_read(path)
                return raw + b'\n' if path == ROOT / name else raw
            with self.subTest(path=name), patch.object(Path, 'read_bytes', read), self.assertRaises(ValueError):
                rank.load_profile(ROOT)

    def test_preparation_captures_all_new_author_inputs_and_rejects_old_v2_record(self):
        record = selection.capture_selection(ROOT)
        self.assertEqual(record['schema'], 'hepta.hia.borrowed-u64-preparation-selection.v4')
        self.assertEqual(len(record['selection_sources']), 17)
        new = (rank.SELF, rank.PROFILE, 'tests/test_hia_background_rank_status.py')
        self.assertTrue(set(new) <= set(record['selection_sources']))
        old = deepcopy(record)
        old['schema'] = 'hepta.hia.borrowed-u64-preparation-selection.v2'
        for name in new:
            del old['selection_sources'][name]
        with self.assertRaises(ValueError):
            selection.validate_record(old)

    def test_all_fourteen_bindings_replay_without_rewriting_any_source(self):
        paths = [ROOT / retained.BOOT / ('release_stage_' + stage + '.hiastd') for stage in retained.STAGES]
        before = {path: path.read_bytes() for path in paths}
        result = status.prepare(ROOT)
        self.assertEqual(result['retained_graphs_replayed'], 14)
        self.assertEqual(result['rank_current_graph'], rank.pin(self.current))
        self.assertEqual(result['rank_publications'], 2)
        self.assertFalse(result['native_cold_qualified'])
        self.assertFalse(result['native_release_qualified'])
        self.assertEqual({path: path.read_bytes() for path in paths}, before)


if __name__ == '__main__':
    unittest.main()
