"""Positive dependency source/capture checks; no original child controls run."""
import ast
from contextlib import ExitStack, contextmanager
import ctypes
import json
import mmap
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


@contextmanager
def no_execution():
    with ExitStack() as stack:
        targets = [(subprocess, 'Popen'), (ctypes, 'CDLL'), (ctypes, 'PyDLL'),
                   (ctypes, '_dlopen'), (mmap, 'mmap')]
        targets.extend((os, name) for name in (
            'system', 'fork', 'forkpty', 'posix_spawn', 'posix_spawnp',
            'execl', 'execle', 'execlp', 'execlpe', 'execv', 'execve', 'execvp',
            'execvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'spawnv',
            'spawnve', 'spawnvp', 'spawnvpe') if hasattr(os, name))
        blocked = [stack.enter_context(patch.object(module, name,
            side_effect=AssertionError('source-only dependency check cannot create a child or native code')))
            for module, name in targets]
        yield
        for mocked in blocked:
            mocked.assert_not_called()


with no_execution():
    from tools import hia_native_default_observer_dependency_successor as successor
    from tools import qualify_hia_native_default_retained_controls as retained


ROOT = Path(__file__).resolve().parents[1]


class ObserverDependencySourceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(no_execution())

    def test_fourteen_complete_relations_preserve_executing_capture_and_read(self):
        support = successor.custody.Capture(ROOT)
        selected = successor._load(support)
        actual = (ROOT / successor.CAPTURE_SOURCE).read_bytes()
        old = successor.capture_predecessor(actual, selected, support)
        self.assertEqual(successor.pin(actual), successor.CAPTURE_CURRENT)
        self.assertEqual(successor.pin(old), successor.CAPTURE_RETAINED)
        self.assertEqual(len(selected['relation_chain']), 14)
        self.assertEqual(set(support.rows), set(successor.SUPPORT))
        nodes = lambda raw: {node.name: ast.dump(node, include_attributes=False)
            for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        before, after = nodes(old), nodes(actual)
        self.assertEqual(set(before), set(after))
        for name in before:
            if name != 'profile':
                self.assertEqual(before[name], after[name], name)
        self.assertEqual(successor.custody._EXECUTED_SOURCE, actual)
        support.verify()

    def test_original_observer_keeps_its_23_actual_sources_and_extra_domain_separate(self):
        capture = retained.custody.Capture(ROOT)
        profile, historical = retained.inputs(capture)
        first = getattr(capture, successor._STATE)
        observed = successor.review(capture)
        expected = {retained.SELF, retained.PROFILE, *retained.NAMES, *retained.DEPENDENCIES}
        self.assertEqual(set(capture.rows), expected)
        self.assertEqual(len(expected), 23)
        self.assertEqual(len(historical), 16)
        self.assertEqual(len(profile['selected_test_ids']), 6)
        self.assertEqual(len(profile['current_unchanged_test_ids']), 11)
        self.assertEqual(observed['actual_capture_source_count'], 23)
        self.assertEqual(observed['additional_support_source_count'], 18)
        self.assertEqual(observed['observed_physical_source_union_count'], 40)
        self.assertEqual(set(observed['actual_capture_sources']), expected)
        self.assertEqual(set(observed['additional_support_sources']), set(successor.SUPPORT))
        self.assertEqual(capture.rows[successor.CAPTURE_SOURCE][0], successor.custody._EXECUTED_SOURCE)
        self.assertIs(type(capture), successor.custody.Capture)
        self.assertIs(capture.verify.__func__, successor.custody.Capture.verify)
        for name in retained.DEPENDENCIES:
            actual = capture.rows[name][0]
            value = first.source(name, actual)
            self.assertEqual(successor.pin(value), profile['observer_dependencies'][name])
            if name != successor.CAPTURE_SOURCE:
                self.assertIs(value, actual)
        repeated, repeated_sources = retained.inputs(capture)
        self.assertIs(getattr(capture, successor._STATE), first)
        self.assertEqual((repeated, repeated_sources), (profile, historical))
        self.assertEqual(successor.review(capture), observed)
        self.assertEqual(observed['qualification'], successor.QUALIFICATION)
        capture.verify()

    def test_complete_ordinary_fixture_and_neutral_capture_use_the_current_class(self):
        names = {retained.SELF, retained.PROFILE, *retained.NAMES, *retained.DEPENDENCIES}
        contents = {name: (ROOT / name).read_bytes() for name in names}
        with TemporaryDirectory(prefix='hia-observer-source-fixture-') as directory:
            folder = Path(directory).resolve()
            for name, raw in contents.items():
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(0o644)
            capture = retained.custody.Capture(folder)
            profile, historical = retained.inputs(capture)
            observed = successor.review(capture)
            self.assertEqual(len(historical), 16)
            self.assertEqual(set(capture.rows), names)
            self.assertEqual(observed['observed_physical_source_union_count'], 41)
            self.assertEqual(observed['actual_capture_root'], str(folder))
            self.assertEqual(observed['additional_support_root'], str(ROOT))
            for name, raw in contents.items():
                self.assertEqual(capture.rows[name][0], raw)
                self.assertEqual((folder / name).read_bytes(), raw)
            successor.verify(capture)
            capture.verify()
        with TemporaryDirectory(prefix='hia-neutral-capture-') as directory:
            folder = Path(directory).resolve()
            path = folder / 'ordinary.txt'
            path.write_bytes(b'ordinary immutable source custody\n')
            path.chmod(0o644)
            capture = successor.custody.Capture(folder)
            self.assertEqual(capture.read('ordinary.txt'), path.read_bytes())
            self.assertEqual(capture.rows['ordinary.txt'], successor.custody._read(path))
            self.assertIs(capture.verify.__func__, successor.custody.Capture.verify)
            capture.verify()

    def test_complete_observer_inverse_preserves_original_controls_child_and_budget(self):
        support = successor.custody.Capture(ROOT)
        selected = successor._load(support)
        actual = (ROOT / successor.OBSERVER).read_bytes()
        old = successor.observer_predecessor(actual, selected)
        self.assertEqual(successor.pin(old), successor.ORIGINAL_OBSERVER_PIN)
        before, after = ast.parse(old), ast.parse(actual)
        functions = lambda tree: {node.name: ast.dump(node, include_attributes=False)
            for node in tree.body if isinstance(node, ast.FunctionDef)}
        old_functions, new_functions = functions(before), functions(after)
        self.assertEqual(set(old_functions), set(new_functions))
        for name in old_functions:
            if name not in ('load_profile', 'inputs', 'qualify'):
                self.assertEqual(old_functions[name], new_functions[name], name)
        values = lambda tree: {node.targets[0].id: ast.dump(node.value, include_attributes=False)
            for node in tree.body if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)}
        self.assertEqual(values(before), values(after))
        calls = lambda tree: [ast.dump(node, include_attributes=False) for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == 'subprocess']
        self.assertEqual(calls(before), calls(after))
        self.assertEqual(len(calls(after)), 1)
        call = next(node for node in ast.walk(after) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and node.func.value.id == 'subprocess')
        self.assertEqual(next(node.value.value for node in call.keywords if node.arg == 'timeout'), 60)
        raw_test = (ROOT / successor.ORIGINAL_TEST).read_bytes()
        self.assertEqual(successor.pin(raw_test), successor.ORIGINAL_TEST_PIN)
        methods = [node.name for group in ast.parse(raw_test).body if isinstance(group, ast.ClassDef)
            for node in group.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')]
        self.assertEqual(len(methods), 13)
        self.assertIn('test_actual_original_six_methods_execute_without_rewriting_the_source_tree', methods)
        support.verify()


if __name__ == '__main__':
    unittest.main()
