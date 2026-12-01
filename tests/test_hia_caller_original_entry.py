"""Complete original class entries retain exact IDs, bytes and physical custody."""
from __future__ import annotations

import ast
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from tests import hia_caller_original_preparation as entry
from tools import hia_current_source_generation as generation

ROOT = Path(__file__).resolve().parents[1]


def write(root, name, raw, mode=None):
    if mode is None:
        mode = entry._EXECUTED_MODE if name == entry.SOURCE else 0o644
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(mode)
    return path


def successful_receipt(name):
    ids = entry.expected_ids(name)
    counts = {
        'tests/test_hia_caller_terminal_admission.py': (15, 125),
        'tests/test_hia_caller_terminal_readback.py': (3, 60),
        'tests/test_hia_caller_qualifier_successor.py': (108, 170),
    }.get(name, (0,) * len(ids))
    return {**{key: list(ids) for key in ('planned', 'started', 'finished', 'successes')},
            **{key: [] for key in ('failures', 'errors', 'skipped', 'expected_failures',
                                    'unexpected_successes')},
            'tests_run': len(ids), 'successful': True,
            'subtests': [{'method': method, 'case': method + ':' + str(index), 'success': True}
                        for method, count in zip(ids, counts) for index in range(count)]}


class OriginalCallerEntrySourceTests(unittest.TestCase):
    def test_complete_four_git_sources_and_all_original_method_bodies_replay_exactly(self):
        self.assertEqual(len(entry.ENTRIES), 4)
        self.assertEqual([len(row['methods']) for row in entry.ENTRIES.values()], [2, 2, 2, 17])
        for name, row in entry.ENTRIES.items():
            current = (ROOT / name).read_bytes()
            original = entry.original_control_source(name, current)
            with self.subTest(path=name):
                self.assertEqual(entry.pin(current), row['current'])
                self.assertEqual(entry.pin(original), row['original'])
                self.assertEqual(entry.original_control_source(name, original), original)
                marker = b"\n\nif __name__ == '__main__':\n"
                self.assertEqual(original.replace(marker, row['footer'].encode() + marker, 1), current)
                old_tree, new_tree = ast.parse(original), ast.parse(current)
                old = next(node for node in old_tree.body if isinstance(node, ast.ClassDef))
                new = next(node for node in new_tree.body if isinstance(node, ast.ClassDef))
                self.assertEqual(ast.dump(old, include_attributes=False),
                                 ast.dump(new, include_attributes=False))
                self.assertEqual(sorted(node.name for node in old.body
                                        if isinstance(node, ast.FunctionDef) and node.name.startswith('test')),
                                 row['methods'])
        self.assertEqual(generation.QUALIFIER_ORIGINAL_CONTROL['sha256'],
                         '3d3ef94e841a7b3e29da749993b7d85e2aae7361d0602b0ca470353b529aeb2a')
        self.assertEqual(generation.QUALIFIER_DOMAIN_FIXTURE_PIN['sha256'],
                         'a54550e0b584f59bcfa929fd49fa8d9aff8075dbe3f080ac0f7f81f04647a290')

    def test_unknown_truncated_mutable_partial_and_unlisted_entries_are_refused(self):
        for name, row in entry.ENTRIES.items():
            raw = (ROOT / name).read_bytes()
            footer = row['footer'].encode()
            for index, replacement in enumerate((raw + b'\n', raw[:-1], bytearray(raw),
                    raw.replace(footer, footer[:-1], 1), raw.replace(b'_bind_original(', b'_bind_original (', 1))):
                with self.subTest(name=name, index=index), self.assertRaises(ValueError):
                    entry.original_control_source(name, replacement)
        with self.assertRaises(ValueError):
            entry.original_control_source('tests/test_unknown.py', b'')

    def test_discovery_prefixes_and_exact_class_ids_are_preserved_without_running_methods(self):
        for name, row in entry.ENTRIES.items():
            for module in (name[:-3].replace('/', '.'), Path(name).stem, '__main__'):
                methods = {'__module__': module}
                for method in row['methods']:
                    methods[method] = lambda self: self.fail('not a control execution')
                original = type(row['class'], (unittest.TestCase,), methods)
                with self.subTest(name=name, module=module), mock.patch.object(entry, 'run_original_class') as run:
                    selected = entry.bind_original_source_class(original, ROOT / name)
                    actual = [test.id() for test in unittest.defaultTestLoader.loadTestsFromTestCase(selected)]
                    self.assertEqual(actual, [module + '.' + row['class'] + '.' + method
                                             for method in row['methods']])
                    self.assertIsNot(selected, original)
                    run.assert_not_called()

    def test_only_complete_prior_five_source_domain_keeps_the_original_class_direct(self):
        name = 'tests/test_hia_caller_terminal_admission.py'
        row = entry.ENTRIES[name]
        with tempfile.TemporaryDirectory(prefix='hia-caller-entry-prior-') as temporary:
            root = Path(temporary)
            write(root, entry.SOURCE, (ROOT / entry.SOURCE).read_bytes())
            write(root, name, (ROOT / name).read_bytes())
            with generation.original_source_view(ROOT, root / 'view', generation.PRIOR.keys(),
                    project_registration=False) as (view, review, history):
                prior = {path: (view / path).read_bytes() for path in generation.PRIOR}
            for path, raw in prior.items():
                write(root, path, raw)
            original = type(row['class'], (unittest.TestCase,),
                            {method: lambda self: None for method in row['methods']})
            self.assertTrue(entry._direct_prior(root))
            self.assertIs(entry.bind_original_source_class(original, root / name), original)
            for path in generation.PRIOR:
                target = root / path
                try:
                    target.write_bytes(prior[path] + b'\n')
                    with self.subTest(path=path):
                        self.assertFalse(entry._direct_prior(root))
                        self.assertIsNot(entry.bind_original_source_class(original, root / name), original)
                finally:
                    target.write_bytes(prior[path])

    def test_reader_changes_after_actual_dynamic_import_refuse_before_first_prepare(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-entry-import-custody-') as temporary:
            root = Path(temporary)
            path = write(root, entry.SOURCE, (ROOT / entry.SOURCE).read_bytes())
            spec = importlib.util.spec_from_file_location('_independent_caller_entry', path)
            loaded = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(loaded)
            name = next(iter(entry.ENTRIES))
            raw = (ROOT / name).read_bytes()
            self.assertEqual(loaded.original_control_source(name, raw),
                             entry.original_control_source(name, raw))
            path.write_bytes(path.read_bytes() + b'\n# changed after the actual private import\n')
            with self.assertRaisesRegex(ValueError, 'import-time'):
                loaded.original_control_source(name, raw)
            loaded.__file__ = str(ROOT / entry.SOURCE)
            with self.assertRaisesRegex(ValueError, 'executing source path'):
                loaded.original_control_source(name, raw)

    def test_receipts_require_every_method_all_subtests_and_no_anomalies(self):
        for name in entry.ENTRIES:
            expected = entry.expected_ids(name)
            value = successful_receipt(name)
            self.assertTrue(entry._complete(value, expected))
            for key in ('planned', 'started', 'finished', 'successes'):
                for action in ('missing', 'duplicate', 'reordered'):
                    altered = deepcopy(value)
                    if action == 'missing':
                        altered[key].pop()
                    elif action == 'duplicate':
                        altered[key].append(altered[key][0])
                    else:
                        altered[key].reverse()
                    with self.subTest(name=name, key=key, action=action):
                        self.assertFalse(entry._complete(altered, expected))
            for key in ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes'):
                altered = deepcopy(value)
                altered[key] = ['actual anomaly']
                self.assertFalse(entry._complete(altered, expected))
            for replacement in (True, len(expected) - 1, len(expected) + 1):
                altered = deepcopy(value)
                altered['tests_run'] = replacement
                self.assertFalse(entry._complete(altered, expected))
            if value['subtests']:
                for action in ('missing', 'duplicate', 'failed'):
                    altered = deepcopy(value)
                    if action == 'missing':
                        altered['subtests'].pop()
                    elif action == 'duplicate':
                        altered['subtests'].append(altered['subtests'][0])
                    else:
                        altered['subtests'][-1]['success'] = False
                    self.assertFalse(entry._complete(altered, expected))

    def test_projected_inventory_rejects_extra_missing_directory_link_mode_and_bytes(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-entry-view-') as temporary:
            root = Path(temporary)
            path = write(root, 'tests/control.py', b'original complete control\n')
            expected = {'tests/control.py': {**entry.pin(path.read_bytes()), 'mode': 0o644}}
            entry._view_inventory(root, expected)
            raw = path.read_bytes()
            for fault in ('extra', 'missing', 'directory', 'symlink', 'hardlink', 'mode', 'bytes'):
                extra = root / 'extra'
                try:
                    if fault == 'extra':
                        extra.write_bytes(b'new source')
                    elif fault == 'missing':
                        path.unlink()
                    elif fault == 'directory':
                        extra.mkdir()
                    elif fault == 'symlink':
                        extra.symlink_to(path)
                    elif fault == 'hardlink':
                        extra.hardlink_to(path)
                    elif fault == 'mode':
                        path.chmod(0o600)
                    else:
                        path.write_bytes(raw + b'\n')
                    with self.subTest(fault=fault), self.assertRaises(ValueError):
                        entry._view_inventory(root, expected)
                finally:
                    if extra.is_symlink() or extra.is_file():
                        extra.unlink()
                    elif extra.is_dir():
                        extra.rmdir()
                    path.write_bytes(raw)
                    path.chmod(0o644)

    def test_duplicate_receipt_fields_and_unsafe_destination_refuse(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-entry-receipt-') as temporary:
            receipt = Path(temporary) / 'receipt.json'
            receipt.write_bytes(b'{"tests_run":2,"tests_run":2}')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                entry._strict_receipt(receipt)
        with mock.patch.object(entry.subprocess, 'Popen') as child:
            with self.assertRaisesRegex(ValueError, 'outside'):
                entry.run_original_class(ROOT, next(iter(entry.ENTRIES)), ROOT / 'unwanted-entry-output')
            child.assert_not_called()
        self.assertFalse((ROOT / 'unwanted-entry-output').exists())


class OriginalCallerEntryProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = generation.QUALIFIER_DOMAIN_INPUTS
        cls.control = generation.QUALIFIER_ORIGINAL_CONTROL['path']
        with tempfile.TemporaryDirectory(prefix='hia-caller-entry-original43-') as temporary:
            with generation.original_source_view(ROOT, Path(temporary) / 'view', cls.names,
                    project_qualifier_caller=True) as (view, review, history):
                cls.physical = dict(history.captures)
                cls.modes = {name: row[1] for name, row in history._initial.items()}
                cls.original = (view / cls.control).read_bytes()
                cls.review = deepcopy(review['caller_qualifier_source_history']['original_source_domain'])
        cls.entry_before = (ROOT / entry.SOURCE).read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-caller-entry-actual-root-')
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / 'physical'
        self.root.mkdir()
        # This private fixture owns its modes. Each original chmod(0600)
        # negative must change a real 0644 file, including the actual reader.
        self.modes = {name: 0o644 for name in self.physical}
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])
        module_name = 'tests.hia_caller_original_preparation'
        spec = importlib.util.spec_from_file_location(module_name, self.root / entry.SOURCE)
        private_entry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private_entry)
        self.enterContext(mock.patch.dict(sys.modules, {module_name: private_entry}))
        self.enterContext(mock.patch.object(sys.modules['tests'],
                                           'hia_caller_original_preparation', private_entry))

    def _four_entries(self):
        for name in entry.ENTRIES:
            if not (self.root / name).exists():
                write(self.root, name, (ROOT / name).read_bytes())
        return tuple(entry.ENTRIES)

    def test_explicit_four_class_view_keeps_current_captures_and_complete_original_files(self):
        names = self._four_entries()
        with generation.original_source_view(self.root, self.folder / 'default-four', names) as (view, review, history):
            self.assertIsNone(review['original_caller_class_source_history'])
            for name in names:
                self.assertEqual((view / name).read_bytes(), (self.root / name).read_bytes())
        with generation.original_source_view(self.root, self.folder / 'original-four', names,
                project_caller_entries=True) as (view, review, history):
            for name in names:
                self.assertEqual(entry.pin(history.captures[name]), entry.ENTRIES[name]['current'])
                self.assertEqual(entry.pin((view / name).read_bytes()), entry.ENTRIES[name]['original'])
            selected = review['original_caller_class_source_history']
            self.assertEqual(set(selected['complete_original_sources']), set(names))
            self.assertEqual(selected['scope'], 'EXPLICIT_ORIGINAL_CALLER_CLASS_SOURCE_DATA_ONLY')
            self.assertFalse(selected['physical_capture_rewritten'])
            self.assertFalse(selected['original_method_bodies_changed'])
            self.assertFalse(selected['current_product_execution_qualified'])
            self.assertFalse(selected['whole_native_stack_qualified'])

    def test_four_class_projection_refuses_unknown_missing_and_truncated_complete_sources(self):
        names = self._four_entries()
        for name in (*names, entry.SOURCE):
            path = self.root / name
            before = path.read_bytes()
            for index, raw in enumerate((before + b'\n', before[:-1], None)):
                destination = self.folder / (Path(name).stem + '-bad-' + str(index))
                try:
                    if raw is None:
                        path.unlink()
                    else:
                        path.write_bytes(raw)
                    with self.subTest(path=name, index=index), self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(self.root, destination, names,
                                project_caller_entries=True):
                            self.fail('incomplete original class source reached materialization')
                    self.assertFalse(destination.exists())
                finally:
                    path.write_bytes(before)

    def test_four_class_projection_rereads_after_last_callback_and_refuses_view_or_review_changes(self):
        names = self._four_entries()
        for name in (*names, entry.SOURCE):
            path = self.root / name
            before, mode = entry._physical(self.root, name)
            for fault in ('bytes', 'mode'):
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        with generation.original_source_view(self.root,
                                self.folder / (Path(name).stem + '-late-' + fault), names,
                                project_caller_entries=True):
                            if fault == 'bytes':
                                path.write_bytes(before + b'\n')
                            else:
                                path.chmod(mode ^ 0o100)
                finally:
                    path.write_bytes(before)
                    path.chmod(mode)
        armed, fired = [], []
        first = self.root / names[0]
        initial = first.read_bytes()
        def take(path):
            raw = path.read_bytes()
            if armed and not fired and path == armed[0]:
                first.write_bytes(initial + b'\n')
                fired.append(True)
            return raw
        try:
            with self.assertRaises(ValueError):
                with generation.original_source_view(self.root, self.folder / 'four-last-callback',
                        names, take=take, project_caller_entries=True) as (view, review, history):
                    armed.append(self.root / next(reversed(history._initial)))
            self.assertEqual(fired, [True])
        finally:
            first.write_bytes(initial)
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'four-view-drift', names,
                    project_caller_entries=True) as (view, review, history):
                (view / names[0]).write_bytes(initial)
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'four-review-drift', names,
                    project_caller_entries=True) as (view, review, history):
                review['original_caller_class_source_history']['physical_capture_rewritten'] = True

    def test_actual_current_capture_remains_distinct_from_complete_fixed_original_class(self):
        self.assertEqual(self.review['source_count'], 43)
        self.assertEqual(entry.pin(self.physical[self.control]), entry.ENTRIES[self.control]['current'])
        self.assertEqual(entry.pin(self.original), entry.ENTRIES[self.control]['original'])
        self.assertEqual(self.review['complete_physical_sources'][self.control],
                         entry.ENTRIES[self.control]['current'])
        self.assertEqual(self.review['complete_original_sources'][self.control],
                         entry.ENTRIES[self.control]['original'])
        projection = self.review['original_class_entry_projection']
        self.assertTrue(projection['inverse_and_forward_replay_verified'])
        self.assertEqual(projection['reader']['path'], entry.SOURCE)
        self.assertFalse(self.review['original_test_methods_changed'])
        self.assertFalse(self.review['original_fixed_authorities_changed'])
        self.assertFalse(self.review['current_product_execution_qualified'])
        self.assertFalse(self.review['whole_native_stack_qualified'])

    def test_new_entry_and_reader_unknown_or_truncated_bytes_refuse_before_materialization(self):
        for name in (self.control, entry.SOURCE):
            path = self.root / name
            for index, replacement in enumerate((self.physical[name] + b'\n',
                                                   self.physical[name][:-1], None)):
                destination = self.folder / ('refused-' + str(index) + '-' + Path(name).stem)
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(name=name, index=index), self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(self.root, destination, self.names,
                                project_qualifier_caller=True):
                            self.fail('unreviewed entry reached original methods')
                    self.assertFalse(destination.exists())
                finally:
                    path.write_bytes(self.physical[name])

    def test_actual_entry_authority_and_view_late_drift_are_physically_refused(self):
        targets = (self.control, entry.SOURCE, generation.QUALIFIER_DOMAIN_FIXTURE)
        for name in targets:
            for fault in ('bytes', 'mode'):
                path = self.root / name
                try:
                    with self.subTest(name=name, fault=fault), self.assertRaises(ValueError):
                        with generation.original_source_view(self.root,
                                self.folder / (Path(name).stem + '-' + fault), self.names,
                                project_qualifier_caller=True):
                            if fault == 'bytes':
                                path.write_bytes(self.physical[name] + b'\n')
                            else:
                                path.chmod(0o600)
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'view-drift', self.names,
                    project_qualifier_caller=True) as (view, review, history):
                (view / self.control).write_bytes(self.physical[self.control])

    def test_last_take_cannot_change_an_earlier_physical_entry_or_replace_the_review(self):
        armed, fired = [], []
        def take(path):
            raw = path.read_bytes()
            if armed and not fired and path == self.root / armed[0]:
                target = self.root / entry.SOURCE
                target.write_bytes(target.read_bytes() + b'\n')
                fired.append(True)
            return raw
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'late-callback', self.names,
                    take=take, project_qualifier_caller=True) as (view, review, history):
                armed.append(next(reversed(history._initial)))
        self.assertEqual(fired, [True])
        (self.root / entry.SOURCE).write_bytes(self.physical[entry.SOURCE])
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'changed-review', self.names,
                    project_qualifier_caller=True) as (view, review, history):
                review['caller_qualifier_source_history']['original_source_domain'][
                    'original_class_entry_projection']['physical_current'] = entry.ENTRIES[self.control]['original']


class RetainedStoreEntryProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = generation.STORE_TEST_ENTRY
        cls.names = (*generation.RETAINED_STORE_CURRENT, cls.name)
        with tempfile.TemporaryDirectory(prefix='hia-retained-store-entry-inputs-') as temporary:
            with generation.original_source_view(ROOT, Path(temporary) / 'view', cls.names,
                    project_store_sources=True) as (view, review, history):
                cls.physical = dict(history.captures)
                cls.modes = {name: row[1] for name, row in history._initial.items()}
                cls.original = (view / cls.name).read_bytes()
                cls.review = deepcopy(review['retained_store_test_entry_source_history'])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-retained-store-entry-root-')
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / 'physical'
        self.root.mkdir()
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])

    def test_store_data_relation_is_explicit_and_original_file_needs_no_new_authority(self):
        from tests import hia_retained_caller_source_fixture as retained
        self.assertEqual(entry.pin(self.physical[self.name]), generation.STORE_TEST_ENTRY_CURRENT)
        self.assertEqual(entry.pin(self.original), generation.STORE_TEST_ENTRY_ORIGINAL)
        self.assertEqual(self.review['scope'], 'EXPLICIT_OUTER_HISTORICAL_SOURCE_DATA_ONLY')
        self.assertFalse(self.review['historical_test_methods_executed'])
        self.assertFalse(self.review['qualification_transferred'])
        with generation.original_source_view(self.root, self.folder / 'default', self.names) as (view, review, history):
            self.assertIsNone(review['retained_store_test_entry_source_history'])
            self.assertEqual((view / self.name).read_bytes(), self.physical[self.name])
        (self.root / self.name).write_bytes(self.original)
        for name in (retained.SOURCE, retained.FIXTURE):
            (self.root / name).unlink()
        with generation.original_source_view(self.root, self.folder / 'old-domain', self.names,
                project_store_sources=True) as (view, review, history):
            self.assertEqual((view / self.name).read_bytes(), self.original)
            self.assertIsNone(review['retained_store_test_entry_source_history'])
            self.assertNotIn(retained.FIXTURE, history.captures)
            self.assertNotIn(retained.SOURCE, history.captures)

    def test_new_store_entry_requires_complete_source_reader_fixture_and_engine(self):
        from tests import hia_retained_caller_source_fixture as retained
        for name in (self.name, retained.SOURCE, retained.FIXTURE, retained.ENGINE):
            path = self.root / name
            before = path.read_bytes()
            for index, raw in enumerate((before + b'\n', before[:-1], None)):
                destination = self.folder / (Path(name).stem + '-bad-' + str(index))
                try:
                    if raw is None:
                        path.unlink()
                    else:
                        path.write_bytes(raw)
                    with self.subTest(path=name, index=index), self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(self.root, destination, self.names,
                                project_store_sources=True):
                            self.fail('unreviewed Store entry reached historical consumption')
                    self.assertFalse(destination.exists())
                finally:
                    path.write_bytes(before)

    def test_new_store_entry_rereads_all_physical_inputs_and_original_view(self):
        from tests import hia_retained_caller_source_fixture as retained
        for name in (self.name, retained.SOURCE, retained.FIXTURE, retained.ENGINE):
            path = self.root / name
            before, mode = entry._physical(self.root, name)
            for fault in ('bytes', 'mode'):
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        with generation.original_source_view(self.root,
                                self.folder / (Path(name).stem + '-late-' + fault), self.names,
                                project_store_sources=True):
                            if fault == 'bytes':
                                path.write_bytes(before + b'\n')
                            else:
                                path.chmod(mode ^ 0o100)
                finally:
                    path.write_bytes(before)
                    path.chmod(mode)
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'view-drift', self.names,
                    project_store_sources=True) as (view, review, history):
                (view / self.name).write_bytes(self.physical[self.name])
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'review-drift', self.names,
                    project_store_sources=True) as (view, review, history):
                review['retained_store_test_entry_source_history']['qualification_transferred'] = True

    def test_store_final_callback_cannot_change_an_outer_source_after_its_previous_check(self):
        from tests import hia_retained_caller_source_fixture as retained
        enabled, armed, fired = [], [], []
        target = self.root / generation.BUILDER
        initial = target.read_bytes()
        last = self.root / sorted((self.name, retained.SOURCE, retained.FIXTURE, retained.ENGINE))[-1]
        real = retained.verify_test_source
        def take(path):
            raw = path.read_bytes()
            if armed and path == last and not fired:
                target.write_bytes(initial + b'\n')
                fired.append(path)
            return raw
        def verify(held):
            if enabled:
                armed.append(True)
            try:
                return real(held)
            finally:
                armed.clear()
        try:
            with mock.patch.object(retained, 'verify_test_source', side_effect=verify):
                with self.assertRaisesRegex(ValueError, 'input changed after final take'):
                    with generation.original_source_view(self.root, self.folder / 'last-callback',
                            self.names, take=take, project_store_sources=True):
                        enabled.append(True)
            self.assertEqual(fired, [last])
        finally:
            target.write_bytes(initial)

    def test_outer_source_above_narrow_reader_size_limit_remains_exactly_bound(self):
        name = 'tests/retained_outer_large_input.bin'
        raw = b'outer-current-source\x00' * 104858
        self.assertGreater(len(raw), 2 << 20)
        write(self.root, name, raw)
        names = (*self.names, name)
        with generation.original_source_view(self.root, self.folder / 'large-outer', names,
                project_store_sources=True) as (view, review, history):
            self.assertEqual(history.captures[name], raw)
            self.assertEqual((view / name).read_bytes(), raw)
            self.assertEqual((view / self.name).read_bytes(), self.original)
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'large-outer-drift', names,
                    project_store_sources=True):
                (self.root / name).write_bytes(raw[:-1])


