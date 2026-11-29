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


class JournalOriginalCallerTerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import qualify_hia_store_artifact_profile_callers as callers
        cls.callers = callers
        cls.original = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        evidence = []
        callers.admit_original_sources(ROOT, cls.original, terminal_evidence=evidence)
        if len(evidence) != 1 or evidence[0]['original_source_count'] != 18:
            raise AssertionError('Journal source control lost the original eighteen caller gate')
        cls.reference = evidence[0]
        cls.actual = {}
        for name, expected in cls.reference['captured_files'].items():
            raw = (ROOT / name).read_bytes()
            if history.pin(raw) != expected:
                raise AssertionError('original caller physical source changed: ' + name)
            cls.actual[name] = raw
        from tools import hia_frozen_component_sources as inverse
        rows = json.loads(cls.actual[history.FIXTURE])['files']
        cls.prior = {name: inverse.history_inverse(cls.actual[name], rows[name], expected)
                     for name, expected in history.PRIOR.items()}

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-journal-original-terminal-') as directory:
            root = Path(directory)
            for name, raw in self.actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_exact_journal_successors_reach_all_eighteen_original_callers(self):
        with self.tree() as root:
            evidence = []
            self.callers.admit_original_sources(root, self.original, terminal_evidence=evidence)
            self.assertEqual(len(evidence), 1)
            record = evidence[0]
            self.assertEqual(record['original_source_count'], 18)
            self.assertEqual(record['production_source_exceptions'], [])
            self.assertTrue(record['original_inventory_bytes_unchanged'])
            self.assertTrue(record['terminal_reread_identical'])
            views = [review for name, review in record['caller_view_source_admission'].items()
                     if name in history.CURRENT]
            self.assertTrue(views)
            for name in history.CURRENT:
                self.assertEqual(record['captured_files'][name], history.CURRENT[name])
            for review in views:
                self.assertEqual(review['complete_current'], history.CURRENT)
                self.assertEqual(review['complete_predecessors'], history.PRIOR)
                self.assertFalse(review['prior_projection_is_physical_source'])
                self.assertFalse(review['whole_native_stack_qualified'])

    def test_unknown_truncated_and_reverted_listed_members_fail_the_real_terminal(self):
        for name in history.CURRENT:
            raw = self.actual[name]
            for changed in (raw + b'\n', raw[:-1], bytes([raw[0] ^ 1]) + raw[1:], self.prior[name]):
                with self.subTest(path=name, bytes=len(changed)), self.tree() as root:
                    (root / name).write_bytes(changed)
                    evidence = []
                    with self.assertRaises((ValueError, OSError)):
                        self.callers.admit_original_sources(root, self.original, terminal_evidence=evidence)
                    self.assertEqual(evidence, [])

    def test_every_new_and_original_authority_is_physically_reread_at_terminal(self):
        from tests import hia_caller_terminal_admission as terminal
        finish = terminal._CapturedAdmission.finish
        names = (*history.CURRENT, history.SELF, history.FIXTURE, history.DISPATCHER,
                 history.ENGINE, *history.AUTHORITIES, legacy.FIXTURE, legacy.PREVIOUS_FIXTURE)
        for name in names:
            with self.subTest(path=name), self.tree() as root:
                def change_then_finish(subject):
                    path = root / name
                    path.write_bytes(path.read_bytes() + b'\n')
                    return finish(subject)
                evidence = []
                with patch.object(terminal._CapturedAdmission, 'finish', change_then_finish):
                    with self.assertRaises(ValueError):
                        self.callers.admit_original_sources(root, self.original, terminal_evidence=evidence)
                self.assertEqual(evidence, [])


if __name__ == '__main__':
    unittest.main()
