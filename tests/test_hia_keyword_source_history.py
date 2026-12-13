"""Counterexamples for the complete physical keyword historical source domain."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from tools import hia_keyword_source_history as history


class KeywordSourceHistoryTests(unittest.TestCase):
    def selection(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-keyword-history-', dir='/dev/shm')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in (history.SELF, history.CHILD, history.CODE_IDENTITY, history.FIXTURE, *history.SHARED_TESTS):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((history.ROOT / name).read_bytes())
            path.chmod(0o644)
        return history.SourceHistory(root)

    def test_complete_actual_commit_inputs_and_all_original_ids(self):
        selected = self.selection()
        self.assertEqual(len(selected.inputs), 66)
        self.assertEqual(len(selected.fixture['original_ordered_ids']), 17)
        self.assertEqual(len(selected.fixture['source_ordered_ids']), 13)
        blobs = history.git_members(selected.fixture['git'])
        for name, raw in selected.inputs.items():
            self.assertEqual(history.object_hash('blob', raw), blobs[name])
        for name in history.SHARED_TESTS:
            self.assertEqual(selected.inputs[name], (history.ROOT / name).read_bytes())
        self.assertTrue(all(value is False for value in selected.fixture['qualification'].values()))

    def test_corrupt_commit_and_directory_proofs_refuse_offline(self):
        selected = self.selection()
        changed = deepcopy(selected.fixture['git'])
        changed['commit_base64'] = 'Y2hhbmdlZA=='
        with self.assertRaises(ValueError):
            history.git_members(changed)
        changed = deepcopy(selected.fixture['git'])
        changed['trees'].pop(next(iter(changed['trees'])))
        with self.assertRaises(ValueError):
            history.git_members(changed)

    def test_same_bytes_leaf_replacement_is_not_the_original_input(self):
        selected = self.selection()
        path = selected.root / history.SHARED_TESTS[0]
        replacement = path.with_suffix('.replacement')
        replacement.write_bytes(path.read_bytes())
        replacement.chmod(0o644)
        replacement.replace(path)
        with self.assertRaises(ValueError):
            selected.verify()

    def test_same_bytes_parent_replacement_is_not_the_original_directory(self):
        selected = self.selection()
        original = selected.root / 'tests'
        moved = selected.root / 'old-tests'
        original.rename(moved)
        original.mkdir()
        for path in moved.rglob('*'):
            if path.is_file():
                target = original / path.relative_to(moved)
                target.parent.mkdir(parents=True, exist_ok=True)
                path.rename(target)
        with self.assertRaises(ValueError):
            selected.verify()

    def test_mode_change_and_restore_still_breaks_input_lifetime(self):
        selected = self.selection()
        path = selected.root / history.SHARED_TESTS[0]
        path.chmod(0o600)
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            selected.verify()

    def test_parent_symlink_is_refused_at_descriptor_traversal(self):
        selected = self.selection()
        original = selected.root / 'tests'
        moved = selected.root / 'saved-tests'
        original.rename(moved)
        original.symlink_to(moved, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            selected.verify()

    def test_decoded_historical_bytes_and_test_plan_are_not_mutable(self):
        selected = self.selection()
        name = history.SHARED_TESTS[0]
        selected.inputs[name] += b'\n'
        with self.assertRaises(ValueError):
            selected.verify()
        other = self.selection()
        other.fixture['original_ordered_ids'].pop()
        with self.assertRaises(ValueError):
            other.verify()

    def test_full_fixture_and_child_remain_in_terminal_custody(self):
        for name in (history.FIXTURE, history.CHILD):
            with self.subTest(path=name):
                selected = self.selection()
                path = selected.root / name
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    selected.verify()

    def test_complete_membership_includes_added_files_and_empty_directories(self):
        selected = self.selection()
        before = history.inventory(selected.root)
        (selected.root / 'extra').mkdir()
        self.assertNotEqual(history.inventory(selected.root), before)
        (selected.root / 'extra/payload').write_bytes(b'x')
        self.assertEqual(history.inventory(selected.root)['extra/payload'], 'file')
        (selected.root / 'redirect').symlink_to(selected.root / history.CHILD)
        with self.assertRaises(ValueError):
            history.inventory(selected.root)

    def test_loaded_reader_function_rebinding_is_rejected(self):
        selected = self.selection()
        original = history.git_members
        try:
            history.git_members = lambda proof: {}
            with self.assertRaises(ValueError):
                selected.verify()
        finally:
            history.git_members = original
        selected.verify()


if __name__ == '__main__':
    unittest.main()
