"""Current selected-launch transport preserves the original execution boundary."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tools import generate_hia_release_launch as subject

ROOT = Path(__file__).resolve().parents[1]


class ReleaseLaunchCurrentInputsTests(unittest.TestCase):
    def private(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-release-launch-current-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in subject._ADAPTER_INPUT_NAMES:
            source = ROOT / name
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
            target.chmod(stat.S_IMODE(source.stat().st_mode))
        return root

    def test_original_complete_input_pins_are_retained(self):
        self.assertEqual(subject.ORIGINAL_ADAPTER_INPUTS, {
            'tools/hia_release_install_syscalls.S':
                '8d131a8f2453f35230851621e9c093be8142e275f8d5c06487564590f4b4bd3e',
            'tools/hia_release_selection_syscalls.S':
                'bc0c4d5aeeb1c8aedf265ae9ccc94a65fb9dae1e32beba3750c3d38db8fa451e',
            'tools/generate_hia_release_selection.py':
                '3c357d803692ad3ea637a8aca558539a3bc11688deae9cd1ffbe33d45fa9b0d7',
        })
        changed = [name for name in subject.ORIGINAL_ADAPTER_INPUTS
                   if subject.ORIGINAL_ADAPTER_INPUTS[name] != subject.EXPECTED_ADAPTER_INPUTS[name]]
        self.assertEqual(changed, ['tools/hia_release_install_syscalls.S'])
        for name, digest in subject.EXPECTED_ADAPTER_INPUTS.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)

    def test_current_verifier_and_original_execution_limits_are_preserved(self):
        current = subject.adapter_source()
        selection = subject.selection_adapter()
        self.assertEqual(current.count('.equ WIRE,67108864'), 1)
        self.assertNotIn('.equ WIRE,256<<20', current)
        self.assertIn('.equ MAPSIZE,294912', current)
        self.assertEqual(current[current.index('verify_tree:\n'):current.index('strlen_bounded:\n')],
                         selection[selection.index('verify_tree:\n'):selection.index('strlen_bounded:\n')])
        self.assertIn('stdin_next:\n mov edi,3\n', current)
        self.assertIn('selection_verified_current:\n call launch_prepare_image\n', current)
        self.assertIn('size > 1048576', subject.policy_source())
        self.assertIn('length(s) > 67108864', subject.policy_source())

    def test_unknown_dependency_is_rejected_before_selection_author(self):
        root = self.private()
        path = root / 'tools/hia_release_install_syscalls.S'
        path.write_bytes(path.read_bytes() + b'\n')
        with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, 'selection_adapter') as selection:
            with self.assertRaisesRegex(ValueError, 'reviewed selected-launch dependency changed'):
                subject.adapter_source()
        selection.assert_not_called()

    def test_symlink_and_shared_inode_inputs_are_rejected(self):
        for kind in ('symlink', 'hardlink'):
            with self.subTest(kind=kind):
                root = self.private()
                target = root / 'tools/hia_release_install_syscalls.S'
                original = target.with_suffix('.saved')
                target.rename(original)
                if kind == 'symlink':
                    target.symlink_to(original)
                else:
                    os.link(original, target)
                with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, 'selection_adapter') as selection:
                    with self.assertRaises((OSError, ValueError)):
                        subject.adapter_source()
                selection.assert_not_called()

    def test_fifo_input_is_rejected_without_waiting_for_a_writer(self):
        with tempfile.TemporaryDirectory(prefix='hia-launch-fifo-') as temporary:
            fifo = Path(temporary) / 'source'
            code = """from pathlib import Path
import os,sys
sys.path.insert(0,sys.argv[1])
from tools import generate_hia_release_launch as subject
path=Path(sys.argv[2]);os.mkfifo(path)
try:
 subject._physical_input(path)
except ValueError as error:
 assert str(error)=='regular independent selected-launch input required'
else:
 raise AssertionError('FIFO admitted as a regular source')
"""
            result = subprocess.run([sys.executable, '-I', '-B', '-c', code,
                                     str(ROOT), str(fifo)], capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b'')

    def test_dependency_changed_by_selection_author_is_rejected(self):
        root = self.private()
        actual = subject.selection_adapter
        def changed():
            result = actual()
            path = root / 'tools/hia_release_install_syscalls.S'
            path.write_bytes(path.read_bytes() + b'\n')
            return result
        with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, 'selection_adapter', changed):
            with self.assertRaisesRegex(ValueError, 'input changed after capture'):
                subject.adapter_source()

    def test_dependency_mode_changed_by_selection_author_is_rejected(self):
        root = self.private()
        actual = subject.selection_adapter
        def changed():
            result = actual()
            path = root / 'tools/hia_release_selection_syscalls.S'
            path.chmod(stat.S_IMODE(path.stat().st_mode) ^ 0o100)
            return result
        with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, 'selection_adapter', changed):
            with self.assertRaisesRegex(ValueError, 'input changed after capture'):
                subject.adapter_source()

    def test_last_splice_callback_cannot_change_already_read_fragment(self):
        root = self.private()
        actual = subject._replace_once
        def changed(text, before, after):
            result = actual(text, before, after)
            if after.endswith('jmp launch_enter\n'):
                path = root / 'tools/hia_release_launch_syscalls.S'
                path.write_bytes(path.read_bytes() + b'\n')
            return result
        with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, '_replace_once', changed):
            with self.assertRaisesRegex(ValueError, 'input changed after capture'):
                subject.adapter_source()

    def test_wire_preimage_is_unique_and_cannot_silently_mix_profiles(self):
        actual = subject.selection_adapter
        for kind in ('missing', 'duplicate'):
            with self.subTest(kind=kind):
                def changed():
                    result = actual()
                    if kind == 'missing':
                        return result.replace('.equ WIRE,256<<20', '.equ WIRE,67108864')
                    return result + '\n.equ WIRE,256<<20\n'
                with mock.patch.object(subject, 'selection_adapter', changed):
                    with self.assertRaisesRegex(ValueError, 'preimage is not unique'):
                        subject.adapter_source()

    def test_capture_does_not_allow_earlier_or_partial_author_bytes(self):
        root = self.private()
        path = root / 'tools/generate_hia_release_launch.py'
        path.write_bytes(path.read_bytes() + b'\n')
        with mock.patch.object(subject, 'ROOT', root), mock.patch.object(subject, 'selection_adapter') as selection:
            with self.assertRaisesRegex(ValueError, 'author differs from executed source'):
                subject.adapter_source()
        selection.assert_not_called()

    def test_import_time_author_bytes_remain_bound_before_first_invocation(self):
        root = self.private()
        path = root / 'tools/generate_hia_release_launch.py'
        spec = importlib.util.spec_from_file_location('_hia_launch_current_private', path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'executed selected-launch author changed'):
            loaded.adapter_source()

    def test_named_file_replacement_during_descriptor_read_is_rejected(self):
        root = self.private()
        target = root / 'tools/hia_release_install_syscalls.S'
        actual = subject.os.read
        changed = False
        def read(fd, count):
            nonlocal changed
            raw = actual(fd, count)
            if not changed and raw:
                changed = True
                replacement = target.with_suffix('.replacement')
                replacement.write_bytes(target.read_bytes())
                replacement.chmod(stat.S_IMODE(target.stat().st_mode))
                replacement.replace(target)
            return raw
        with mock.patch.object(subject.os, 'read', read):
            with self.assertRaisesRegex(ValueError, 'changed during capture'):
                subject._physical_input(target)


if __name__ == '__main__':
    unittest.main()
