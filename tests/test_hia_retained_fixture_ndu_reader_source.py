"""Complete reader custody for the unchanged retained Store source controls."""
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from tests import hia_retained_caller_source_fixture as retained
from tools import hia_current_source_generation as history
from tools import hia_frozen_component_sources as engine

ROOT = Path(__file__).resolve().parents[1]
CURRENT = {'bytes': 231441, 'sha256': '029fb3389d819efd07cf882da0ccd555af00048e3ed4741ae4f48e02a804c5e0'}
PRIOR = {'bytes': 199628, 'sha256': '20ad9c7494148b51cf329acf246dea5e02cf3e368ffe24a9fe6cb812a0c5f8e8'}


class RetainedFixtureNduReaderSourceTests(unittest.TestCase):
    def setUp(self):
        from tests.hia_borrowed_u64_retained_inputs import bind
        bind(self, globals(), 'fixture-reader')

    def stage(self, root):
        names = (history.STORE_TEST_ENTRY, history.STORE_TEST_ENTRY_READER,
                 history.STORE_TEST_ENTRY_READER_NDU_FIXTURE,
                 retained.FIXTURE, retained.ENGINE)
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        return names

    def test_full_source_inverse_preserves_all_old_nodes_except_exact_ndu_data_adaptation(self):
        physical = (ROOT / retained.SOURCE).read_bytes()
        captured = history.PhysicalHistory(ROOT, Path.read_bytes)
        old, review = history._store_test_ndu_reader_predecessor(captured, physical, engine)
        self.assertEqual(history.pin(physical), CURRENT)
        self.assertEqual(history.pin(old), PRIOR)
        before, after = ast.parse(old), ast.parse(physical)
        added = {'NDU_INVENTORY_READER', 'NDU_INVENTORY_READER_SUCCESSOR',
                 '_ndu_inventory_reader_predecessor'}
        def name(node):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                return node.name
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                return node.targets[0].id
            return None
        original_nodes = {name(node): node for node in before.body if name(node)}
        current_nodes = {name(node): node for node in after.body if name(node)}
        self.assertEqual(set(current_nodes) - set(original_nodes), added)
        self.assertEqual(set(original_nodes) - set(current_nodes), set())
        changed = {key for key in original_nodes
                   if ast.dump(original_nodes[key]) != ast.dump(current_nodes[key])}
        self.assertEqual(changed, {'_current_source_predecessors'})
        after.body = [deepcopy(original_nodes['_current_source_predecessors'])
                      if name(node) == '_current_source_predecessors' else node
                      for node in after.body if name(node) not in added]
        self.assertEqual(ast.dump(after), ast.dump(before))
        for key in ('ControlSourceRelation', 'original_test_source', '_test_source_state',
                    'verify_test_source', 'Fixture', '_physical', '_authority'):
            self.assertEqual(ast.get_source_segment(old.decode(), original_nodes[key]),
                             ast.get_source_segment(physical.decode(), current_nodes[key]))
        self.assertEqual(sha256((ROOT / retained.FIXTURE).read_bytes()).hexdigest(),
                         '207947081d2fea9853b1310c16ee9be8adeda03b95ba0d41f71d44eca17ec975')
        self.assertEqual(set(retained.CLASSES), {'journal-callers', 'journal-installed',
                                               'artifact-terminal', 'store-transaction'})
        self.assertEqual(review['complete_physical_current'], CURRENT)
        self.assertEqual(review['complete_retained_comparison'], PRIOR)
        self.assertTrue(review['current_reader_execution_required'])
        self.assertFalse(review['historical_reader_executed_as_current'])
        self.assertFalse(review['current_product_execution_qualified'])
        history._terminal_physical(captured)
        from tools.hia_selfhost_contract import SOURCE_FILES
        for path in (history.STORE_TEST_ENTRY_READER_NDU_FIXTURE,
                     'tests/test_hia_retained_fixture_ndu_reader_source.py'):
            self.assertEqual(SOURCE_FILES.count(path), 1)

    def test_original_test_source_uses_actual_current_reader_and_all_fixed_older_endpoints(self):
        physical = history.PhysicalHistory(ROOT, Path.read_bytes)
        sources, held, review = history._store_test_entry_source(physical, (history.STORE_TEST_ENTRY,))
        self.assertEqual(history.pin(sources[history.STORE_TEST_ENTRY]), history.STORE_TEST_ENTRY_ORIGINAL)
        self.assertEqual(history.pin(held.captured[retained.SOURCE][0]), CURRENT)
        self.assertEqual(history.pin(Path(retained.__file__).read_bytes()), CURRENT)
        self.assertEqual(review['physical_current'], CURRENT)
        self.assertEqual(review['complete_prior_comparison'], history.STORE_TEST_ENTRY_READER_PIN)
        self.assertEqual(review['current_ndu_reader_source_successor']['complete_retained_comparison'], PRIOR)
        self.assertEqual(review['current_reader_source_successor']['physical_current'], CURRENT)
        self.assertEqual(review['current_reader_source_successor']['retained_relation_current'], PRIOR)
        self.assertFalse(review['historical_reader_executed_as_current'])
        self.assertTrue(review['current_reader_execution_verified'])
        retained.verify_test_source(held)
        history._terminal_physical(physical)

    def test_unknown_complete_reader_or_authority_does_not_acquire_an_old_view(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            names = self.stage(root)
            for name in names:
                path = root / name
                raw = path.read_bytes()
                with self.subTest(path=name):
                    path.write_bytes(raw + b'\n')
                    try:
                        physical = history.PhysicalHistory(root, Path.read_bytes)
                        with self.assertRaises((ValueError, OSError)):
                            history._store_test_entry_source(physical, (history.STORE_TEST_ENTRY,))
                    finally:
                        path.write_bytes(raw)

    def test_current_reader_changed_after_last_callback_is_rejected_by_both_custodies(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            target = root / retained.SOURCE
            original = target.read_bytes()
            armed = False
            def take(path):
                raw = path.read_bytes()
                if armed and path == root / retained.ENGINE:
                    target.write_bytes(original + b'\n')
                return raw
            physical = history.PhysicalHistory(root, take)
            _, held, _ = history._store_test_entry_source(physical, (history.STORE_TEST_ENTRY,))
            armed = True
            try:
                with self.assertRaises(ValueError):
                    retained.verify_test_source(held)
                with self.assertRaises(ValueError):
                    history._terminal_physical(physical)
            finally:
                armed = False
                target.write_bytes(original)

    def test_actual_source_view_keeps_current_reader_and_rejects_changed_comparison_review(self):
        names = (history.STORE_TEST_ENTRY, retained.SOURCE, *history.RETAINED_STORE_CURRENT)
        for mutate in (False, True):
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as temporary:
                reached = False
                def consume():
                    nonlocal reached
                    with history.original_source_view(
                            ROOT, Path(temporary) / 'view', names,
                            project_store_sources=True) as (view, review, physical):
                        self.assertEqual(history.pin((view / retained.SOURCE).read_bytes()), CURRENT)
                        self.assertEqual(history.pin(physical.captures[retained.SOURCE]), CURRENT)
                        self.assertEqual(history.pin((view / history.STORE_TEST_ENTRY).read_bytes()),
                                         history.STORE_TEST_ENTRY_ORIGINAL)
                        source_review = review['retained_store_test_entry_reader_source_history']
                        self.assertEqual(source_review['physical_current'], CURRENT)
                        self.assertEqual(source_review['current_ndu_reader_source_successor']
                                         ['complete_retained_comparison'], PRIOR)
                        reached = True
                        if mutate:
                            source_review['current_ndu_reader_source_successor']['physical_capture_rewritten'] = True
                    self.assertTrue(review['terminal_reread_identical'])
                if mutate:
                    with self.assertRaisesRegex(ValueError, 'retained Store test entry reader review changed'):
                        consume()
                else:
                    consume()
                self.assertTrue(reached)


class BorrowedU64CurrentReaderInputsTests(unittest.TestCase):
    """Current source evidence is checked without the historical setup scope."""

    def current_copy(self):
        from tests import hia_borrowed_u64_retained_inputs as inputs
        temporary = tempfile.TemporaryDirectory(prefix='hia-u64-current-source-control-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        prepared = inputs.PreparedInputs(ROOT)
        for name, raw in prepared.current.captures.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(prepared.current._initial[name][1])
        prepared.verify_current()
        return inputs, root

    def test_current_copy_uses_complete_captured_bytes_and_modes_and_rechecks_terminal_source(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from tests import hia_borrowed_u64_retained_inputs as inputs

        initial = inputs.PreparedInputs(ROOT)
        captured = dict(initial.current.captures)
        modes = {name: row[1] for name, row in initial.current._initial.items()}
        extra_support = 'tools/hia_cli_assembly_source_history.py'
        self.assertIn(extra_support, captured)
        self.assertNotIn(extra_support, inputs.HISTORICAL_INPUTS)
        real_prepared = inputs.PreparedInputs
        real_read, real_stat = Path.read_bytes, Path.stat
        real_write = Path.write_bytes

        for mutate in (False, True):
            with self.subTest(terminal_mutation=mutate), tempfile.TemporaryDirectory(
                    prefix='hia-u64-copy-window-source-') as temporary:
                source_root = Path(temporary)
                for name, raw in captured.items():
                    target = source_root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                    target.chmod(modes[name])
                initial.verify_current()
                state = {'copying': False, 'terminal': False}
                actual = []

                def prepare(root):
                    self.assertEqual(root, source_root)
                    prepared = real_prepared(root)
                    actual.append(prepared)
                    self.assertEqual(prepared.current.captures, captured)
                    state['copying'] = True

                    def terminal():
                        state['copying'] = False
                        state['terminal'] = True
                        if mutate:
                            real_write(source_root / extra_support,
                                       captured[extra_support] + b'\n')
                        prepared.verify_current()

                    return SimpleNamespace(current=prepared.current,
                                           verify_current=terminal)

                def checked_read(path):
                    if state['copying'] and path.is_relative_to(source_root):
                        self.fail('copy phase reread a source instead of its captured bytes')
                    return real_read(path)

                def checked_stat(path, *args, **kwargs):
                    if state['copying'] and path.is_relative_to(source_root):
                        self.fail('copy phase reread a source mode instead of its captured mode')
                    return real_stat(path, *args, **kwargs)

                with (patch.dict(globals(), {'ROOT': source_root}),
                      patch.object(inputs, 'PreparedInputs', side_effect=prepare),
                      patch.object(Path, 'read_bytes', checked_read),
                      patch.object(Path, 'stat', checked_stat)):
                    if mutate:
                        with self.assertRaises(ValueError):
                            self.current_copy()
                    else:
                        _, copied_root = self.current_copy()
                self.assertEqual(len(actual), 1)
                self.assertTrue(state['terminal'])
                if not mutate:
                    copied_names = {path.relative_to(copied_root).as_posix()
                                    for path in copied_root.rglob('*') if path.is_file()}
                    self.assertEqual(copied_names, set(captured))
                    for name, raw in captured.items():
                        self.assertEqual((copied_root / name).read_bytes(), raw, name)
                        self.assertEqual((copied_root / name).stat().st_mode & 0o7777,
                                         modes[name], name)
                    actual[0].verify_current()
        initial.verify_current()

    def test_actual_current_readers_keep_both_complete_predecessors_and_physical_origins(self):
        from tests import hia_borrowed_u64_retained_inputs as inputs
        prepared = inputs.PreparedInputs(ROOT)
        self.assertEqual(len(prepared.original), 544)
        self.assertEqual(prepared.report['historical_method_count'], 7)
        for name, row in inputs.CURRENT_RELATIONS.items():
            self.assertEqual(history.pin(prepared.current.captures[name]), {
                'bytes': row['new_bytes'], 'sha256': row['new_sha256']})
            self.assertEqual(history.pin(prepared.original[name][0]), {
                'bytes': row['old_bytes'], 'sha256': row['old_sha256']})
        captured = history.PhysicalHistory(ROOT, Path.read_bytes)
        raw = captured.capture(ROOT / retained.SOURCE)
        old, review = history._store_test_ndu_reader_predecessor(captured, raw, engine)
        self.assertEqual(history.pin(raw), {'bytes': 237958,
            'sha256': '4f1c914cd9a44bafcae3a8d75496bc815bcf8b4f765aeee4bd402213bb7d2232'})
        self.assertEqual(history.pin(old), PRIOR)
        self.assertEqual(review['current_package_reader_relation']['complete_retained_comparison'], CURRENT)
        self.assertEqual(captured.captures[retained.SOURCE], raw)
        self.assertEqual(Path(retained.__file__).absolute(), ROOT / retained.SOURCE)
        resources, resource_review = history._current_resource_sources(captured)
        physical = captured.captures[history.RESOURCE_HISTORY]
        self.assertEqual(history.pin(physical), {'bytes': 37314,
            'sha256': '238ebe67f4aa86d339636fc4ec643cf972ea1d803cf5d201d9c733ab13dbee2e'})
        self.assertEqual(resource_review['complete_physical_current'], history.pin(physical))
        self.assertEqual(Path(resources.__file__).absolute(), ROOT / history.RESOURCE_HISTORY)
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(resource_review['physical_capture_rewritten'])
        self.assertFalse(prepared.report['current_reader_execution_claimed'])
        self.assertFalse(prepared.report['current_product_execution_qualified'])
        prepared.verify_current()
        history._terminal_physical(captured)

    def test_original_seven_method_sources_and_unchanged_helper_methods_are_exact(self):
        from tests import hia_borrowed_u64_retained_inputs as inputs
        prepared = inputs.PreparedInputs(ROOT)
        count = 0
        for name, class_name in (
                ('tests/test_hia_retained_stdio_source.py', 'RetainedStdioSourceTests'),
                ('tests/test_hia_retained_fixture_ndu_reader_source.py', 'RetainedFixtureNduReaderSourceTests')):
            before = prepared.original[name][0].decode()
            after = prepared.current.captures[name].decode()
            def methods(raw):
                group = next(node for node in ast.parse(raw).body
                             if isinstance(node, ast.ClassDef) and node.name == class_name)
                return {node.name: (ast.dump(node), ast.get_source_segment(raw, node))
                        for node in group.body if isinstance(node, ast.FunctionDef)}
            old_methods, new_methods = methods(before), methods(after)
            self.assertEqual(set(new_methods) - set(old_methods), {'setUp'})
            self.assertEqual({name: new_methods[name] for name in old_methods}, old_methods)
            count += sum(name.startswith('test_') for name in old_methods)
        self.assertEqual(count, 7)
        prepared.verify_current()

    def test_unknown_or_mixed_current_source_is_rejected_before_historical_execution(self):
        inputs, root = self.current_copy()
        for name in (*inputs.CURRENT_RELATIONS, 'tools/hia_frozen_component_sources.py'):
            path = root / name
            raw = path.read_bytes()
            with self.subTest(path=name):
                path.write_bytes(raw + b'\n')
                try:
                    with self.assertRaises(ValueError):
                        inputs.PreparedInputs(root)
                finally:
                    path.write_bytes(raw)
        name = 'tests/hia_installed_resource_history.py'
        path = root / name
        current = path.read_bytes()
        prepared = inputs.PreparedInputs(root)
        path.write_bytes(prepared.original[name][0])
        try:
            with self.assertRaises(ValueError):
                inputs.PreparedInputs(root)
        finally:
            path.write_bytes(current)

    def test_late_bytes_mode_and_equal_byte_inode_replacement_refuse_actual_current_capture(self):
        import os
        for change in ('bytes', 'mode', 'inode'):
            inputs, root = self.current_copy()
            prepared = inputs.PreparedInputs(root)
            target = root / 'tests/hia_retained_caller_source_fixture.py'
            with self.subTest(change=change):
                if change == 'bytes':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif change == 'mode':
                    target.chmod((target.stat().st_mode & 0o777) ^ 0o100)
                else:
                    replacement = root / 'replacement'
                    replacement.write_bytes(target.read_bytes())
                    replacement.chmod(target.stat().st_mode & 0o777)
                    os.replace(replacement, target)
                with self.assertRaises(ValueError):
                    prepared.verify_current()

    def test_private_old_tree_refusals_and_body_error_restore_actual_current_bindings(self):
        import sys
        import types
        from tests import hia_borrowed_u64_retained_inputs as inputs
        from tests import test_hia_retained_stdio_source as stdio
        for change in ('exception', 'stage-bytes', 'stage-extra', 'report', 'binding', 'foreign-module'):
            namespace = dict(vars(stdio))
            original = {key: namespace[key] for key in ('ROOT', 'history')}
            modules = {key: value for key, value in sys.modules.items()
                       if key.split('.', 1)[0] in ('hepta', 'tests', 'tools')}
            previous_path = sys.path
            stage = None
            expected = RuntimeError if change == 'exception' else ValueError
            with self.subTest(change=change), self.assertRaises(expected):
                with inputs.historical_inputs(namespace, 'stdio') as (prepared, staged):
                    stage = staged.root
                    self.assertNotEqual(stage, ROOT)
                    self.assertEqual((stage / history.RESOURCE_HISTORY).read_bytes(),
                                     prepared.original[history.RESOURCE_HISTORY][0])
                    self.assertNotEqual(prepared.current.captures[history.RESOURCE_HISTORY],
                                        prepared.original[history.RESOURCE_HISTORY][0])
                    self.assertEqual(Path(namespace['history'].__file__).absolute(),
                                     stage / 'tools/hia_current_source_generation.py')
                    self.assertFalse(prepared.report['physical_capture_rewritten'])
                    if change == 'exception':
                        raise RuntimeError('controlled historical method failure')
                    if change == 'stage-bytes':
                        path = stage / history.RESOURCE_HISTORY
                        path.write_bytes(path.read_bytes() + b'\n')
                    elif change == 'stage-extra':
                        (stage / 'unexpected.py').write_bytes(b'pass\n')
                    elif change == 'report':
                        prepared.report['current_product_execution_qualified'] = True
                    elif change == 'binding':
                        namespace['ROOT'] = ROOT
                    else:
                        sys.modules['tools._foreign_historical_control'] = types.ModuleType(
                            'tools._foreign_historical_control')
            self.assertEqual({key: namespace[key] for key in original}, original)
            self.assertIs(sys.path, previous_path)
            restored = {key: value for key, value in sys.modules.items()
                        if key.split('.', 1)[0] in ('hepta', 'tests', 'tools')}
            self.assertEqual(restored, modules)
            self.assertIsNotNone(stage)
            self.assertFalse(stage.exists())
