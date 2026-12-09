"""Complete F7 recipe/source lineage and ABI-boundary rejection controls.

Native execution observations are separately retained by the component probe;
these tests never turn a recorded success into new native qualification.
"""
from copy import deepcopy
from hashlib import sha256
import ast
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import hia_background_error_status as status
from tools.hia_background_rank_status import retained_host_source
from tools import hia_borrowed_u64_release_binding as retained
from tools import hia_borrowed_u64_preparation_receipt as selection
from tools import hia_borrowed_u64_prepare as prepare
from tools.hia_borrowed_u64_ndu import source_predecessor
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

ROOT = Path(__file__).resolve().parents[1]


class BackgroundErrorStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = status.load_profile(ROOT)
        cls.current = (ROOT / status.GRAPH).read_bytes()
        cls.previous = status.predecessor(cls.current, profile=cls.profile)

    def test_complete_previous_graph_and_forward_replay_are_exact(self):
        self.assertEqual(status.pin(self.previous), status.PREVIOUS_GRAPH)
        current, changes = status.authored_successor(self.previous)
        self.assertEqual(current, self.current)
        self.assertEqual(changes, self.profile['graph']['changes'])
        self.assertEqual(status.bind_graph(current, profile=self.profile), current)
        self.assertEqual(status.bind_graph(self.previous, profile=self.profile), current)
        self.assertEqual(parse_graph(self.previous)[0], 2)
        self.assertEqual(len(parse_graph(self.previous)[1]), 3135)
        self.assertEqual(len(parse_graph(current)[1]), 3153)
        self.assertEqual(max(n[1] for n in parse_graph(current)[1]), 2030)

    def test_complete_retained_u64_lineage_is_still_admitted_without_edits(self):
        old_profile = retained.load_profile(ROOT)
        self.assertEqual(retained.bind_graph(self.previous, 'background_core', profile=old_profile), self.previous)
        older = retained.reverse(self.previous, 'background_core', profile=old_profile)
        self.assertEqual(status.pin(older), old_profile['graphs']['background_core']['previous'])
        replay, edits = retained.forward(older, 'background_core', profile=old_profile)
        self.assertEqual(replay, self.previous)
        self.assertEqual(edits, old_profile['graphs']['background_core']['edits'])
        with self.assertRaises(ValueError):
            retained.bind_graph(self.current, 'background_core', profile=old_profile)

    def test_business_instructions_and_original_publication_pins_are_unchanged(self):
        old_nodes = parse_graph(self.previous)[1]
        new_nodes = parse_graph(self.current)[1]
        self.assertEqual([n for n in old_nodes if n[0] == 7], [n for n in new_nodes if n[0] == 7])
        picked = {row[0] for row in status.PICKERS}
        literal = {row[0] for row in status.SOURCE_LITERALS}
        at = 0
        for index, old in enumerate(old_nodes):
            if index in picked:
                at += 10
            else:
                if index in literal:
                    self.assertEqual(old[:3], new_nodes[at][:3])
                else:
                    self.assertEqual(old, new_nodes[at], index)
                at += 1
        self.assertEqual(at, len(new_nodes))

    def test_full_current_image_is_checked_before_each_native_projection(self):
        nodes = parse_graph(self.current)[1]
        for row in self.profile['graph']['changes']:
            if row['kind'] != 'explicit-status-ABI-view':
                continue
            at = row['current_node']
            selected = nodes[at:at + 10]
            self.assertEqual([n[0] for n in selected], [4, 17, 12, 8, 13, 12, 8, 15, 15, 16])
            raw = row['raw_handle']
            self.assertEqual(selected[1][2], (raw,))
            self.assertEqual(selected[2][3], struct.pack('<Q', status.CURRENT_IMAGE['bytes']))
            self.assertEqual(selected[4][2], (raw,))
            self.assertEqual(selected[5][3], bytes.fromhex(status.CURRENT_IMAGE['sha256']))
            self.assertEqual(selected[7][2], (raw, 0, 62))
            self.assertEqual(selected[8][2], (raw, 535, 161777))
            self.assertEqual(selected[9][1], row['status_handle'])
            self.assertEqual(selected[9][2], (selected[7][1], selected[8][1]))
            self.assertEqual([n[3] for n in selected if n[0] == 12],
                             [struct.pack('<Q', 162312), bytes.fromhex(status.CURRENT_IMAGE['sha256'])])

    def test_actual_current_source_guard_and_retained_status_guard_are_both_exact(self):
        source = (ROOT / status.SOURCE).read_bytes()
        self.assertEqual(status.pin(source), status.CURRENT_SOURCE)
        definitions = {n[1]: n for n in parse_graph(self.current)[1] if n[1]}
        self.assertEqual(definitions[1276][3], struct.pack('<Q', len(source)))
        self.assertEqual(definitions[1278][3], sha256(source).digest())
        self.assertEqual(definitions[1280][3], struct.pack('<Q', status.STATUS_IMAGE['bytes']))
        self.assertEqual(definitions[1282][3], bytes.fromhex(status.STATUS_IMAGE['sha256']))
        self.assertEqual(definitions[1279][2], (229,))
        self.assertEqual(definitions[1281][2], (229,))

    def test_current_recipe_rejects_truncation_extra_bytes_and_endpoint_mutations(self):
        variants = [self.previous, self.current[:-1], self.current + b'\0', bytearray(self.current)]
        for at in (0, 8, 16, 24, 1024, len(self.current) // 2, len(self.current) - 1):
            variants.append(self.current[:at] + bytes([self.current[at] ^ 1]) + self.current[at + 1:])
        for raw in variants:
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                status.predecessor(raw, profile=self.profile)

    def test_graph_view_boundaries_cannot_move_even_when_reencoded_canonically(self):
        published, nodes = parse_graph(self.current)
        for row in self.profile['graph']['changes']:
            if row['kind'] != 'explicit-status-ABI-view':
                continue
            for offset, argument, replacement in ((7, 2, 61), (7, 2, 63), (8, 1, 534), (8, 1, 536)):
                changed = list(nodes)
                at = row['current_node'] + offset
                op, handle, args, payload = changed[at]
                values = list(args)
                values[argument] = replacement
                changed[at] = op, handle, tuple(values), payload
                with self.subTest(at=at, replacement=replacement), self.assertRaises(ValueError):
                    status.predecessor(encode_graph(published, changed), profile=self.profile)

    def test_extra_consumers_and_business_literal_edits_cannot_be_hidden(self):
        published, nodes = parse_graph(self.current)
        variants = [nodes + [(16, 2031, (2017,), b'')]]
        changed = list(nodes)
        at = next(i for i, n in enumerate(changed) if n[0] == 12 and n[1] == 1998)
        op, handle, args, payload = changed[at]
        changed[at] = op, handle, args, bytes([payload[0] ^ 1]) + payload[1:]
        variants.append(changed)
        for value in variants:
            with self.assertRaises(ValueError):
                status.predecessor(encode_graph(published, value), profile=self.profile)

    def test_host_projection_boundary_parameters_are_exact_integers(self):
        variants = (((0, 61), (535, 161777)), ((0, 63), (535, 161777)),
                    ((0, 62), (534, 161777)), ((0, 62), (536, 161777)),
                    ((False, 62), (535, 161777)), [[0, 62], [535, 161777]])
        for spans in variants:
            with self.subTest(spans=spans), self.assertRaisesRegex(ValueError, 'unreviewed background status ABI extents'):
                status.status_image(b'', spans=spans)

    def test_host_projection_requires_the_complete_current_raw_image(self):
        for raw in (b'', bytes(162311), bytes(162312), bytes(162313), bytearray(162312)):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                status.status_image(raw)

    def test_complete_host_source_inverses_preserve_all_original_assertions(self):
        for name, relation in self.profile['host_source_relations'].items():
            current = retained_host_source(name, root=ROOT)
            previous = source_predecessor(current, relation)
            self.assertEqual(status.pin(previous), relation['before'])
            def assertions(raw):
                return [ast.dump(node, include_attributes=False) for node in ast.walk(ast.parse(raw))
                        if isinstance(node, ast.Assert) or isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute) and node.func.attr.startswith('assert')]
            self.assertEqual(assertions(previous), assertions(current), name)
            with self.assertRaises(ValueError):
                source_predecessor(current + b'\n', relation)

    def test_current_profile_rejects_original_or_mutated_physical_inputs(self):
        original_read = Path.read_bytes
        names = [status.PROFILE, status.SOURCE, status.SELF, *self.profile['host_source_relations']]
        for name in names:
            def read(path):
                raw = original_read(path)
                return raw + b'\n' if path == ROOT / name else raw
            with self.subTest(path=name), patch.object(Path, 'read_bytes', read), self.assertRaises(ValueError):
                status.load_profile(ROOT)

    def test_preparation_v4_captures_new_sources_and_rejects_original_record_shape(self):
        record = selection.capture_selection(ROOT)
        self.assertEqual(record['schema'], 'hepta.hia.borrowed-u64-preparation-selection.v4')
        self.assertEqual(len(record['selection_sources']), 17)
        self.assertTrue({status.PROFILE, status.SELF, 'tests/test_hia_background_error_status.py'} <= set(record['selection_sources']))
        changed = deepcopy(record)
        changed['schema'] = 'hepta.hia.borrowed-u64-preparation-selection.v1'
        for name in (status.PROFILE, status.SELF, 'tests/test_hia_background_error_status.py'):
            del changed['selection_sources'][name]
        with self.assertRaises(ValueError):
            selection.validate_record(changed)

    def test_preparation_selection_keeps_complete_original_ast_and_limits(self):
        raw = Path(prepare.retained.__file__).read_bytes()
        selected = prepare.select_main(raw)
        calls = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'module'
                 and len(node.args) >= 2
                 and all(isinstance(arg, ast.Constant) for arg in node.args[:2])]
        selected_modules = [(node.args[0].value, node.args[1].value) for node in calls]
        self.assertIn(('u64-release-bindings', 'tools.hia_background_error_status'), selected_modules)
        self.assertIn(('u64-release-bindings-check', 'tools.hia_background_error_status'), selected_modules)
        for changed in (raw + b'\n', raw.replace(b'"cleanup_wall_limit_seconds": 3', b'"cleanup_wall_limit_seconds": 4')):
            self.assertNotEqual(changed, raw)
            with self.assertRaises(ValueError):
                prepare.select_main(changed)

    def test_readonly_preparation_replays_every_retained_graph(self):
        paths = [ROOT / retained.BOOT / ('release_stage_' + stage + '.hiastd') for stage in retained.STAGES]
        before = {p: p.read_bytes() for p in paths}
        result = status.prepare(ROOT)
        self.assertEqual(result['retained_graphs_replayed'], 14)
        self.assertEqual(result['retained_builder_graphs'], 12)
        self.assertEqual(result['publications'], 2)
        self.assertFalse(result['native_limits_changed'])
        self.assertFalse(result['native_cold_qualified'])
        self.assertFalse(result['native_release_qualified'])
        self.assertEqual({p: p.read_bytes() for p in paths}, before)


if __name__ == '__main__':
    unittest.main()
