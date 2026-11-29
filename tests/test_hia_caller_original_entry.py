"""Complete original class entries retain exact IDs, bytes and physical custody."""
from __future__ import annotations

import ast
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tests import hia_caller_original_preparation as entry
from tools import hia_current_source_generation as generation

ROOT = Path(__file__).resolve().parents[1]


def write(root, name, raw, mode=0o644):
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
        for name, raw in self.physical.items():
            write(self.root, name, raw, self.modes[name])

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


if __name__ == '__main__':
    unittest.main()
