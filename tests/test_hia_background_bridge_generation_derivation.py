"""Actual bridge selection, complete old buffers and unchanged control owners."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_background_bridge_generation_derivation as current

ROOT = Path(__file__).resolve().parents[1]


class BackgroundBridgeGenerationDerivationTests(unittest.TestCase):
    def test_two_actual_entrypoints_recover_the_complete_frozen_sources(self):
        for name, expected in current.ORIGINAL_SOURCES.items():
            raw = (ROOT / name).read_bytes()
            previous = current.source_predecessor(name, raw)
            self.assertEqual(current.generation.current.pin(previous), expected)
            self.assertNotEqual(raw, previous)
            self.assertEqual(previous[:-len(current.ORIGINAL_ENTRY)]
                             + current.SELECTED_ENTRIES[name], raw)
            self.assertEqual(current.source_predecessor(name, previous), previous)
            self.assertEqual(previous.split(current.ORIGINAL_ENTRY)[0],
                             raw.split(current.SELECTED_ENTRIES[name])[0])

    def test_unreviewed_body_tail_duplicate_and_budget_changes_refuse(self):
        for name in current.ORIGINAL_SOURCES:
            raw = (ROOT / name).read_bytes()
            old = current.source_predecessor(name, raw)
            invalid = [raw + b'\n', raw[:-1], bytearray(raw),
                       raw + current.SELECTED_ENTRIES[name],
                       raw.replace(b'from __future__', b'# unreviewed\nfrom __future__', 1),
                       old + b'\n']
            if b'timeout=240' in raw:
                invalid.append(raw.replace(b'timeout=240', b'timeout=241'))
            for body in invalid:
                with self.subTest(name=name, size=len(body)), self.assertRaises(ValueError):
                    current.source_predecessor(name, body)
        with self.assertRaises(ValueError):
            current.source_predecessor('tools/unregistered.py', b'')

    def test_private_function_has_the_whole_original_body_and_no_module_mutation(self):
        module = current.generation
        namespace = dict(vars(module))
        physical = (ROOT / module.SELF).read_bytes()
        previous = current.source_predecessor(module.SELF, physical)
        selected = current.retained_function(module, 'validate_preparation_selection',
                                             lambda name: (ROOT / name).read_bytes())
        original = next(node for node in ast.parse(previous).body
                        if isinstance(node, ast.FunctionDef)
                        and node.name == 'validate_preparation_selection')
        scope = dict(vars(module))
        exec(compile(ast.Module(body=[original], type_ignores=[]), '<original>', 'exec'), scope)
        before = scope['validate_preparation_selection']
        self.assertEqual(selected.__code__.co_code, before.__code__.co_code)
        self.assertEqual(selected.__code__.co_consts, before.__code__.co_consts)
        self.assertEqual(selected.__code__.co_names, before.__code__.co_names)
        self.assertIsNot(selected.__globals__, vars(module))
        self.assertEqual(vars(module), namespace)
        self.assertEqual(selected.__globals__['EXECUTED_SOURCE'], previous)

    def test_actual_old_pin_refuses_but_composed_view_keeps_current_physical_rows(self):
        capture = current.generation.previous.PhysicalInputs(ROOT)
        with self.assertRaisesRegex(ValueError, 'generation source observer differs'):
            current.generation.load_profile(ROOT, read=capture.read)
        profile, selected, retained, previous = current.capture_selection(capture)
        self.assertEqual(profile['control_counts'], [18, 11])
        self.assertEqual(len(previous), 9)
        self.assertEqual(set(previous), {*current.bridge.RELATIONS,
            *(row['path'] for row in selected['graphs'].values())})
        for name, before in previous.items():
            physical = (ROOT / name).read_bytes()
            self.assertNotEqual(physical, before)
            self.assertEqual(retained(name), before)
            self.assertEqual(capture.rows[name][:2], current.generation.current.pin(physical))
        self.assertEqual(len(json.loads(capture.read(current.generation.current.current.AUTHORITY))['paths']),
                         1912)
        capture.verify()

    def test_composed_predecessors_keep_original_four_and_all_six_bridge_inputs(self):
        capture = current.generation.previous.PhysicalInputs(ROOT)
        generation = current.generation_predecessors(capture)
        bridge = current.bridge_fixture_predecessors(capture)
        self.assertEqual(set(generation), set(current.generation.CURRENT_PRODUCTS))
        self.assertEqual(len(bridge), 6)
        self.assertFalse(set(generation).intersection(bridge))
        fixture_names = set(current.qualifier.previous.fixture_names(capture))
        self.assertEqual(set(bridge).difference(fixture_names), set(current.FIXTURE_AUTHORS))
        self.assertEqual(set(current.FIXTURE_AUTHORS), set(current.bridge.AUTHORS))
        for name, before in {**generation, **bridge}.items():
            self.assertNotEqual(capture.read(name), before)
        capture.verify()

    def test_actual_catalog_and_graph_tampering_are_not_accepted_as_historical_views(self):
        names = (current.bridge.CATALOG,
                 current.bridge.BOOT + 'release_stage_generation_root.hiastd',
                 current.bridge.AUTHORS[0])
        for selected_name in names:
            def read(name):
                raw = (ROOT / name).read_bytes()
                return raw + b'\n' if name == selected_name else raw
            with self.subTest(name=selected_name), self.assertRaises(ValueError):
                current.context(ROOT, read)

    def test_original_control_bodies_and_240_second_deadlines_are_retained(self):
        old = current.source_predecessor(current.generation.SELF,
                                        (ROOT / current.generation.SELF).read_bytes())
        for name in ('retained_controls', 'write_retained_fixture'):
            selected = current.selected_function(old, current.generation, name)
            self.assertEqual(selected.body[0].name, name)
        selected = current.selected_function(old, current.generation, 'retained_controls')
        deadlines = [keyword.value.value for node in ast.walk(selected)
                     if isinstance(node, ast.Call)
                     for keyword in node.keywords
                     if keyword.arg == 'timeout' and isinstance(keyword.value, ast.Constant)]
        self.assertEqual(deadlines, [240])
        self.assertEqual(current.generation.original_control_ids(
            lambda name: (ROOT / name).read_bytes()),
            sorted(current.generation.original_control_ids(lambda name: (ROOT / name).read_bytes())))
        raw = (ROOT / 'tools/qualify_hia_current_source_derivation.py').read_bytes()
        tree = current.selected_function(raw, current.qualifier, 'current_inputs')
        source = ast.unparse(tree)
        self.assertIn("native['retained_graphs_replayed'] == 14", source)
        self.assertIn("native['native_limits_changed'] is False", source)
        self.assertIn("'qualification_phases': 60", source)
        self.assertEqual(current.qualifier.selected_function(raw, 'qualify').body[0].name, 'qualify')
        for mutated in (raw + b'\n', raw.replace(b'timeout=240', b'timeout=241')):
            with self.assertRaises(ValueError):
                current.selected_function(mutated, current.qualifier, 'current_inputs')

    def test_checkout_selector_does_not_expand_shipping_or_native_authority(self):
        read = lambda name: (ROOT / name).read_bytes()
        names = set(current.generation.previous.splices._names(read('MANIFEST.in')))
        names.update(current.generation.previous.source_inventory(read('tools/hia_selfhost_contract.py')))
        names.update(json.loads(read(current.generation.current.current.AUTHORITY))['paths'])
        self.assertNotIn(current.SELF, names)
        self.assertNotIn('tests/test_hia_background_bridge_generation_derivation.py', names)
        self.assertFalse(set(current.ORIGINAL_SOURCES).intersection(names))


if __name__ == '__main__':
    unittest.main()
