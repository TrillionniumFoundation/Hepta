"""Physical and whole-file controls for the installed Store registration history."""
from pathlib import Path
import os
import tempfile
import unittest
from tools import hia_store_registration_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class StoreRegistrationSourceHistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-store-registration-history-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.sources = {name: (ROOT / name).read_bytes()
                        for name in (history.SOURCE, history.SELF)}
        self.restore()

    def restore(self):
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_symlink():
                path.unlink()
            path.write_bytes(raw)
            path.chmod(0o644)

    def prepare(self, **kwargs):
        return history.prepare(self.root, {history.SOURCE:
                               (self.root / history.SOURCE).read_bytes()}, **kwargs)

    def test_current_registration_keeps_physical_source_and_exact_old_domain(self):
        projected, admitted = self.prepare()
        self.assertEqual(history.pin(projected[history.SOURCE]), history.PRIOR)
        self.assertEqual(admitted['captures'][history.SOURCE], self.sources[history.SOURCE])
        self.assertEqual(projected[history.SOURCE] + history.TAIL, self.sources[history.SOURCE])
        self.assertEqual(len(history.TAIL), 198)
        self.assertFalse(admitted['review']['physical_capture_rewritten'])
        self.assertFalse(admitted['review']['prior_projection_is_physical_source'])
        self.assertFalse(admitted['review']['current_product_execution_qualified'])
        history.verify_unchanged(admitted)
        self.assertEqual((self.root / history.SOURCE).read_bytes(), self.sources[history.SOURCE])

    def test_reader_inverse_keeps_the_complete_previous_fixture_input(self):
        raw = (ROOT / history.READER).read_bytes()
        prior = history.reader_predecessor(raw)
        self.assertEqual(history.pin(prior), history.READER_PRIOR)
        for altered in (raw + b'\n', raw[:-1], b'# changed\n' + raw):
            with self.subTest(size=len(altered)):
                with self.assertRaises(ValueError):
                    history.reader_predecessor(altered)

    def test_each_admission_source_is_required_and_bound(self):
        for name in self.sources:
            path = self.root / name
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    path.unlink() if missing else path.write_bytes(self.sources[name] + b'\n')
                    try:
                        with self.assertRaises((OSError, ValueError)):
                            self.prepare()
                    finally:
                        self.restore()

    def test_unknown_complete_registration_source_is_rejected(self):
        raw = self.sources[history.SOURCE]
        for changed in (raw[:-1], raw + b'\n', raw.replace(b'_register_loaded_source',
                                                        b'_register_loaded_sourcd', 1)):
            with self.subTest(size=len(changed)):
                (self.root / history.SOURCE).write_bytes(changed)
                with self.assertRaises(ValueError):
                    self.prepare()
        self.restore()

    def test_prior_argument_and_forged_take_cannot_claim_physical_identity(self):
        prior = history._predecessor(self.sources[history.SOURCE])
        with self.assertRaises(ValueError):
            history.prepare(self.root, {history.SOURCE: prior})
        def forged(path):
            return prior if path == self.root / history.SOURCE else path.read_bytes()
        with self.assertRaises(ValueError):
            self.prepare(take=forged)

    def test_same_bytes_links_and_parent_alias_are_rejected(self):
        target = self.root / 'copy.py'
        target.write_bytes(self.sources[history.SOURCE])
        path = self.root / history.SOURCE
        for symbolic in (False, True):
            with self.subTest(symbolic=symbolic):
                path.unlink()
                path.symlink_to(target) if symbolic else os.link(target, path)
                with self.assertRaises(ValueError):
                    self.prepare()
                path.unlink()
                self.restore()
        directory = self.root / 'hepta'
        moved = self.root / 'physical-hepta'
        directory.rename(moved)
        directory.symlink_to(moved, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.prepare()

    def test_terminal_bytes_mode_and_same_bytes_inode_changes_are_rejected(self):
        for name in self.sources:
            for change in ('bytes', 'mode', 'inode'):
                with self.subTest(path=name, change=change):
                    _, admitted = self.prepare()
                    path = self.root / name
                    if change == 'bytes':
                        path.write_bytes(self.sources[name] + b'\n')
                    elif change == 'mode':
                        path.chmod(0o600)
                    else:
                        replacement = self.root / 'replacement.py'
                        replacement.write_bytes(self.sources[name])
                        os.replace(replacement, path)
                    try:
                        with self.assertRaises(ValueError):
                            history.verify_unchanged(admitted)
                    finally:
                        self.restore()

    def test_mutated_projection_and_capture_are_not_retained_as_evidence(self):
        _, admitted = self.prepare()
        admitted['prior'] += b'\n'
        with self.assertRaises(ValueError):
            history.verify_unchanged(admitted)
        _, admitted = self.prepare()
        admitted['captures'][history.SOURCE] = admitted['prior']
        with self.assertRaises(ValueError):
            history.verify_unchanged(admitted)
        _, admitted = self.prepare()
        admitted['review']['physical_capture_rewritten'] = True
        with self.assertRaises(ValueError):
            history.verify_unchanged(admitted)

    def test_source_change_during_take_is_rejected(self):
        changed = False
        def take(path):
            nonlocal changed
            raw = path.read_bytes()
            if not changed and path == self.root / history.SOURCE:
                changed = True
                path.write_bytes(raw + b'\n')
            return raw
        with self.assertRaises(ValueError):
            self.prepare(take=take)
        self.assertTrue(changed)

    def test_prior_reader_rechecks_current_registration_before_consumption(self):
        _, admitted = self.prepare()
        path = self.root / history.SOURCE
        path.write_bytes(self.sources[history.SOURCE] + b'\n')
        with self.assertRaises(ValueError):
            admitted['prior_take'](path)


    def test_explicit_current_view_reaches_the_unchanged_complete_store_domain(self):
        from tools import hia_current_store_source_history as current
        from tools import hia_current_source_generation as generation
        from tools import hia_evaluation_cold_source_history as cold
        from tools import hia_evaluation_window_history as window
        from tools import hia_frozen_component_sources as frozen
        supplied = {name: (ROOT / name).read_bytes() for name in frozen.CURRENT}
        _, actual = current.restore(supplied, root=ROOT)
        names = sorted(actual['captures'])
        stage = self.root / 'complete-original-view'
        with generation.original_source_view(
                ROOT, stage, names, project_registration=True) as (view, report, custody):
            changed = {name for name in names
                       if (view / name).read_bytes() != (ROOT / name).read_bytes()}
            self.assertEqual(changed, set(generation.PRIOR) | {history.SOURCE})
            self.assertEqual(history.pin((view / history.SOURCE).read_bytes()), history.PRIOR)
            self.assertEqual(history.pin((ROOT / history.SOURCE).read_bytes()), history.CURRENT)
            self.assertEqual(report['store_registration_source_history']['physical_source'],
                             {'path': history.SOURCE, **history.CURRENT})
            inputs = {name: (view / name).read_bytes() for name in frozen.CURRENT}
            prior, cold_history = cold.prepare(view, inputs)
            prior, window_history = window.prepare(
                view, prior, take=cold_history['prior_take'])
            restored, fixed = frozen.restore(
                prior, root=view, take=window_history['prior_take'])
            self.assertEqual({name: history.pin(raw) for name, raw in restored.items()},
                             frozen.PREDECESSORS)
            frozen.verify_unchanged(fixed)
            window.verify_unchanged(window_history)
            cold.verify_unchanged(cold_history)
        self.assertTrue(report['terminal_reread_identical'])
        current.verify_unchanged(actual)
        with self.assertRaises(ValueError):
            with generation.original_source_view(
                    ROOT, self.root / 'invalid-view', names, project_registration='yes'):
                self.fail('a non-boolean original domain selector was accepted')

if __name__ == '__main__':
    unittest.main()