class UnifiedOriginal393ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = (*generation.RETAINED_STORE_CURRENT, *generation.UNIFIED393_CURRENT,
                     generation.COMPONENT_ENTRY)
        with tempfile.TemporaryDirectory(prefix='hia-unified393-inputs-') as temporary:
            with generation.original_source_view(ROOT, Path(temporary) / 'view', cls.names,
                    project_store_sources=True) as (view, review, history):
                cls.physical = dict(history.captures)
                cls.modes = {name: row[1] for name, row in history._initial.items()}
                cls.originals = {name: (view / name).read_bytes() for name in generation.UNIFIED393_CURRENT}
                cls.review = deepcopy(review['retained_unified393_source_history'])
                cls.component_original = (view / generation.COMPONENT_ENTRY).read_bytes()
                cls.component_review = deepcopy(review['retained_original_component_reader_history'])
        from tools import hia_component_reader_source as relation
        cls.component_inputs = (relation.COMPONENT, relation.SOURCE, relation.HISTORY, relation.FIXTURE)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-unified393-root-')
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / 'physical'
        self.root.mkdir()
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])

    def test_complete_five_git_sources_are_only_projected_in_explicit_original_domain(self):
        self.assertEqual(self.review['original_131_source_domain_count'], 131)
        self.assertTrue(self.review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(self.review['physical_capture_rewritten'])
        self.assertFalse(self.review['current_product_execution_qualified'])
        self.assertEqual(entry.pin(self.component_original), generation.COMPONENT_ENTRY_ORIGINAL)
        self.assertTrue(self.component_review['historical_view_contains_original_executing_reader'])
        self.assertFalse(self.component_review['current_product_execution_qualified'])
        self.assertEqual({name: entry.pin(raw) for name, raw in self.originals.items()},
                         generation.UNIFIED393_PRIOR)
        with generation.original_source_view(self.root, self.folder / 'default', self.names) as (view, review, history):
            self.assertIsNone(review['retained_unified393_source_history'])
            for name in generation.UNIFIED393_CURRENT:
                self.assertEqual((view / name).read_bytes(), self.physical[name])
                self.assertEqual(entry.pin(history.captures[name]), generation.UNIFIED393_CURRENT[name])
        for name, raw in self.originals.items():
            (self.root / name).write_bytes(raw)
        (self.root / generation.COMPONENT_ENTRY).write_bytes(self.component_original)
        (self.root / generation.UNIFIED393_FIXTURE).unlink()
        (self.root / generation.COMPONENT_ENTRY_READER).unlink()
        with generation.original_source_view(self.root, self.folder / 'original', self.names,
                project_store_sources=True) as (view, review, history):
            self.assertIsNone(review['retained_unified393_source_history'])
            self.assertIsNone(review['retained_original_component_reader_history'])
            self.assertNotIn(generation.UNIFIED393_FIXTURE, history.captures)
            for name, raw in self.originals.items():
                self.assertEqual((view / name).read_bytes(), raw)

    def test_unknown_truncated_missing_reverted_or_partial_source_group_refuses(self):
        for name in generation.UNIFIED393_CURRENT:
            path = self.root / name
            initial = path.read_bytes()
            for index, changed in enumerate((initial + b'\n', initial[:-1], None, self.originals[name])):
                destination = self.folder / (path.stem + '-bad-' + str(index))
                try:
                    if changed is None:
                        path.unlink()
                    else:
                        path.write_bytes(changed)
                    with self.subTest(path=name, index=index), self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(self.root, destination, self.names,
                                project_store_sources=True):
                            self.fail('unreviewed unified source reached original controls')
                    self.assertFalse(destination.exists())
                finally:
                    path.write_bytes(initial)
            with self.subTest(path=name, fault='partial-name-inventory'), self.assertRaises(ValueError):
                with generation.original_source_view(self.root, self.folder / (path.stem + '-partial'),
                        [item for item in self.names if item != name], project_store_sources=True):
                    self.fail('partial current group reached original controls')

    def test_all_original_authorities_and_complete_new_relation_are_required(self):
        for name in (generation.UNIFIED393_FIXTURE, *generation.UNIFIED393_AUTHORITIES,
                     *self.component_inputs):
            path = self.root / name
            initial = path.read_bytes()
            for index, changed in enumerate((initial + b'\n', initial[:-1], None)):
                destination = self.folder / (path.stem + '-authority-' + str(index))
                try:
                    if changed is None:
                        path.unlink()
                    else:
                        path.write_bytes(changed)
                    with self.subTest(path=name, index=index), self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(self.root, destination, self.names,
                                project_store_sources=True):
                            self.fail('changed original authority reached original controls')
                    self.assertFalse(destination.exists())
                finally:
                    path.write_bytes(initial)

    def test_all_sources_authorities_views_and_reviews_are_checked_after_consumption(self):
        names = (*generation.UNIFIED393_CURRENT, generation.UNIFIED393_FIXTURE,
                 *generation.UNIFIED393_AUTHORITIES, *self.component_inputs)
        for name in names:
            path = self.root / name
            initial, mode = entry._physical(self.root, name)
            for fault in ('bytes', 'mode'):
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        with generation.original_source_view(self.root,
                                self.folder / (path.stem + '-late-' + fault), self.names,
                                project_store_sources=True):
                            if fault == 'bytes':
                                path.write_bytes(initial + b'\n')
                            else:
                                path.chmod(mode ^ 0o100)
                finally:
                    path.write_bytes(initial)
                    path.chmod(mode)
        for name in generation.UNIFIED393_CURRENT:
            with self.subTest(path=name, fault='projected-view'), self.assertRaises(ValueError):
                with generation.original_source_view(self.root, self.folder / (Path(name).stem + '-view'),
                        self.names, project_store_sources=True) as (view, review, history):
                    (view / name).write_bytes(self.physical[name])
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'review', self.names,
                    project_store_sources=True) as (view, review, history):
                review['retained_unified393_source_history']['current_product_execution_qualified'] = True
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, self.folder / 'component-review', self.names,
                    project_store_sources=True) as (view, review, history):
                review['retained_original_component_reader_history']['physical_capture_rewritten'] = True

    def test_component_terminal_callbacks_cannot_change_outer_sources_or_custody(self):
        from tools import hia_component_reader_source as relation
        real = relation.verify_unchanged
        for fault in ('outer-source', 'captured-scope'):
            enabled, active, fired = [], [], []
            target = self.root / generation.BUILDER
            initial = target.read_bytes()
            last = self.root / sorted(self.component_inputs)[-1]
            def take(path):
                raw = path.read_bytes()
                if active and path == last and not fired:
                    if fault == 'outer-source':
                        target.write_bytes(initial + b'\n')
                    else:
                        active[-1].scope = (self.root / 'changed-scope', active[-1].take)
                    fired.append(path)
                return raw
            def verify(held):
                if enabled:
                    active.append(held)
                try:
                    return real(held)
                finally:
                    active.clear()
            try:
                message = ('input changed after final take' if fault == 'outer-source'
                           else 'custody changed after callbacks')
                with mock.patch.object(relation, 'verify_unchanged', side_effect=verify):
                    with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, message):
                        with generation.original_source_view(self.root, self.folder / fault,
                                self.names, take=take, project_store_sources=True):
                            enabled.append(True)
                self.assertEqual(fired, [last])
            finally:
                target.write_bytes(initial)


class CurrentRetainedCallerSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests import hia_retained_caller_source_fixture as retained
        cls.retained = retained
        cls.current = {name: (ROOT / name).read_bytes() for name in retained.SOURCE_SUCCESSORS}
        cls.modes = {name: retained._physical(ROOT / name)[1] for name in cls.current}
        cls.selected = {'current': {name: {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
                                   for name, row in retained.SOURCE_SUCCESSORS.items()}}
        from tools import hia_frozen_component_sources as engine
        cls.engine = engine

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-retained-source-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name, raw in self.current.items():
            write(self.root, name, raw, self.modes[name])

    def admit(self):
        from types import SimpleNamespace
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        state = SimpleNamespace(read=lambda name: history.capture(self.root / name))
        physical = {name: state.read(name) for name in self.selected['current']}
        prior, review = self.retained._current_source_predecessors(
            state, self.selected, physical, self.engine)
        generation._terminal_physical(history)
        return prior, review, history

    def test_complete_eight_current_sources_replay_to_the_unchanged_retained_endpoints(self):
        self.assertEqual(len(self.current), 8)
        prior, review, history = self.admit()
        self.assertEqual({name: entry.pin(raw) for name, raw in prior.items()}, self.selected['current'])
        self.assertEqual(review['complete_current_sources'],
                         {name: entry.pin(raw) for name, raw in self.current.items()})
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['historical_sources_executed_as_current'])
        self.assertFalse(review['native_qualification_transferred'])
        self.assertEqual(history.captures, self.current)
        for name, raw in prior.items():
            (self.root / name).write_bytes(raw)
        complete_prior, no_successor, _ = self.admit()
        self.assertEqual(complete_prior, prior)
        self.assertIsNone(no_successor)

    def test_each_changed_missing_truncated_or_individually_reverted_successor_refuses(self):
        prior, _, _ = self.admit()
        for name, raw in self.current.items():
            path = self.root / name
            for fault, replacement in (('changed', raw + b'\n'), ('truncated', raw[:-1]),
                                       ('missing', None), ('reverted', prior[name])):
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(path=name, fault=fault), self.assertRaises((ValueError, OSError)):
                        self.admit()
                finally:
                    path.write_bytes(raw)
                    path.chmod(self.modes[name])

    def test_all_eight_actual_sources_and_modes_remain_bound_after_projection(self):
        for name, raw in self.current.items():
            for fault in ('bytes', 'mode'):
                _, _, history = self.admit()
                path = self.root / name
                try:
                    if fault == 'bytes':
                        path.write_bytes(raw + b'\n')
                    else:
                        path.chmod(self.modes[name] ^ 0o100)
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        generation._terminal_physical(history)
                finally:
                    path.write_bytes(raw)
                    path.chmod(self.modes[name])


