"""Complete original program and empty-cache boundaries remain explicit."""
import ast
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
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
        self.assertEqual(len(changed.body), 1)
        self.assertIsInstance(changed.body[0], ast.With)
        self.assertEqual(len(changed.body[0].items), 1)
        self.assertEqual(shape(changed.body[0].items[0].context_expr),
                         shape(ast.parse('construction_source_scope()', mode='eval').body))
        changed.body = changed.body[0].body
        data = next(node for node in ast.walk(changed) if isinstance(node, ast.Dict)
                    and any(isinstance(key, ast.Constant) and key.value == '_continuation_retained_read'
                            for key in node.keys))
        index = next(i for i, key in enumerate(data.keys) if key.value == '_continuation_retained_read')
        data.keys.pop(index)
        data.values.pop(index)
        self.assertEqual(shape(changed), shape(original['preparation']))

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

    def test_preparation_callbacks_keep_complete_author_inputs_without_copying_the_native_tree(self):
        actual = {name: (ROOT / name).read_bytes() for name in current.PHASE_INPUTS}
        callbacks = []
        def read(name):
            callbacks.append(name)
            return actual[name]
        current.check_phase_inputs(read, actual.__getitem__)
        self.assertEqual(callbacks, list(current.PHASE_INPUTS))
        with self.assertRaisesRegex(ValueError, 'substituted a complete author input'):
            current.check_phase_inputs(lambda name: actual[name] +
                                       (b'changed' if name == current.AUTHORITY else b''),
                                       actual.__getitem__)
        self.assertIn(current.AUTHORITY, callbacks)
        self.assertIn(current.COLD, callbacks)
        self.assertIn(current.CATALOG, callbacks)
        self.assertIn(current.OWNER, callbacks)
        self.assertNotIn(current.CONTRACT, callbacks)

    def test_complete_native_source_owner_substitution_is_refused_before_construction(self):
        with patch.object(current.inputs, 'SourceInputs', lambda *args, **kwargs: None):
            with self.assertRaises(ValueError):
                current.source_selection(lambda name: (ROOT / name).read_bytes())

    def test_construction_scope_shares_one_owner_and_releases_it_before_author_execution(self):
        made = []
        class Owner:
            def __init__(self, root):
                self.root, self.verified = root, 0
                made.append(self)
            def verify(self):
                self.verified += 1
        with patch.object(current.inputs, 'SourceInputs', Owner):
            with current.construction_source_scope():
                first = current.construction_source_owner()
                self.assertIs(current.construction_source_owner(), first)
                self.assertEqual(len(made), 1)
            self.assertIsNone(current._CONSTRUCTION_SOURCES.get())
            self.assertEqual(first.verified, 1)
            with current.construction_source_scope():
                second = current.construction_source_owner()
                self.assertIsNot(first, second)
            self.assertEqual(len(made), 2)
            self.assertEqual(second.verified, 1)
            self.assertIsNot(current.construction_source_owner(),
                             current.construction_source_owner())

    def test_construction_scope_restores_context_on_failure_and_rejects_overlap(self):
        with self.assertRaisesRegex(RuntimeError, 'author construction refused'):
            with current.construction_source_scope():
                with self.assertRaisesRegex(ValueError, 'must not overlap'):
                    with current.construction_source_scope():
                        self.fail('nested construction source scope admitted')
                raise RuntimeError('author construction refused')
        self.assertIsNone(current._CONSTRUCTION_SOURCES.get())

    def test_construction_scope_terminal_readback_is_mandatory_on_exception(self):
        verified = []
        class Owner:
            def __init__(self, root):
                self.root = root
            def verify(self):
                verified.append(self)
                raise ValueError('source changed during namespace construction')
        with patch.object(current.inputs, 'SourceInputs', Owner):
            with self.assertRaisesRegex(ValueError, 'source changed during namespace construction'):
                with current.construction_source_scope():
                    owner = current.construction_source_owner()
                    raise RuntimeError('construction also failed')
        self.assertEqual(verified, [owner])
        self.assertIsNone(current._CONSTRUCTION_SOURCES.get())

    def test_construction_scope_context_replacement_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'source owner was replaced'):
            with current.construction_source_scope():
                current._CONSTRUCTION_SOURCES.set([])
        self.assertIsNone(current._CONSTRUCTION_SOURCES.get())

    def test_unreviewed_parent_and_historical_domain_are_rejected(self):
        with self.assertRaises(ValueError):
            current._author_ast((ROOT / current._LEAF_SOURCE).read_bytes() + b'\n')
        old = self.selected()
        old['release']['stages'] = 38
        with self.assertRaises(ValueError):
            current.preparation_program(Path(current.workspace.__file__).read_bytes(), old)


if __name__ == '__main__':
    unittest.main()
