"""Complete original program and empty-cache boundaries remain explicit."""
import ast
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_native_continuation_prepare as current

ROOT = Path(__file__).resolve().parents[1]


def functions(raw):
    return {node.name: node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)}


def shape(node):
    return ast.dump(node, include_attributes=False)


class NativeContinuationPreparationTests(unittest.TestCase):
    def selected(self):
        return {'native': {'authority_paths': list(range(1908)), 'cold_paths': list(range(1907))},
                'release': {'stages': 41, 'catalog_profile': 'explicit-test-complete-current-domain'}}

    def test_complete_original_early_author_has_an_exact_inverse(self):
        raw = (ROOT / current._LEAF_SOURCE).read_bytes()
        selected = current._author_ast(raw)
        actual = functions((ROOT / current.SELF).read_bytes())['_author_entry']
        self.assertEqual(shape(selected.body[0]), shape(actual))
        self.assertEqual(len(selected.body[0].body), len(functions(raw)['_author_entry'].body) + 1)
        self.assertIsInstance(actual.body[2], ast.If)
        self.assertEqual(shape(actual.body[3]), shape(ast.parse('_check_author_source()').body[0]))

    def test_original_empty_cache_guard_precedes_repository_imports(self):
        fresh = subprocess.run([sys.executable, '-I', '-B', str(ROOT / current.SELF), '--author', '--help'],
                               cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(fresh.returncode, 0, fresh.stderr.decode(errors='replace'))
        loaded = subprocess.run([sys.executable, '-I', '-B', '-c',
            'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));import tools.hia_scalar_leaf_native_prepare;'
            'sys.argv=["entry","--author","--help"];'
            'runpy.run_path("tools/hia_native_continuation_prepare.py",run_name="__main__")', str(ROOT)],
            cwd=ROOT, capture_output=True, timeout=30)
        self.assertNotEqual(loaded.returncode, 0)
        self.assertIn(b'fresh isolated source entry', loaded.stderr)

    def test_complete_original_source_export_binding_and_main_functions_are_unchanged(self):
        original = functions((ROOT / current._LEAF_SOURCE).read_bytes())
        actual = functions((ROOT / current.SELF).read_bytes())
        for name in ('_capture', '_parent', 'predecessor', '_author_pins', 'generate', 'export',
                     '_publication_modules', 'binding', 'current_observation', 'main'):
            with self.subTest(name=name):
                self.assertEqual(shape(actual[name]), shape(original[name]))
        changed = deepcopy(actual['preparation'])
        data = next(node for node in ast.walk(changed) if isinstance(node, ast.Dict)
                    and any(isinstance(key, ast.Constant) and key.value == '_continuation_retained_read'
                            for key in node.keys))
        for name, expression in (
            ('_continuation_retained_read', '_continuation_retained_read'),
            ('_continuation_catalog_pins', 'catalog_pins'),
            ('_continuation_author_pins', 'author_pins'),
        ):
            indices = [i for i, key in enumerate(data.keys) if key.value == name]
            self.assertEqual(len(indices), 1)
            self.assertEqual(shape(data.values[indices[0]]), shape(ast.parse(expression, mode='eval').body))
            data.keys.pop(indices[0])
            data.values.pop(indices[0])
        initialization = ast.parse('catalog_pins, author_pins = _initial_pins(capture, selected)').body[0]
        indices = [i for i, node in enumerate(changed.body) if shape(node) == shape(initialization)]
        self.assertEqual(len(indices), 1)
        changed.body.pop(indices[0])
        admission = ast.parse('selected = relation(capture.take)').body[0]
        original_admission = ast.parse('relation(capture.take)').body[0]
        self.assertEqual(sum(shape(node) == shape(admission) for node in ast.walk(changed)), 1)
        changed = current.encoder._replace(changed, admission, original_admission)
        selection = ast.parse('preparation_program(raw, selected)', mode='eval').body
        original_selection = ast.parse('preparation_program(raw)', mode='eval').body
        self.assertEqual(sum(shape(node) == shape(selection) for node in ast.walk(changed)), 1)
        changed = current.encoder._replace(changed, selection, original_selection)
        self.assertEqual(shape(changed), shape(original['preparation']))

    def test_factory_pin_values_come_from_the_same_complete_capture_and_author_endpoint(self):
        raw = {name: ('complete current input: ' + name + '\n').encode()
               for name in (current.AUTHORITY, current.COLD, current.TABLE)}
        reads = []

        class Capture:
            def take(self, name):
                reads.append(name)
                return raw[name]

        selected = {'source_relations': {current.CATALOG: {
            'before': current.source.pair(current.workspace.PINS['catalog']),
            'after': current.source.pin(b'complete current catalog author\n'),
        }}}
        catalogs, authors = current._initial_pins(Capture(), selected)
        self.assertEqual(reads, list(raw))
        self.assertEqual(catalogs, {name: (len(value), current.source.pin(value)['sha256'])
                                    for name, value in raw.items()})
        expected = selected['source_relations'][current.CATALOG]['after']
        self.assertEqual(authors, dict(current.workspace.PINS,
                                      catalog=(expected['bytes'], expected['sha256'])))
        selected['source_relations'][current.CATALOG]['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            current._initial_pins(Capture(), selected)

    def test_reused_relation_capture_keeps_the_original_physical_and_execution_owners(self):
        with self.assertRaisesRegex(ValueError, 'complete original physical capture'):
            current._relation_pin(object())
        capture = current.custody._Capture(ROOT)
        capture.root = ROOT.parent
        with self.assertRaisesRegex(ValueError, 'complete original physical capture'):
            current._relation_pin(capture)
        capture.root = ROOT
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / Path(current.SELF).name
            copy.write_bytes(current.EXECUTED_SOURCE)
            self.assertEqual(copy.read_bytes(), current.EXECUTED_SOURCE)
            with patch.object(current, '__file__', str(copy)):
                with self.assertRaisesRegex(ValueError, 'executing preparation differs'):
                    current._relation_pin(capture)

    def test_factory_initializers_and_record_reuse_have_explicit_complete_ast_inverses(self):
        raw = Path(current.workspace.__file__).read_bytes()
        before = current.leaf.preparation_program(raw)
        after = current.preparation_program(raw, self.selected())
        for name, original, selected in (
            ('CATALOG_PINS', '_leaf_catalog_pins()', '_continuation_catalog_pins'),
            ('PINS', '_leaf_author_pins()', '_continuation_author_pins'),
        ):
            left = current.encoder._assignment(before, name, original)[0]
            right = current.encoder._assignment(after, name, selected)[0]
            self.assertEqual(shape(left.value), shape(ast.parse(original, mode='eval').body))
            self.assertEqual(shape(right.value), shape(ast.parse(selected, mode='eval').body))
            restored = deepcopy(right)
            restored.value = ast.parse(original, mode='eval').body
            self.assertEqual(shape(restored), shape(left))
        old_record = next(n for n in ast.walk(before)
                          if isinstance(n, ast.FunctionDef) and n.name == 'record')
        new_record = next(n for n in ast.walk(after)
                          if isinstance(n, ast.FunctionDef) and n.name == 'record')
        original = ast.parse('_leaf_relation_pin()', mode='eval').body
        selected = ast.parse('_leaf_relation_pin(self.capture)', mode='eval').body
        self.assertEqual(sum(shape(node) == shape(original) for node in ast.walk(old_record)), 1)
        self.assertEqual(sum(shape(node) == shape(selected) for node in ast.walk(new_record)), 1)
        restored = current.encoder._replace(deepcopy(new_record), selected, original)
        old_result = next(node.value for node in old_record.body if isinstance(node, ast.Return))
        new_result = next(node.value for node in restored.body if isinstance(node, ast.Return))
        for original_key, original_value, selected_key, selected_value in zip(
                old_result.keys, old_result.values, new_result.keys, new_result.values):
            if original_key.value in ('source_count', 'cold_source_count'):
                selected_value.value = original_value.value
            elif original_key.value == 'leaf_source_relation':
                selected_key.value = original_key.value
        self.assertEqual(shape(restored), shape(old_record))

    def test_complete_preparation_keeps_main_process_and_all_five_constructor_comparisons(self):
        raw = Path(current.workspace.__file__).read_bytes()
        old = current.leaf.preparation_program(raw)
        selected = current.preparation_program(raw, self.selected())
        self.assertEqual(shape(next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == 'main')),
                         shape(next(n for n in selected.body if isinstance(n, ast.FunctionDef) and n.name == 'main')))
        before = [n for n in ast.walk(old) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and isinstance(n.func.value, ast.Name) and n.func.value.id == 'constructor'
                  and n.func.attr in ('source_profile', 'metadata', 'package_policy')]
        after = [n for n in ast.walk(selected) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == 'constructor'
                 and n.func.attr in ('source_profile', 'metadata', 'package_policy')]
        self.assertEqual(len(before), 5)
        self.assertEqual(len(after), 5)
        for left, right in zip(before, after):
            restored = deepcopy(right)
            self.assertEqual(restored.args[0].func.id, '_continuation_retained_read')
            restored.args[0] = deepcopy(left.args[0])
            self.assertEqual(shape(left), shape(restored))

    def test_complete_binding_keeps_original_main_and_exact_five_count_inputs(self):
        from tools import bind_hia_scalar_workspace_delivery as binding
        raw = Path(binding.__file__).read_bytes()
        before = current.leaf.binding_program(raw)
        after = current.binding_program(raw, self.selected())
        self.assertEqual(shape(next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == 'main')),
                         shape(next(n for n in after.body if isinstance(n, ast.FunctionDef) and n.name == 'main')))
        changed = [n for n in ast.walk(after) if isinstance(n, ast.Constant) and type(n.value) is int and n.value == 1908]
        self.assertEqual(len(changed), 5)

    def test_unreviewed_parent_and_historical_domain_are_rejected(self):
        with self.assertRaises(ValueError):
            current._author_ast((ROOT / current._LEAF_SOURCE).read_bytes() + b'\n')
        old = self.selected()
        old['release']['stages'] = 38
        with self.assertRaises(ValueError):
            current.preparation_program(Path(current.workspace.__file__).read_bytes(), old)


if __name__ == '__main__':
    unittest.main()
