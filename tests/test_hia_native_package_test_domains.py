"""Original control preservation and strict current source-admission checks."""
import ast
from pathlib import Path
import re
import unittest

from tools import qualify_hia_native_package_test_domains as domains
from tools.run_hia_unittest_gate import load_declared_suite


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


class PackageTestDomainControls(unittest.TestCase):
    def test_complete_original_class_and_twelve_methods_remain_unchanged(self):
        captured = domains.check_current_class()
        body = domains.original_class(captured.physical[domains.CONTROL])
        self.assertEqual(domains.pin(body), domains.ORIGINAL_CLASS)
        tree = ast.parse(body)
        self.assertEqual(sum(isinstance(node, ast.FunctionDef) and node.name.startswith('test_')
                             for node in tree.body[0].body), 12)
        captured.verify()

    def test_all_seventy_seven_original_ids_survive_the_one_named_domain_selection(self):
        original, plan = load_declared_suite(domains.ORIGINAL_SELECTORS)
        suite, selected, captured = domains.select_original_controls(Path('/not-executed-fixture-selection'))
        actual = tuple(cases(suite))
        self.assertEqual(original.countTestCases(), 77)
        self.assertEqual(len(actual), 77)
        self.assertEqual(tuple(case.id() for case in actual), plan)
        self.assertEqual([case for case in actual if isinstance(case, domains.HistoricalManifestCase)],
                         [selected])
        self.assertEqual(selected.id(), domains.TARGET)
        self.assertIn('historical package domain', str(selected))
        captured.verify()

    def test_current_gate_preserves_the_real_current_contract_result(self):
        from tools.build_hia_json_preflight import current_sources
        try:
            actual = current_sources()
        except ValueError as error:
            with self.assertRaisesRegex(ValueError, '^' + re.escape(str(error)) + '$'):
                domains.current_contract_gate()
        else:
            observed = domains.current_contract_gate()
            self.assertTrue(observed['current_contract_admitted'])
            self.assertEqual(observed['native_source_count'], len(actual))
            self.assertEqual(observed['input_domain'], 'ACTUAL_CURRENT_PACKAGE_CHECKOUT')
            for name in domains.QUALIFICATION:
                self.assertIs(observed[name], False)


if __name__ == '__main__':
    unittest.main()