class CurrentOriginal393SourceSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = tuple(dict.fromkeys((*generation.SCOPED_SOURCE_CURRENT,
            *generation.CURRENT_RESOURCE_INPUTS, *generation.SCOPED_SOURCE_AUTHORITIES,
            generation.ENGINE, generation.BOOTSTRAP_QUALIFIER, generation.BOOTSTRAP_QUALIFIER_READER)))
        cls.physical = {name: (ROOT / name).read_bytes() for name in cls.names}
        cls.modes = {name: entry._physical(ROOT, name)[1] for name in cls.names}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-original393-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])

    def admit(self, *, names=None, take=Path.read_bytes):
        state = generation.PhysicalHistory(self.root, take)
        scoped, scoped_review = generation._scoped_source_predecessors(
            state, self.names if names is None else names, {'physical_profile': 'current'})
        bootstrap, bootstrap_review = generation._bootstrap_source_predecessor(state, self.names)
        generation._terminal_physical(state)
        return scoped, bootstrap, scoped_review, bootstrap_review, state

    def test_current_pair_and_bootstrap_retain_both_original_admission_layers(self):
        scoped, bootstrap, review, bootstrap_review, state = self.admit()
        self.assertEqual({name: entry.pin(raw) for name, raw in scoped.items()}, generation.SCOPED_SOURCE_PRIOR)
        row = generation.BOOTSTRAP_QUALIFIER_SOURCE_RELATION
        self.assertEqual(entry.pin(bootstrap[generation.BOOTSTRAP_QUALIFIER]),
                         {'bytes': row['old_bytes'], 'sha256': row['old_sha256']})
        self.assertTrue(review['original_fixture_will_replay_its_own_prior_relation'])
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertTrue(bootstrap_review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(bootstrap_review['physical_capture_rewritten'])
        self.assertEqual(state.captures, {name: self.physical[name] for name in state.captures})
        old_name, new_name = tuple(generation.SCOPED_SOURCE_AUTHORITIES)
        original, successor = json.loads(self.physical[old_name]), json.loads(self.physical[new_name])
        self.assertEqual(original['domains'], successor['domains'])
        self.assertEqual(set(successor['updated_paths']), set(generation.SCOPED_SOURCE_CURRENT))

    def test_partial_reverted_pairs_and_every_changed_authority_are_refused(self):
        scoped, _, _, _, _ = self.admit()
        for name in generation.SCOPED_SOURCE_CURRENT:
            with self.subTest(path=name, fault='partial'), self.assertRaises(ValueError):
                self.admit(names=[item for item in self.names if item != name])
            path = self.root / name
            try:
                path.write_bytes(scoped[name])
                with self.subTest(path=name, fault='one-reverted'), self.assertRaises(ValueError):
                    self.admit()
            finally:
                path.write_bytes(self.physical[name])
        for name, raw in scoped.items():
            (self.root / name).write_bytes(raw)
        with self.assertRaises(ValueError):
            self.admit()
        for name in scoped:
            (self.root / name).write_bytes(self.physical[name])
        for name in self.names:
            path = self.root / name
            for replacement in (self.physical[name] + b'\n', self.physical[name][:-1], None):
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(path=name, missing=replacement is None), self.assertRaises((ValueError, OSError)):
                        self.admit()
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])

    def test_last_take_cannot_rewrite_an_earlier_physical_qualifier(self):
        target_name = next(iter(generation.SCOPED_SOURCE_CURRENT))
        target = self.root / target_name
        for fault in ('bytes', 'mode'):
            fired = []
            def take(path):
                raw = path.read_bytes()
                if path == self.root / generation.ENGINE and not fired:
                    if fault == 'bytes':
                        target.write_bytes(self.physical[target_name] + b'\n')
                    else:
                        target.chmod(self.modes[target_name] ^ 0o100)
                    fired.append(path)
                return raw
            try:
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    self.admit(take=take)
                self.assertEqual(fired, [self.root / generation.ENGINE])
            finally:
                target.write_bytes(self.physical[target_name])
                target.chmod(self.modes[target_name])


