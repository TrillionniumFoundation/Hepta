"""Fixed complete source relations for retained tests, without running callers."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_additive_caller_gate_history as history

ROOT = Path(__file__).resolve().parents[1]


class AdditiveCallerGateHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retained_source_review = cls.enterClassContext(retained_control_class(globals()))

    def stage(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-caller-gate-source-controls-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in (history.SELF, history.FIXTURE, *history.SOURCES):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        return root

    def test_all_thirteen_complete_git_predecessors_and_forward_replays(self):
        prior, state = history.prepare(ROOT, history.SOURCES)
        self.assertEqual(set(prior), set(history.SOURCES))
        relation = json.loads((ROOT / history.FIXTURE).read_bytes())
        self.assertEqual(len(prior), 13)
        for name, raw in prior.items():
            row = relation['files'][name]
            physical = (ROOT / name).read_bytes()
            self.assertEqual(history.pin(raw), row['original'])
            self.assertEqual(history.blob(raw), row['original_git_blob'])
            self.assertEqual(history.blob(physical), row['current_git_blob'])
            self.assertEqual(history._splice(raw, row['splices']), physical)
            self.assertEqual(state['prior_take'](ROOT / name), raw)
            self.assertEqual((ROOT / name).read_bytes(), physical)
        self.assertEqual(state['review']['authority'],
                         {'path': history.FIXTURE, **history.FIXTURE_PIN})
        self.assertTrue(state['review']['complete_inverse_and_forward_replay_verified'])
        for name in ('physical_capture_rewritten', 'prior_projection_is_physical_source',
                     'current_product_execution_qualified', 'whole_native_stack_qualified'):
            self.assertFalse(state['review'][name])
        history.verify_unchanged(state)

    def test_subset_still_checks_the_complete_group_and_fixed_legacy_group_is_data_only(self):
        root = self.stage()
        all_prior, _ = history.prepare(root, history.SOURCES)
        subset, state = history.prepare(root, history.SOURCES[:2])
        self.assertEqual(set(subset), set(history.SOURCES[:2]))
        self.assertEqual(set(state['review']['complete_physical_sources']), set(history.SOURCES))
        last = root / history.SOURCES[-1]
        last.write_bytes(last.read_bytes() + b'\n')
        with self.assertRaises(ValueError):
            history.prepare(root, history.SOURCES[:2])
        for name, raw in all_prior.items():
            (root / name).write_bytes(raw)
        self.assertEqual(history.prepare(root, history.SOURCES), ({}, None))
        self.assertEqual(history.prepare(root, ('tests/unrelated.py',)), ({}, None))

    def test_unknown_mixed_symlinked_sources_or_changed_authorities_are_refused(self):
        root = self.stage()
        prior, _ = history.prepare(root, history.SOURCES)
        for name in (history.SELF, history.FIXTURE, *history.SOURCES):
            path = root / name
            original = path.read_bytes()
            try:
                path.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    history.prepare(root, history.SOURCES)
            finally:
                path.write_bytes(original)
        first = root / history.SOURCES[0]
        physical = first.read_bytes()
        first.write_bytes(prior[history.SOURCES[0]])
        with self.assertRaises(ValueError):
            history.prepare(root, history.SOURCES)
        first.unlink()
        first.symlink_to(ROOT / history.SOURCES[0])
        with self.assertRaises(ValueError):
            history.prepare(root, history.SOURCES)
        first.unlink()
        first.write_bytes(physical)

    def test_every_physical_input_and_both_returned_data_views_are_reread(self):
        root = self.stage()
        _, state = history.prepare(root, history.SOURCES)
        for name in (history.SELF, history.FIXTURE, *history.SOURCES):
            path = root / name
            original = path.read_bytes()
            try:
                path.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    history.verify_unchanged(state)
            finally:
                path.write_bytes(original)
        saved = state['prior_sources'][history.SOURCES[0]]
        state['prior_sources'][history.SOURCES[0]] = saved + b'\n'
        with self.assertRaises(ValueError):
            state['prior_take'](root / history.SOURCES[0])
        with self.assertRaises(ValueError):
            history.verify_unchanged(state)
        state['prior_sources'][history.SOURCES[0]] = saved
        state['review']['physical_capture_rewritten'] = True
        with self.assertRaises(ValueError):
            history.verify_unchanged(state)
        state['review']['physical_capture_rewritten'] = False
        history.verify_unchanged(state)

    def test_splice_offsets_and_payloads_cannot_be_repaired_by_new_outer_metadata(self):
        relation = json.loads((ROOT / history.FIXTURE).read_bytes())
        name = history.SOURCES[0]
        current = (ROOT / name).read_bytes()
        rows = relation['files'][name]['splices']
        self.assertGreater(len(rows), 0)
        for change in ('offset', 'content', 'duplicate'):
            altered = deepcopy(rows)
            if change == 'offset':
                altered[0]['new_offset'] += 1
            elif change == 'content':
                altered[0]['new_hex'] += '00'
            else:
                altered.insert(0, deepcopy(altered[0]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                history._splice(current, altered, reverse=True)


from tests.test_hia_additive_caller_generation import (
    AdditiveCallerGenerationTests, retained_control_class)


if __name__ == '__main__':
    unittest.main()
