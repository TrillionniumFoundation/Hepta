"""Current source selection with every original bootstrap readback gate."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import CodeType, FunctionType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools import export_hia_scalar_workspace_bootstrap as export

ROOT = Path(__file__).resolve().parents[1]


class ScalarWorkspaceExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selection = export.preparation.capture_selection(ROOT)
        cls.expected = cls.selection.record()
        cls.record = json.loads(export.retained.json_bytes(cls.expected))
        cls.originals = {name: (ROOT / name).read_bytes()
                         for name in cls.record['selection_sources']}

    def fixture_calls(self):
        # Execute the original selected main's unchanged module launcher body;
        # the fixture records argv without spawning authors or granting a PASS.
        tree = export.preparation.selected_main()
        node = next(node for node in ast.walk(tree)
                    if isinstance(node, ast.FunctionDef) and node.name == 'module')
        calls = []
        def invoke(label, argv):
            calls.append({'label': label, 'argv': argv, 'returncode': 0})
        namespace = {'sys': SimpleNamespace(executable='/fixture/python'),
                     'source': ROOT, 'invoke': invoke}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                     '<original-preparation-module-control>', 'exec'), namespace)
        module = namespace['module']
        authority = str(ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
        owner = 'tools.hia_scalar_workspace_native_prepare'
        phase = 'tools.generate_hia_common_source_phase_plans'
        module('release-source-dependencies', 'tools.hia_native_release_dependencies', ['--check-source-files'])
        module('release-stage-recipes', 'tools.generate_hia_release_stage_recipes', [])
        module('worker-native-authority', owner, ['--worker', '--native-source-authority', authority])
        module('source-qualification-phases', phase, ['--source', str(ROOT)])
        invoke('native-contract-producer', ['/fixture/hia-source-contract'])
        module('worker-native-authority-check', owner,
               ['--worker', '--native-source-authority', authority, '--check'])
        for name in ('source_release_cold_admit', 'cold_report_admit'):
            module(name + '-check', 'tools.generate_hia_' + name,
                   ['--contract-root', str(ROOT), '--native-source-authority', authority, '--check'])
        module('release-stage-recipes-check', 'tools.generate_hia_release_stage_recipes', ['--check'])
        module('source-qualification-phases-check', phase, ['--source', str(ROOT), '--check'])
        module('release-contract-check', 'tools.generate_hia_selfhost_contract', ['--check'])
        return {'native_producer': {'path': '/fixture/hia-source-contract'}, 'calls': calls}

    def test_complete_original_reader_bodies_and_all_other_gates_are_retained(self):
        raw = Path(export.retained.__file__).read_bytes()
        tree = export.select_program(raw)
        self.assertEqual([node.name for node in tree.body], ['check_preparation', 'main'])
        function = export.export_function()
        for name in ('check_preseed', 'check_owner_derivation', 'check_construction',
                     'reviewed_preparation_metadata', 'owned_receipt', 'Capture', 'Source', 'create'):
            self.assertIs(function.__globals__[name], getattr(export.retained, name))
        self.assertIs(function.__globals__['_check_u64_preparation_selection'],
                      export.check_preparation_selection)
        self.assertIs(function.__globals__['_reviewed_u64_metadata'], export.reviewed_metadata)
        choices = [node for node in ast.walk(tree) if isinstance(node, ast.keyword)
                   and node.arg == 'choices']
        self.assertEqual(len(choices), 1)
        self.assertEqual(ast.literal_eval(choices[0].value), (export.PROFILE,))
        self.assertNotEqual(export.selector.selection.PROFILE, export.PROFILE)
        for changed in (raw + b'\n', raw[:-1], raw.replace(b'== 180', b'== 181'),
                        raw.replace(b'== 3', b'== 4')):
            with self.subTest(change=len(changed)), self.assertRaises(ValueError):
                export.select_program(changed)

    def test_current_common_metadata_requires_complete_existing_inverse(self):
        raw = (ROOT / export.preparation.common.METADATA).read_bytes()
        with self.assertRaisesRegex(ValueError, 'complete reviewed native preparation metadata'):
            export.retained.reviewed_preparation_metadata(raw)
        previous = export.preparation.common.metadata_predecessor(raw)
        self.assertEqual(export.retained.pin(previous), export.retained.CURRENT_NATIVE_METADATA_PIN)
        self.assertEqual(export.reviewed_metadata(raw), 479890)
        for changed in (previous, raw + b'\n', raw[:-1]):
            with self.subTest(change=len(changed)), self.assertRaises(ValueError):
                export.reviewed_metadata(changed)

    def test_same_count_metadata_and_budgets_cannot_be_relabelled(self):
        raw = (ROOT / export.preparation.common.METADATA).read_bytes()
        for field, value in (('qualification_wall_limit_seconds', 181),
                             ('cleanup_wall_limit_seconds', 4)):
            document = json.loads(raw)
            document['native_cold_qualification'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                export.reviewed_metadata(export.retained.json_bytes(document))
        document = json.loads(raw)
        phases = document['native_cold_qualification']['phase_plan_catalog']
        phases[0], phases[1] = phases[1], phases[0]
        with self.assertRaises(ValueError):
            export.reviewed_metadata(export.retained.json_bytes(document))

    def test_original_operator_metadata_control_runs_on_exact_complete_predecessor(self):
        from tests import test_hia_borrowed_u64_export as original
        path = Path(original.__file__).resolve(strict=True)
        raw = path.read_bytes()
        self.assertEqual(export.preparation.pin(raw),
                         (9005, '914d89cde77767d8e8125142ad835003b3c1da1af66da9014544fddaaea7f466'))
        name = 'test_current_metadata_enters_all_original_checks_only_via_complete_inverse'
        case = original.BorrowedU64ExportTests(name)
        method = getattr(type(case), name)
        code = compile(raw, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        class_code = next(item for item in code.co_consts if type(item) is CodeType
                          and item.co_name == 'BorrowedU64ExportTests')
        expected = next(item for item in class_code.co_consts if type(item) is CodeType
                        and item.co_name == name)
        self.assertEqual(export.preparation.loaded._code_shape(method.__code__),
                         export.preparation.loaded._code_shape(expected))
        current = (ROOT / export.preparation.common.METADATA).read_bytes()
        predecessor = export.preparation.common.metadata_operator(current)
        self.assertEqual(export.preparation.pin(predecessor),
                         export.preparation.common.operator.OPERATOR_METADATA)
        # Only the read-only fixture root changes in a private globals copy.
        # Every original assertion, refusal and original reader stays intact.
        with tempfile.TemporaryDirectory(prefix='hia-common-complete-export-control-') as directory:
            root = Path(directory)
            metadata = root / export.preparation.common.METADATA
            metadata.parent.mkdir(parents=True)
            metadata.write_bytes(predecessor)
            metadata.chmod(0o644)
            function = FunctionType(method.__code__, dict(method.__globals__, ROOT=root),
                                    method.__name__, method.__defaults__, method.__closure__)
            case.setUp()
            try:
                function(case)
                self.assertEqual(metadata.read_bytes(), predecessor)
            finally:
                case.doCleanups()
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual((ROOT / export.preparation.common.METADATA).read_bytes(), current)
        self.assertEqual(original.ROOT, ROOT)

    def test_both_committed_views_cover_every_actual_preparation_input(self):
        current_reads, base_reads = [], []
        def current(name, expected):
            current_reads.append(name)
            self.assertEqual(expected, self.record['selection_sources'][name])
            return self.originals[name]
        def base(name):
            base_reads.append(name)
            return self.originals[name]
        export.verify_committed(self.record, self.expected, current, base)
        self.assertEqual(current_reads, list(self.record['selection_sources']))
        self.assertEqual(base_reads, current_reads)
        self.assertEqual(len(current_reads), 141)
        self.selection.verify()

    def test_record_cannot_drop_add_relabel_sources_or_claim_qualification(self):
        variants = []
        name = next(iter(self.record['selection_sources']))
        value = deepcopy(self.record)
        value['selection_sources'].pop(name)
        variants.append(value)
        value = deepcopy(self.record)
        value['selection_sources']['tools/undeclared.py'] = value['selection_sources'][name]
        variants.append(value)
        for field, replacement in (('profile', 'borrowed-u64'), ('source_count', 1883),
                                   ('cold_source_count', 1884), ('ndu_inputs', 98),
                                   ('native_execution_claimed', True), ('whole_cold_qualified', True),
                                   ('whole_native_delivery_qualified', True),
                                   ('historical_qualification_transferred', True),
                                   ('native_execution_claimed', 0)):
            value = deepcopy(self.record)
            value[field] = replacement
            variants.append(value)
        for value in variants:
            with self.subTest(profile=value['profile']), self.assertRaises(ValueError):
                export.verify_committed(value, self.expected,
                    lambda name, row: self.originals[name], lambda name: self.originals[name])

    def test_record_keeps_all_physical_identity_fields(self):
        name = export.preparation.SELF
        identity = self.record['selection_sources'][name]['identity']
        for index in range(len(identity)):
            value = deepcopy(self.record)
            value['selection_sources'][name]['identity'][index] += 1
            with self.subTest(field=index), self.assertRaises(ValueError):
                export.verify_committed(value, self.expected,
                    lambda name, row: self.originals[name], lambda name: self.originals[name])

    def test_current_or_original_source_change_is_refused(self):
        name = export.preparation.SELF
        for current in (False, True):
            def read(path, row):
                return self.originals[path] + (b'\n' if current and path == name else b'')
            def base(path):
                return self.originals[path] + (b'\n' if not current and path == name else b'')
            with self.subTest(current=current), self.assertRaises(ValueError):
                export.verify_committed(self.record, self.expected, read, base)

    def test_actual_original_module_launcher_selects_current_authors(self):
        fixture = self.fixture_calls()
        export.check_calls(ROOT, fixture)
        self.assertEqual(len(fixture['calls']), 11)
        self.assertEqual(sum(row['label'] == 'native-contract-producer'
                             for row in fixture['calls']), 1)

    def test_old_worker_phase_or_profile_cannot_claim_current_selection(self):
        fixture = self.fixture_calls()
        for label, before, after in (
                ('worker-native-authority', 'tools.hia_scalar_workspace_native_prepare',
                 'tools.generate_hia_native_worker_sources'),
                ('worker-native-authority-check', 'tools.hia_scalar_workspace_native_prepare',
                 'tools.generate_hia_native_worker_sources'),
                ('source-qualification-phases', 'tools.generate_hia_common_source_phase_plans',
                 'tools.generate_hia_cold_source_phase_plans'),
                ('source-qualification-phases-check', 'tools.generate_hia_common_source_phase_plans',
                 'tools.generate_hia_cold_source_phase_plans')):
            value = deepcopy(fixture)
            row = next(row for row in value['calls'] if row['label'] == label)
            row['argv'][-1] = row['argv'][-1].replace(before, after)
            with self.subTest(label=label), self.assertRaises(ValueError):
                export.check_calls(ROOT, value)

    def test_call_inventory_order_isolation_and_producer_are_exact(self):
        fixture = self.fixture_calls()
        variants = []
        value = deepcopy(fixture); value['calls'].pop(); variants.append(value)
        value = deepcopy(fixture); value['calls'].append(value['calls'][0]); variants.append(value)
        value = deepcopy(fixture); value['calls'][0], value['calls'][1] = value['calls'][1], value['calls'][0]; variants.append(value)
        value = deepcopy(fixture); value['calls'][0]['argv'].remove('-I'); variants.append(value)
        value = deepcopy(fixture); value['calls'][0]['argv'][0] = 'python'; variants.append(value)
        value = deepcopy(fixture); value['calls'][1]['argv'][0] = '/other/python'; variants.append(value)
        value = deepcopy(fixture); value['calls'][4]['argv'] = ['/fixture/other-native']; variants.append(value)
        value = deepcopy(fixture); value['calls'][0]['returncode'] = 1; variants.append(value)
        for value in variants:
            with self.subTest(calls=len(value['calls'])), self.assertRaises(ValueError):
                export.check_calls(ROOT, value)

    def test_loaded_original_function_replacement_is_refused(self):
        with patch.object(export.retained, 'check_construction', lambda *args: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original reader'):
                export.export_function()
        with patch.object(export.selector, '_statement', lambda *args: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original reader'):
                export.export_function()

    def test_executed_export_and_preparation_sources_are_bound(self):
        rows = {name: (ROOT / name).read_bytes()
                for name in (*export.ORIGINALS, export.SELF, export.TEST,
                             'tools/hia_selfhost_contract.py', 'MANIFEST.in')}
        class Source:
            root = ROOT
            def read(self, name):
                return rows[name]
        export.check_executed_sources(Source())
        for name in (export.SELF, export.preparation.SELF,
                     'tools/export_hia_native_cold_bootstrap.py'):
            previous = rows[name]
            try:
                rows[name] += b'\n'
                with self.subTest(path=name), self.assertRaises(ValueError):
                    export.check_executed_sources(Source())
            finally:
                rows[name] = previous

    def test_missing_selection_or_foreign_physical_checkout_is_refused(self):
        class Source:
            root = ROOT
        with self.assertRaisesRegex(ValueError, 'actual current preparation selection receipt'):
            export.check_preparation_selection(Source(), {'base_commit': '0' * 40})
        Source.root = ROOT / 'another-checkout'
        with self.assertRaisesRegex(ValueError, 'another physical checkout'):
            export.check_preparation_selection(Source(), {export.preparation.RECORD: self.record})

    def test_actual_isolated_entry_selects_only_explicit_current_profile(self):
        result = subprocess.run([sys.executable, '-I', '-B', str(ROOT / export.SELF), '--help'],
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertIn(export.PROFILE.encode(), result.stdout)
        self.assertIn(b'--source-profile', result.stdout)


if __name__ == '__main__':
    unittest.main()
