"""Current custody and all 39 unchanged CLI/source-map domain controls."""
from pathlib import Path
import tempfile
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
        with domains.current_comparison_view(domains.ROOT):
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
                current = record['retained_input_comparison']
                self.assertTrue(current['unchanged_original_comparison_executed'])
                self.assertEqual(current['actual_current_sources'], record['physical_current_sources'])
                self.assertTrue(current['materialized_owners_use_actual_current_bytes'])
                for name in domains.QUALIFICATION:
                    self.assertIs(current[name], False)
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
        self.assertEqual(set(selected.changes),
                         {domains.CALLER, domains.assembly.SOURCE, history.CONTROL,
                          *domains.CURRENT_CLI_PATHS})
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


    def current_fixture(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-cli-control-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        profile = reader.load_profile(domains.ROOT)
        for name in {*profile['current_input_sources'], reader.SELF, reader.PROFILE}:
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((domains.ROOT / name).read_bytes())
            destination.chmod(0o644)
        return root

    def test_current_relations_reproduce_both_complete_public_git_sources(self):
        self.assertEqual(domains.author_current_cli_relations(), domains.current_cli_relation_bytes())
        capture = reader._Capture(domains.ROOT)
        selected = domains.current_cli_relations(capture.take)
        for name in domains.CURRENT_CLI_PATHS:
            actual = capture.take(name)
            before = domains.current_cli_predecessor(name, actual, selected)
            self.assertEqual(domains.pin(before), selected['relations'][name]['before'])
            self.assertEqual(domains.splices.project(
                before, selected['relations'][name], reverse=False), actual)
        for key in domains.QUALIFICATION:
            self.assertIs(selected['qualification'][key], False)
        capture.verify()

    def test_actual_guard_rejects_each_missing_or_changed_current_input(self):
        profile = reader.load_profile(domains.ROOT)
        for name in profile['current_input_sources']:
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    root = self.current_fixture()
                    path = root / name
                    if missing:
                        path.unlink()
                    else:
                        raw = path.read_bytes()
                        path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                    with self.assertRaises(ValueError):
                        with domains.current_comparison_view(domains.ROOT):
                            with reader.original_cli_guard_view(root, install=False):
                                self.fail('the actual current CLI guard admitted a changed input')

    def test_actual_guard_rejects_duplicate_or_reordered_owner_profiles(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate):
                root = self.current_fixture()
                profile = reader.load_profile(root)
                owners = profile['owner_files']
                profile['owner_files'] = ([owners[0], *owners[:-1]]
                                          if duplicate else list(reversed(owners)))
                (root / reader.PROFILE).write_bytes(domains._canonical(profile))
                with self.assertRaises(ValueError):
                    with domains.current_comparison_view(domains.ROOT):
                        with reader.original_cli_guard_view(root, install=False):
                            self.fail('the actual guard admitted another owner plan')

    def test_current_comparison_rejects_missing_extra_duplicate_and_reordered_inputs(self):
        root = self.current_fixture()
        profile = reader.load_profile(root)
        capture = reader._Capture(root)
        inputs = {name: capture.take(name) for name in profile['current_input_sources']}
        first = next(iter(inputs))
        missing = dict(inputs)
        del missing[first]
        candidates = (
            missing, {**inputs, 'unknown.py': b'foreign'},
            list(inputs.items()) + [(first, inputs[first])],
            dict(reversed(tuple(inputs.items()))),
            {**inputs, first: bytearray(inputs[first])},
        )
        for changed in candidates:
            with self.subTest(kind=type(changed).__name__, count=len(changed)):
                with domains.current_comparison_view(domains.ROOT):
                    with self.assertRaises(ValueError):
                        domains.InputComparison(capture, changed, profile)
        capture.verify()

    def test_current_guard_never_accepts_mixed_or_wholly_retained_inputs(self):
        capture = reader._Capture(domains.ROOT)
        selected = domains.current_cli_relations(capture.take)
        for names in (domains.CURRENT_CLI_PATHS[:1], domains.CURRENT_CLI_PATHS):
            with self.subTest(paths=names):
                root = self.current_fixture()
                for name in names:
                    path = root / name
                    path.write_bytes(domains.current_cli_predecessor(name, path.read_bytes(), selected))
                with self.assertRaises(ValueError):
                    with domains.current_comparison_view(domains.ROOT):
                        with reader.original_cli_guard_view(root, install=False):
                            self.fail('current guard silently selected a historical source domain')
        capture.verify()

    def test_current_capture_rejects_late_same_bytes_rewrite_or_inode_replacement(self):
        for name in ('examples/hia_bootstrap/cli_control.hepta',
                     'tools/hia_cli_unicode_tables.json'):
            for replacement in (False, True):
                with self.subTest(path=name, replacement=replacement):
                    root = self.current_fixture()
                    profile = reader.load_profile(root)
                    current = reader._Capture(root)
                    inputs = {path: current.take(path) for path in profile['current_input_sources']}
                    with self.assertRaises(ValueError):
                        with domains.current_comparison_view(domains.ROOT):
                            comparison = domains.InputComparison(current, inputs, profile)
                            path = root / name
                            raw = path.read_bytes()
                            if replacement:
                                other = path.with_suffix('.replacement')
                                other.write_bytes(raw)
                                other.chmod(0o644)
                                other.replace(path)
                            else:
                                path.write_bytes(raw)
                            comparison.verify()



    def test_complete_current_relation_archive_rejects_truncation_and_trailing_stream(self):
        packed = domains.base64.b85decode(domains._CURRENT_RELATION_ARCHIVE)
        cases = (
            (domains._CURRENT_RELATION_ARCHIVE[:-1], domains._CURRENT_RELATION_ARCHIVE_PIN),
            (domains.base64.b85encode(packed[:-1]), domains.pin(packed[:-1])),
            (domains.base64.b85encode(packed + packed), domains.pin(packed + packed)),
        )
        for encoded, packed_pin in cases:
            with self.subTest(encoded_bytes=len(encoded)), self.assertRaises(ValueError):
                domains._decode_cli_relation(encoded, packed_pin, domains._CURRENT_RELATION_PIN)



def load_tests(loader, suite, pattern):
    return unittest.TestSuite([suite, domains.select_original_cli_controls()])


if __name__ == '__main__':
    unittest.main()
