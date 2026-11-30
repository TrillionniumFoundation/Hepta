"""Synthetic process-record controls; these tests grant no native or cold authority."""
from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess
import sys
import os
import struct
import tempfile
import unittest
from unittest import mock

from tools import qualify_hia_release_launch as subject
from tools import hia_selfhost_native_observer as transport
from tools import read_hia_cold_native_transport as reader


class ReleaseLaunchNativeObserverTests(unittest.TestCase):
    def fixture(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-launch-native-observation-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        label = 'frontend'
        image = root / 'compiler.bin'
        image.write_bytes(b'explicit-synthetic-unit-compiler')
        payload = b'explicit-synthetic-unit-source'
        observer = b'\x7fELFexplicit-synthetic-unit-observer'
        output = b'\x31' + b'\xa5' * (subject.CAPACITY - 1)
        initial = b'\xa5' * subject.CAPACITY
        source = root / (label + '.input.bin');source.write_bytes(payload)
        target = root / (label + '.output.bin');target.write_bytes(output)
        frame = transport.frame(image.read_bytes(), payload, subject.CAPACITY, subject.CAPACITY, 0)
        request = {'format': 'flat-x86-64', 'transport': 'HIA-emitted-static-ELF-observer-v2',
                   'image': str(image.resolve()), 'image_sha256': sha256(image.read_bytes()).hexdigest(),
                   'source': str(source.resolve()), 'source_sha256': sha256(payload).hexdigest(),
                   'capacity': subject.CAPACITY, 'workspace_size': subject.CAPACITY, 'workspace_fill': 0,
                   'observer_sha256': sha256(observer).hexdigest(), 'shared_output_fd': None,
                   'observe_trap_writes': False, 'output_initial_sha256': sha256(initial).hexdigest(),
                   'frame_sha256': sha256(frame).hexdigest(), 'output': str(target.resolve())}
        receipt = {'result_u64': 1, 'native_elapsed_ns': 7,
                   'runner_sha256': sha256(observer).hexdigest(), 'transport': request['transport'],
                   'fresh_native_exec': True, 'successor_process_reuse': False,
                   'workspace_header': {str(at): 0 for at in transport.WORKSPACE_FIELDS}}
        stdout = b'HIAOBR02' + struct.pack('<2Q', 1, 7) + payload + output + bytes(subject.CAPACITY)
        value = {'root': root, 'label': label, 'image': image, 'payload': payload,
                 'observer': observer, 'request': request, 'receipt': receipt,
                 'output': output, 'stdout': stdout}
        self.retain(value)
        return value

    def retain(self, value, *, stdout=None, stderr=b'', returncode=0, timed_out=False):
        root, label = value['root'], value['label']
        (root / (label + '.request.json')).write_text(json.dumps(value['request'], sort_keys=True) + '\n')
        (root / (label + '.receipt.json')).write_text(json.dumps(value['receipt'], sort_keys=True) + '\n')
        transport.retain_process_streams(root, label, value['stdout'] if stdout is None else stdout,
                                         stderr, request=value['request'], returncode=returncode, timed_out=timed_out)

    def admit(self, value):
        return subject._native_observer_binding(value['root'], value['label'], value['image'], value['payload'],
                                                value['observer'], value['request'], value['receipt'], value['output'])

    def test_complete_original_process_frame_is_consumed(self):
        value = self.fixture()
        self.assertEqual(self.admit(value), sha256(value['observer']).hexdigest())

    def test_native_request_fields_cannot_be_ignored_or_mixed(self):
        changes = {'transport': 'legacy', 'observer_sha256': '0' * 64, 'shared_output_fd': 3,
                   'observe_trap_writes': True, 'output_initial_sha256': '0' * 64,
                   'frame_sha256': '0' * 64, 'workspace_fill': False, 'capacity': subject.CAPACITY + 1,
                   'extra_future_field': True}
        for name, new in changes.items():
            with self.subTest(field=name):
                value = self.fixture();value['request'][name] = new;self.retain(value)
                with self.assertRaises(ValueError):
                    self.admit(value)

    def test_observer_and_actual_compiler_bytes_are_bound(self):
        for name in ('observer', 'compiler'):
            with self.subTest(input=name):
                value = self.fixture()
                if name == 'observer':
                    value['observer'] += b'changed'
                else:
                    value['image'].write_bytes(value['image'].read_bytes() + b'changed')
                with self.assertRaises(ValueError):
                    self.admit(value)

    def test_full_response_source_output_return_and_workspace_are_bound(self):
        for at in (0, 8, 16, 24, 24 + len(b'explicit-synthetic-unit-source'),
                   24 + len(b'explicit-synthetic-unit-source') + subject.CAPACITY):
            with self.subTest(offset=at):
                value = self.fixture();data = bytearray(value['stdout']);data[at] ^= 1
                self.retain(value, stdout=bytes(data))
                with self.assertRaises(ValueError):
                    self.admit(value)

    def test_nonzero_timeout_or_stderr_cannot_be_a_successful_observation(self):
        for options in ({'returncode': 1}, {'returncode': None, 'timed_out': True}, {'stderr': b'failure'}):
            with self.subTest(options=options):
                value = self.fixture();self.retain(value, **options)
                with self.assertRaises(ValueError):
                    self.admit(value)

    def test_missing_or_truncated_original_stream_is_rejected(self):
        for suffix in ('.process-streams.json', '.process.stdout.zlib', '.process.stderr.zlib'):
            for missing in (True, False):
                with self.subTest(suffix=suffix, missing=missing):
                    value = self.fixture();path = value['root'] / (value['label'] + suffix)
                    if missing:path.unlink()
                    else:path.write_bytes(path.read_bytes()[:-1])
                    with self.assertRaises((OSError, ValueError)):
                        self.admit(value)

    def test_last_decoder_callback_cannot_change_captured_earlier_bytes_or_modes(self):
        actual = reader.decode_original_process_streams
        for suffix in ('.input.bin', '.receipt.json', '.process.stdout.zlib'):
            for mode in (False, True):
                with self.subTest(suffix=suffix, mode=mode):
                    value = self.fixture();path = value['root'] / (value['label'] + suffix)
                    def changed(*args, **kwargs):
                        result = actual(*args, **kwargs)
                        if mode:path.chmod(stat.S_IMODE(path.stat().st_mode) ^ 0o100)
                        else:path.write_bytes(path.read_bytes() + b'changed')
                        return result
                    with mock.patch.object(reader, 'decode_original_process_streams', changed):
                        with self.assertRaisesRegex(ValueError, 'changed after complete process observation'):
                            self.admit(value)

    def test_legacy_and_native_transport_selection_remain_explicit(self):
        value = self.fixture()
        with self.assertRaisesRegex(ValueError, 'actual native request differs'):
            subject._observation(value['root'], value['label'], value['image'], value['payload'])
        for field in ('transport', 'observer_sha256', 'shared_output_fd', 'observe_trap_writes',
                      'output_initial_sha256', 'frame_sha256'):
            del value['request'][field]
        self.retain(value)
        with self.assertRaisesRegex(ValueError, 'actual native request differs'):
            subject._observation(value['root'], value['label'], value['image'], value['payload'],
                                 native_observer=value['observer'])

    def test_native_first_read_rejects_fifo_without_opening_a_wait(self):
        value = self.fixture()
        path = value['root'] / (value['label'] + '.receipt.json')
        path.unlink();os.mkfifo(path)
        code = "from pathlib import Path; from tools import qualify_hia_release_launch as q; q._observation(Path(%r), %r, Path(%r), %r, native_observer=%r)" % (
            str(value['root']), value['label'], str(value['image']), value['payload'], value['observer'])
        completed = subprocess.run([sys.executable, '-B', '-c', code], cwd=subject.ROOT,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3)
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn(b'ValueError', completed.stderr)

    def test_produced_image_fifo_after_complete_observer_callback_is_refused(self):
        code = r"""
from hashlib import sha256
import os
from unittest import mock
from tests.test_hia_release_launch_native_observer import ReleaseLaunchNativeObserverTests
from tools import qualify_hia_release_launch as q
from tools import qualify_hia_selfhost as compiler
case=ReleaseLaunchNativeObserverTests()
try:
    value=case.fixture()
    path=value['root']/(value['label']+'.image.bin')
    produced=value['output'][:1];path.write_bytes(produced)
    value['receipt'].update(case=value['label'],produced_image=str(path),produced_sha256=sha256(produced).hexdigest(),produced_bytes=1,
        limits={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':q.CAPACITY,'stack_bytes':8388608,'workspace_bytes':q.CAPACITY})
    case.retain(value)
    actual=q._native_observer_binding
    def after(*args,**kwargs):
        result=actual(*args,**kwargs)
        path.unlink();os.mkfifo(path)
        return result
    with mock.patch.object(compiler,'_compile_observation_size',return_value=1):
        admitted=q._compile_observation(value['root'],value['label'],value['image'],value['payload'],native_observer=value['observer'])
        assert admitted[0]==path
        with mock.patch.object(q,'_native_observer_binding',after):
            try:
                q._compile_observation(value['root'],value['label'],value['image'],value['payload'],native_observer=value['observer'])
            except ValueError:
                pass
            else:
                raise AssertionError('late FIFO produced image was admitted')
finally:
    case.doCleanups()
"""
        completed = subprocess.run([sys.executable, '-B', '-c', code], cwd=subject.ROOT,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3)
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_receipt_transport_reuse_and_boolean_scalar_cannot_be_relabelled(self):
        for name, new in (('fresh_native_exec', False), ('successor_process_reuse', True),
                          ('runner_sha256', '0' * 64), ('native_elapsed_ns', True)):
            with self.subTest(field=name):
                value = self.fixture();value['receipt'][name] = new;self.retain(value)
                with self.assertRaises(ValueError):
                    self.admit(value)


if __name__ == '__main__':
    unittest.main()
