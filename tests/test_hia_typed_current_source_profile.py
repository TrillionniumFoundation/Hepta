"""Additive authority and complete preparation-selection controls; no cold claim."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_typed_current_source_profile as typed
from tools import hia_typed_current_native_prepare as preparation

ROOT = Path(__file__).resolve().parents[1]


class TypedCurrentSourceProfileControls(unittest.TestCase):
    def parent(self):
        raw = (ROOT / typed.AUTHORITY).read_bytes()
        return typed.inverse_authority(raw) if typed.pin(raw) == typed.AUTHORITY_PIN else raw

    def test_additive_domain_keeps_all_1912_and_exactly_twelve_new_sources(self):
        parent = self.parent()
        actual = typed.compose_authority(parent)
        before, after = json.loads(parent)['paths'], json.loads(actual)['paths']
        self.assertEqual(typed.pin(actual), typed.AUTHORITY_PIN)
        self.assertEqual(len(before), 1912)
        self.assertEqual(len(after), 1924)
        self.assertEqual(set(after) - set(before), set(typed.ADDITIONS))
        self.assertFalse(set(before) - set(after))
        self.assertEqual(typed.inverse_authority(actual), parent)
        self.assertEqual(typed.compose_authority(actual), actual)

    def test_composition_keeps_current_background_rank_source(self):
        self.assertIn(typed.current.ADAPTER, json.loads(typed.compose_authority(self.parent()))['paths'])

    def test_older_1911_authority_cannot_skip_current_parent(self):
        old = typed.current.inverse_authority(self.parent())
        with self.assertRaisesRegex(ValueError, 'complete current 1912'):
            typed.compose_authority(old)

    def test_unknown_extra_dropped_parent_or_missing_new_source_refuses(self):
        original = json.loads(typed.compose_authority(self.parent()))
        for remove, add in ((None, 'examples/hia_bootstrap/unregistered.hepta'),
                            (typed.current.ADAPTER, None), (typed.ADDITIONS[0], None)):
            with self.subTest(remove=remove, add=add):
                value = dict(original, paths=list(original['paths']))
                if remove: value['paths'].remove(remove)
                if add: value['paths'].append(add)
                value['paths'].sort()
                with self.assertRaisesRegex(ValueError, 'unreviewed complete'):
                    typed.inverse_authority(typed.encoded(value))

    def test_noncanonical_or_duplicate_domain_refuses(self):
        raw = typed.compose_authority(self.parent())
        value = json.loads(raw)
        value['paths'].append(value['paths'][-1])
        for actual in (raw + b' ', typed.encoded(value), raw.replace(b'  "schema"', b' "schema"', 1)):
            with self.assertRaises(ValueError):
                typed.inverse_authority(actual)

    def test_selection_does_not_write_default_authority(self):
        path = ROOT / typed.AUTHORITY
        original = path.read_bytes()
        typed.compose_authority(original)
        typed.checked_additions(ROOT)
        self.assertEqual(path.read_bytes(), original)

    def test_every_actual_addition_is_captured(self):
        self.assertEqual(set(typed.checked_additions(ROOT)), set(typed.ADDITIONS))

    def test_empty_or_redirected_native_addition_refuses(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for path in typed.ADDITIONS:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'fixture native source')
            target = root / typed.ADDITIONS[0]
            target.write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'source is empty'):
                typed.checked_additions(root)
            target.unlink()
            target.symlink_to(root / typed.ADDITIONS[1])
            with self.assertRaisesRegex(ValueError, 'source is redirected'):
                typed.checked_additions(root)

    def test_complete_construction_function_retains_code_and_selects_only_authority(self):
        before, after = typed.current.construction_function(), typed.construction_function()
        self.assertEqual(before.__code__, after.__code__)
        self.assertIs(after.__globals__['compose_authority'], typed.compose_authority)
        self.assertIs(before.__globals__['graph'], after.__globals__['graph'])

    def test_preparer_selects_new_field_and_preserves_all_other_guards(self):
        raw = Path(preparation.previous.borrowed.retained.__file__).read_bytes()
        selected = preparation.select_main(raw)
        text = ast.unparse(selected)
        self.assertIn('from tools.hia_typed_current_source_profile import generate', text)
        self.assertIn(typed.PROFILE, text)
        self.assertIn('typed_current_source_successor', text)
        self.assertNotIn('current_native_source_successor', text)
        self.assertIn('_capture_retained_generation_selection', text)
        self.assertIn('_capture_bridge_selection', text)
        self.assertIn('background_bridge_successor', text)
        self.assertIn('--background-bridge-profile', text)
        self.assertIn('tools.hia_background_bridge_prepare', text)
        self.assertNotIn('tools.hia_generation_composite_prepare', text)
        self.assertIn('_capture_u64_selection', text)
        self.assertIn('target_or_successor_compiler_used', text)
        self.assertEqual(text.count('_unchanged_typed_selection('), 2)
        self.assertEqual(text.count('_unchanged_retained_generation_selection('), 2)
        self.assertEqual(text.count('_unchanged_bridge_selection('), 2)
        self.assertEqual(text.count('_unchanged_u64_selection('), 2)
        scope = preparation.preparation_function().__globals__
        self.assertIs(scope['_capture_retained_generation_selection'],
                      preparation.bridge.capture_retained_generation)
        self.assertIs(scope['_unchanged_retained_generation_selection'],
                      preparation.bridge.unchanged_retained_generation)
        self.assertIs(scope['_capture_bridge_selection'], preparation.bridge.capture_selection)
        self.assertIs(scope['_unchanged_bridge_selection'], preparation.bridge.unchanged)
        self.assertNotIn('_capture_generation_selection', scope)

    def test_changed_original_preparation_source_is_not_admitted(self):
        raw = Path(preparation.previous.borrowed.retained.__file__).read_bytes()
        with self.assertRaisesRegex(ValueError, 'complete original native preparation'):
            preparation.select_main(raw + b'\n')


if __name__ == '__main__':
    unittest.main()
