"""Journal successor custody and unchanged original cold caller controls."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_caller_view_source_history as legacy
from tools import hia_journal_caller_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class JournalCallerSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = tuple(dict.fromkeys((
            *history.CURRENT, *legacy.CURRENT, history.SELF, history.FIXTURE,
            history.DISPATCHER, history.ENGINE, history.COLD_READER,
            *history.AUTHORITIES, legacy.FIXTURE, legacy.PREVIOUS_FIXTURE)))
        cls.actual = {name: (ROOT / name).read_bytes() for name in cls.names}
        cls.modes = {name: stat.S_IMODE((ROOT / name).stat().st_mode) for name in cls.names}
        from tools import hia_frozen_component_sources as inverse
        records = json.loads(cls.actual[history.FIXTURE])['files']
        cls.prior = {name: inverse.history_inverse(cls.actual[name], records[name], expected)
                     for name, expected in history.PRIOR.items()}

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-journal-source-history-') as directory:
            root = Path(directory)
            for name, raw in self.actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(self.modes[name])
            yield root

    def supplied(self, root):
        return {name: (root / name).read_bytes() for name in history.CURRENT}

    def test_complete_two_sources_and_lazy_original_caller_views_replay_exactly(self):
        with self.tree() as root:
            current = self.supplied(root)
            projected, proof = legacy.prepare(root, current)
            self.assertEqual(projected, self.prior)
            self.assertEqual({name: history.pin(raw) for name, raw in projected.items()}, history.PRIOR)
            for name in legacy.CURRENT:
                self.assertEqual(history.pin(proof['prior_take'](root / name)), legacy.PRIOR[name])
            legacy.verify_unchanged(proof)
            for name, raw in self.actual.items():
                self.assertEqual((root / name).read_bytes(), raw)
            review = proof['review']
            self.assertTrue(review['terminal_reread_identical'])
            self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
            self.assertFalse(review['prior_projection_is_physical_source'])
            self.assertFalse(review['physical_capture_rewritten'])
            self.assertFalse(review['current_product_execution_qualified'])
            self.assertFalse(review['whole_native_stack_qualified'])
            self.assertEqual(review['original_caller_view']['authority'],
                             {'path': legacy.FIXTURE, **legacy.FIXTURE_PIN})
            self.assertEqual(review['original_caller_view']['original_authority'],
                             {'path': legacy.PREVIOUS_FIXTURE, **legacy.PREVIOUS_FIXTURE_PIN})

    def test_every_unknown_truncated_and_single_reverted_member_refuses_the_pair(self):
        for name in history.CURRENT:
            raw = self.actual[name]
            changes = {'extra-byte': raw + b'\n', 'truncated': raw[:-1],
                       'same-length': bytes([raw[0] ^ 1]) + raw[1:],
                       'single-reverted': self.prior[name]}
            for label, changed in changes.items():
                with self.subTest(path=name, fault=label), self.tree() as root:
                    (root / name).write_bytes(changed)
                    with self.assertRaises(ValueError):
                        legacy.prepare(root, self.supplied(root))

    def test_complete_prior_and_unknown_inputs_borrow_no_journal_authority(self):
        def forbidden(path):
            self.fail('an unselected source read a new Journal authority')
        for supplied in (self.prior, {'unlisted.py': b'unknown'},
                         {next(iter(history.CURRENT)): b'unreviewed'}):
            with self.subTest(inputs=tuple(supplied)):
                self.assertEqual(history.prepare(ROOT, supplied, take=forbidden), (supplied, None))
                self.assertEqual(legacy.prepare(ROOT, supplied, take=forbidden), (supplied, None))

    def test_original_and_new_authorities_must_exist_and_match_complete_bytes(self):
        dependencies = (history.SELF, history.FIXTURE, history.DISPATCHER,
                        history.ENGINE, history.COLD_READER, *history.AUTHORITIES,
                        legacy.FIXTURE, legacy.PREVIOUS_FIXTURE)
        for name in dependencies:
            for missing in (False, True):
                with self.subTest(path=name, missing=missing), self.tree() as root:
                    path = root / name
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.actual[name] + b'\n')
                    with self.assertRaises((ValueError, OSError)):
                        legacy.prepare(root, self.supplied(root))

    def test_each_physical_capture_and_its_mode_remain_bound_at_terminal(self):
        for name in self.names:
            for mode_only in (False, True):
                with self.subTest(path=name, mode_only=mode_only), self.tree() as root:
                    _, proof = legacy.prepare(root, self.supplied(root))
                    path = root / name
                    if mode_only:
                        path.chmod(self.modes[name] ^ 0o100)
                    else:
                        path.write_bytes(self.actual[name] + b'\n')
                    with self.assertRaises(ValueError):
                        legacy.verify_unchanged(proof)

    def test_prior_arguments_and_public_state_rewrites_cannot_replace_physical_sources(self):
        with self.tree() as root:
            supplied = self.supplied(root)
            supplied[next(iter(history.CURRENT))] = self.prior[next(iter(history.CURRENT))]
            with self.assertRaises(ValueError):
                legacy.prepare(root, supplied)
        faults = ('capture', 'predecessor', 'review', 'current-pin', 'physical-take')
        for fault in faults:
            with self.subTest(fault=fault), self.tree() as root:
                name = next(iter(history.CURRENT))
                if fault == 'physical-take':
                    def take(path):
                        raw = path.read_bytes()
                        return self.prior[name] if path == root / name else raw
                    with self.assertRaises(ValueError):
                        history.prepare(root, self.supplied(root), take=take)
                    continue
                _, proof = legacy.prepare(root, self.supplied(root))
                if fault == 'capture':
                    proof['captures'][name] = b'forged physical bytes'
                elif fault == 'predecessor':
                    proof['_state'].views[name] = b'forged predecessor'
                elif fault == 'review':
                    proof['review']['whole_native_stack_qualified'] = True
                else:
                    proof['review']['complete_current'][name]['sha256'] = '0' * 64
                with self.assertRaises(ValueError):
                    legacy.verify_unchanged(proof)
                self.assertEqual(history.CURRENT[name], history.pin(self.actual[name]))

    def test_last_take_cannot_rewrite_an_already_read_source(self):
        with self.tree() as root:
            armed, calls, selected = [False], [0], [None]
            target = next(iter(history.CURRENT))
            def take(path):
                raw = path.read_bytes()
                if armed[0] and path == root / selected[0]:
                    calls[0] += 1
                    if calls[0] == 2:
                        (root / target).write_bytes(self.actual[target] + b'\n')
                return raw
            _, proof = history.prepare(root, self.supplied(root), take=take)
            selected[0] = tuple(proof['_state']._initial)[-1]
            self.assertIn(selected[0], proof['_state'].legacy['captures'])
            self.assertNotEqual(selected[0], target)
            armed[0] = True
            with self.assertRaisesRegex(ValueError, 'changed after final take'):
                history.verify_unchanged(proof)
            self.assertEqual(calls[0], 2)

    def test_explicit_domains_path_boundaries_and_owned_files_are_preserved(self):
        with self.tree() as root:
            supplied = self.supplied(root)
            name = next(iter(legacy.CURRENT))
            supplied[name] = self.actual[name]
            with self.assertRaisesRegex(ValueError, 'separate explicit history domain'):
                legacy.prepare(root, supplied)
            _, proof = legacy.prepare(root, self.supplied(root))
            with self.assertRaises(ValueError):
                proof['prior_take'](root / '..' / 'elsewhere.py')
        for fault in ('symlink', 'hardlink'):
            with self.subTest(fault=fault), self.tree() as root:
                name = next(iter(history.CURRENT))
                path = root / name
                retained = root / 'retained.py'
                path.rename(retained)
                if fault == 'symlink':
                    path.symlink_to(retained)
                else:
                    os.link(retained, path)
                with self.assertRaises(ValueError):
                    legacy.prepare(root, self.supplied(root))


class JournalNativeColdCallerHistoryTests(unittest.TestCase):
    """Exercise the two Journal callers through their unchanged cold reader."""
    @classmethod
    def setUpClass(cls):
        from tools import hia_native_cold_caller_history as cold
        cls.cold = cold
        cls.cold_prior, proof, cold_proof = cls.admit(ROOT)
        cls.actual = dict(proof['captures'])
        cls.modes = {name: stat.S_IMODE((ROOT / name).stat().st_mode) for name in cls.actual}
        cls.prior = dict(proof['_state'].views)
        frozen = json.loads(cls.actual[cold.FIXTURE])['files']
        cls.original_pins = {name: frozen[name]['predecessor'] for name in history.CURRENT}
        if {name: history.pin(raw) for name, raw in cls.cold_prior.items()} != cls.original_pins:
            raise AssertionError('Journal caller did not reach both complete original cold sources')
        if set(cold_proof['review']['native_cold_caller_sources']) != set(history.CURRENT):
            raise AssertionError('Journal caller omitted one actual cold source relation')

    @classmethod
    def admit(cls, root, *, take=Path.read_bytes):
        supplied = {name: (root / name).read_bytes() for name in history.CURRENT}
        predecessors, proof = legacy.prepare(root, supplied, take=take)
        if proof is None:
            raise AssertionError('known current Journal callers lost their explicit source history')
        original, cold_proof = cls.cold.prepare(root, predecessors, take=proof['prior_take'])
        cls.cold.verify_unchanged(cold_proof)
        legacy.verify_unchanged(proof)
        return original, proof, cold_proof

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-journal-cold-consumer-') as directory:
            root = Path(directory)
            for name, raw in self.actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(self.modes[name])
            yield root

    def test_both_complete_journal_callers_reach_the_actual_original_cold_reader(self):
        with self.tree() as root:
            original, proof, cold_proof = self.admit(root)
            self.assertEqual(original, self.cold_prior)
            self.assertEqual({name: history.pin(raw) for name, raw in original.items()},
                             self.original_pins)
            for name in history.CURRENT:
                self.assertEqual(history.pin(proof['captures'][name]), history.CURRENT[name])
                self.assertEqual(cold_proof['captures'][name], self.prior[name])
                self.assertNotEqual(proof['captures'][name], cold_proof['captures'][name])
                row = cold_proof['review']['native_cold_caller_sources'][name]
                self.assertEqual(row['physical_current'], history.PRIOR[name])
                self.assertEqual(row['predecessor'], self.original_pins[name])
                self.assertTrue(row['complete_predecessor_restored'])
                self.assertTrue(row['complete_current_replayed'])
                self.assertFalse(row['whole_native_delivery_qualified'])
            self.assertEqual(proof['review']['complete_current'], history.CURRENT)
            self.assertTrue(proof['review']['terminal_reread_identical'])
            self.assertTrue(cold_proof['review']['terminal_reread_identical'])
            self.assertFalse(proof['review']['prior_projection_is_physical_source'])
            self.assertFalse(proof['review']['physical_capture_rewritten'])
            self.assertFalse(proof['review']['current_product_execution_qualified'])
            self.assertFalse(proof['review']['whole_native_stack_qualified'])
            self.assertEqual({name: (root / name).read_bytes() for name in self.actual}, self.actual)

    def test_unknown_truncated_and_reverted_listed_members_never_enter_the_cold_reader(self):
        for name in history.CURRENT:
            raw = self.actual[name]
            for changed in (raw + b'\n', raw[:-1], bytes([raw[0] ^ 1]) + raw[1:], self.prior[name]):
                with self.subTest(path=name, bytes=len(changed)), self.tree() as root:
                    (root / name).write_bytes(changed)
                    with patch.object(self.cold, 'prepare', wraps=self.cold.prepare) as entered:
                        with self.assertRaises((ValueError, OSError)):
                            self.admit(root)
                        entered.assert_not_called()

    def test_every_actual_cold_and_journal_input_remains_bound_at_terminal(self):
        for name in self.actual:
            with self.subTest(path=name), self.tree() as root:
                _, proof, cold_proof = self.admit(root)
                path = root / name
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    self.cold.verify_unchanged(cold_proof)
                    legacy.verify_unchanged(proof)
        # The original cold reader has already completed here. Its dependency
        # captures still cannot let the final callback hide an earlier mutation.
        with self.tree() as root:
            armed, calls, selected = [False], [0], [None]
            target = next(iter(history.CURRENT))
            def take(path):
                raw = path.read_bytes()
                if armed[0] and path == root / selected[0]:
                    calls[0] += 1
                    if calls[0] == 2:
                        (root / target).write_bytes(self.actual[target] + b'\n')
                return raw
            _, proof, cold_proof = self.admit(root, take=take)
            self.cold.verify_unchanged(cold_proof)
            selected[0] = tuple(proof['_state']._initial)[-1]
            self.assertIn(selected[0], proof['_state'].legacy['captures'])
            self.assertNotEqual(selected[0], target)
            armed[0] = True
            with self.assertRaisesRegex(ValueError, 'changed after final take'):
                legacy.verify_unchanged(proof)
            self.assertEqual(calls[0], 2)


if __name__ == '__main__':
    unittest.main()
