"""Mechanical process and result-custody controls, not a native installation.

Tiny explicit Linux ELF fixtures only write bytes, exit, or wait for cleanup.
No fabricated cold receipt is admitted and no test qualifies a HIA product.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_typed_workspace_worker_bundle import _take
from tools import hia_typed_current_native_install as observer
from tools import build_hia_native_distribution as ownership
from tools.build_hia_typed_native_coordinator import write_new


def fixture_elf(body=b'fixture output', *, status=0, wait=False):
    code = (b'\xb8\x01\0\0\0\xbf\x01\0\0\0\x48\x8d\x35' + struct.pack('<i', 19)
        + b'\xba' + struct.pack('<I', len(body)) + b'\x0f\x05\xbf' + struct.pack('<I', status)
        + b'\xb8\x3c\0\0\0\x0f\x05')
    if wait:
        code = b'\xeb\xfe'
    raw = bytearray(120)
    raw[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', raw, 16, 2, 62, 1, 0x400078, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    struct.pack_into('<II6Q', raw, 64, 1, 5, 0, 0x400000, 0x400000,
                     len(raw) + len(code) + len(body), len(raw) + len(code) + len(body), 4096)
    return bytes(raw) + code + body


def result_fixture(root):
    root.mkdir()
    value = {'schema': observer.RESULT_SCHEMA, 'installed': True, 'source_attested': True,
             'package_sha256': 'd' * 64, 'production_activated': False}

    def member(pathkey, pinkey, relative, raw):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        value[pathkey], value[pinkey] = str(path), sha256(raw).hexdigest()

    member('native_helpers_manifest', 'native_helpers_sha256', 'worker.json', b'{"fixture":"v24"}\n')
    member('python_executable', 'native_worker_executable_sha256', 'hia-agent-worker', fixture_elf())
    for kind in observer.KINDS:
        stem = 'native_' + kind.replace('-', '_') + '_worker'
        member(stem + '_manifest', stem + '_sha256', kind + '-worker.json', kind.encode())
    member('hia_controller_manifest', 'hia_controller_sha256',
           'controller/' + 'a' * 64 + '/hia-controller.json', b'{"fixture":"controller"}\n')
    return value


def wire(value):
    return (json.dumps(value, sort_keys=True) + '\n').encode()


class NativeInstallObservationControls(unittest.TestCase):
    def call(self, root, raw, *, evidence='evidence'):
        path = root / observer.ENTRY_NAME
        write_new(path, raw, 0o500)
        captured = _take(path, observer.ENTRY_LIMIT)
        return observer.run_captured_entry(captured, [str(path), '--fixture'], root / evidence)

    def test_real_sealed_child_preserves_terminal_streams_and_original_bounds(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            stdout, row = self.call(root, fixture_elf())
            self.assertEqual(stdout, b'fixture output')
            self.assertEqual(row['returncode'], 0)
            self.assertTrue(row['terminal'])
            self.assertTrue(row['process_group_terminal'])
            self.assertEqual(row['executable_memfd_seals'] & 15, 15)
            self.assertEqual((row['work_timeout_seconds'], row['cleanup_limit_seconds']), (3600, 3))
            self.assertEqual(row['stdout']['sha256'], sha256(stdout).hexdigest())

    def test_changed_entry_path_cannot_change_the_executed_captured_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            path = root / observer.ENTRY_NAME
            original = fixture_elf(b'held bytes')
            write_new(path, original, 0o500)
            captured = _take(path, observer.ENTRY_LIMIT)
            real_popen = subprocess.Popen

            def replace_then_launch(*args, **kwargs):
                path.unlink()
                write_new(path, fixture_elf(b'changed pathname'), 0o500)
                return real_popen(*args, **kwargs)

            with patch.object(observer.subprocess, 'Popen', replace_then_launch):
                with self.assertRaisesRegex(ValueError, 'entry changed'):
                    observer.run_captured_entry(captured, [str(path)], root / 'evidence')
            self.assertEqual((root / 'evidence/stdout.bin').read_bytes(), b'held bytes')

    def test_any_wait_exception_closes_the_owned_actual_process_group(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(ownership, '_wait_process_group', side_effect=RuntimeError('fixture wait failure')):
                with self.assertRaisesRegex(RuntimeError, 'fixture wait failure'):
                    self.call(root, fixture_elf(wait=True))
            row = json.loads((root / 'evidence/process.json').read_bytes())
            self.assertTrue(row['cleanup_confirmed'])
            self.assertTrue(row['terminal'])
            self.assertTrue(ownership._process_group_absent(row['pid']))

    def test_unconfirmed_cleanup_never_seals_streams_as_terminal_evidence(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            actual_cleanup = ownership._cleanup_process_group

            def unconfirmed(child, row):
                self.assertTrue(actual_cleanup(child, row))
                row['cleanup_confirmed'] = False
                return False

            with patch.object(ownership, '_wait_process_group', side_effect=RuntimeError('fixture unknown wait')):
                with patch.object(ownership, '_cleanup_process_group', unconfirmed):
                    with self.assertRaisesRegex(RuntimeError, 'fixture unknown wait'):
                        self.call(root, fixture_elf(wait=True))
            row = json.loads((root / 'evidence/process.json').read_bytes())
            self.assertFalse(row['terminal'])
            self.assertNotIn('stdout', row)
            self.assertNotIn('stderr', row)

    def test_native_nonzero_result_retains_failure_without_success(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with self.assertRaisesRegex(ValueError, 'installation failed: 17'):
                self.call(root, fixture_elf(b'failed fixture', status=17))
            row = json.loads((root / 'evidence/process.json').read_bytes())
            self.assertEqual(row['returncode'], 17)
            self.assertTrue(row['terminal'])
            self.assertFalse((root / 'evidence/verified-result.json').exists())

    def test_missing_external_entry_pin_never_creates_output(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with self.assertRaisesRegex(ValueError, 'explicit native Worker installer'):
                observer.install_worker(root / 'worker', root / 'compiler', root / 'cold',
                    root / 'package', 'a' * 64, installer=None, installer_sha256=None, source=root)
            self.assertFalse((root / 'worker').exists())
            self.assertFalse((root / 'worker.native-install-evidence').exists())

    def test_wrong_package_pin_refuses_before_any_native_execution(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            raw = fixture_elf()
            entry = root / observer.ENTRY_NAME
            write_new(entry, raw, 0o500)
            (root / 'package').write_bytes(b'explicit inert package fixture bytes')
            with self.assertRaisesRegex(ValueError, 'package differs'):
                observer.install_worker(root / 'worker', root / 'compiler', root / 'cold',
                    root / 'package', 'a' * 64, installer=entry,
                    installer_sha256=sha256(raw).hexdigest(), source=root)
            self.assertFalse((root / 'worker.native-install-evidence').exists())

    def test_result_readback_binds_every_original_capsule_and_worker(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'worker'
            value = result_fixture(root)
            path, pin = observer.verify_native_result(wire(value), root, 'd' * 64)
            self.assertEqual(path, root / 'worker.json')
            self.assertEqual(pin, value['native_helpers_sha256'])

    def test_every_pinned_result_member_change_refuses(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'worker'
            value = result_fixture(root)
            keys = [name for name in value if name.endswith('_manifest')] + ['python_executable']
            for key in keys:
                with self.subTest(member=key):
                    path = Path(value[key])
                    original = path.read_bytes()
                    path.write_bytes(original + b'changed')
                    try:
                        with self.assertRaisesRegex(ValueError, 'member changed'):
                            observer.verify_native_result(wire(value), root, 'd' * 64)
                    finally:
                        path.write_bytes(original)

    def test_result_scope_package_and_exact_booleans_cannot_be_substituted(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'worker'
            original = result_fixture(root)
            for key, value in (('installed', 1), ('source_attested', False),
                               ('production_activated', True), ('package_sha256', 'e' * 64),
                               ('extra_scope', True)):
                with self.subTest(field=key):
                    with self.assertRaisesRegex(ValueError, 'complete pinned envelope'):
                        observer.verify_native_result(wire(dict(original, **{key: value})), root, 'd' * 64)

    def test_controller_cannot_reference_another_installation(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'worker'
            value = result_fixture(root)
            value['hia_controller_manifest'] = str(root.parent / 'elsewhere/hia-controller.json')
            with self.assertRaisesRegex(ValueError, 'outside this new installation'):
                observer.verify_native_result(wire(value), root, 'd' * 64)


if __name__ == '__main__':
    unittest.main()
