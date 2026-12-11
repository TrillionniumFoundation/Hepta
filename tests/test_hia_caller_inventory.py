"""Real-loader controls for the source-only caller inventory preflight."""
from __future__ import annotations

import types
import unittest

from tools.check_hia_caller_inventory import (
    check_inventory, compare_loaded_group, forbid_test_execution,
)


class CallerInventoryTests(unittest.TestCase):
    def fixture(self):
        def must_not_execute(self):
            raise AssertionError('inventory fixture test bodies must never execute')

        case = type('ExampleTests', (unittest.TestCase,), {
            '__module__': 'caller_inventory_fixture',
            'test_alpha': must_not_execute, 'test_beta': must_not_execute,
        })
        module = types.ModuleType('caller_inventory_fixture')
        module.ExampleTests = case
        loader = unittest.TestLoader()

        def load():
            return [test.id() for group in loader.loadTestsFromModule(module) for test in group]

        frozen = load()
        declaration = dict(qualifier='fixture', label='original-machine',
                           modules=[module.__name__], expected_methods=len(frozen),
                           report_denominator=len(frozen), frozen_ids=list(frozen))
        self.assertTrue(compare_loaded_group(declaration, frozen, loader.errors)['inventory_matches'])
        return case, loader, load, declaration, must_not_execute

    def test_repository_declarations_match_real_loading_without_execution(self):
        report = check_inventory()
        self.assertEqual(report['status'], 'PASS', report.get('exception') or report['groups'])
        self.assertTrue(report['groups'])
        self.assertTrue(report['source_stable'])
        self.assertEqual(report['tests_executed'], 0)
        self.assertFalse(report['native_executed'])
        self.assertFalse(report['native_qualification_established'])
        self.assertEqual(report['execution_guard_attempts'], [])

    def test_added_method_is_rejected_by_real_loader_inventory(self):
        case, loader, load, declaration, method = self.fixture()
        case.test_gamma = method
        self.assertFalse(compare_loaded_group(declaration, load(), loader.errors)['inventory_matches'])

    def test_removed_method_is_rejected_by_real_loader_inventory(self):
        case, loader, load, declaration, _ = self.fixture()
        del case.test_beta
        self.assertFalse(compare_loaded_group(declaration, load(), loader.errors)['inventory_matches'])

    def test_frozen_order_drift_is_rejected_with_same_count(self):
        _, loader, load, declaration, _ = self.fixture()
        declaration['frozen_ids'].reverse()
        self.assertFalse(compare_loaded_group(declaration, load(), loader.errors)['inventory_matches'])

    def test_duplicate_ids_are_rejected_with_matching_count_and_frozen_ids(self):
        _, loader, load, declaration, _ = self.fixture()
        loaded = load()
        loaded[-1] = loaded[0]
        declaration['frozen_ids'] = list(loaded)
        self.assertFalse(compare_loaded_group(declaration, loaded, loader.errors)['inventory_matches'])

    def test_report_denominator_drift_is_rejected(self):
        _, loader, load, declaration, _ = self.fixture()
        declaration['report_denominator'] += 1
        self.assertFalse(compare_loaded_group(declaration, load(), loader.errors)['inventory_matches'])

    def test_execution_guard_stops_runner_before_any_test_body(self):
        case, _, _, _, _ = self.fixture()
        attempts = []
        with forbid_test_execution(attempts):
            with self.assertRaisesRegex(RuntimeError, 'loader-only'):
                unittest.TextTestRunner().run(unittest.TestSuite([case('test_alpha')]))
        self.assertTrue(attempts)


if __name__ == '__main__':
    unittest.main()
