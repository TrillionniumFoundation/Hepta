"""Current v7 source-domain controls; native receipts are separate evidence."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools import hia_enum_workspace_native_profile as current
from tools import hia_enum_workspace_source_successor as source
from tools import hia_native_encoder_profile as previous_encoder
from tools import hia_scalar_workspace_native_prepare as previous

ROOT = Path(__file__).resolve().parents[1]


class EnumWorkspaceNativeProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preparation = current.preparation()

    def test_complete_native_domain_and_all_registration_inverses(self):
        capture = previous.custody._Capture(ROOT)
        selected = source.relation(capture.take)
        for name in source.RELATIONS:
            actual = capture.take(name)
            before = source.predecessor(actual, name, selected)
            self.assertEqual(source.pin(before), source.BASE_ENDPOINTS[name])
            self.assertEqual(source.splice.project(before, selected['source_relations'][name],
                                                   reverse=False), actual)
        authority = json.loads(capture.take(source.AUTHORITY))['paths']
        cold = json.loads(capture.take(source.COLD))['files']
        self.assertEqual((len(authority), len(cold)), (1888, 1887))
        self.assertEqual(set(authority), set(cold) | {source.CONTRACT})
        self.assertTrue(set(source.NATIVE_SOURCES) <= set(cold))
        self.assertTrue(all(not name.endswith(('.py', '.rs', '.elf', '.flat')) for name in authority))
        self.assertTrue(all(value is False for value in selected['qualification'].values()))
        for name, expected in source.PARENTS.items():
            self.assertEqual(source.pin(capture.take(name)), source.pair(expected))
        capture.verify()

    def test_changed_or_missing_actual_support_fails_closed(self):
        # These are harmless data changes at the explicit read boundary, never
        # executable payloads or weakened source-custody assertions.
        for target in (*source.SUPPORT_SOURCES, *source.RELATIONS, *source.PARENTS):
            for missing in (False, True):
                def read(name):
                    if name == target and missing:
                        raise FileNotFoundError(name)
                    raw = (ROOT / name).read_bytes()
                    return raw + b' ' if name == target else raw
                with self.subTest(path=target, missing=missing), self.assertRaises((ValueError, FileNotFoundError)):
                    source.relation(read)

    def test_original_1885_reader_does_not_admit_new_source_domain(self):
        with self.assertRaises(ValueError):
            previous_encoder.preparation()
        with self.assertRaises(ValueError):
            previous.compose_authority((ROOT / source.AUTHORITY).read_bytes())
        self.assertEqual(previous_encoder.PROFILE, 'native-hia-encoders-1885-stage37-v1')
        self.assertEqual(previous.PROFILE, 'native-scalar-workspace-1884-stage37-v1')

    def test_selected_preparation_retains_every_original_assertion_and_owner(self):
        raw = Path(previous.retained.__file__).read_bytes()
        original = next(node for node in ast.parse(raw).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'main')
        selected = self.preparation.selected_main().body[0]
        dump = lambda value: ast.dump(value, include_attributes=False)
        self.assertEqual([dump(node) for node in ast.walk(original) if isinstance(node, ast.Assert)],
                         [dump(node) for node in ast.walk(selected) if isinstance(node, ast.Assert)])
        for name in ('invoke', 'module', 'save', 'write_json'):
            a = next(node for node in ast.walk(original) if isinstance(node, ast.FunctionDef) and node.name == name)
            b = next(node for node in ast.walk(selected) if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(dump(a), dump(b), name)
        for changed in (Path(previous.__file__).read_bytes() + b' ', Path(previous.__file__).read_bytes()[:-1]):
            with self.assertRaises(ValueError):
                current.preparation_program(changed)

    def test_real_current_selection_preserves_old_construction_and_ndu_domains(self):
        selected = self.preparation.capture_selection(ROOT)
        record = selected.record()
        self.assertEqual(record['profile'], current.PROFILE)
        self.assertEqual(record['schema'], current.SCHEMA)
        self.assertEqual((record['source_count'], record['cold_source_count']), (1888, 1887))
        self.assertEqual((record['release']['stages'], record['release']['publications']), (37, 153))
        self.assertEqual(record['release']['retained_encoder_domain'],
                         {'native_sources': 1885, 'cold_sources': 1884, 'stages': 37, 'publications': 153})
        self.assertEqual((record['ndu_sources'], record['ndu_inputs'], record['ndu_outputs']), (89, 99, 8))
        self.assertEqual(record['construction_plans'],
                         {name: source.pair(row) for name, row in previous.CONSTRUCTION_PLANS.items()})
        self.assertEqual(record['enum_workspace_source_relation'],
                         {'path': source.PROFILE, **source.PROFILE_PIN})
        for name in (*source.SUPPORT_SOURCES, *source.RELATIONS, *source.PARENTS):
            self.assertEqual(record['selection_sources'][name]['sha256'],
                             sha256((ROOT / name).read_bytes()).hexdigest(), name)
        for name in ('historical_qualification_transferred', 'native_execution_claimed',
                     'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(record[name], False)
        selected.verify()

    def test_same_count_catalog_changes_and_old_domain_refuse_without_rewrite(self):
        capture = previous.custody._Capture(ROOT)
        relation = source.relation(capture.take)
        authority = capture.take(source.AUTHORITY)
        self.assertEqual(self.preparation.compose_authority(authority), authority)
        old = source.catalog_predecessor(authority, cold=False, selected=relation)
        modified = json.loads(authority)
        modified['paths'][-1] = 'tools/undeclared-same-count.S'
        for raw in (old, authority + b' ', source.canonical(modified)):
            with self.subTest(pin=source.pin(raw)), self.assertRaises(ValueError):
                self.preparation.compose_authority(raw)
        path = ROOT / source.COLD
        before = previous.custody.history._read(path)
        self.preparation.write_cold_catalog(path, json.loads(before[0]))
        self.assertEqual(previous.custody.history._read(path), before)
        capture.verify()

    def test_contract_observation_never_transfers_cold_qualification(self):
        row = source.current_observation()
        self.assertEqual((row['source_count'], row['cold_source_count']), (1888, 1887))
        self.assertIn(row['contract_status'],
                      ('HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'))
        self.assertTrue(all(value is False for value in row['qualification'].values()))
        if row['contract_status'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED':
            from tools.build_hia_json_preflight import current_sources
            actual = current_sources()
            self.assertEqual(set(actual), set(json.loads((ROOT / source.AUTHORITY).read_bytes())['paths']))
            for name, expected in actual.items():
                self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_export_and_binding_preserve_original_methods_and_named_selection(self):
        from tools import export_hia_scalar_workspace_bootstrap as old_export
        from tools import bind_hia_scalar_workspace_delivery as old_bind
        selected = current.export()
        self.assertEqual(selected.ORIGINALS, old_export.ORIGINALS)
        source.retained.loaded_functions(selected, Path(old_export.__file__).read_bytes())
        new_calls = selected.expected_calls(ROOT, '/actual-native-producer')
        old_calls = old_export.expected_calls(ROOT, '/actual-native-producer')
        self.assertEqual(len(new_calls), len(old_calls))
        for (label, module, arguments), (old_label, old_module, old_arguments) in zip(new_calls, old_calls):
            self.assertEqual((label, arguments), (old_label, old_arguments))
            self.assertEqual(module, current.MODULE if old_module == previous.MODULE else old_module)
        binding = current.binding()
        self.assertEqual(binding.PINS, old_bind.PINS)
        self.assertEqual(binding.REPORTS, old_bind.REPORTS)
        self.assertEqual(binding.PROFILE, current.PROFILE)
        actual, original = binding.modules(), old_bind.modules()
        self.assertIs(actual.publication.Observation.bind_delivery,
                      original.publication.Observation.bind_delivery)
        self.assertIs(actual.portable.project, original.portable.project)


if __name__ == '__main__':
    unittest.main()
