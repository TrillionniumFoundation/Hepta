"""Ordinary current package custody and exact retained comparison controls."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools import hia_native_package_custody as custody
from tools import hia_native_package_development_successor as successor
from tools import hia_native_package_optional_target_successor as optional
from tests import test_hia_native_package_custody as original

ROOT = Path(__file__).resolve().parents[1]


class PackageDevelopmentComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comparison = successor.Comparison()

    def tearDown(self):
        self.comparison.verify()

    def test_complete_classifier_inverse_preserves_every_producer_function(self):
        selected = self.comparison
        current, retained = selected.physical[successor.SOURCE], selected.sources[successor.SOURCE]
        self.assertEqual(successor.compose_classifier(retained), current)
        self.assertEqual(successor.bodies(retained), successor.bodies(current))
        old = set(successor.declarations(retained, 'DEVELOPMENT_PACKAGE_SOURCES'))
        self.assertEqual(len(old), 22)
        self.assertEqual(custody.DEVELOPMENT_PACKAGE_SOURCES, old | set(successor.ADDITIONS))
        self.assertEqual(len(custody.DEVELOPMENT_PACKAGE_SOURCES), 28)
        self.assertEqual(successor.declarations(retained, 'OPTIONAL_TARGET_SOURCES'),
                         successor.declarations(current, 'OPTIONAL_TARGET_SOURCES'))

    def test_all_original_test_classes_and_expected_remain_complete(self):
        selected = self.comparison
        for name in successor.CONTROLS:
            with self.subTest(path=name):
                before, after = selected.sources[name], selected.physical[name]
                self.assertEqual(successor.pin(before), successor.CONTROL_PINS[name])
                def classes(raw):
                    lines = raw.splitlines(keepends=True)
                    return {node.name: b''.join(lines[node.lineno - 1:node.end_lineno])
                            for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)}
                self.assertEqual(classes(before), classes(after))
        name = optional.DEVELOPMENT
        self.assertEqual(successor.declarations(selected.sources[name], 'EXPECTED'),
                         successor.declarations(selected.physical[name], 'EXPECTED'))

    def test_retained_catalogs_match_the_original_complete_pins(self):
        selected = self.comparison
        profile = json.loads((ROOT / optional.PROFILE).read_bytes())
        for name, key, count in ((successor.AUTHORITY, 'paths', 1912),
                                 (successor.COLD_FILES, 'files', 1911)):
            raw = selected.sources[name]
            self.assertEqual(successor.history.pin(raw), profile['unchanged_inputs'][name])
            self.assertEqual(len(json.loads(raw)[key]), count)
        self.assertEqual(len(json.loads(selected.physical[successor.AUTHORITY])['paths']), 1879)
        self.assertEqual(len(json.loads(selected.physical[successor.COLD_FILES])['files']), 1878)

    def test_named_constructor_catalog_addition_preserves_exact_prior_endpoints(self):
        from tools import hia_native_final_source_profile as final
        for name, cold, expected, count in (
                (successor.AUTHORITY, False, final.AUTHORITY_PIN, 1878),
                (successor.COLD_FILES, True, final.COLD_PIN, 1877)):
            with self.subTest(path=name):
                current = self.comparison.physical[name]
                retained = successor.catalog_predecessor(current, cold=cold)
                self.assertEqual((len(retained), sha256(retained).hexdigest()), expected)
                key = 'files' if cold else 'paths'
                self.assertEqual(len(json.loads(retained)[key]), count)
                self.assertEqual(set(json.loads(current)[key]) - set(json.loads(retained)[key]),
                                 set(successor.CATALOG_ADDITION_PINS))
                self.assertFalse(set(json.loads(retained)[key]) - set(json.loads(current)[key]))

    def test_catalog_inverse_rejects_missing_duplicate_unrelated_and_reordered_paths(self):
        addition = next(iter(successor.CATALOG_ADDITION_PINS))
        for name, cold in ((successor.AUTHORITY, False), (successor.COLD_FILES, True)):
            value = json.loads(self.comparison.physical[name])
            key = 'files' if cold else 'paths'
            other = next(item for item in value[key]
                         if item not in successor.CATALOG_ADDITION_PINS and item != successor.CONTRACT)
            variants = {
                'missing': [item for item in value[key] if item != addition],
                'duplicate': sorted([*value[key], addition]),
                'unrelated': sorted('docs/UNDECLARED_NATIVE_SOURCE.json' if item == other else item
                                    for item in value[key]),
                'reordered': list(reversed(value[key])),
            }
            for label, paths in variants.items():
                with self.subTest(path=name, mutation=label), self.assertRaises(ValueError):
                    successor.catalog_predecessor(successor.canonical(dict(value, **{key: paths})), cold=cold)
            with self.subTest(path=name, mutation='encoding'), self.assertRaises(ValueError):
                successor.catalog_predecessor(self.comparison.physical[name] + b' ', cold=cold)

    def test_complete_constructor_addition_and_source_relation_bytes_cannot_be_substituted(self):
        captured = {name: (ROOT / name).read_bytes() for name in successor.CATALOG_INPUTS}
        successor.checked_catalog_additions(captured.__getitem__)
        for name, raw in captured.items():
            with self.subTest(path=name), self.assertRaises(ValueError):
                changed = {**captured, name: raw[:-1] + b' '}
                successor.checked_catalog_additions(changed.__getitem__)

    def test_named_optional_fixture_runs_original_comparison_and_restores_current_inputs(self):
        before = {name: (ROOT / name).read_bytes() for name in successor.COMPARISONS + successor.CONTROLS}
        with successor.retained_optional_view() as (stage, selected):
            self.assertNotEqual(stage, ROOT)
            retained = (stage / successor.SOURCE).read_bytes()
            self.assertEqual(retained, selected.sources[successor.SOURCE])
            predecessor = optional.project(retained, reverse=True, root=stage)
            self.assertEqual(optional.project(predecessor, root=stage), retained)
            self.assertEqual(optional.compose_classifier(predecessor), retained)
            self.assertNotEqual(retained, selected.physical[successor.SOURCE])
        self.assertEqual(before, {name: (ROOT / name).read_bytes() for name in before})

    def test_current_classifier_replays_through_the_unchanged_development_relation(self):
        from tests.test_hia_native_package_development import PROFILE, project
        profile = json.loads((ROOT / PROFILE).read_bytes())
        current = (ROOT / successor.SOURCE).read_bytes()
        predecessor = project(current, profile, True)
        self.assertEqual(sha256(predecessor).hexdigest(),
                         'fb9529fc273974e5bc218f7abd37d17fe3bf28b27988f840d3cf2ace90c6fca5')
        self.assertEqual(project(predecessor, profile, False), current)

    def test_real_current_inventory_and_contract_admission_are_separate(self):
        from tools.build_hia_json_preflight import current_sources
        observed = successor.current_inventory_observation()
        self.assertEqual(observed['development_count'], 28)
        self.assertEqual(observed['additional_development_paths'], list(successor.ADDITIONS))
        self.assertEqual((observed['native_source_count'], observed['cold_source_count']), (1879, 1878))
        self.assertEqual(observed['status'], successor.STATUS)
        self.assertTrue(all(value is False for value in observed['qualification'].values()))
        if observed['contract_status'] == 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT':
            with self.assertRaisesRegex(ValueError, '^release source contract differs from the current source closure$'):
                current_sources()
        else:
            self.assertEqual(observed['contract_status'], 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED')
            native = json.loads((ROOT / successor.AUTHORITY).read_bytes())['paths']
            self.assertEqual(set(current_sources()), set(native))

    def test_comparison_has_no_native_qualification_or_replacement_admission(self):
        self.assertEqual(self.comparison.review['status'], successor.STATUS)
        self.assertTrue(all(value is False for value in self.comparison.review['qualification'].values()))
        self.assertFalse(hasattr(successor, 'current_sources'))
        self.assertNotIn(successor.CONTRACT, self.comparison.sources)


class CurrentDevelopmentPackageCustodyTests(unittest.TestCase):
    setUp = original.NativePackageCustodyTests.setUp
    git = original.NativePackageCustodyTests.git
    commit = original.NativePackageCustodyTests.commit
    capture = original.NativePackageCustodyTests.capture
    _builder_fixture = original.NativePackageCustodyTests._builder_fixture
    _verify_builder_fixture = original.NativePackageCustodyTests._verify_builder_fixture

    def add_development(self, names):
        for name in names:
            self.captured[name] = ('ordinary package-only fixture: ' + name + '\n').encode()
        self.captured['MANIFEST.in'] = ''.join('include ' + name + '\n' for name in names).encode()
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        self.names = tuple(sorted(self.captured))
        self.commit()

    def test_all_twenty_eight_have_disjoint_real_git_custody(self):
        names = tuple(sorted(custody.DEVELOPMENT_PACKAGE_SOURCES))
        self.assertEqual(len(names), 28)
        self.add_development(names)
        value = self.capture()
        self.assertEqual(set(value['development_package_inputs']), set(names))
        self.assertEqual(set(value['native_inputs']), set(self.sources))
        self.assertEqual(value['optional_target_package_inputs'], {})
        domains = ('native_inputs', 'optional_target_package_inputs',
                   'development_package_inputs', 'host_package_and_authoring_inputs')
        self.assertEqual(sum(len(value[name]) for name in domains), len(self.captured))
        self.assertEqual(set().union(*(set(value[name]) for name in domains)), set(self.captured))
        for name in names:
            row = value['development_package_inputs'][name]
            self.assertEqual(self.git('cat-file', 'blob', row['git_blob']), self.captured[name])
        self.assertFalse(value['development_package_is_native_qualified'])
        self.assertFalse(value['whole_native_delivery_qualified'])

    def test_each_new_source_requires_exact_manifest_and_package_membership(self):
        self.add_development(successor.ADDITIONS)
        for name in successor.ADDITIONS:
            line = ('include ' + name + '\n').encode()
            with self.subTest(path=name, condition='declaration'), self.assertRaisesRegex(
                    ValueError, 'exact declared package member'):
                self.capture(captured={**self.captured, 'MANIFEST.in': self.captured['MANIFEST.in'].replace(line, b'')})
            with self.subTest(path=name, condition='membership'), self.assertRaisesRegex(
                    ValueError, 'exact declared package member'):
                self.capture(names=tuple(item for item in self.names if item != name))

    def test_each_new_source_remains_outside_native_builder_authority(self):
        self.add_development(successor.ADDITIONS)
        value = self._builder_fixture()
        ordinary = {name: raw for name, raw in self.captured.items() if name not in successor.ADDITIONS}
        accepted = self._verify_builder_fixture(value, captured=ordinary)
        self.assertFalse(accepted['host_package_is_native_qualified'])
        for name in successor.ADDITIONS:
            with self.subTest(path=name), self.assertRaisesRegex(
                    ValueError, 'package-only development source is outside this native builder authority'):
                self._verify_builder_fixture(value, captured={name: self.captured[name]})


if __name__ == '__main__':
    unittest.main()
