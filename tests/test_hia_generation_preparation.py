"""Complete predecessor replay and refusal controls for explicit preparation.

Native generation construction is qualified by its separate actual observer.
These tests retain original source assertions and validate selection custody.
"""
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest import mock

from tools import hia_generation_composite_prepare as binding
from tools import hia_generation_native_prepare as prepare
from tools import hia_generation_composite_successor as composite
from tools import hia_background_error_status as old
from tools import hia_borrowed_u64_release_binding as borrowed
from tests import hia_generation_predecessor_controls as fixture

ROOT = Path(__file__).resolve().parents[1]


class GenerationPreparationTests(unittest.TestCase):
    def test_complete_old_functions_are_recovered_before_selection(self):
        raw = (ROOT / old.SELF).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()), binding.STATUS_PIN)
        for name in ('prepare', 'retained_graph'):
            selected = binding.selected_function(raw, name)
            self.assertEqual([x.name for x in selected.body], [name])
            for changed in (raw + b'\n', raw[:-1], raw.replace(b'len(prepared)', b'len([])', 1)):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    binding.selected_function(changed, name)
        with self.assertRaises(ValueError):
            binding.selected_function(raw, 'unknown')

    def test_ambiguous_anchor_is_rejected_before_any_ast_mutation(self):
        source = ast.parse('check()\ncheck()\n')
        before = binding.dump(source)
        with self.assertRaises(ValueError):
            binding.replace(source, ast.parse('check()').body, ast.parse('replacement()').body)
        self.assertEqual(binding.dump(source), before)

    def test_all_fourteen_current_graphs_keep_original_borrowed_assertions(self):
        profile = borrowed.load_profile(ROOT)
        for stage in borrowed.STAGES:
            raw = binding.retained_graph(stage, root=ROOT)
            old_raw = borrowed.reverse(raw, stage, profile=profile)
            self.assertEqual(borrowed.pin(old_raw), profile['graphs'][stage]['previous'])
            restored, edits = borrowed.forward(old_raw, stage, profile=profile)
            self.assertEqual(restored, raw)
            self.assertEqual(edits, profile['graphs'][stage]['edits'])

    def test_readonly_preparation_keeps_complete_physical_graphs(self):
        paths = [ROOT / borrowed.BOOT / ('release_stage_' + stage + '.hiastd') for stage in borrowed.STAGES]
        initial = {str(path): path.read_bytes() for path in paths}
        result = binding.prepare(ROOT, write=False)
        self.assertEqual(result['retained_graphs_replayed'], 14)
        self.assertTrue(result['original_assertions_preserved'])
        self.assertFalse(result['native_limits_changed'])
        self.assertFalse(result['generation_composite_selection']['physical_capture_rewritten'])
        self.assertEqual({str(path): path.read_bytes() for path in paths}, initial)

    def test_immutable_original_preparer_still_refuses_unselected_new_graphs(self):
        with self.assertRaises(ValueError):
            old.prepare(ROOT, write=False)
        self.assertEqual(Path(old.__file__).read_bytes(), old.EXECUTED_SOURCE)

    def test_selected_functions_do_not_mutate_original_module_globals(self):
        old_globals, core_globals = dict(vars(old)), dict(vars(composite))
        binding.prepare(ROOT, write=False)
        self.assertEqual(vars(old), old_globals)
        self.assertEqual(vars(composite), core_globals)
        native_globals = dict(vars(prepare.current.borrowed.retained))
        current_globals = dict(vars(prepare.current))
        selected = prepare.preparation_function()
        self.assertEqual(vars(prepare.current.borrowed.retained), native_globals)
        self.assertEqual(vars(prepare.current), current_globals)
        self.assertIsNot(selected.__globals__, vars(prepare.current.borrowed.retained))

    def test_current_main_preserves_original_native_deadlines_and_calls(self):
        original = Path(prepare.current.borrowed.retained.__file__).read_bytes()
        selected = prepare.select_main(original)
        previous = prepare.current.select_main(original)
        def native_calls(tree):
            return [binding.dump(node) for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == 'invoke']
        self.assertEqual(native_calls(selected), native_calls(previous))
        self.assertTrue(any('native-contract-producer' in value for value in native_calls(selected)))
        with self.assertRaises(ValueError):
            prepare.select_main(original + b'\n')

    def test_physical_selector_record_refuses_missing_extra_or_changed_inputs(self):
        record = prepare.capture_selection(ROOT)
        prepare.unchanged(ROOT, record)
        read = lambda name: (ROOT / name).read_bytes()
        prepare.validate_record(record, read)
        for kind in ('missing', 'extra', 'digest', 'identity', 'claim'):
            changed = deepcopy(record)
            names = changed['selection_sources']
            first = next(iter(names))
            if kind == 'missing':
                names.pop(first)
            elif kind == 'extra':
                names['undeclared.py'] = names[first]
            elif kind == 'digest':
                names[first]['sha256'] = '0' * 64
            elif kind == 'identity':
                names[first]['identity'][3] = 2
            else:
                changed['native_execution_claimed'] = True
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                prepare.validate_record(changed, read)

    def test_all_fifty_six_original_assertions_use_complete_four_source_fixture(self):
        result = fixture.run(ROOT, suite='all')
        self.assertEqual(result['tests'], 56)
        self.assertEqual((result['errors'], result['failures'], result['skips']), (0, 0, 0))
        self.assertEqual(len(result['fixture_source_files']), 4)
        self.assertFalse(result['physical_current_capture_rewritten'])
        self.assertFalse(result['native_execution_claimed'])

    def test_replaced_core_function_and_direct_alias_are_refused(self):
        before = composite.retained_graph
        with mock.patch.object(composite, 'retained_graph', lambda *args, **kwargs: b''):
            with self.assertRaisesRegex(ValueError, 'runtime function differs from captured source'):
                binding.prepare(ROOT, write=False)
        self.assertIs(composite.retained_graph, before)
        with mock.patch.object(composite, 'parse_graph', lambda *args: (0, [])):
            with self.assertRaisesRegex(ValueError, 'direct dependency alias differs'):
                binding.prepare(ROOT, write=False)


if __name__ == '__main__':
    unittest.main()
