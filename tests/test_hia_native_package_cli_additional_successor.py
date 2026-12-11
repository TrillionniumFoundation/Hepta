"""Positive current/retained source domains with process and native-load guards."""
from contextlib import ExitStack
import ctypes
import importlib
import json
import mmap
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools import hia_audit_package_successor as engine
from tools import hia_native_package_cli_additional_successor as additional
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_cli_input_successor as original
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class AdditionalCliSourceTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        self.blocked = []
        for module, name in ((subprocess, 'Popen'), (ctypes, 'CDLL'),
                             (ctypes, 'PyDLL'), (ctypes, '_dlopen'), (mmap, 'mmap')):
            self.blocked.append(stack.enter_context(patch.object(
                module, name, side_effect=AssertionError('source test cannot create children or native code'))))
        for name in ('system', 'fork', 'forkpty', 'posix_spawn', 'posix_spawnp',
                     'execl', 'execle', 'execlp', 'execlpe', 'execv', 'execve', 'execvp',
                     'execvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'spawnv',
                     'spawnve', 'spawnvp', 'spawnvpe'):
            if hasattr(os, name):
                self.blocked.append(stack.enter_context(patch.object(
                    os, name, side_effect=AssertionError('source test cannot start a process'))))

    def tearDown(self):
        for blocked in self.blocked:
            blocked.assert_not_called()

    def test_complete_reader_and_fixture_scope_relations_preserve_all_eleven_methods(self):
        selected = json.loads((ROOT / additional.PROFILE).read_bytes())
        self.assertEqual(additional.pin(additional.canonical(selected)), additional.PROFILE_PIN)
        for name in (additional.ORIGINAL, additional.ORIGINAL_TEST):
            raw = (ROOT / name).read_bytes()
            prior = additional.original_source(name, raw, selected, engine)
            self.assertEqual(engine.project(prior, selected['source_relations'][name], reverse=False), raw)
        self.assertEqual(len(selected['original_method_names']), 11)
        self.assertEqual(original.PATHS, ('hepta/cli.py', 'hepta/hia_cli_native.py'))
        self.assertEqual(additional.pin((ROOT / original.PROFILE).read_bytes()),
                         additional.ORIGINAL_PROFILE_PIN)
        self.assertEqual(history.pin((ROOT / reader.PROFILE).read_bytes()), reader.PROFILE_PIN)
        self.assertEqual(additional.pin((ROOT / additional.PUBLIC_TYPED).read_bytes()),
                         additional.PUBLIC_TYPED_PIN)
        self.assertEqual(additional.pin((ROOT / reader.SELF).read_bytes()),
                         {'bytes': 14368, 'sha256': '37a6a651124b2ab928160f010ff8b2e97fa9b55bdca4e0517eb185c7773b1e4b'})

    def test_actual_six_comparisons_keep_all_fourteen_physical_input_bytes(self):
        profile = reader.load_profile(ROOT)
        capture = reader._Capture(ROOT)
        inputs = {name: capture.take(name) for name in profile['current_input_sources']}
        before = dict(inputs)
        selected = original.InputComparison(capture, inputs, profile)
        self.assertEqual(len(inputs), 14)
        self.assertEqual(selected.additional.domain, additional.CURRENT_DOMAIN)
        self.assertEqual(selected.review['comparison_projected_paths'], list(original.PATHS))
        self.assertEqual(selected.additional.review['additional_projected_paths'], list(additional.PATHS))
        self.assertEqual(selected.additional.review['continued_original_projected_paths'],
                         list(additional.CONTINUED_ORIGINAL_PATHS))
        original_profile = json.loads((ROOT / original.PROFILE).read_bytes())
        for name in additional.CONTINUED_ORIGINAL_PATHS:
            self.assertEqual(history.pin(selected.additional.original_input(name, inputs[name])),
                             original_profile['source_relations'][name]['current_source'])
        self.assertEqual(selected.additional.review['physical_input_data_count'], 14)
        all_projected = set(original.PATHS) | set(additional.PATHS)
        self.assertEqual(len(all_projected), 6)
        for name, raw in inputs.items():
            self.assertEqual(raw, (ROOT / name).read_bytes())
            self.assertEqual(capture.files[ROOT / name][0], raw)
            self.assertEqual(history.pin(selected.sources[name]), profile['current_input_sources'][name])
            if name not in all_projected:
                self.assertEqual(selected.sources[name], raw)
        support = selected.additional.review['extra_support_sources']
        self.assertEqual(set(support), set(additional.EXTRA_SUPPORT))
        for name, expected in support.items():
            self.assertEqual(history.pin((ROOT / name).read_bytes()), expected)
        observed = set(capture.files) | set(selected.support.files) | set(selected.additional.support.files)
        self.assertEqual(selected.additional.review['observed_physical_source_count'], len(observed))
        for domain in ('current_capture_sources', 'original_support_sources'):
            self.assertTrue(all(row['mode'] == 0o644
                                for row in selected.additional.review[domain].values()))
        self.assertEqual(selected.additional.review['qualification'], additional.QUALIFICATION)
        selected.verify()
        self.assertEqual(inputs, before)

    def test_original_guard_materializes_nine_current_owners_and_current_preflight(self):
        profile = reader.load_profile(ROOT)
        actual = {name: (ROOT / name).read_bytes() for name in profile['current_input_sources']}
        with reader.original_cli_guard_view(ROOT, install=False) as (_, record, view):
            self.assertEqual(len(profile['owner_files']), 9)
            for name in profile['owner_files']:
                expected = reader.original_cli_source(actual[name], profile) if name == reader.SOURCE else actual[name]
                self.assertEqual((view / name).read_bytes(), expected, name)
            self.assertEqual((view / reader.PREFLIGHT).read_bytes(), actual[reader.PREFLIGHT])
            self.assertEqual(record['physical_current_sources'],
                             {name: history.pin(raw) for name, raw in actual.items()})
            extra = record['retained_input_comparison']['additional_input_comparison']
            self.assertEqual(extra['input_domain'], additional.CURRENT_DOMAIN)
            self.assertEqual(extra['additional_projected_paths'], list(additional.PATHS))
            self.assertFalse(record['current_product_execution_qualified'])
            self.assertFalse(record['whole_native_stack_qualified'])
        self.assertTrue(record['terminal_reread_identical'])
        self.assertEqual({name: (ROOT / name).read_bytes() for name in actual}, actual)

    def test_original_class_setup_enters_its_retained_domain_without_running_controls(self):
        module = importlib.import_module('tests.test_hia_native_package_cli_input_successor')
        controls = module.PackageCliInputSuccessorTests
        original_root = module.ROOT
        entered = False
        try:
            controls.setUpClass()
            entered = True
            self.assertNotEqual(module.ROOT, original_root)
            self.assertEqual(controls.retained_original_input_review['scope'], additional.RETAINED_DOMAIN)
            self.assertEqual(controls.retained_original_input_review['changed_fixture_paths'],
                             list(additional.PATHS + additional.CONTINUED_ORIGINAL_PATHS))
            methods = unittest.defaultTestLoader.getTestCaseNames(controls)
            self.assertEqual(methods, controls.retained_original_input_review['original_method_names'])
            self.assertEqual(len(methods), 11)
            capture = reader._Capture(module.ROOT)
            inputs = {name: capture.take(name) for name in controls.old_profile['current_input_sources']}
            selected = original.InputComparison(capture, inputs, controls.old_profile,
                                                support_root=module.ROOT)
            self.assertEqual(selected.additional.domain, additional.RETAINED_DOMAIN)
            self.assertEqual(selected.additional.review['additional_projected_paths'], [])
            self.assertEqual(selected.additional.review['continued_original_projected_paths'], [])
            for name, raw in inputs.items():
                if name not in original.PATHS:
                    self.assertEqual(selected.sources[name], raw)
            selected.verify()
        finally:
            if entered:
                controls.tearDownClass()
        self.assertEqual(module.ROOT, original_root)
        spec = importlib.util.spec_from_file_location(
            'test_hia_native_package_cli_input_successor', ROOT / additional.ORIGINAL_TEST)
        discovered = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(discovered)
        self.assertEqual(unittest.defaultTestLoader.getTestCaseNames(discovered.PackageCliInputSuccessorTests),
                         methods)


if __name__ == '__main__':
    unittest.main()
