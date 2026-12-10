"""Actual Git/descriptor controls for typed source-only observations.

Custody fixtures contain synthetic source bytes and incomplete preparation
reports. They cannot be used as a cold-build or native execution receipt.
"""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_typed_current_source_derivation as current
from tools import hia_typed_current_native_prepare as preparation
from tools import hia_typed_current_source_profile as typed
from tests import test_hia_native_source_manifest_scope as fixtures

ROOT = Path(__file__).resolve().parents[1]
products = current.previous.previous_products
original = products.prior


class TypedCurrentSourceDerivationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.relation = current.load_relation()
        cls.before, cls.after = {}, {}
        for role, name in current.WORKER_PATHS.items():
            raw = (ROOT / name).read_bytes()
            row = cls.relation['worker_records'][role]
            cls.before[role] = (current.worker_predecessor(role, raw, relation=cls.relation)
                                if current.history.pin(raw) == row['after'] else raw)
            cls.after[role] = current.worker_current(role, cls.before[role], relation=cls.relation)

    def fixture(self, base):
        helper = fixtures.NativeSourceManifestScopeTests(
            'test_original_default_domain_and_report_shape_are_retained')
        authority = typed.compose_authority((ROOT / typed.AUTHORITY).read_bytes())
        source, _, _ = helper.fixture(base, authority)
        for role, name in current.WORKER_PATHS.items():
            (source / name).write_bytes(self.before[role])
        (source / original.DEVELOPMENT_ALIAS).write_bytes(
            (source / original.ALIAS_NATIVE_SOURCE).read_bytes())
        (source / 'outside-author-output.txt').write_bytes(b'original independent custody file\n')
        head, tree = helper.commit(source)
        inputs = base / 'inputs'
        with redirect_stdout(io.StringIO()):
            current.capture(source, head, tree, inputs, authority_profile=current.PROFILE)
        prep = base / 'preparation'
        prep.mkdir()
        before = {name: original.pin((source / name).read_bytes())
                  for name in json.loads(authority)['paths']}
        before.update({name: None for name in original.DEVELOPMENT})
        (prep / 'before-source-pins.json').write_bytes(original._encoded(before))
        report = {'schema': 'hepta.hia.current-native-source-preparation.v1',
                  'source': str(source), 'base_commit': head, 'passed': False}
        (prep / 'report.json').write_bytes(original._encoded(report))
        return source, head, tree, inputs, prep

    def capture_products(self, row, output):
        source, head, _, inputs, prep = row
        return current.capture_products(source, prep, inputs, head, output)

    def test_actual_isolated_cli_captures_every_one_of_1924_git_blobs(self):
        helper = fixtures.NativeSourceManifestScopeTests(
            'test_original_default_domain_and_report_shape_are_retained')
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-capture-') as temporary:
            base = Path(temporary).resolve()
            authority = typed.compose_authority((ROOT / typed.AUTHORITY).read_bytes())
            source, head, tree = helper.fixture(base, authority)
            output = base / 'captured'
            command = [sys.executable, '-I', '-B', str(ROOT / current.SELF), 'capture-inputs',
                '--source', str(source), '--expected-head', head, '--expected-tree', tree,
                '--output', str(output), '--authority-profile', current.PROFILE]
            process = subprocess.run(command, capture_output=True, timeout=30)
            self.assertEqual(process.returncode, 0, process.stderr.decode())
            self.assertEqual(process.stderr, b'')
            report = helper.check_complete_result(source, output, 1924)
            self.assertEqual(report['authority_profile'], {'name': current.PROFILE, 'paths': 1924,
                'complete_authority': dict(zip(('bytes', 'sha256'), typed.AUTHORITY_PIN))})
            self.assertLessEqual(set(typed.ADDITIONS), {row['path'] for row in report['files']})

    def test_hidden_new_source_mutation_and_missing_source_refuse_publication(self):
        helper = fixtures.NativeSourceManifestScopeTests(
            'test_original_default_domain_and_report_shape_are_retained')
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-hidden-') as temporary:
            base = Path(temporary).resolve()
            source, head, tree = helper.fixture(base,
                typed.compose_authority((ROOT / typed.AUTHORITY).read_bytes()))
            name = typed.ADDITIONS[0]
            helper.git(source, 'update-index', '--assume-unchanged', name)
            (source / name).write_bytes(b'uncommitted typed source\n')
            with self.assertRaisesRegex(ValueError, 'Git blob'):
                current.capture(source, head, tree, base / 'changed', authority_profile=current.PROFILE)
            (source / name).unlink()
            with self.assertRaises((ValueError, FileNotFoundError)):
                current.capture(source, head, tree, base / 'missing', authority_profile=current.PROFILE)
            self.assertFalse((base / 'changed').exists() or (base / 'missing').exists())

    def test_1912_authority_or_implicit_profile_cannot_select_typed_capture(self):
        raw = typed.compose_authority((ROOT / typed.AUTHORITY).read_bytes())
        for body, profile in ((typed.inverse_authority(raw), current.PROFILE),
                              (raw, current.previous.PROFILE), (raw, None)):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                current.selected_authority_paths(body, profile)

    def test_original_descriptor_function_and_record_capture_are_unchanged(self):
        capture = current.capture_function()
        baseline = current.previous.capture_function()
        for name in ('co_code', 'co_consts', 'co_names'):
            self.assertEqual(getattr(capture.__code__, name), getattr(baseline.__code__, name))
        before = dict(vars(original))
        selected = current.product_scope()
        self.assertEqual(vars(original), before)
        self.assertEqual(selected['PROFILE'], current.PROFILE)
        self.assertEqual(selected['AUTHORITY_PIN'], dict(zip(('bytes', 'sha256'), typed.AUTHORITY_PIN)))
        self.assertIs(selected['_typed_preparation_selection'], current.validate_preparation_selection)
        self.assertEqual(selected['MAXIMUM_RECEIPT_BYTES'], 4 * 1024 * 1024)
        self.assertEqual(selected['DEVELOPMENT'], original.DEVELOPMENT)
        old = current.service.retained_function(products, '_capture_record',
            current.previous.PRODUCTS_PIN).__code__
        new = selected['_service_record_capture'].__code__
        for name in ('co_code', 'co_consts', 'co_names'):
            self.assertEqual(getattr(old, name), getattr(new, name))

    def test_new_worker_records_recover_every_old_byte_and_only_twelve_paths(self):
        for role in current.WORKER_PATHS:
            after = self.after[role]
            self.assertEqual(current.worker_predecessor(role, after), self.before[role])
            self.assertEqual(current.worker_current(role, after), after)
            for changed in (after + b'\n', after[:-1], bytearray(after)):
                with self.subTest(role=role), self.assertRaises(ValueError):
                    current.worker_predecessor(role, changed)
        old, new = json.loads(self.before['record']), json.loads(self.after['record'])
        for get in (lambda v: v['sources']['native_source_authority']['paths'],
                    lambda v: v['sources']['runtime_files']):
            self.assertEqual(set(get(new)) - set(get(old)), set(typed.ADDITIONS))
            self.assertFalse(set(get(old)) - set(get(new)))

    def test_original_author_reproduces_all_three_frozen_worker_successors(self):
        from tools import generate_hia_worker_protocol_manifest as author
        # Native authoring data is checked; no generated code executes here.
        actual, _ = author.generated_files(ROOT / typed.AUTHORITY, protocol='02')
        for role, name in current.WORKER_PATHS.items():
            self.assertEqual(actual[name], self.after[role])

    def test_partial_product_capture_retains_new_source_and_exact_record_delta(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-products-') as temporary:
            base = Path(temporary).resolve()
            row = self.fixture(base)
            source = row[0]
            for role, name in current.WORKER_PATHS.items():
                (source / name).write_bytes(self.after[role])
            (source / typed.ADDITIONS[0]).write_bytes(b'actual incomplete typed author output\n')
            output = base / 'products'
            result = self.capture_products(row, output)
            self.assertEqual(result['status'], 'partial')
            self.assertFalse(result['complete_preparation_snapshot'])
            observed = json.loads((output / 'observed-source-pins.json').read_bytes())
            self.assertEqual(len(observed), 1926)
            self.assertNotIn(products.DEVELOPMENT_RECORD, observed)
            record, = result['development_records']
            self.assertTrue(record['changed'] and record['matches_native_bytes'])
            self.assertFalse(record['native_authority_member'] or record['producer_rerun'])
            self.assertEqual((output / record['member']).read_bytes(), self.after['record'])
            captured = next(item for item in result['files'] if item['path'] == typed.ADDITIONS[0])
            self.assertEqual((output / captured['member']).read_bytes(),
                             b'actual incomplete typed author output\n')

    def test_unknown_tracked_change_or_unregistered_before_domain_is_refused(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-domain-') as temporary:
            base = Path(temporary).resolve()
            row = self.fixture(base)
            path = row[0] / 'outside-author-output.txt'
            original_bytes = path.read_bytes()
            path.write_bytes(b'unregistered tracked edit\n')
            with self.assertRaisesRegex(ValueError, 'unreviewed tracked source change'):
                self.capture_products(row, base / 'outside')
            path.write_bytes(original_bytes)
            snapshot = row[4] / 'before-source-pins.json'
            value = json.loads(snapshot.read_bytes())
            value['unregistered/extra.hepta'] = value.pop(typed.ADDITIONS[0])
            snapshot.write_bytes(original._encoded(value))
            with self.assertRaisesRegex(ValueError, 'fixed author output domain'):
                self.capture_products(row, base / 'extra')
            self.assertFalse((base / 'outside').exists() or (base / 'extra').exists())

    def test_record_symlink_and_hardlink_are_refused(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-record-link-') as temporary:
            base = Path(temporary).resolve()
            row = self.fixture(base)
            path = row[0] / products.DEVELOPMENT_RECORD
            path.unlink()
            outside = base / 'outside-record'
            outside.write_bytes(self.before['record'])
            path.symlink_to(outside)
            with self.assertRaises(ValueError):
                self.capture_products(row, base / 'symlink')
            path.unlink()
            os.link(outside, path)
            with self.assertRaises(ValueError):
                self.capture_products(row, base / 'hardlink')
            self.assertFalse((base / 'symlink').exists() or (base / 'hardlink').exists())

    def test_record_replacement_after_descriptor_read_is_refused(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-record-race-') as temporary:
            base = Path(temporary).resolve()
            row = self.fixture(base)
            read = original.SourceTree.read
            changed = False
            def replace(reader, name, maximum=original.MAXIMUM_SOURCE_BYTES):
                nonlocal changed
                actual = read(reader, name, maximum)
                if reader.source == row[0] and name == products.DEVELOPMENT_RECORD and not changed:
                    changed = True
                    (reader.source / name).write_bytes(actual[0] + b'\n')
                return actual
            with patch.object(original.SourceTree, 'read', replace):
                with self.assertRaisesRegex(ValueError, 'Worker development record changed'):
                    self.capture_products(row, base / 'race')
            self.assertTrue(changed)
            self.assertFalse((base / 'race').exists())

    def test_complete_record_requires_exact_current_native_table_and_policy(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-1924-record-complete-') as temporary:
            base = Path(temporary).resolve()
            row = self.fixture(base)
            source = row[0]
            for role, name in current.WORKER_PATHS.items():
                (source / name).write_bytes(self.after[role])
            metadata = fixtures.NativeSourceManifestScopeTests().git(
                source, 'ls-tree', 'HEAD', products.DEVELOPMENT_RECORD)
            fields, path = metadata.rstrip(b'\n').split(b'\t')
            tracked = {path.decode(): tuple(fields.decode().split())}
            selected = current.product_scope()['_service_record_capture']
            def capture():
                with original.SourceTree(source) as reader:
                    observed, states = {}, {}
                    for name in (products.TABLE, products.POLICY):
                        raw, info = reader.read(name)
                        observed[name], states[name] = original.pin(raw), original.file_identity(info)
                    result = {'files': []}
                    selected(source, reader, tracked, True, observed, states, {}, result)
                    return result
            result = capture()
            self.assertTrue(result['development_records'][0]['matches_native_bytes'])
            for name in (products.TABLE, products.POLICY):
                path = source / name
                raw = path.read_bytes()
                path.write_bytes(raw + b'unreviewed native mutation')
                with self.subTest(path=name), self.assertRaisesRegex(ValueError, 'actual native table or policy'):
                    capture()
                path.write_bytes(raw)

    def selection_report(self):
        # This is metadata for validator controls, never an actual preparation receipt.
        return {'schema': 'hepta.hia.current-native-source-preparation.v1', 'passed': True,
            'source_count': 1924, 'phase_count': 60, 'qualification_nodes': 479890,
            'plan_regeneration_twice_exact': True, 'target_or_successor_compiler_used': False,
            'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
            'source_authority': dict(zip(('bytes', 'sha256'), typed.AUTHORITY_PIN)),
            'typed_current_source_successor': preparation.capture_selection(ROOT),
            'borrowed_u64_successor': preparation.previous.borrowed.capture_selection(ROOT),
            'generation_composite_successor': preparation.bridge.capture_retained_generation(ROOT),
            'background_bridge_successor': preparation.bridge.capture_selection(ROOT)}

    def test_actual_four_physical_selectors_and_all_original_limits_are_checked(self):
        report = self.selection_report()
        self.assertTrue(current.validate_preparation_selection(report, ROOT))
        for name, value in (('source_count', 1912), ('phase_count', 59),
                            ('qualification_nodes', 479891), ('plan_regeneration_twice_exact', False),
                            ('target_or_successor_compiler_used', True), ('whole_cold_qualified', True),
                            ('whole_native_delivery_qualified', True)):
            with self.subTest(field=name), self.assertRaises(ValueError):
                current.validate_preparation_selection(dict(report, **{name: value}), ROOT)
        for name in ('typed_current_source_successor', 'borrowed_u64_successor',
                     'generation_composite_successor', 'background_bridge_successor'):
            changed = deepcopy(report)
            changed[name]['profile'] = 'unregistered-selection'
            with self.subTest(selection=name), self.assertRaises(ValueError):
                current.validate_preparation_selection(changed, ROOT)
        renamed = dict(report)
        renamed['current_native_source_successor'] = renamed.pop('typed_current_source_successor')
        with self.assertRaises((KeyError, ValueError)):
            current.validate_preparation_selection(renamed, ROOT)
        absent = dict(report)
        del absent['generation_composite_successor']
        with self.assertRaisesRegex(ValueError, 'generation preparation selection record is missing'):
            current.validate_preparation_selection(absent, ROOT)
        absent = dict(report)
        del absent['background_bridge_successor']
        with self.assertRaisesRegex(ValueError, 'actual bridge preparation selection receipt is required'):
            current.validate_preparation_selection(absent, ROOT)

    def test_new_observer_remains_outside_all_installed_and_native_domains(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        declared = set(current.history.splices._names((ROOT / 'MANIFEST.in').read_bytes()))
        native = set(json.loads((ROOT / typed.AUTHORITY).read_bytes())['paths'])
        self.assertFalse(set(current.SUPPORT).intersection(declared | native | set(SOURCE_FILES)))
        self.assertIs(current.load_relation()['whole_native_delivery_qualified'], False)


if __name__ == '__main__':
    unittest.main()
