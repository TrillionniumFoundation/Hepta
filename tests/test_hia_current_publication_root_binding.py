"""Current root source comparisons preserve all actual descriptors and inputs."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_current_publication_root_binding as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentPublicationRootBindingTests(unittest.TestCase):
    def test_four_actual_edges_include_complete_root_metadata_comparison(self):
        selected = current.CurrentPublicationRootInputs(ROOT)
        name = current.release.METADATA
        self.assertEqual(len(selected.current), 4)
        self.assertEqual(len(selected.current[name]), 144104)
        self.assertEqual(current.pin(selected.previous[name]), current.release.METADATA_BEFORE)
        self.assertEqual(selected.historical_read(name), selected.previous[name])
        self.assertEqual(selected.physical.read(name), selected.current[name])
        record = selected.record()
        self.assertTrue(record['complete_metadata_predecessor_named'])
        self.assertEqual(record['recorded_root_construction']['source'], current.release.SOURCE_STATE)
        self.assertFalse(record['recorded_root_construction']['current_source_execution_claimed'])
        for flag in ('physical_capture_rewritten', 'historical_qualification_transferred',
                     'current_root_execution_qualified', 'whole_cold_qualified',
                     'whole_native_delivery_qualified', 'installed_worker_qualified'):
            self.assertIs(record[flag], False)
        for row in record['physical_inputs'].values():
            self.assertEqual(len(row['identity']), 9)
        selected.verify()

    def test_complete_root_graph_has_28_typed_changes_and_old_five_depot_checks(self):
        selected = current.CurrentPublicationRootInputs(ROOT)
        path = current.release.previous.GRAPH
        graph = selected.forward_graph(selected.previous[path])
        self.assertEqual(graph, selected.current[path])
        before_pub, before = current.release.parse_graph(selected.previous[path])
        after_pub, after = current.release.parse_graph(graph)
        self.assertEqual((before_pub, after_pub, len(before), len(after)), (1, 1, 1867, 1867))
        changed = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
        self.assertEqual(len(changed), 28)
        self.assertTrue(all(a[:3] == b[:3] and a[0] == 12 for a, b in changed))
        old, profile = current._root4_depot_preimages(selected.read)
        self.assertEqual(set(old), set(current._outer().DEPOT_PATHS))
        self.assertEqual(len(old), 5)
        for name in current.OVERLAPPING_PATHS:
            self.assertEqual(current.pin(selected.previous[name]), profile['relations'][name]['after'])
            self.assertEqual(current.pin(old[name]), profile['relations'][name]['before'])
        with self.assertRaisesRegex(ValueError, 'complete named depot predecessor'):
            selected.forward_graph(selected.previous[path] + b'\0')
        selected.verify()

    def test_complete_outer_program_inverse_preserves_old_class_and_checker_sources(self):
        outer = current._outer()
        source = (ROOT / outer.SELF).read_bytes()
        program = current.selected_program(source)
        compile(program, outer.__file__, 'exec', dont_inherit=True)
        selected = current.RootRebase(outer)
        old, profile = selected.namespace['checked_depot_preimages'], outer.checked_depot_preimages
        self.assertIsNot(old, profile)
        self.assertEqual((ROOT / outer.SELF).read_bytes(), source)
        changed = source.replace(b'depots.predecessors(self.physical.read)',
                                 b'depots.predecessors(self.take)', 1)
        self.assertNotEqual(changed, source)
        with self.assertRaisesRegex(ValueError, 'one complete root comparison'):
            current.selected_program(changed)

    def test_historical_callback_bytes_never_replace_physical_root_metadata(self):
        selected = current.CurrentPublicationRootInputs(ROOT)
        name = current.release.METADATA
        def historical(path):
            return selected.previous[name] if path == name else (ROOT / path).read_bytes()
        with self.assertRaisesRegex(ValueError, 'callback differs from actual complete bytes'):
            current.CurrentPublicationRootInputs(ROOT, historical)
        selected.verify()

    def test_sidecar_stage24_retains_actual_metadata_and_its_exact_named_predecessor(self):
        outer = current._outer()
        selected = current.RootRebase(outer).namespace["CurrentSidecarInputs"](ROOT)
        name = current.release.METADATA
        self.assertEqual(selected.captures[name], (ROOT / name).read_bytes())
        self.assertEqual(selected.physical.read(name), selected.captures[name])
        self.assertEqual(selected.stage24[name], {
            "historical": current.release.METADATA_BEFORE,
            "physical_current": current.pin(selected.captures[name])})
        selected.verify()

    def test_current_buffers_record_and_capture_map_mutations_refuse(self):
        selected = current.CurrentPublicationRootInputs(ROOT)
        name = current.release.METADATA
        saved = selected.current[name]
        selected.current[name] += b'\n'
        with self.assertRaisesRegex(ValueError, 'source selection or retained record changed'):
            selected.verify()
        selected.current[name] = saved
        selected.recorded['whole_cold_qualified'] = True
        with self.assertRaisesRegex(ValueError, 'source selection or retained record changed'):
            selected.verify()
        selected.recorded['whole_cold_qualified'] = False
        identity = selected.identities[name]
        selected.identities[name] = (identity[0], identity[1][:-1] + (identity[1][-1] + 1,))
        with self.assertRaisesRegex(ValueError, 'nine-field identity changed'):
            selected.verify()
        selected.identities[name] = identity
        selected.captures.pop(name)
        with self.assertRaisesRegex(ValueError, 'capture map changed'):
            selected.verify()

    def test_metadata_is_a_required_additional_edge_in_current_fixture(self):
        outer = current._outer()
        names = current._base_paths(outer)
        incomplete = {name: b'' for name in names}
        with self.assertRaisesRegex(ValueError, 'current root fixture domain differs'):
            current.checked_preimages(incomplete, deepcopy(incomplete))
        self.assertEqual(len(names), 33)
        self.assertNotIn(current.release.METADATA, names)
        self.assertEqual(len(set(names) | set(current.NATIVE_PATHS)), 34)


if __name__ == '__main__':
    unittest.main()
