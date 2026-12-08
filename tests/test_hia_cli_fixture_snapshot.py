"""Actual descriptor and Git controls for immutable fixture observations.

These tests create only component input relations. They do not synthesize a
native cold report or replace the original full CLI fixture admission.
"""
from __future__ import annotations
from hashlib import sha256
import os
from pathlib import Path
import resource
import shutil
import signal
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from tools import hia_cli_fixture_snapshot as snapshot
from tools.hia_component_input_custody import _git_inputs


class PhysicalFixtureInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-cli-inputs-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.directory = self.root / 'source'
        self.directory.mkdir(mode=0o700)
        self.path = self.directory / 'input'
        self.raw = bytes(range(256)) * 32
        self.path.write_bytes(self.raw)
        self.path.chmod(0o600)
        self.empty = self.directory / 'empty'
        self.empty.write_bytes(b'')
        self.empty.chmod(0o640)

    def capture(self, *, mapped=True):
        result = (snapshot.MappedPhysicalInputs if mapped else snapshot.PhysicalInputs)(
            [self.path, self.empty])
        if mapped:
            self.addCleanup(result.close)
        return result

    def test_complete_current_bytes_and_empty_file_are_repeatedly_observed(self):
        for mapped in (False, True):
            with self.subTest(mapped=mapped):
                value = self.capture(mapped=mapped)
                before = value.passes
                for _ in range(3):
                    value.verify()
                self.assertEqual(value.passes, before + 3)
                self.assertEqual({name: raw for name, raw, _ in value.rows},
                                 {str(self.path): self.raw, str(self.empty): b''})

    def test_same_size_in_place_write_is_seen_by_existing_mapping(self):
        for mapped in (False, True):
            with self.subTest(mapped=mapped):
                value = self.capture(mapped=mapped)
                with self.path.open('r+b') as stream:
                    stream.seek(4096)
                    stream.write(b'X')
                with self.assertRaisesRegex(ValueError, 'complete.*bytes changed'):
                    value.verify()
                with self.path.open('r+b') as stream:
                    stream.seek(0)
                    stream.write(self.raw)
                value.verify()

    def test_full_posix_mode_change_is_not_a_git_execute_bit_cache(self):
        value = self.capture()
        self.path.chmod(0o620)
        with self.assertRaisesRegex(ValueError, 'mode or path identity'):
            value.verify()

    def test_truncated_file_is_rejected_before_mapping_read(self):
        value = self.capture()
        with self.path.open('r+b') as stream:
            stream.truncate(4096)
        with self.assertRaisesRegex(ValueError, 'mode or path identity'):
            value.verify()

    def test_extended_empty_input_is_rejected(self):
        value = self.capture()
        self.empty.write_bytes(b'x')
        with self.assertRaisesRegex(ValueError, 'mode or path identity'):
            value.verify()

    def test_same_bytes_replacement_inode_is_rejected(self):
        value = self.capture()
        saved = self.directory / 'saved'
        self.path.rename(saved)
        self.path.write_bytes(self.raw)
        self.path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, 'mode or path identity'):
            value.verify()

    def test_symlink_leaf_does_not_redirect_the_live_mapping(self):
        value = self.capture()
        saved = self.directory / 'saved'
        self.path.rename(saved)
        self.path.symlink_to(saved.name)
        with self.assertRaisesRegex(ValueError, 'redirected or unreadable'):
            value.verify()

    def test_source_directory_replacement_is_rejected_even_with_same_files(self):
        value = self.capture()
        saved = self.root / 'saved-source'
        self.directory.rename(saved)
        shutil.copytree(saved, self.directory)
        with self.assertRaisesRegex(ValueError, 'directory was replaced'):
            value.verify()

    def test_source_directory_mode_is_reread(self):
        value = self.capture()
        self.directory.chmod(0o750)
        with self.assertRaisesRegex(ValueError, 'directory was replaced'):
            value.verify()

    def test_closed_mapping_is_rejected_before_pointer_use(self):
        value = self.capture()
        value.close()
        with self.assertRaisesRegex(ValueError, 'no longer complete and readonly'):
            value.verify()

    def test_complete_expected_rows_and_directory_inventory_are_immutable(self):
        value = self.capture()
        with self.assertRaisesRegex(ValueError, 'records are immutable'):
            value.rows = ()
        with self.assertRaisesRegex(ValueError, 'records are immutable'):
            value.paths = ()
        with self.assertRaises(TypeError):
            value.directories[str(self.directory)] = (0, 0, 0)
        value.verify()

    def test_same_size_actual_write_during_comparison_is_detected_after_read(self):
        value = self.capture()
        original = snapshot._COMPARE
        changed = False

        def compare(pointer, expected, size):
            nonlocal changed
            result = original(pointer, expected, size)
            if size == len(self.raw) and not changed:
                changed = True
                with self.path.open('r+b') as stream:
                    stream.seek(4096)
                    stream.write(b'X')
            return result

        try:
            snapshot._COMPARE = compare
            with self.assertRaisesRegex(ValueError, 'changed during.*mapped read'):
                value.verify()
        finally:
            snapshot._COMPARE = original
        self.assertTrue(changed)

    def test_source_directory_swap_during_comparison_is_detected_at_exit(self):
        value = self.capture()
        original = snapshot._COMPARE
        saved = self.root / 'saved-source'
        changed = False

        def compare(pointer, expected, size):
            nonlocal changed
            result = original(pointer, expected, size)
            if size == len(self.raw) and not changed:
                changed = True
                self.directory.rename(saved)
                shutil.copytree(saved, self.directory)
            return result

        try:
            snapshot._COMPARE = compare
            with self.assertRaisesRegex(ValueError, 'parent path changed'):
                value.verify()
        finally:
            snapshot._COMPARE = original
        self.assertTrue(changed)

    def test_concurrent_truncate_cannot_return_a_successful_observation(self):
        pid = os.fork()
        if pid == 0:
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            value = self.capture()
            original = snapshot._COMPARE
            changed = False

            def compare(pointer, expected, size):
                nonlocal changed
                if size == len(self.raw) and not changed:
                    changed = True
                    with self.path.open('r+b') as stream:
                        stream.truncate(0)
                return original(pointer, expected, size)

            snapshot._COMPARE = compare
            try:
                value.verify()
            except BaseException:
                os._exit(70)
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        self.assertTrue((os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGBUS)
                        or (os.WIFEXITED(status) and os.WEXITSTATUS(status) == 70))

    def test_parent_traversal_and_nonregular_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'absolute input paths'):
            snapshot.PhysicalInputs([self.directory / '..' / 'source' / 'input'])
        with self.assertRaises(ValueError):
            snapshot.PhysicalInputs([self.directory])


class RealGitFixtureInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-cli-git-inputs-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / 'source').mkdir()
        self.path = self.root / 'source' / 'input'
        self.path.write_bytes(b'complete source input\n')
        self.extra = self.root / 'unbound-tracked'
        self.extra.write_bytes(b'still covered by real clean Git\n')
        self.git('init', '--quiet', '--initial-branch=main')
        self.git('add', 'source/input', 'unbound-tracked')
        self.git('commit', '--quiet', '-m', 'component input test')
        self.captured = {'source/input': self.path.read_bytes()}
        head, tree, rows = _git_inputs(self.root, self.captured)
        self.custody = {'source_head': head, 'source_tree': tree,
                        'native_inputs': {}, 'host_authoring_inputs': rows}

    def git(self, *args):
        environment = {'PATH': os.defpath, 'LANG': 'C', 'GIT_CONFIG_NOSYSTEM': '1',
                       'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_NO_REPLACE_OBJECTS': '1',
                       'GIT_NO_LAZY_FETCH': '1', 'GIT_AUTHOR_NAME': 'HIA Fixture Tests',
                       'GIT_AUTHOR_EMAIL': 'hia-fixture-tests@localhost',
                       'GIT_COMMITTER_NAME': 'HIA Fixture Tests',
                       'GIT_COMMITTER_EMAIL': 'hia-fixture-tests@localhost'}
        result = subprocess.run(['git', '-c', 'core.fsmonitor=false', *args],
                                cwd=self.root, env=environment, check=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        return result.stdout

    def test_actual_raw_git_closure_is_reread_at_each_boundary(self):
        value = snapshot.GitInputs(self.root, self.custody)
        before = value.passes
        for _ in range(3):
            value.verify()
        self.assertEqual(value.passes, before + 3)
        self.assertGreaterEqual(value.object_count, 4)

    def test_real_head_change_is_rejected(self):
        value = snapshot.GitInputs(self.root, self.custody)
        self.git('commit', '--quiet', '--allow-empty', '-m', 'different actual HEAD')
        with self.assertRaisesRegex(ValueError, 'root or HEAD'):
            value.verify()

    def test_dirty_tracked_input_outside_captured_map_is_rejected(self):
        value = snapshot.GitInputs(self.root, self.custody)
        self.extra.write_bytes(b'changed outside the captured map\n')
        with self.assertRaisesRegex(ValueError, 'uncommitted tracked changes'):
            value.verify()

    def test_actual_blob_body_change_under_old_object_path_is_rejected(self):
        value = snapshot.GitInputs(self.root, self.custody)
        blob = self.custody['host_authoring_inputs']['source/input']['git_blob']
        path = self.root / '.git' / 'objects' / blob[:2] / blob[2:]
        original = path.read_bytes()
        try:
            decoded = zlib.decompress(original)
            prefix, payload = decoded.split(b'\0', 1)
            modified = bytes([payload[0] ^ 1]) + payload[1:]
            path.chmod(0o600)
            path.write_bytes(zlib.compress(prefix + b'\0' + modified))
            with self.assertRaisesRegex(ValueError, 'Git commit/tree/blob inputs changed'):
                value.verify()
        finally:
            path.write_bytes(original)
            path.chmod(0o444)
        value.verify()

    def test_additional_source_is_bound_to_the_same_actual_git_tree(self):
        extra_raw = self.extra.read_bytes()
        head, tree, rows = _git_inputs(self.root, {'unbound-tracked': extra_raw})
        self.assertEqual((head, tree),
                         (self.custody['source_head'], self.custody['source_tree']))
        value = snapshot.GitInputs(self.root, self.custody, rows)
        value.verify()
        self.assertIn(rows['unbound-tracked']['git_blob'].encode(), value.request)

    def test_disagreeing_original_and_additional_git_rows_are_rejected(self):
        rows = {'source/input': {**self.custody['host_authoring_inputs']['source/input'],
                                 'git_mode': '100755'}}
        with self.assertRaisesRegex(ValueError, 'Git inputs disagree'):
            snapshot.GitInputs(self.root, self.custody, rows)

    def test_complete_git_observation_identity_is_immutable(self):
        value = snapshot.GitInputs(self.root, self.custody)
        for name, replacement in [('head', '0' * 40), ('batch', b''), ('request', b'')]:
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, 'records are immutable'):
                    setattr(value, name, replacement)
        value.verify()


