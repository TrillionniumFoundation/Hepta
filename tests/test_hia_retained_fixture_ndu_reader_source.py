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
