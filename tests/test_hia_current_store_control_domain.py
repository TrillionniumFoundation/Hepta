"""Current physical Store custody and retained comparisons; no native qualification."""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_store_control_domain as current
from tools import hia_current_store_source_history as retained
from tools import hia_evaluation_cold_source_history as cold
from tools import hia_frozen_component_sources as frozen

ROOT = Path(__file__).resolve().parents[1]


class CurrentStoreControlDomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = {name: (ROOT / name).read_bytes() for name in frozen.CURRENT}
        cls.restored, cls.proof = current.restore(cls.actual, root=ROOT)
        current.verify_unchanged(cls.proof)
        cls.state = cls.proof['current_store_control_domain']

    def copy_root(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-store-domain-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name, raw in self.state.captures.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        return root

    def state_at(self, root):
        return current.prepare(root, {name: (root / name).read_bytes() for name in frozen.CURRENT})

    def test_complete_physical_group_replays_all_retained_readers(self):
        self.assertEqual({name: current.pin(self.restored[name]) for name in frozen.CURRENT}, frozen.PREDECESSORS)
        self.assertEqual(self.proof['review']['complete_current'],
                         {name: current.pin(raw) for name, raw in self.actual.items()})
        self.assertEqual(self.state.captures[current.SERVICE], self.actual[current.SERVICE])
        self.assertNotEqual(self.state.prior_take(ROOT / current.SERVICE), self.actual[current.SERVICE])
        self.assertTrue(self.proof['review']['terminal_reread_identical'])
        for key, expected in current.QUALIFICATION.items():
            self.assertIs(self.proof['review'][key], expected)

    def test_complete_fixed_relation_preserves_all_five_evaluation_functions(self):
        review = self.state.review()
        self.assertEqual(len(review['unchanged_definitions']), 5)
        previous = self.state.prior_take(ROOT / current.SERVICE)
        for name, expected in review['unchanged_definitions'].items():
            with self.subTest(definition=name):
                before = current.definition(previous, name)
                self.assertEqual(before, current.definition(self.actual[current.SERVICE], name))
                self.assertEqual(current.pin(before), expected)

    def test_original_readers_still_refuse_the_unreviewed_current_group(self):
        with self.assertRaises(ValueError):
            retained.restore(self.actual, root=ROOT)
        with self.assertRaises(ValueError):
            cold.prepare(ROOT, {name: self.actual[name] for name in cold.CURRENT})
        with self.assertRaises(ValueError):
            frozen.restore(self.actual, root=ROOT)

    def test_any_changed_complete_source_or_authority_is_rejected(self):
        names = [*self.state._spec['current'], *self.state._spec['context'],
                 *self.state._spec['readers'], *self.state._spec['authorities'], current.FIXTURE]
        for name in names:
            with self.subTest(path=name):
                root = self.copy_root()
                target = root / name
                target.write_bytes(target.read_bytes() + b'\n')
                with self.assertRaises((ValueError, OSError)):
                    current.restore({path: (root / path).read_bytes() for path in frozen.CURRENT}, root=root)

    def test_callback_cannot_substitute_prior_bytes_for_actual_source(self):
        root = self.copy_root()
        prior = self.state.prior_take(ROOT / current.SERVICE)
        def false_take(path):
            return prior if path == root / current.SERVICE else path.read_bytes()
        with self.assertRaises(ValueError):
            current.prepare(root, {current.SERVICE: (root / current.SERVICE).read_bytes()}, take=false_take)
        with self.assertRaises(ValueError):
            current.prepare(root, {current.SERVICE: prior})

    def test_terminal_checks_detect_content_inode_and_mode_changes(self):
        for change in ('content', 'inode', 'mode'):
            with self.subTest(change=change):
                root = self.copy_root()
                state = self.state_at(root)
                target = root / 'hepta/hia_evaluation_native.py'
                if change == 'content':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif change == 'inode':
                    replacement = target.with_suffix('.replacement')
                    replacement.write_bytes(target.read_bytes())
                    replacement.replace(target)
                else:
                    target.chmod(target.stat().st_mode ^ 0o100)
                with self.assertRaises(ValueError):
                    state.verify()

    def test_callback_cannot_modify_a_previously_checked_source(self):
        root = self.copy_root()
        armed = False
        target = root / 'hepta/hia_evaluation_native.py'
        def mutating_take(path):
            nonlocal armed
            value = path.read_bytes()
            if armed and path.name == 'hia_evaluation_native_cold_history_v1.json':
                target.write_bytes(target.read_bytes() + b'\n')
                armed = False
            return value
        state = current.prepare(root, {current.SERVICE: (root / current.SERVICE).read_bytes()}, take=mutating_take)
        armed = True
        with self.assertRaises(ValueError):
            state.verify()

    def test_fixed_relation_or_labelled_input_mutation_cannot_survive_terminal(self):
        for mutation in ('capture', 'comparison', 'specification', 'callback', 'root'):
            with self.subTest(mutation=mutation):
                root = self.copy_root()
                state = self.state_at(root)
                if mutation == 'capture':
                    state.captures[current.SERVICE] += b'\n'
                elif mutation == 'comparison':
                    state._prior[current.SERVICE] += b'\n'
                elif mutation == 'specification':
                    state._spec['qualification']['whole_native_stack_qualified'] = True
                elif mutation == 'callback':
                    state.take = lambda path: path.read_bytes()
                else:
                    state.root = root.parent
                with self.assertRaises(ValueError):
                    state.verify()

    def test_false_review_or_execution_qualification_is_rejected(self):
        for field in ('whole_native_stack_qualified', 'physical_capture_rewritten', 'complete_current'):
            with self.subTest(field=field):
                root = self.copy_root()
                _source, proof = current.restore(
                    {current.SERVICE: (root / current.SERVICE).read_bytes()}, root=root)
                proof['review'][field] = True
                with self.assertRaises(ValueError):
                    current.verify_unchanged(proof)

    def test_symlink_hardlink_and_path_escape_do_not_gain_physical_custody(self):
        for kind in ('symlink', 'hardlink', 'escape'):
            with self.subTest(kind=kind):
                root = self.copy_root()
                if kind == 'escape':
                    state = self.state_at(root)
                    with self.assertRaises(ValueError):
                        state.capture(root / '..' / 'outside')
                    continue
                target = root / 'hepta/hia_evaluation_native.py'
                original = target.with_suffix('.original')
                target.rename(original)
                if kind == 'symlink':
                    target.symlink_to(original)
                else:
                    os.link(original, target)
                with self.assertRaises((ValueError, OSError)):
                    self.state_at(root)


if __name__ == '__main__':
    unittest.main()
