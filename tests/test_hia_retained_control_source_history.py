"""Exact source-pair, physical custody and negative controls for retained gates."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_retained_control_source_history as subject

ROOT = Path(subject.__file__).resolve().parents[1]


class RetainedControlSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = {}
        cls.originals = {}
        for group, names in subject.GROUPS.items():
            supplied = {name: (ROOT / name).read_bytes() for name in names}
            prior, history = subject.prepare(ROOT, group, supplied)
            cls.inputs[group] = dict(history['captures'])
            cls.originals.update(prior)
            subject.verify_unchanged(history)

    def stage(self, group):
        directory = tempfile.TemporaryDirectory(prefix='hia-retained-control-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        for name, raw in self.inputs[group].items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        return root

    def admit(self, root, group, **kwargs):
        supplied = {name: (root / name).read_bytes() for name in subject.GROUPS[group]}
        return subject.prepare(root, group, supplied, **kwargs)

    def test_three_complete_git_sources_restore_the_unchanged_original_fixture_pins(self):
        for group, names in subject.GROUPS.items():
            with self.subTest(group=group):
                root = self.stage(group)
                prior, history = self.admit(root, group)
                self.assertEqual({name: subject.pin(raw) for name, raw in prior.items()},
                                 {name: subject.PRIOR[name] for name in names})
                self.assertEqual(prior, {name: self.originals[name] for name in names})
                proof = history['review']
                self.assertEqual(proof['selected_group'], group)
                self.assertEqual(proof['complete_current'], {name: subject.CURRENT[name] for name in names})
                self.assertTrue(proof['complete_inverse_and_forward_replay_verified'])
                self.assertTrue(proof['original_assertions_and_budgets_preserved'])
                self.assertFalse(proof['restored_sources_executed'])
                self.assertFalse(proof['physical_capture_rewritten'])
                self.assertFalse(proof['current_product_execution_qualified'])
                self.assertFalse(proof['whole_native_delivery_qualified'])
                self.assertEqual(history['captures'], self.inputs[group])
                subject.verify_unchanged(history)

    def test_every_current_source_and_authority_is_required_at_the_explicit_root(self):
        for group, inputs in self.inputs.items():
            for name in inputs:
                with self.subTest(group=group, missing=name):
                    root = self.stage(group)
                    (root / name).unlink()
                    with self.assertRaises((ValueError, OSError)):
                        self.admit(root, group)

    def test_every_source_fixture_reader_and_engine_rejects_complete_byte_mutation(self):
        for group, inputs in self.inputs.items():
            for name, raw in inputs.items():
                with self.subTest(group=group, altered=name):
                    root = self.stage(group)
                    (root / name).write_bytes(raw + b'\n# unknown source mutation\n')
                    with self.assertRaises(ValueError):
                        self.admit(root, group)

    def test_argument_must_equal_the_selected_physical_source(self):
        for group, names in subject.GROUPS.items():
            root = self.stage(group)
            for name in names:
                with self.subTest(group=group, path=name), self.assertRaises(ValueError):
                    subject.prepare(root, group, {name: (root / name).read_bytes() + b'\n'})

    def test_cli_requires_both_complete_current_sources_and_rejects_mixed_old_new(self):
        group = 'cli-word-catalog'
        for name in subject.GROUPS[group]:
            with self.subTest(path=name):
                root = self.stage(group)
                (root / name).write_bytes(self.originals[name])
                with self.assertRaisesRegex(ValueError, 'unknown, mixed or not physical'):
                    self.admit(root, group)

    def test_unknown_or_mixed_group_has_no_source_exception(self):
        for group in ('unknown', 'artifact-terminal'):
            root = self.stage('artifact-terminal')
            with self.subTest(group=group), self.assertRaises(ValueError):
                subject.prepare(root, group, {'hepta/hia_schema.py': b'unknown'})

    def test_capture_callback_cannot_replace_actual_source_bytes(self):
        group = 'cli-word-catalog'
        root = self.stage(group)
        target = root / subject.GROUPS[group][0]
        def take(path):
            raw = path.read_bytes()
            return raw + b'\n' if path == target else raw
        with self.assertRaisesRegex(ValueError, 'actual physical source'):
            self.admit(root, group, take=take)

    def test_terminal_reread_rejects_each_late_physical_source_or_authority_change(self):
        for group, inputs in self.inputs.items():
            for name, raw in inputs.items():
                with self.subTest(group=group, path=name):
                    root = self.stage(group)
                    _, history = self.admit(root, group)
                    (root / name).write_bytes(raw + b'\n')
                    with self.assertRaises(ValueError):
                        subject.verify_unchanged(history)

    def test_a_late_callback_cannot_hide_drift_in_an_earlier_read(self):
        group = 'artifact-terminal'
        root = self.stage(group)
        armed = [False]
        first = root / subject.SELF
        last = root / subject.GROUPS[group][-1]
        def take(path):
            raw = path.read_bytes()
            if armed[0] and path == last:
                first.write_bytes(first.read_bytes() + b'\n')
            return raw
        _, history = self.admit(root, group, take=take)
        armed[0] = True
        with self.assertRaisesRegex(ValueError, 'final physical read'):
            subject.verify_unchanged(history)

    def test_terminal_mode_change_is_not_a_same_byte_source(self):
        group = 'artifact-terminal'
        root = self.stage(group)
        _, history = self.admit(root, group)
        path = root / subject.GROUPS[group][0]
        path.chmod(path.stat().st_mode ^ 0o100)
        with self.assertRaisesRegex(ValueError, 'mode changed'):
            subject.verify_unchanged(history)

    def test_symlink_and_hardlink_inputs_cannot_borrow_a_valid_external_source(self):
        group = 'artifact-terminal'
        name = subject.GROUPS[group][0]
        for kind in ('file-symlink', 'parent-symlink', 'hardlink'):
            with self.subTest(kind=kind):
                root = self.stage(group)
                path = root / name
                if kind == 'parent-symlink':
                    outside = root / 'outside-hepta'
                    path.parent.rename(outside)
                    path.parent.symlink_to(outside, target_is_directory=True)
                else:
                    outside = root / 'outside.py'
                    path.rename(outside)
                    if kind == 'file-symlink':
                        path.symlink_to(outside)
                    else:
                        os.link(outside, path)
                with self.assertRaises((ValueError, OSError)):
                    self.admit(root, group)

    def test_mutable_capture_view_and_report_cannot_grant_a_new_identity(self):
        group = 'artifact-terminal'
        name = subject.GROUPS[group][0]
        for target in ('capture', 'view', 'review', 'state-alias'):
            with self.subTest(target=target):
                root = self.stage(group)
                _, history = self.admit(root, group)
                if target == 'capture':
                    history['captures'][name] += b'\n'
                elif target == 'view':
                    history['_state'].views[name] += b'\n'
                elif target == 'review':
                    history['review']['current_product_execution_qualified'] = True
                else:
                    history['captures'] = dict(history['captures'])
                with self.assertRaises(ValueError):
                    subject.verify_unchanged(history)


if __name__ == '__main__':
    unittest.main()
