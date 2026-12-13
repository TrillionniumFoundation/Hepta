"""Current source author controls; native construction is a separate gate."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
from types import FunctionType
import unittest
from unittest.mock import patch

from tools import author_hia_scalar_workspace_distribution_frontend as selected
from tools import author_hia_typed_native_distribution_frontend as typed
from tools import generate_hia_native_distribution_entry as entry
from tools import hia_native_final_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class ScalarWorkspaceFrontendTests(unittest.TestCase):
    def reader(self, changes=None):
        captured = {}
        changes = {} if changes is None else changes

        def read(name):
            raw = changes.get(name, (ROOT / name).read_bytes())
            captured[name] = raw
            return raw

        return read, captured

    def test_full_current_owner_reaches_original_with_identical_helpers(self):
        read, captured = self.reader()
        chosen = selected._selected_history(read)
        relation = chosen.load_relation()
        owner = read(selected.OWNER)
        original = chosen.owner_original_predecessor(owner, relation=relation)
        self.assertEqual(selected.pin(original), typed.OWNER_BEFORE)
        before = entry._common_helpers(original.decode()).encode()
        after = entry._common_helpers(owner.decode()).encode()
        self.assertEqual(before, after)
        self.assertEqual(selected.pin(after), typed.HELPERS_PIN)
        self.assertEqual(relation['relations'][selected.OWNER]['after'],
                         selected.record(selected.OWNER_BEFORE))
        actual = selected._current_owner_relation(relation['relations'][selected.OWNER])
        self.assertEqual(actual, {'before': selected.record(selected.OWNER_BEFORE),
                                  'after': selected.record(selected.OWNER_AFTER)})
        for name in (history.PROFILE, history.previous.PROFILE,
                     history.previous.previous.RELATION,
                     history.previous.previous.history.PROFILE):
            self.assertEqual(captured[name], (ROOT / name).read_bytes())
        self.assertEqual(captured[selected.CATALOG], (ROOT / selected.CATALOG).read_bytes())
        self.assertNotEqual(captured[selected.CATALOG],
                            selected.catalog_predecessor(captured[selected.CATALOG]))
        self.assertTrue(chosen.scalar_workspace_source_selection[
            'complete_inverse_and_forward_replay_verified'])
        for flag in ('physical_capture_rows_rewritten', 'historical_relation_rows_rewritten',
                     'original_reader_guards_removed', 'native_executed',
                     'whole_native_distribution_qualified'):
            self.assertIs(chosen.scalar_workspace_source_selection[flag], False)

    def test_current_and_all_retained_input_endpoints_are_distinct(self):
        for name, inverse, expected in (
            (selected.CATALOG, selected.catalog_predecessor, selected.CATALOG_BEFORE),
            (selected.OWNER, selected.owner_predecessor, selected.OWNER_BEFORE),
        ):
            raw = (ROOT / name).read_bytes()
            before = inverse(raw)
            self.assertEqual(selected.pin(before), expected)
            for changed in (raw + b'\n', raw[:-1], before, bytearray(raw)):
                with self.subTest(path=name, changed_length=len(changed)):
                    with self.assertRaises(ValueError):
                        inverse(changed)
        row = deepcopy(history.previous.load_relation()['relations'][selected.OWNER])
        with self.assertRaises(ValueError):
            selected._current_owner_relation(row)

    def test_both_exact_source_asts_reject_mutated_complete_parents(self):
        for name, factory in ((selected.PARENT, selected.selected_program),
                              (selected.PROFILE, selected.reader_program)):
            raw = (ROOT / name).read_bytes()
            compile(factory(raw), '<checked-complete-frontend>', 'exec')
            for changed in (raw + b'\n', raw[:-1]):
                with self.subTest(path=name):
                    with self.assertRaises(ValueError):
                        factory(changed)
        original = ast.parse((ROOT / selected.PARENT).read_bytes())
        current = selected.selected_program((ROOT / selected.PARENT).read_bytes())
        old = next(node for node in original.body
                   if isinstance(node, ast.FunctionDef) and node.name == 'main')
        new = next(node for node in current.body
                   if isinstance(node, ast.FunctionDef) and node.name == 'main')
        old_outer = deepcopy(old)
        new_outer = deepcopy(new)
        old_outer.body = [node for node in old.body
                          if not isinstance(node, ast.FunctionDef) or node.name != 'output']
        new_outer.body = [node for node in new.body
                          if not isinstance(node, ast.FunctionDef) or node.name != 'output']
        self.assertEqual(ast.dump(old_outer, include_attributes=False),
                         ast.dump(new_outer, include_attributes=False))

    def test_every_other_original_reader_pin_remains_enforced(self):
        for name in history.current.READER_PINS:
            if name == selected.CATALOG:
                continue
            raw = (ROOT / name).read_bytes()
            read, _ = self.reader({name: raw + b'\n'})
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    selected._selected_history(read).load_relation()

    def test_current_source_and_all_relation_capture_mutations_are_refused(self):
        names = (selected.SELF, selected.HISTORY, selected.PROFILE,
                 selected.CATALOG, selected.OWNER, history.PROFILE,
                 history.previous.PROFILE, history.previous.previous.RELATION,
                 history.previous.previous.history.PROFILE)
        for name in names:
            read, _ = self.reader({name: (ROOT / name).read_bytes() + b'\n'})
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    selected._selected_history(read).load_relation()

    def test_loaded_history_functions_cannot_be_replaced(self):
        read, _ = self.reader()
        with patch.object(history, 'load_relation', lambda: {}):
            with self.assertRaisesRegex(ValueError, 'loaded complete source reader'):
                selected._selected_history(read)
        with patch.object(history.current, 'checked_previous', lambda: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete source reader'):
                selected._selected_history(read)

    def test_private_selection_does_not_change_original_reader_globals(self):
        modules = (history, history.current, history.previous, typed, entry)
        before = {module.__name__: dict(vars(module)) for module in modules}
        read, _ = self.reader()
        chosen = selected._selected_history(read)
        relation = chosen.load_relation()
        chosen.owner_original_predecessor((ROOT / selected.OWNER).read_bytes(), relation=relation)
        for module in modules:
            self.assertEqual(set(vars(module)), set(before[module.__name__]))
            for name, value in before[module.__name__].items():
                self.assertIs(vars(module)[name], value, (module.__name__, name))
        with self.assertRaisesRegex(ValueError, 'complete original reader differs'):
            history.load_relation()

    def test_complete_current_entry_outputs_equal_the_committed_roles(self):
        read, _ = self.reader()
        chosen = selected._selected_history(read)
        relation = chosen.load_relation()
        scope = dict(vars(typed), ROOT=ROOT,
            owner_predecessor=lambda body: chosen.owner_original_predecessor(body, relation=relation))
        call = FunctionType(typed.selected_entry.__code__, scope,
                            typed.selected_entry.__name__, typed.selected_entry.__defaults__)
        inputs = {name: read(name) for name in entry.INPUT_PINS}
        output = call(entry, inputs)
        generated, layout = output(ROOT)
        self.assertTrue(generated)
        for name, raw in generated.items():
            self.assertEqual(raw, (ROOT / name).read_bytes(), name)
        self.assertEqual(layout['binding_order'], list(entry.FRONTEND_INPUTS))
        self.assertEqual(len(layout['binding_order']), 9)
        self.assertIs(type(layout['offsets']['entry_pins']), int)


if __name__ == '__main__':
    unittest.main()
