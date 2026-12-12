"""Current custody and all 39 unchanged CLI/source-map domain controls."""
import unittest

from tools import hia_native_package_cli_test_domains as domains
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_source_history as history
from tools import hia_public_native_package_custody as public


class CliSourceDomainControls(unittest.TestCase):
    def test_complete_original_plans_keep_every_method_id_and_order(self):
        selected = domains.select_original_cli_controls()
        identities = tuple(case.id() for case in domains.cases(selected))
        expected = tuple(identity for name in domains.SELECTORS for identity in domains.original_plan(
            name, (domains.ROOT / (name.replace('.', '/') + '.py')).read_bytes()))
        self.assertEqual(identities, expected)
        self.assertEqual(len(identities), len(set(identities)))
        self.assertEqual(len(identities), 39)
        self.assertEqual([group.countTestCases() for group in selected], [15, 6, 18])
        first = next(iter(selected))
        with self.assertRaises(ValueError):
            domains.OriginalCliSourceDomainSuite(
                unittest.TestSuite(tuple(domains.cases(first))[:-1]), domains.SELECTORS[:2])

    def test_complete_package_plan_keeps_all_77_ids_and_both_original_history_classes(self):
        from tools.qualify_hia_native_package_test_domains import ORIGINAL_SELECTORS
        from tools.run_hia_unittest_gate import load_declared_suite
        suite, before = load_declared_suite(ORIGINAL_SELECTORS)
        wrapped = domains.wrap_original_cli_history(suite)
        self.assertEqual(tuple(case.id() for case in domains.cases(suite)), before)
        self.assertEqual(suite.countTestCases(), 77)
        self.assertEqual([item.countTestCases() for item in wrapped], [8, 10])
        self.assertEqual([item.modules for item in wrapped], [
            ('tests.test_hia_native_package_source_history',),
            ('tests.test_hia_native_package_cli_history',)])

    def test_current_guard_binds_all_fourteen_actual_inputs_and_nine_current_owners(self):
        profile = reader.load_profile(domains.ROOT)
        actual = {name: (domains.ROOT / name).read_bytes() for name in profile['current_input_sources']}
        self.assertEqual(len(actual), 14)
        with public.comparison_view(domains.ROOT):
            with reader.original_cli_guard_view(domains.ROOT, install=False) as (_, record, view):
                self.assertEqual(record['physical_current_sources'],
                                 {name: history.pin(raw) for name, raw in actual.items()})
                self.assertEqual(len(profile['owner_files']), 9)
                for name in profile['owner_files']:
                    expected = (reader.original_cli_source(actual[name], profile)
                                if name == reader.SOURCE else actual[name])
                    self.assertEqual((view / name).read_bytes(), expected)
                self.assertEqual((view / reader.PREFLIGHT).read_bytes(), actual[reader.PREFLIGHT])
                self.assertFalse(record['current_product_execution_qualified'])
        self.assertTrue(record['terminal_reread_identical'])
        self.assertEqual(actual, {name: (domains.ROOT / name).read_bytes() for name in actual})

    def test_changed_complete_original_source_or_unknown_domain_is_refused(self):
        for name in domains.SELECTORS:
            raw = (domains.ROOT / (name.replace('.', '/') + '.py')).read_bytes()
            with self.subTest(module=name), self.assertRaises(ValueError):
                domains.original_plan(name, raw + b'\n')
        with self.assertRaises(ValueError):
            domains.SourceFixture('UNDECLARED_SOURCE_DOMAIN')

    def test_support_fixture_keeps_current_capture_and_detects_late_same_byte_rewrite(self):
        selected = domains.SourceFixture(domains.SUPPORT_DOMAIN)
        self.addCleanup(selected.close)
        self.assertEqual(set(selected.inputs), set(selected.profile['current_input_sources']))
        self.assertEqual(len(selected.inputs), 14)
        self.assertEqual(set(selected.changes), {domains.CALLER, domains.assembly.SOURCE, history.CONTROL})
        self.assertEqual(history.pin(selected.prepared[history.CONTROL]),
                         selected.profile['current_input_sources'][history.CONTROL])
        for name, raw in selected.inputs.items():
            self.assertEqual(selected.physical.rows[name][0], raw)
            self.assertEqual((domains.ROOT / name).read_bytes(), raw)
        observed = selected.observation()
        self.assertEqual(observed['current_owner_count'], 9)
        for name in domains.QUALIFICATION:
            self.assertIs(observed[name], False)
        path = selected.root / history.CONTROL
        path.write_bytes(path.read_bytes())
        with self.assertRaises(ValueError):
            selected.verify()


def load_tests(loader, suite, pattern):
    return unittest.TestSuite([suite, domains.select_original_cli_controls()])


if __name__ == '__main__':
    unittest.main()
