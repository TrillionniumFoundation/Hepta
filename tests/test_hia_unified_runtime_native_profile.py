"""Finite source controls for the explicit 1889 native profile.

No compiler or machine-code consumer runs in this module. Actual cold, service,
journal, ordinary release and installed delivery receipts remain separate.
"""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_unified_runtime_native_profile as current
from tools import hia_unified_runtime_source_successor as source
from tools import hia_enum_workspace_native_profile as enum_profile
from tools import hia_enum_workspace_source_successor as enum_source
from tools import hia_scalar_workspace_native_prepare as scalar

ROOT = Path(__file__).resolve().parents[1]


class UnifiedRuntimeNativeProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preparation = current.preparation()

    def capture(self):
        return scalar.custody._Capture(ROOT)

    def test_complete_domain_and_both_registration_compositions(self):
        capture = self.capture()
        selected = source.relation(capture.take)
        for name in source.RELATIONS:
            actual = capture.take(name)
            before = source.predecessor(actual, name, selected)
            self.assertEqual(source.pin(before), source.BASE_ENDPOINTS[name])
            self.assertEqual(source.splice.project(
                before, selected['source_relations'][name], reverse=False), actual)
        view = source.PreviousInputs(capture, selected)
        retained = enum_source.relation(view.take)
        for name in source.REGISTRATIONS:
            combined = source.predecessor(capture.take(name), name, selected)
            acc84 = source.constructor_registration_predecessor(combined, name, selected)
            self.assertEqual(acc84, view.take(name))
            self.assertEqual(enum_source.pin(enum_source.predecessor(acc84, name, retained)),
                             enum_source.BASE_ENDPOINTS[name])
        authority = json.loads(capture.take(source.AUTHORITY))['paths']
        cold = json.loads(capture.take(source.COLD))['files']
        old = json.loads(source.catalog_predecessor(
            capture.take(source.AUTHORITY), cold=False, selected=selected))['paths']
        self.assertEqual((len(authority), len(cold)), (1889, 1888))
        self.assertEqual(set(authority) - set(old), {source.NATIVE_ADDITION})
        self.assertEqual(set(authority), set(cold) | {source.CONTRACT})
        self.assertTrue(set(source.NATIVE_CHANGES) <= set(old))
        self.assertTrue(all(not name.endswith(('.py', '.rs', '.elf', '.flat'))
                            for name in authority))
        self.assertTrue(all(value is False for value in selected['qualification'].values()))
        self.assertEqual(len(source.SUPPORT_SOURCES), 23)
        self.assertEqual(len(source.CONTRIBUTIONS), 21)
        capture.verify()

    def test_changed_or_missing_actual_contributions_refuse(self):
        # Only harmless source-data changes at the read boundary are used.
        targets = (*source.NATIVE_CHANGES, source.NATIVE_ADDITION,
                   'tools/hia_installed_release_ledger_helper.py',
                   'hepta/hia_installed_release_journal.py',
                   'tools/hia_worker_release_subject.py',
                   *source.HOST_CHANGES, *source.REGISTRATIONS,
                   source.ENTRY, source.PROFILE)
        for target in targets:
            for missing in (False, True):
                def read(name):
                    if name == target and missing:
                        raise FileNotFoundError(name)
                    raw = (ROOT / name).read_bytes()
                    return raw + b' ' if name == target else raw
                with self.subTest(path=target, missing=missing):
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        source.relation(read)

    def test_same_count_substitution_and_old_catalog_refuse(self):
        capture = self.capture()
        selected = source.relation(capture.take)
        actual = capture.take(source.AUTHORITY)
        original = source.catalog_predecessor(actual, cold=False, selected=selected)
        value = json.loads(actual)
        value['paths'][value['paths'].index(source.NATIVE_ADDITION)] = 'tools/undeclared-same-count.S'
        python_role = json.loads(actual)
        python_role['paths'][python_role['paths'].index(source.NATIVE_ADDITION)] = 'tools/undeclared.py'
        for raw in (original, actual + b' ', source.canonical(value),
                    source.canonical(python_role)):
            with self.subTest(pin=source.pin(raw)), self.assertRaises(ValueError):
                self.preparation.compose_authority(raw)
        self.assertEqual(self.preparation.compose_authority(actual), actual)
        capture.verify()

    def test_all_runtime_source_declarations_are_bound(self):
        for name in ('SUPPORT_SOURCES', 'PARENTS', 'BASE_ENDPOINTS',
                     'CONSTRUCTOR_REGISTRATION_NAMES',
                     'CONSTRUCTOR_REGISTRATION_ENDPOINTS', 'CONTRIBUTIONS',
                     'QUALIFICATION', 'PROFILE_PIN'):
            value = deepcopy(getattr(source, name))
            if isinstance(value, dict):
                value['undeclared'] = False
            else:
                value = (*value, 'tools/undeclared.py')
            with self.subTest(name=name), patch.object(source, name, value):
                with self.assertRaises(ValueError):
                    source.relation(lambda path: (ROOT / path).read_bytes())

    def test_old_1888_entry_stays_closed(self):
        self.assertEqual(enum_profile.PROFILE, 'native-enum-workspace-1888-stage37-v1')
        with self.assertRaises(ValueError):
            enum_profile.preparation()
        with self.assertRaises(ValueError):
            enum_source.current_observation()
        self.assertEqual(current.PROFILE, 'native-unified-runtime-1889-stage37-v1')

    def test_original_preparation_assertions_and_native_owners_are_preserved(self):
        raw = Path(scalar.retained.__file__).read_bytes()
        original = next(node for node in ast.parse(raw).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'main')
        selected = self.preparation.selected_main().body[0]
        dump = lambda node: ast.dump(node, include_attributes=False)
        self.assertEqual([dump(node) for node in ast.walk(original) if isinstance(node, ast.Assert)],
                         [dump(node) for node in ast.walk(selected) if isinstance(node, ast.Assert)])
        for name in ('invoke', 'module', 'save', 'write_json'):
            old = next(node for node in ast.walk(original)
                       if isinstance(node, ast.FunctionDef) and node.name == name)
            new = next(node for node in ast.walk(selected)
                       if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(dump(old), dump(new), name)
        for changed in (Path(scalar.__file__).read_bytes() + b' ',
                        Path(scalar.__file__).read_bytes()[:-1]):
            with self.assertRaises(ValueError):
                current.preparation_program(changed)

    def test_actual_selection_keeps_current_and_comparison_domains_separate(self):
        selected = self.preparation.capture_selection(ROOT)
        record = selected.record()
        self.assertEqual(record['profile'], current.PROFILE)
        self.assertEqual(record['schema'], current.SCHEMA)
        self.assertEqual((record['source_count'], record['cold_source_count']), (1889, 1888))
        self.assertEqual((record['release']['stages'], record['release']['publications']), (37, 153))
        self.assertEqual(record['release']['retained_enum_domain'],
                         {'native_sources': 1888, 'cold_sources': 1887,
                          'stages': 37, 'publications': 153})
        self.assertEqual(record['release']['retained_encoder_domain'],
                         {'native_sources': 1885, 'cold_sources': 1884,
                          'stages': 37, 'publications': 153})
        self.assertEqual((record['ndu_sources'], record['ndu_inputs'], record['ndu_outputs']),
                         (89, 99, 8))
        self.assertEqual(record['unified_runtime_source_relation'],
                         {'path': source.PROFILE, **source.PROFILE_PIN})
        for name in (*source.SUPPORT_SOURCES, *source.RELATIONS, *source.PARENTS):
            self.assertEqual(record['selection_sources'][name]['sha256'],
                             sha256((ROOT / name).read_bytes()).hexdigest(), name)
        for name in ('historical_qualification_transferred', 'native_execution_claimed',
                     'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(record[name], False)
        selected.verify()

    def test_cold_catalog_is_checked_without_rewriting_physical_input(self):
        path = ROOT / source.COLD
        before = scalar.custody.history._read(path)
        self.preparation.write_cold_catalog(path, json.loads(before[0]))
        self.assertEqual(scalar.custody.history._read(path), before)

    def test_current_contract_observation_does_not_confer_cold_qualification(self):
        row = source.current_observation()
        self.assertEqual((row['source_count'], row['cold_source_count']), (1889, 1888))
        self.assertIn(row['contract_status'],
                      ('HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT',
                       'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'))
        self.assertTrue(all(value is False for value in row['qualification'].values()))
        if row['contract_status'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED':
            from tools.build_hia_json_preflight import current_sources
            actual = current_sources()
            self.assertEqual(set(actual), set(json.loads(
                (ROOT / source.AUTHORITY).read_bytes())['paths']))
            for name, expected in actual.items():
                self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_export_binding_keep_original_native_calls_and_consumers(self):
        from tools import export_hia_scalar_workspace_bootstrap as old_export
        from tools import bind_hia_scalar_workspace_delivery as old_binding
        export = current.export()
        self.assertEqual(export.ORIGINALS, old_export.ORIGINALS)
        source.retained.loaded_functions(export, Path(old_export.__file__).read_bytes())
        actual = export.expected_calls(ROOT, '/actual-native-producer')
        original = old_export.expected_calls(ROOT, '/actual-native-producer')
        self.assertEqual(len(actual), len(original))
        for (label, module, args), (old_label, old_module, old_args) in zip(actual, original):
            self.assertEqual((label, args), (old_label, old_args))
            self.assertEqual(module, current.MODULE if old_module == scalar.MODULE else old_module)
        binding = current.binding()
        self.assertEqual(binding.PROFILE, current.PROFILE)
        self.assertEqual(binding.PINS, old_binding.PINS)
        self.assertEqual(binding.REPORTS, old_binding.REPORTS)
        a, b = binding.modules(), old_binding.modules()
        self.assertIs(a.publication.Observation.bind_delivery, b.publication.Observation.bind_delivery)
        self.assertIs(a.portable.project, b.portable.project)


if __name__ == '__main__':
    unittest.main()
