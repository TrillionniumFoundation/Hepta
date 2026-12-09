"""Physical whole-fixture mode and custody controls, without native qualification."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import unittest
from unittest import mock

from tests import hia_distribution_fixture as fixture
from tools import hia_native_sdist as sdist
from tools.export_hia_native_cold_bootstrap import identity


@contextmanager
def restricted_umask():
    previous = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(previous)


class DistributionFixtureModeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.source, self.target = self.base / 'source', self.base / 'target'
        self.source.mkdir()
        self.target.mkdir()
        self.extra = ('tools/manifest_only_builder.py', 'docs/manifest_only.md',
                      'examples/manifest_only.hepta')
        self.cold_names = ('examples/cold_only.hepta', 'docs/cold_only.json')
        self.package = 'hepta/late_package_helper.py'
        names = set(sdist.REQUIRED) | set(self.extra) | set(self.cold_names)
        names.update((self.package, 'setup.py', 'MANIFEST.in'))
        modes = (0o644, 0o755, 0o500, 0o400, 0o600, 0o700, 0o744)
        self.inputs = {}
        for index, name in enumerate(sorted(names)):
            raw = (name + '\n').encode()
            if name == 'MANIFEST.in':
                raw = ('# Exact development inputs\n' +
                       ''.join('include ' + item + '\n' for item in self.extra)).encode()
            mode = modes[index % len(modes)]
            self.inputs[name] = (raw, mode)
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        self.cold = {name: sha256(self.inputs[name][0]).hexdigest()
                     for name in self.cold_names}
        for patch in (mock.patch.object(fixture, 'ROOT', self.source),
                      mock.patch.object(fixture, '_sources', return_value=self.cold)):
            patch.start()
            self.addCleanup(patch.stop)

    def prestage(self, names=None, mode=0o600):
        for name in self.inputs if names is None else names:
            path = self.target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                path.chmod(0o600)
            shutil.copyfile(self.source / name, path)
            path.chmod(mode)

    def snapshots(self, root):
        return {name: (identity(path.stat()), path.read_bytes())
                for name in self.inputs if (path := root / name).exists()}

    def assert_complete(self, names):
        actual = {path.relative_to(self.target).as_posix()
                  for path in self.target.rglob('*') if path.is_file()}
        self.assertEqual(actual, set(names))
        for name in names:
            raw, mode = self.inputs[name]
            self.assertEqual((self.target / name).read_bytes(), raw, name)
            self.assertEqual(stat.S_IMODE((self.target / name).stat().st_mode), mode, name)

    def test_new_native_and_frontend_files_keep_every_mode_under_077(self):
        before = self.snapshots(self.source)
        with restricted_umask():
            fixture.stage_cold_sources(self.target)
        self.assert_complete(set(sdist.REQUIRED) | set(self.cold))
        self.assertEqual(self.snapshots(self.source), before)

    def test_existing_complete_domain_keeps_original_modes_under_077(self):
        self.prestage()
        before = self.snapshots(self.source)
        inodes = {name: (self.target / name).stat().st_ino for name in self.inputs}
        with restricted_umask():
            fixture.stage_cold_sources(self.target)
        self.assert_complete(self.inputs)
        self.assertEqual(self.snapshots(self.source), before)
        self.assertEqual({name: (self.target / name).stat().st_ino for name in self.inputs},
                         inodes)
        complete = self.snapshots(self.target)
        fixture.stage_cold_sources(self.target)
        self.assertEqual(self.snapshots(self.target), complete)

    def test_manifest_only_and_package_copies_are_in_the_same_mode_domain(self):
        selected = (*self.extra, self.package, 'setup.py', 'MANIFEST.in')
        self.prestage(selected)
        with restricted_umask():
            fixture.stage_cold_sources(self.target)
        self.assert_complete(set(sdist.REQUIRED) | set(self.cold) | set(selected))

    def test_changed_existing_bytes_refuse_before_any_mode_is_repaired(self):
        self.prestage()
        (self.target / self.extra[0]).write_bytes(b'changed source\n')
        before = self.snapshots(self.target)
        with self.assertRaisesRegex(ValueError, 'changed a source input'):
            fixture.stage_cold_sources(self.target)
        self.assertEqual(self.snapshots(self.target), before)

    def test_changed_admitted_cold_source_is_refused_before_any_write(self):
        (self.source / self.cold_names[0]).write_bytes(b'not the admitted source\n')
        with self.assertRaisesRegex(ValueError, 'cold input changed'):
            fixture.stage_cold_sources(self.target)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_hard_links_are_refused_even_when_modes_already_match(self):
        name = sdist.REQUIRED[0]
        for side in ('source', 'target'):
            with self.subTest(side=side):
                self.prestage()
                linked = (self.source if side == 'source' else self.target) / name
                outside = self.base / ('outside-' + side)
                os.link(linked, outside)
                if side == 'target':
                    linked.chmod(self.inputs[name][1])
                before = (identity(outside.stat()), outside.read_bytes())
                try:
                    with self.assertRaisesRegex(ValueError, 'owned single file'):
                        fixture.stage_cold_sources(self.target)
                    self.assertEqual((identity(outside.stat()), outside.read_bytes()), before)
                finally:
                    outside.unlink()

    def test_symlink_file_directory_and_root_are_refused(self):
        name = sdist.REQUIRED[0]
        cases = ('source-file', 'target-file', 'source-directory',
                 'target-directory', 'target-root')
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                original = self.source / name
                if case.endswith('-file'):
                    if case.startswith('target'):
                        self.prestage()
                    path = original if case.startswith('source') else self.target / name
                elif case.endswith('-directory'):
                    path = (self.source if case.startswith('source') else self.target) / 'tools'
                    if not path.exists():
                        path.mkdir()
                else:
                    path = self.target
                retained = Path(temp) / 'retained'
                path.rename(retained)
                path.symlink_to(retained, target_is_directory=retained.is_dir())
                try:
                    with self.assertRaises((ValueError, OSError)):
                        fixture.stage_cold_sources(self.target)
                finally:
                    path.unlink()
                    retained.rename(path)

    def test_unsafe_original_modes_are_refused_without_normalizing_source(self):
        name = sdist.REQUIRED[0]
        for mode in (0o666, 0o4755):
            with self.subTest(mode=oct(mode)):
                (self.source / name).chmod(mode)
                with self.assertRaisesRegex(ValueError, 'source mode is not admissible'):
                    fixture.stage_cold_sources(self.target)
                self.assertEqual(stat.S_IMODE((self.source / name).stat().st_mode), mode)
                self.assertEqual(list(self.target.iterdir()), [])

    def test_manifest_scope_refusals_precede_mode_changes(self):
        self.prestage()
        for line in ('include tools/*.py', 'include ../outside.py',
                     'recursive-include tools *.py', 'include a b'):
            with self.subTest(line=line):
                (self.source / 'MANIFEST.in').write_text(line + '\n')
                before = self.snapshots(self.target)
                with self.assertRaises(ValueError):
                    fixture.stage_cold_sources(self.target)
                self.assertEqual(self.snapshots(self.target), before)

    def test_replaced_target_is_not_chmodded_through_its_new_path(self):
        self.prestage()
        name = next(name for name in sorted(self.inputs) if self.inputs[name][1] != 0o600)
        path = self.target / name
        selected_inode = path.stat().st_ino
        actual_chmod = os.fchmod
        triggered = []
        def replace_before_chmod(fd, mode):
            if os.fstat(fd).st_ino == selected_inode and not triggered:
                triggered.append(True)
                path.unlink()
                path.write_bytes(self.inputs[name][0])
                path.chmod(0o600)
            actual_chmod(fd, mode)
        with mock.patch.object(os, 'fchmod', side_effect=replace_before_chmod):
            with self.assertRaisesRegex(ValueError, 'inode changed|replaced'):
                fixture.stage_cold_sources(self.target)
        self.assertEqual(triggered, [True])
        self.assertNotEqual(path.stat().st_ino, selected_inode)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_terminal_readback_catches_earlier_staged_file_mutation(self):
        self.prestage()
        changed = [name for name in sorted(self.inputs) if self.inputs[name][1] != 0o600]
        first, last = changed[0], changed[-1]
        last_inode = (self.target / last).stat().st_ino
        actual_chmod = os.fchmod
        def mutate_after_last_chmod(fd, mode):
            actual_chmod(fd, mode)
            if os.fstat(fd).st_ino == last_inode:
                (self.target / first).chmod(0o600)
        with mock.patch.object(os, 'fchmod', side_effect=mutate_after_last_chmod):
            with self.assertRaisesRegex(ValueError, 'terminal readback'):
                fixture.stage_cold_sources(self.target)

    def test_terminal_readback_catches_replaced_source_manifest_and_added_target(self):
        for mutation in ('manifest', 'extra-file', 'extra-directory'):
            with self.subTest(mutation=mutation):
                self.prestage()
                actual_chmod = os.fchmod
                changed = []
                def change_after_chmod(fd, mode):
                    actual_chmod(fd, mode)
                    if not changed:
                        changed.append(True)
                        if mutation == 'manifest':
                            path = self.source / 'MANIFEST.in'
                            raw = path.read_bytes()
                            path.unlink()
                            path.write_bytes(raw)
                            path.chmod(self.inputs['MANIFEST.in'][1])
                        elif mutation == 'extra-file':
                            (self.target / 'undeclared.txt').write_bytes(b'unexpected\n')
                        else:
                            (self.target / 'undeclared-directory').mkdir()
                with mock.patch.object(os, 'fchmod', side_effect=change_after_chmod):
                    with self.assertRaisesRegex(ValueError, 'manifest changed|source input changed|file domain changed'):
                        fixture.stage_cold_sources(self.target)
                if mutation == 'extra-file':
                    (self.target / 'undeclared.txt').unlink()
                elif mutation == 'extra-directory':
                    (self.target / 'undeclared-directory').rmdir()

    def test_terminal_directory_binding_rejects_same_byte_replacement(self):
        self.prestage()
        selected = self.target / 'tools'
        retained = self.base / 'retained-tools'
        actual_chmod = os.fchmod
        changed = []
        def replace_directory(fd, mode):
            actual_chmod(fd, mode)
            if not changed:
                changed.append(True)
                selected.rename(retained)
                shutil.copytree(retained, selected)
        with mock.patch.object(os, 'fchmod', side_effect=replace_directory):
            with self.assertRaisesRegex(ValueError, 'directory changed'):
                fixture.stage_cold_sources(self.target)
        self.assertTrue(retained.is_dir())

    def test_source_fifo_is_refused_without_reading_or_blocking(self):
        path = self.source / sdist.REQUIRED[0]
        path.unlink()
        os.mkfifo(path, 0o600)
        with self.assertRaisesRegex(ValueError, 'owned single file'):
            fixture.stage_cold_sources(self.target)
        self.assertEqual(list(self.target.iterdir()), [])


class DistributionFixtureModeHistoryTests(unittest.TestCase):
    def setUp(self):
        from tests import hia_distribution_fixture_mode_history as history
        self.history = history
        self.root = Path(__file__).resolve().parents[1]
        self.current = (self.root / history.TARGET).read_bytes()

    def test_complete_inverse_and_forward_replay_preserve_original_authorities(self):
        from tests import hia_native_default_source_history as default
        from tests.hia_reference_profile_history import restore

        history = self.history
        previous_raw = (self.root / history.PREVIOUS_FIXTURE).read_bytes()
        self.assertEqual(sha256(previous_raw).hexdigest(), history.PREVIOUS_SHA256)
        previous_records = json.loads(previous_raw)['files']
        records = history.records(self.root)
        prior = history.predecessor(self.root, history.TARGET, self.current)
        self.assertEqual(history.pin(prior), history.PREVIOUS_TARGET)
        self.assertEqual(set(records), set(previous_records))
        for name in records:
            if name != history.TARGET:
                self.assertEqual(records[name], previous_records[name])
        original = restore(prior, previous_records[history.TARGET])
        self.assertEqual(restore(self.current, records[history.TARGET]), original)
        self.assertEqual(default.predecessor(self.root, history.TARGET, self.current), original)
        tail = b'\ndef installed_wheel_path(directory, member):\n'
        self.assertEqual(self.current.split(tail, 1)[1], prior.split(tail, 1)[1])

    def test_changed_complete_source_and_mutable_input_are_refused(self):
        history = self.history
        for damaged in (self.current + b'\n', self.current[:-1],
                        b'!' + self.current[1:], bytearray(self.current)):
            with self.subTest(kind=type(damaged).__name__), self.assertRaises(ValueError):
                history.predecessor(self.root, history.TARGET, damaged)

    def test_every_physical_dependency_is_bound_and_reread(self):
        history = self.history
        for name in (history.TARGET, history.SOURCE, history.HELPER,
                     history.FIXTURE, history.PREVIOUS_FIXTURE):
            for first in (True, False):
                counts = {}
                def take(path):
                    relative = path.relative_to(self.root).as_posix()
                    raw = path.read_bytes()
                    counts[relative] = counts.get(relative, 0) + 1
                    if relative == name and (first or counts[relative] > 1):
                        return raw + b'\n'
                    return raw
                with self.subTest(name=name, first=first), self.assertRaises(ValueError):
                    history.predecessor(self.root, history.TARGET, self.current, take=take)

    def test_unrelated_sources_are_never_projected(self):
        def forbidden(path):
            raise AssertionError('unrelated source must not read fixture history')
        raw = b'an unrelated complete source\n'
        self.assertIs(self.history.predecessor(self.root, 'other.py', raw, take=forbidden), raw)


if __name__ == '__main__':
    unittest.main()
