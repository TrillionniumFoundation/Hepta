"""Native release-tool bootstrap validation independent of the installer runtime."""
from pathlib import Path
import os
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_release_install as installer
from tools import build_hia_release_selection as selector
from tools.hia_release_native_pack import _batch, _images, ReleasePack, ROLES, LIMIT


def row(name, raw):
    return struct.pack('<3Q', len(name), 0o400, len(raw)) + name.encode() + raw


class NativePackTests(unittest.TestCase):
    def test_selections_require_original_cold_and_paired_source_builder_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'image'
            cold = Path(temp) / 'cold'
            source.write_bytes(b'nonexecutable')
            cold.write_text('{}')
            dest = Path(temp) / 'product'
            for tool in installer, selector:
                options = {'native_pack': True} if tool is installer else {}
                with patch.object(tool, 'invoke', side_effect=AssertionError('fallback')), \
                        patch.object(tool, 'compile_stage', side_effect=AssertionError('fallback')):
                    for values in ({'source_builder_manifest': source}, {'source_builder_manifest_sha256': 'a' * 64}):
                        with self.assertRaises(ValueError):
                            tool.build(dest, None, None, **options, **values)
                    with self.assertRaisesRegex(ValueError, 'matching native cold'):
                        tool.build(dest, source, cold, source_builder_manifest=source,
                                   source_builder_manifest_sha256='a' * 64, **options)
            for value in (True, 1, None, 'true'):
                with self.assertRaisesRegex(ValueError, 'pinned source builder'):
                    installer.build(dest, None, None, native_pack=value)
            self.assertFalse(dest.exists())

    def test_complete_echo_exact_members_and_role_order(self):
        for names in ROLES:
            inputs = {name: b'original-' + name.encode() for name in names}
            header = struct.pack('<8s2Q', b'HIAREL01', len(names), 0)
            self.assertEqual(_batch(inputs), header + b''.join(
                row(k + '.hepta', v) for k, v in inputs.items()))
            result = struct.pack('<8s2Q', b'HIAREL01', 2 * len(names), 0) + b''.join(
                row(k + '.hepta', v) + row(k + '.hepta.bin', b'compiled') for k, v in inputs.items())
            self.assertEqual(_images(result, inputs), dict.fromkeys(names, b'compiled'))
            for bad in (result[:-1], result + b'!', result[1:], bytearray(result),
                        result.replace(b'original-', b'altered!-'), result.replace(b'.bin', b'.elf'),
                        result.replace(struct.pack('<Q', 0o400), struct.pack('<Q', 0o500), 1)):
                with self.assertRaises(ValueError):
                    _images(bad, inputs)
        for invalid in ({}, {'unknown': b'?'}, {'release': b'r', 'frame': b'f'},
                        {'cli': b''}, {'cli': bytes(LIMIT + 1)}, {'cli': bytearray(b'source')}):
            with self.assertRaises(ValueError):
                _batch(invalid)

    def test_native_pack_failure_or_partial_output_cannot_publish(self):
        errors = [subprocess.CompletedProcess(['native'], 2, b'partial', b''),
                  subprocess.CompletedProcess(['native'], 0, b'partial', b'failure'),
                  subprocess.CompletedProcess(['native'], False, b'partial', b''),
                  subprocess.TimeoutExpired(['native'], 20, b'partial', b'timeout')]
        owner = ReleasePack.__new__(ReleasePack)
        for failure in errors:
            options = {'side_effect': failure} if isinstance(failure, BaseException) else {'return_value': failure}
            with tempfile.TemporaryDirectory() as temp, \
                    patch('tools.hia_release_native_pack._sealed_executable',
                          side_effect=lambda _: (os.open(os.devnull, os.O_RDONLY), 15)), \
                    patch('subprocess.run', **options) as run, self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                output = Path(temp)
                try:
                    owner._run(output, 'pack', b'not executed', b'frame')
                finally:
                    self.assertEqual(run.call_count, 1)
                    self.assertEqual(run.call_args.kwargs['env'], {'PATH': ''})
                    self.assertEqual(run.call_args.kwargs['timeout'], 20)
                    self.assertEqual((output / 'native-pack/pack/stdout.bin').read_bytes(), b'partial')
                    self.assertEqual(list(output.iterdir()), [output / 'native-pack'])
