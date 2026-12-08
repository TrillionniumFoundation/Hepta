"""A selected current pair needs the complete thirteen-source data relation."""
from pathlib import Path
import json
import tempfile
import unittest

from tests import hia_retained_solver_contract_data as subject
from tools import hia_additive_caller_gate_history as gates

ROOT = Path(__file__).resolve().parents[1]


class RetainedAdditiveGateDataTests(unittest.TestCase):
    def endpoints(self):
        return {name: {'bytes': value[0], 'sha256': value[1]} for name, value in (
            ('expected_prior', subject.PRIOR), ('expected_proof', subject.PROOF_PRIOR),
            ('expected_tools', subject.TOOLS_PRIOR))}

    def captured(self, root):
        return {name: subject._physical(root / name) for name in
                (subject.CONTRACT, subject.PROOF, subject.TOOLS, *subject.GATE_PRIOR)}

    def stage(self, *, current=False):
        temporary = tempfile.TemporaryDirectory(prefix='hia-retained-gate-data-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        sources = {name: subject._physical(ROOT / name) for name in
                   (*subject.INPUTS, gates.SELF, gates.FIXTURE, *gates.SOURCES)}
        from tools import hia_merge_source_history as merged
        from tools import hia_current_source_generation as generation
        if current:
            for name in (merged.SELF, merged.FIXTURE, generation.SELF):
                sources[name] = subject._physical(ROOT / name)
        else:
            authority = json.loads(sources[gates.FIXTURE][0])['files']
            expected = {name: row['current'] for name, row in authority.items()}
            projected, custody = merged.source_predecessors(
                ROOT, {name: sources[name][0] for name in gates.SOURCES}, expected)
            for name, raw in projected.items():
                sources[name] = (raw, sources[name][1])
            merged.verify_source_predecessors(custody)
        for name, (raw, mode) in sources.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    def test_actual_pair_keeps_current_capture_and_admits_every_physical_gate(self):
        captured = self.captured(ROOT)
        original = dict(captured)
        with subject.prepare(ROOT, captured, **self.endpoints()) as state:
            self.assertEqual(captured, original)
            self.assertEqual(state.original, original)
            self.assertEqual({name: subject.pin(state.sources[name][0])
                              for name in subject.GATE_PRIOR}, subject.GATE_PRIOR)
            self.assertEqual({name: subject.pin(state.physical[name][0])
                              for name in subject.GATE_CURRENT}, subject.GATE_CURRENT)
            for name in (gates.SELF, gates.FIXTURE, *gates.SOURCES):
                self.assertEqual(state.physical[name], subject._physical(ROOT / name))
            review = state.report['additive_gate_source_data']
            relation = review['complete_source_relation']
            self.assertEqual(len(relation['complete_physical_sources']), 13)
            self.assertEqual(set(relation['complete_physical_sources']), set(gates.SOURCES))
            self.assertTrue(relation['complete_inverse_and_forward_replay_verified'])
            self.assertFalse(review['physical_capture_rewritten'])
            self.assertFalse(review['current_product_execution_qualified'])
        self.assertEqual(captured, original)
        for name, expected in captured.items():
            self.assertEqual(subject._physical(ROOT / name), expected)
        from tools.hia_selfhost_contract import SOURCE_FILES
        self.assertEqual(SOURCE_FILES.count('tests/test_hia_retained_additive_gate_data.py'), 1)

    def test_known_old_pair_is_data_only_and_partial_mixed_or_unknown_pairs_are_refused(self):
        root = self.stage()
        current = self.captured(root)
        prior, _ = gates.prepare(root, subject.GATE_PRIOR)
        for name, raw in prior.items():
            (root / name).write_bytes(raw)
        old = self.captured(root)
        with subject.prepare(root, old, **self.endpoints()) as state:
            self.assertIsNone(state.gate_state)
            self.assertEqual(state.report['additive_gate_source_data']['scope'],
                             'EXACT_RETAINED_GATE_PAIR_DATA')
            for name in subject.GATE_PRIOR:
                self.assertEqual(state.sources[name], old[name])
        first = next(iter(subject.GATE_PRIOR))
        (root / first).write_bytes(current[first][0])
        with self.assertRaisesRegex(ValueError, 'pair is mixed or unreviewed'):
            with subject.prepare(root, self.captured(root), **self.endpoints()):
                self.fail('a mixed pair obtained a fixture')
        for name in subject.GATE_PRIOR:
            (root / name).write_bytes(current[name][0])
        incomplete = self.captured(root)
        del incomplete[first]
        with self.assertRaisesRegex(ValueError, 'complete selected pair'):
            with subject.prepare(root, incomplete, **self.endpoints()):
                self.fail('a partial pair obtained a fixture')
        (root / first).write_bytes(current[first][0] + b'\n')
        with self.assertRaisesRegex(ValueError, 'pair is mixed or unreviewed'):
            with subject.prepare(root, self.captured(root), **self.endpoints()):
                self.fail('an unknown pair obtained a fixture')

    def test_all_thirteen_sources_authorities_and_detached_relation_are_bound(self):
        for name in (gates.SELF, gates.FIXTURE, *gates.SOURCES):
            with self.subTest(path=name):
                root = self.stage()
                captured = self.captured(root)
                reached = False
                with self.assertRaises(ValueError):
                    with subject.prepare(root, captured, **self.endpoints()):
                        reached = True
                        path = root / name
                        path.write_bytes(path.read_bytes() + b'\n')
                self.assertTrue(reached)
        root = self.stage()
        unselected = root / gates.SOURCES[-1]
        unselected.write_bytes(unselected.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'mixed or unreviewed'):
            with subject.prepare(root, self.captured(root), **self.endpoints()):
                self.fail('an unreviewed unselected gate was ignored')
        root = self.stage()
        with self.assertRaisesRegex(ValueError, 'captured or detached data map changed'):
            with subject.prepare(root, self.captured(root), **self.endpoints()) as state:
                state.gate_state['prior_sources'][gates.SOURCES[-1]] += b'\n'

    def test_last_nested_callback_cannot_change_an_earlier_gate_after_its_final_callback(self):
        root = self.stage()
        captured = self.captured(root)
        target = root / next(iter(subject.GATE_PRIOR))
        trigger = root / gates.SOURCES[-1]
        before = target.read_bytes()
        armed, calls = False, 0
        def take(path):
            nonlocal calls
            raw = path.read_bytes()
            if armed and path == trigger:
                calls += 1
                if calls == 2:
                    target.write_bytes(before + b'\n')
            return raw
        try:
            with self.assertRaisesRegex(ValueError, 'terminal physical input differs'):
                with subject.prepare(root, captured, take=take, **self.endpoints()):
                    armed = True
            self.assertEqual(calls, 2)
        finally:
            armed = False
            target.write_bytes(before)

    def test_merged_complete_group_keeps_actual_custody_and_private_fixed_reader(self):
        root = self.stage(current=True)
        before = {name: subject._physical(root / name) for name in gates.SOURCES}
        with subject.prepare(root, self.captured(root), **self.endpoints()) as state:
            self.assertIsNotNone(state.gate_projection)
            private = state.gate_root
            self.assertNotEqual(private, root)
            self.assertEqual(state.gate_state['capture'].root, private)
            authority = json.loads((root / gates.FIXTURE).read_bytes())['files']
            for name in gates.SOURCES:
                self.assertEqual(state.physical[name], before[name])
                self.assertEqual(subject.pin((private / name).read_bytes()),
                                 (authority[name]['current']['bytes'],
                                  authority[name]['current']['sha256']))
            review = state.report['additive_gate_source_data']
            self.assertEqual(review['merged_source_data']['scope'],
                             'EXPLICIT_MERGED_SOURCE_FILE_DATA_ONLY')
            self.assertFalse(review['current_product_execution_qualified'])
        self.assertFalse(private.exists())
        self.assertEqual(before, {name: subject._physical(root / name) for name in gates.SOURCES})

    def test_merged_private_view_inventory_and_owner_changes_are_rejected(self):
        for change in ('bytes', 'extra', 'symlink', 'owner'):
            with self.subTest(change=change):
                root = self.stage(current=True)
                with self.assertRaises(ValueError):
                    with subject.prepare(root, self.captured(root), **self.endpoints()) as state:
                        private = state.gate_root
                        target = private / gates.SOURCES[-1]
                        if change == 'bytes':
                            target.write_bytes(target.read_bytes() + b'\n')
                        elif change == 'extra':
                            (private / 'extra.py').write_bytes(b'pass\n')
                        elif change == 'symlink':
                            target.unlink()
                            target.symlink_to(root / gates.SOURCES[-1])
                        else:
                            state.gate_projection = None
                self.assertFalse(private.exists())

    def test_merged_source_authorities_and_late_actual_mutation_are_rejected(self):
        from tools import hia_merge_source_history as merged
        from tools import hia_current_source_generation as generation
        for name in (merged.SELF, merged.FIXTURE, generation.SELF, gates.SOURCES[-1]):
            with self.subTest(path=name):
                root = self.stage(current=True)
                with self.assertRaises(ValueError):
                    with subject.prepare(root, self.captured(root), **self.endpoints()):
                        path = root / name
                        path.write_bytes(path.read_bytes() + b'\n')
        root = self.stage(current=True)
        armed = False
        target = root / gates.SOURCES[-1]
        trigger = root / merged.FIXTURE
        before = target.read_bytes()
        def take(path):
            raw = path.read_bytes()
            if armed and path == trigger:
                target.write_bytes(before + b'\n')
            return raw
        with self.assertRaises(ValueError):
            with subject.prepare(root, self.captured(root), take=take, **self.endpoints()):
                armed = True


if __name__ == '__main__':
    unittest.main()
