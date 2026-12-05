"""The complete current NDU reader remains physical during retained comparison."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from tools import hia_component_ndu_reader_source as adapter
from tools import hia_component_reader_source as original
from tools import hia_current_source_generation as history

ROOT = Path(__file__).resolve().parents[1]


class ComponentNduReaderSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (ROOT / original.COMPONENT).read_bytes()
        cls.prior, cls.admitted, cls.review = adapter.prepare(ROOT, cls.current)

    @classmethod
    def tearDownClass(cls):
        original.verify_unchanged(cls.admitted)

    def stage(self, root):
        for name, (raw, mode) in self.admitted.captured.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)

    def test_unchanged_admission_retains_actual_read_bind_and_terminal_sources(self):
        self.assertIs(type(self.admitted), original.Admission)
        self.assertEqual(adapter.pin(self.prior), original.ORIGINAL)
        self.assertEqual(adapter.pin(self.admitted.captured[original.HISTORY][0]),
                         adapter.NDU_HISTORY_PIN)
        self.assertEqual(adapter.pin(self.admitted.loaded[original.HISTORY][1][0]),
                         adapter.NDU_HISTORY_PIN)
        self.assertEqual(self.review['complete_physical_inputs'][original.HISTORY],
                         adapter.NDU_HISTORY_PIN)
        self.assertEqual(self.review['retained_comparison_inputs'][original.HISTORY],
                         original.HISTORY_PIN)
        self.assertEqual(self.review['retained_comparison_inputs'], {
            original.COMPONENT: original.CURRENT, original.HISTORY: original.HISTORY_PIN,
            original.FIXTURE: original.FIXTURE_PIN})
        self.assertTrue(self.review['current_history_reader_executed'])
        self.assertFalse(self.review['historical_reader_executed_as_current'])
        self.assertFalse(self.review['physical_capture_rewritten'])
        self.assertFalse(self.review['current_product_execution_qualified'])
        self.assertEqual(adapter.pin((ROOT / original.SOURCE).read_bytes()),
                         adapter.ORIGINAL_READER_PIN)
        self.assertEqual(sha256((ROOT / original.SOURCE).read_bytes()).hexdigest(),
                         'd4ae73f0e068366cac458f155b40dfadb7afe7ca4744dbe732a2e916eea7d14a')
        original.verify_unchanged(self.admitted)
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in (adapter.SELF, 'tests/test_hia_component_ndu_reader_source.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)

    def test_unknown_physical_reader_adapter_authority_or_argument_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            adapter.prepare(root, self.current)
            for name in (original.SOURCE, original.HISTORY, original.FIXTURE,
                         adapter.SELF, history.STORE_TEST_ENTRY_READER_NDU_FIXTURE,
                         history.ENGINE):
                with self.subTest(path=name):
                    target = root / name
                    raw = target.read_bytes()
                    target.write_bytes(raw + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            adapter.prepare(root, self.current)
                    finally:
                        target.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'complete current component source'):
                adapter.prepare(root, self.current + b'\n')

    def test_callback_cannot_replace_actual_history_with_the_old_comparison_bytes(self):
        from tests import hia_retained_caller_source_fixture as retained
        from tools import hia_frozen_component_sources as engine
        prior = retained._ndu_inventory_reader_predecessor(
            original.HISTORY, (ROOT / original.HISTORY).read_bytes(), engine)
        self.assertEqual(adapter.pin(prior), original.HISTORY_PIN)
        def take(path):
            return prior if path == ROOT / original.HISTORY else path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'capture differs from its physical source'):
            adapter.prepare(ROOT, self.current, take=take)

    def test_late_current_source_change_and_capture_alias_change_fail_original_terminal_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            armed = False
            target = root / original.HISTORY
            before = target.read_bytes()
            def take(path):
                raw = path.read_bytes()
                if armed and path == root / history.ENGINE:
                    target.write_bytes(before + b'\n')
                return raw
            _, state, _ = adapter.prepare(root, self.current, take=take)
            armed = True
            try:
                with self.assertRaisesRegex(ValueError, 'terminal (callback|readback)'):
                    original.verify_unchanged(state)
            finally:
                armed = False
                target.write_bytes(before)
            original.verify_unchanged(state)
            state.captured[original.HISTORY] = (before + b'\n',
                                                state.captured[original.HISTORY][1])
            with self.assertRaisesRegex(ValueError, 'capture aliases changed'):
                original.verify_unchanged(state)

    def test_materialized_component_view_preserves_current_capture_and_freezes_review(self):
        names = tuple(dict.fromkeys((*history.RETAINED_STORE_CURRENT,
                 *history.UNIFIED393_CURRENT, original.COMPONENT,
                 original.HISTORY, original.SOURCE, adapter.SELF)))
        for mutate in (False, True):
            reached = False
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as temporary:
                def consume():
                    nonlocal reached
                    with history.original_source_view(
                            ROOT, Path(temporary) / 'view', names,
                            project_store_sources=True) as (view, review, captured):
                        self.assertEqual(adapter.pin((view / original.COMPONENT).read_bytes()),
                                         original.ORIGINAL)
                        self.assertEqual(adapter.pin(captured.captures[original.HISTORY]),
                                         adapter.NDU_HISTORY_PIN)
                        self.assertEqual(adapter.pin((view / original.HISTORY).read_bytes()),
                                         adapter.NDU_HISTORY_PIN)
                        component = review['retained_original_component_reader_history']
                        self.assertEqual(component['current_ndu_comparison']
                                         ['retained_comparison_inputs'][original.HISTORY],
                                         original.HISTORY_PIN)
                        reached = True
                        if mutate:
                            component['current_ndu_comparison']['physical_capture_rewritten'] = True
                    self.assertTrue(review['terminal_reread_identical'])
                if mutate:
                    with self.assertRaisesRegex(ValueError, 'component reader review changed'):
                        consume()
                else:
                    consume()
                self.assertTrue(reached)
