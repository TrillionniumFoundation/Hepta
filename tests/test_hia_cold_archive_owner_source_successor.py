"""Ordinary source checks; original archive control methods are only discovered."""
from contextlib import ExitStack, contextmanager
import ast
from pathlib import Path
import unittest
from unittest.mock import patch


@contextmanager
def no_execution():
    targets = ('subprocess.Popen', 'os.fork', 'os.forkpty', 'os.posix_spawn',
               'os.posix_spawnp', 'os.system', 'os.execv', 'os.execve', 'os.execvp',
               'os.execvpe', 'os.execl', 'os.execle', 'os.execlp', 'os.execlpe',
               'ctypes.CDLL', 'ctypes.PyDLL', 'mmap.mmap',
               'socket.socket.connect', 'socket.socket.connect_ex', 'socket.create_connection')
    with ExitStack() as stack:
        mocks = [stack.enter_context(patch(target, side_effect=AssertionError(
            'ordinary archive source test cannot dispatch: ' + target))) for target in targets]
        yield
        for mock in mocks:
            mock.assert_not_called()


with no_execution():
    from tools import hia_cold_archive_owner_source_successor as current


class ColdArchiveOwnerSourceSuccessorTests(unittest.TestCase):
    def setUp(self):
        self.guard = no_execution()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)

    def test_complete_owner_chain_preserves_every_policy_byte(self):
        capture = current.Capture()
        actual = capture.read(current.OWNER)
        old, versions = current.owner_predecessor(actual, capture)
        self.assertEqual([entry['bytes'] for entry in versions], [112301, 112318, 112299, 112044])
        self.assertEqual(versions[-1]['git_blob'], current.OWNER_ORIGINAL_BLOB)
        self.assertEqual(current._policy(actual), current._policy(old))
        self.assertEqual(len(current._policy(actual)), 65336)
        capture.verify()

    def test_both_readers_keep_actual_inputs_and_complete_policy_outputs(self):
        for kind in ('payload', 'window'):
            with self.subTest(reader=kind):
                (inputs, before, after), observation = current.bound_sources(kind, with_observation=True)
                self.assertEqual(inputs[current.OWNER], (current.ROOT / current.OWNER).read_bytes())
                self.assertEqual(current.pin(inputs[current.OWNER]), current.OWNER_CURRENT)
                self.assertEqual(observation['actual_owner']['bytes'], 112301)
                self.assertEqual(observation['historical_owner']['bytes'], 112044)
                self.assertTrue(observation['policy_bytes_equal_at_every_boundary'])
                self.assertIn(current.SELF, observation['additional_support'])
                self.assertIn(current.ENGINE, observation['additional_support'])
                self.assertEqual(set(inputs), set(observation['physical_sources']))
                self.assertFalse(set(inputs).intersection(observation['additional_support']))
                self.assertFalse(observation['physical_capture_rewritten'])
                self.assertFalse(observation['native_execution_claimed'])
                self.assertFalse(observation['whole_native_delivery_qualified'])
                self.assertTrue(before and after)

    def test_all_original_classes_and_methods_remain_discoverable(self):
        counts = {}
        for kind, (name, expected, names) in current.TEST_MODULES.items():
            raw = (current.ROOT / name).read_bytes()
            self.assertEqual(current.pin(raw), expected)
            original = {node.name: sorted(child.name for child in node.body
                        if isinstance(child, ast.FunctionDef) and child.name.startswith('test_'))
                        for node in ast.parse(raw).body if isinstance(node, ast.ClassDef) and node.name in names}
            selected = current.test_scope(kind)
            self.assertEqual(set(selected), set(names))
            for class_name, test_class in selected.items():
                methods = unittest.defaultTestLoader.getTestCaseNames(test_class)
                self.assertEqual(methods, original[class_name])
                counts[class_name] = len(methods)
        self.assertEqual(counts, {'ColdArchivePayloadTests': 17, 'ColdArchiveLZWordTests': 13,
                                 'ColdArchiveWindowTests': 12, 'ColdArchiveReadWorkerTests': 6})
        self.assertEqual(sum(counts.values()), 48)

    def test_workflow_changes_only_the_explicit_complete_source_selection(self):
        raw = (current.ROOT / current.WORKFLOW).read_bytes()
        old = current.workflow_predecessor(raw)
        self.assertEqual(current.pin(old), current.WORKFLOW_PRIOR)
        self.assertIn(b'tests.test_hia_native_default_retained_controls', raw)
        self.assertIn(b'tools/qualify_hia_native_default_retained_controls.py', raw)
        self.assertIn(b'timeout-minutes: 15', raw)
        self.assertIn(b'setuptools==78.1.1', raw)


if __name__ == '__main__':
    unittest.main()