class CompleteScopedOriginal393ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = tuple(dict.fromkeys((*generation.SCOPED_SOURCE_CURRENT,
            *generation.CURRENT_RESOURCE_INPUTS, *generation.SCOPED_SOURCE_AUTHORITIES,
            generation.ENGINE, generation.SCOPED_READER)))
        cls.physical = {name: (ROOT / name).read_bytes() for name in cls.names}
        cls.modes = {name: entry._physical(ROOT, name)[1] for name in cls.names}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-complete-scoped-reader-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])

    def admit(self, *, names=None, take=Path.read_bytes):
        names = self.names if names is None else names
        state = generation.PhysicalHistory(self.root, take)
        qualifiers, review = generation._scoped_source_predecessors(
            state, names, {'physical_profile': 'current'})
        reader, reader_review = generation._scoped_reader_predecessor(
            state, names, qualifiers, review)
        generation._terminal_physical(state)
        return {**qualifiers, **reader}, reader_review, state

    def test_complete_three_file_group_replays_to_the_exact_v1_reader(self):
        restored, review, state = self.admit()
        row = generation.SCOPED_READER_SOURCE_RELATION
        expected = {**generation.SCOPED_SOURCE_PRIOR, generation.SCOPED_READER:
                    {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}}
        self.assertEqual({name: entry.pin(raw) for name, raw in restored.items()}, expected)
        self.assertEqual(review['complete_retained_current'], expected)
        self.assertEqual(review['complete_physical_current'],
                         {name: entry.pin(self.physical[name]) for name in restored})
        constants = {n.targets[0].id: ast.literal_eval(n.value)
            for n in ast.parse(restored[generation.SCOPED_READER]).body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ('FIXTURE', 'FIXTURE_SHA256')}
        fixed_name = next(iter(generation.SCOPED_SOURCE_AUTHORITIES))
        self.assertEqual(constants['FIXTURE'], fixed_name)
        self.assertEqual(constants['FIXTURE_SHA256'],
                         generation.SCOPED_SOURCE_AUTHORITIES[fixed_name]['sha256'])
        self.assertEqual(state.captures,
                         {name: self.physical[name] for name in state.captures})
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])

    def test_omitted_reverted_changed_or_truncated_reader_refuses_the_group(self):
        restored, _, _ = self.admit()
        name = generation.SCOPED_READER
        with self.assertRaises(ValueError):
            self.admit(names=[item for item in self.names if item != name])
        path = self.root / name
        for replacement in (None, restored[name], self.physical[name] + b'\n',
                            self.physical[name][:-1]):
            try:
                if replacement is None:
                    path.unlink()
                else:
                    path.write_bytes(replacement)
                with self.subTest(missing=replacement is None), self.assertRaises((ValueError, OSError)):
                    self.admit()
            finally:
                path.write_bytes(self.physical[name])
                path.chmod(self.modes[name])

    def test_all_three_physical_sources_and_modes_remain_bound_after_projection(self):
        for name in (*generation.SCOPED_SOURCE_CURRENT, generation.SCOPED_READER):
            path = self.root / name
            for fault in ('bytes', 'mode'):
                _, _, state = self.admit()
                try:
                    if fault == 'bytes':
                        path.write_bytes(self.physical[name] + b'\n')
                    else:
                        path.chmod(self.modes[name] ^ 0o100)
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        generation._terminal_physical(state)
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])

    def test_final_inverse_engine_callback_cannot_rewrite_the_captured_reader(self):
        name = generation.SCOPED_READER
        path = self.root / name
        for fault in ('bytes', 'mode'):
            engine_reads, fired = [], []
            def take(target):
                raw = target.read_bytes()
                if target == self.root / generation.ENGINE:
                    engine_reads.append(target)
                    if len(engine_reads) == 2:
                        if fault == 'bytes':
                            path.write_bytes(self.physical[name] + b'\n')
                        else:
                            path.chmod(self.modes[name] ^ 0o100)
                        fired.append(name)
                return raw
            try:
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    self.admit(take=take)
                self.assertEqual(fired, [name])
            finally:
                path.write_bytes(self.physical[name])
                path.chmod(self.modes[name])



if __name__ == '__main__':
    unittest.main()