class CompleteFixtureSelectionTests(unittest.TestCase):
    def test_finite_source_rows_require_complete_bytes_and_full_posix_mode(self):
        rows = {'tools/example.py': (b'complete bytes\n', 0o640)}
        self.assertEqual(snapshot._rows(rows), (('tools/example.py', b'complete bytes\n', 0o640),))
        for bad in ({}, {'../outside': (b'x', 0o644)}, {'tools/x.py': ('x', 0o644)},
                    {'tools/x.py': (b'x', True)}, {'tools/x.py': (b'x', 0o10000)}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    snapshot._rows(bad)

    def reader_rows(self):
        names = (snapshot.SELF, snapshot.QUALIFIER)
        return snapshot._rows({name: ((snapshot.ROOT / name).read_bytes(),
                                     stat.S_IMODE((snapshot.ROOT / name).stat().st_mode))
                               for name in names})

    def test_complete_original_reader_uses_its_actual_direct_function_imports(self):
        from tools import hia_cli_discovery_custody as custody
        reader = snapshot._reader(snapshot.ROOT, self.reader_rows())
        self.assertEqual(reader.__name__, 'admit_fixture')
        self.assertEqual(reader.__globals__['ROOT'], snapshot.ROOT)
        self.assertNotIn('custody', reader.__globals__)
        for name in ('admit_cold', 'admit_compilation', 'binding', 'check_bindings',
                     'encoded', 'guard_authority', 'owner_sources', 'publish',
                     'read_json', 'require'):
            with self.subTest(imported=name):
                selected = reader.__globals__[name]
                self.assertIs(selected, getattr(custody, name))
                self.assertIs(selected.__globals__, vars(custody))
                self.assertEqual(selected.__code__.co_filename,
                                 str(snapshot.ROOT / 'tools/hia_cli_discovery_custody.py'))

    def test_complete_original_reader_rejects_a_foreign_custody_root(self):
        from tools import hia_cli_discovery_custody as custody
        with patch.object(custody, 'ROOT', snapshot.ROOT.parent):
            with self.assertRaisesRegex(ValueError, 'selected another source root'):
                snapshot._reader(snapshot.ROOT, self.reader_rows())

    def test_complete_original_reader_rejects_a_foreign_custody_module_path(self):
        from tools import hia_cli_discovery_custody as custody
        with patch.object(custody, '__file__', str(snapshot.ROOT.parent / 'other-custody.py')):
            with self.assertRaisesRegex(ValueError, 'selected another source root'):
                snapshot._reader(snapshot.ROOT, self.reader_rows())

    def test_complete_original_reader_rejects_an_import_with_other_globals(self):
        from tools import hia_cli_discovery_custody as custody
        original = custody.admit_cold
        foreign = type(original)(original.__code__, dict(vars(custody)), original.__name__)
        with patch.object(custody, 'admit_cold', foreign):
            with self.assertRaisesRegex(ValueError, 'custody imports changed'):
                snapshot._reader(snapshot.ROOT, self.reader_rows())

    def test_arbitrary_reader_source_cannot_replace_complete_original_admission(self):
        with self.assertRaisesRegex(ValueError, 'selected complete physical source'):
            snapshot._reader(snapshot.ROOT, ((snapshot.SELF, b'fake reader', 0o644),))
        with self.assertRaisesRegex(ValueError, 'original CLI fixture admission changed'):
            snapshot._reader(snapshot.ROOT, (
                (snapshot.SELF, snapshot._EXECUTED_SOURCE, 0o644),
                (snapshot.QUALIFIER, b'def admit_fixture(path): return {}\n', 0o644)))

    def test_current_reader_cannot_select_another_physical_root(self):
        with tempfile.TemporaryDirectory(prefix='hia-cli-wrong-root-') as folder:
            with self.assertRaisesRegex(ValueError, 'exact physical source root'):
                snapshot.FixtureGuards(Path(folder), {snapshot.SELF: (snapshot._EXECUTED_SOURCE, 0o644)})


if __name__ == '__main__':
    unittest.main()
