"""Explicit consumer admission tests. Every exercised path is data only.

HIA_CORE_BUILD_TEST_BUNDLE selects the retained real portable bundle for the
three operation preflights and refusal controls. No native entry is called.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).absolute().parents[1]
SPEC = importlib.util.spec_from_file_location('hia_private_emitter_under_test', ROOT / 'tools/emit_hia_core_private_backend.py')
EMIT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = EMIT
SPEC.loader.exec_module(EMIT)
SOURCE = ROOT / 'examples/hia_bootstrap/private_backend_agent_math.hepta'


class ConsumerSourceTests(unittest.TestCase):
    def test_changed_consumer_cannot_be_loaded(self):
        with tempfile.TemporaryDirectory(prefix='hia-emit-source-data-') as directory:
            root = Path(directory)
            (root / 'tools').mkdir()
            raw = (ROOT / 'tools/check_hia_core_private_backend_bundle.py').read_bytes()
            (root / 'tools/check_hia_core_private_backend_bundle.py').write_bytes(b'!' + raw[1:])
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                with EMIT.checked_consumer(root):
                    self.fail('changed consumer was loaded')

    def test_operation_is_required(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            EMIT.main(['--bundle', '/unused', '--input', str(SOURCE), '--check-inputs'])
        self.assertEqual(raised.exception.code, 2)

    def test_pointer_arguments_are_not_a_cli_surface(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            EMIT.main(['--bundle', '/unused', '--input', str(SOURCE), '--operation', 'assemble',
                       '--argument-pointer', '4096', '--check-inputs'])
        self.assertEqual(raised.exception.code, 2)


@unittest.skipUnless(os.environ.get('HIA_CORE_BUILD_TEST_BUNDLE'), 'retained ordinary build bundle not supplied')
class ActualConsumerDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-emit-actual-data-')
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.bundle = Path(os.environ['HIA_CORE_BUILD_TEST_BUNDLE'])
        with EMIT.checked_consumer(ROOT) as consumer:
            with consumer.checked_builder(ROOT) as builder:
                profile = json.loads((ROOT / builder.PROFILE_PATH).read_bytes())
                inputs = {row['path']: builder.bind(ROOT / row['path'],
                          {key: row[key] for key in ('bytes', 'sha256')}) for row in profile['inputs']}
                with builder.dependencies(inputs) as deps:
                    raw = SOURCE.read_bytes()
                    functions = deps.cut.inspect_source(raw, sha256(raw).hexdigest())
                    self.packet = self.directory / 'agent_math.packet'
                    self.packet.write_bytes(deps.cut.pack_module('agent_math', functions, (), ('f0',)))

    def call(self, operation, source, *, module_packets=(), output=None):
        arguments = ['--bundle', str(self.bundle), '--operation', operation,
                     '--input', str(source), '--check-inputs']
        for path in module_packets:
            arguments.extend(('--module-packet', str(path)))
        if output is not None:
            arguments.extend(('--output', str(output)))
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(EMIT, 'emit', side_effect=AssertionError('data check entered native emission')):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = EMIT.main(arguments)
        return code, json.loads(stdout.getvalue() or stderr.getvalue())

    def test_three_complete_operation_preflights_do_not_enter_emission(self):
        rows = [('assemble', SOURCE, ()), ('object', self.packet, ()),
                ('link', self.bundle / 'links/core-private-image.packet',
                 (self.bundle / 'packets/core_library.packet', self.bundle / 'packets/core_entry.packet'))]
        for operation, source, packets in rows:
            with self.subTest(operation=operation):
                output = self.directory / ('not-created-' + operation)
                code, result = self.call(operation, source, module_packets=packets, output=output)
                self.assertEqual(code, 0, result)
                self.assertEqual(result['status'], 'INPUTS_CHECKED_DATA_ONLY')
                self.assertEqual(result['operation'], operation)
                self.assertEqual(result['native_targets_executed'], 0)
                self.assertIs(result['new_artifact_execution_authorized'], False)
                self.assertFalse(output.exists())

    def test_oversize_assembly_input_is_refused(self):
        source = self.directory / 'oversize.hepta'
        source.write_bytes(b'x' * ((1 << 20) + 1))
        code, result = self.call('assemble', source)
        self.assertEqual(code, 1)
        self.assertIn('fixed file bound', result['error'])

    def test_plain_binary_is_not_assembly_input(self):
        source = self.directory / 'wrong-input.bin'
        source.write_bytes(b'\x7fELF\0not HIA assembly\n')
        code, result = self.call('assemble', source)
        self.assertEqual(code, 1)
        self.assertIn('HIA assembly text', result['error'])

    def test_assembly_does_not_accept_unrelated_module_packets(self):
        code, result = self.call('assemble', SOURCE, module_packets=(self.packet,))
        self.assertEqual(code, 1)
        self.assertIn('no module-packet arguments', result['error'])

    def test_old_source_packet_magic_is_refused(self):
        raw = self.packet.read_bytes()
        self.packet.write_bytes(b'OLDCPR01' + raw[8:])
        code, result = self.call('object', self.packet)
        self.assertEqual(code, 1)
        self.assertIn('error', result)

    def test_link_needs_one_complete_source_packet_per_object(self):
        code, result = self.call('link', self.bundle / 'links/core-private-image.packet')
        self.assertEqual(code, 1)
        self.assertIn('one to 64 source module packets', result['error'])

    def test_link_source_packets_cannot_be_reordered(self):
        code, result = self.call('link', self.bundle / 'links/core-private-image.packet',
            module_packets=(self.bundle / 'packets/core_entry.packet', self.bundle / 'packets/core_library.packet'))
        self.assertEqual(code, 1)
        self.assertIn('link input refused', result['error'])

    def test_excessive_packet_count_refuses_before_opening_any_supplied_packet(self):
        never_open = self.directory / 'never-opened.packet'
        observed = []
        original = Path.read_bytes

        def watched(path):
            if path == never_open:
                observed.append(path)
            return original(path)

        with patch.object(Path, 'read_bytes', watched):
            code, result = self.call('link', self.bundle / 'links/core-private-image.packet',
                module_packets=(never_open,) * 65)
        self.assertEqual(code, 1)
        self.assertIn('one to 64 source module packets', result['error'])
        self.assertEqual(observed, [])

    def test_aggregate_bound_refuses_before_opening_the_excess_payload(self):
        packet = self.directory / 'bounded-packet.data'
        packet.write_bytes(b'x' * (1 << 20))
        never_open = self.directory / 'aggregate-excess.data'
        never_open.write_bytes(b'x')
        observed = []
        original = Path.read_bytes

        def watched(path):
            if path == packet or path == never_open:
                observed.append(path)
            return original(path)

        with patch.object(Path, 'read_bytes', watched):
            code, result = self.call('link', self.bundle / 'links/core-private-image.packet',
                module_packets=(packet,) * 8 + (never_open,))
        self.assertEqual(code, 1)
        self.assertIn('existing eight MiB aggregate bound', result['error'])
        self.assertEqual(observed, [packet] * 8)

    def test_existing_output_is_preserved(self):
        output = self.directory / 'existing-output'
        output.mkdir()
        sentinel = output / 'KEEP'
        sentinel.write_bytes(b'unchanged')
        code, result = self.call('assemble', SOURCE, output=output)
        self.assertEqual(code, 1)
        self.assertIn('new directory', result['error'])
        self.assertEqual(list(output.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b'unchanged')

    def test_symbolic_source_path_is_refused(self):
        source = self.directory / 'linked.hepta'
        source.symlink_to(SOURCE)
        code, result = self.call('assemble', source)
        self.assertEqual(code, 1)
        self.assertIn('without symbolic links', result['error'])

    def test_fixed_compiler_image_cannot_be_swapped_by_manifest_rehash(self):
        copied = self.directory / 'bundle'
        shutil.copytree(self.bundle, copied)
        image = copied / 'images/core.hiacpb'
        image.chmod(0o600)
        raw = bytearray(image.read_bytes())
        raw[256] ^= 1
        image.write_bytes(raw)
        manifest = json.loads((copied / 'manifest.json').read_bytes())
        manifest['files']['images/core.hiacpb']['sha256'] = sha256(raw).hexdigest()
        (copied / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.bundle = copied
        code, result = self.call('assemble', SOURCE)
        self.assertEqual(code, 1)
        self.assertIn('complete bundle file', result['error'])


if __name__ == '__main__':
    unittest.main()
