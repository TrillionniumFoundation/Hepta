"""Source, default-profile, and refusal controls for reference QA adapters."""
import ast
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import hia_reference_profile_history as history
from tests import hia_reference_profile_migration as migration
from tests import hia_reference_profile_current_bindings as current_bindings
from tests.hia_distribution_fixture import (reference_build_settings, reference_fixture_environment,
                                            clean_reference_environment)

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'tests/test_hia_cli_native.py',
    'tests/test_hia_json_wire_native.py',
    'tests/test_hia_continuation_native.py',
    'tests/hia_distribution_fixture.py',
    'tests/test_hia_agent_installed_resources.py',
    'tests/test_hia_bounded_memory_native.py',
    'tests/test_hia_candidate_budget_native.py',
    'tests/test_hia_composite_functions_native.py',
    'tests/test_hia_composite_outer_integration.py',
    'tests/test_hia_execution_budget_native.py',
    'tests/test_hia_generation_retention_native.py',
    'tests/test_hia_native_mapping_native.py',
    'tests/test_hia_publication_measurement_native.py',
    'tests/test_hia_scalar_profile_native.py',
    'tests/test_hia_slot_ledger_native_integration.py',
    'tests/test_hia_store_native_delivery.py',
}


class ReferenceProfileContinuityTests(unittest.TestCase):
    def test_complete_original_sources_and_forward_replay_keep_all_assertions_and_budgets(self):
        records = history.records()
        self.assertEqual(set(records), EXPECTED)
        for name, record in records.items():
            with self.subTest(name=name):
                physical = (ROOT / name).read_bytes()
                current = current_bindings.reference_source(name, physical)
                original = history.predecessor(name, current)
                self.assertEqual(history._pin(original), record['original'])
                self.assertEqual(history._pin(current), record['current'])
                def controls(raw):
                    tree = ast.parse(raw)
                    return [ast.dump(node, include_attributes=False) for node in ast.walk(tree)
                            if isinstance(node, ast.Assert)
                            or isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr.startswith('assert')
                            or isinstance(node, ast.keyword) and node.arg in ('timeout', 'wall_seconds')]
                self.assertEqual(controls(original), controls(current))
                for damaged in (current + b'\n', current[:-1], b'!' + current[1:]):
                    self.assertEqual(history.predecessor(name, damaged), damaged)
                    with self.assertRaises(ValueError):
                        history.restore(damaged, record)

    def test_explicit_reference_selection_does_not_change_production_default(self):
        from tools.hia_wheel_backend import _reference_distribution
        self.assertFalse(_reference_distribution(None))
        self.assertFalse(_reference_distribution({}))
        settings = reference_build_settings()
        self.assertEqual(settings, ('--config-settings', 'hia.reference-wheel=true'))
        name, value = settings[1].split('=', 1)
        self.assertTrue(_reference_distribution({name: value}))
        with self.assertRaises(ValueError):
            _reference_distribution({name: 'TRUE'})

    def test_clean_reference_child_preserves_only_complete_packaging_inputs(self):
        clean_environment = clean_reference_environment
        selected = {'HEPTA_HIA_TEST_PACKAGING_PYTHON': '/qa/python',
                    'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/qa/reference.whl',
                    'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': 'a' * 64}
        ambient = dict(selected, HEPTA_HIA_AGENT_STORE_MANIFEST='/forbidden/provider',
                       HEPTA_HIA_SELFHOST_BUILD_DEVELOPMENT_COMPILER='/forbidden/compiler',
                       PYTHONPATH='/forbidden/imports', PYTHONHOME='/forbidden/home', PATH='/normal')
        self.assertEqual(reference_fixture_environment(ambient), selected)
        with patch.dict(os.environ, ambient, clear=True):
            self.assertEqual(clean_environment(), dict(selected, PATH='/normal'))
        for missing in ('HEPTA_HIA_TEST_DISTRIBUTION_WHEEL', 'HEPTA_HIA_TEST_DISTRIBUTION_SHA256'):
            invalid = dict(ambient); del invalid[missing]
            with self.assertRaises(ValueError):
                reference_fixture_environment(invalid)


    def test_native_source_mutation_is_refused_before_history_projection(self):
        name = 'tests/test_hia_slot_ledger_native_integration.py'
        current = (ROOT / name).read_bytes()
        for damaged in (current + b'\n', current[:-1], b'!' + current[1:]):
            with self.subTest(damaged=history._pin(damaged)), self.assertRaises(ValueError):
                migration.reference_source(name, damaged)

    def test_physical_source_and_all_authorities_are_reread(self):
        name = 'tests/test_hia_cli_native.py'
        current = (ROOT / name).read_bytes()
        for changed in (name, migration.FIXTURE, migration.ORIGINAL_FIXTURE, migration.HELPER):
            counts = {}
            def take(path):
                relative = str(path.relative_to(ROOT))
                raw = path.read_bytes()
                counts[relative] = counts.get(relative, 0) + 1
                return raw + b'\n' if relative == changed and counts[relative] > 1 else raw
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                migration.reference_source(name, current, take=take)

    def test_reference_complete_archive_budget_and_native_component_budget_are_distinct(self):
        name = 'tests/test_hia_slot_ledger_native_integration.py'
        native = (ROOT / name).read_bytes()
        reference = migration.reference_source(name, native)
        timeouts = [node.value.value for node in ast.walk(ast.parse(reference))
                    if isinstance(node, ast.keyword) and node.arg == 'timeout'
                    and isinstance(node.value, ast.Constant)]
        self.assertIn(1800, timeouts)
        self.assertIn(b'component_wheel(source)', native)
        self.assertIn(b'"whole_native_delivery_qualified": False', native)
        self.assertNotEqual(native, reference)

    def test_reference_environment_rejects_partial_and_malformed_pins(self):
        for value in ('A' * 64, 'a' * 63, 'g' * 64, ''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                reference_fixture_environment({
                    'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/qa/reference.whl',
                    'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': value})



    def test_native_base_projection_keeps_complete_existing_test_and_all_assertions(self):
        from tests import hia_reference_profile_native_history as native_history
        records = __import__('json').loads((ROOT / native_history.FIXTURE).read_bytes())['files']
        for name in native_history.PATHS:
            with self.subTest(name=name):
                actual = (ROOT / name).read_bytes()
                prior = native_history.predecessor(ROOT, name, actual)
                from tests.hia_native_default_source_history import predecessor as default_predecessor
                previous = default_predecessor(ROOT, name, actual)
                self.assertEqual(history._pin(previous), records[name]['current'])
                self.assertEqual(history._pin(prior), records[name]['original'])
                if name.startswith('tests/test_'):
                    def controls(raw):
                        return [ast.dump(node, include_attributes=False)
                                for node in ast.walk(ast.parse(raw))
                                if isinstance(node, ast.Assert)
                                or isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                and node.func.attr.startswith('assert')
                                or isinstance(node, ast.keyword) and node.arg in ('timeout', 'wall_seconds')]
                    self.assertEqual(controls(actual), controls(prior))
                for damaged in (actual + b'\n', actual[:-1], b'!' + actual[1:]):
                    with self.assertRaises(ValueError):
                        native_history.predecessor(ROOT, name, damaged)

    def test_native_base_projection_rereads_every_physical_dependency(self):
        from tests import hia_reference_profile_native_history as native_history
        name = 'tests/hia_distribution_fixture.py'
        actual = (ROOT / name).read_bytes()
        for changed in (name, native_history.FIXTURE, native_history.HELPER, native_history.SOURCE):
            counts = {}
            def take(path):
                relative = str(path.relative_to(ROOT))
                raw = path.read_bytes()
                counts[relative] = counts.get(relative, 0) + 1
                return raw + b'\n' if relative == changed and counts[relative] > 1 else raw
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                native_history.predecessor(ROOT, name, actual, take=take)


if __name__ == '__main__':
    unittest.main()
