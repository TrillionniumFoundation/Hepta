"""Data-only custody controls; all builder/process calls are explicit test doubles.

These tests exercise request/reply preservation and rejection. They never
compile HIA, map code, invoke a native image, or qualify a cold source.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_current_core_component_custody as custody
from tools.build_hia_source_build import BUNDLE_MAGIC, _named_source_request


class CurrentCoreComponentCustodyDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-batch-custody-data-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.compiler = self.root / 'compiler.input.bin'
        self.cold = self.root / 'cold.input.json'
        self.compiler.write_bytes(b'non-executable compiler input fixture')
        self.cold.write_bytes(b'{"data_fixture":true}\n')
        self.sources = {
            'current_budgeted_core_frontend.hepta': b'frontend source fixture',
            'current_budgeted_core_object.hepta': b'object source fixture',
            'current_budgeted_core_linker.hepta': b'linker source fixture',
        }
        self.images = {name: b'image bytes: ' + name.encode() for name in self.sources}
        self.bootstrap = self.root / 'bootstrap'
        self.retained = self.root / 'bootstrap-batch-originals'

    def bundle(self, sources=None):
        sources = self.sources if sources is None else sources
        raw = bytearray(struct.pack('<3Q', BUNDLE_MAGIC, len(sources) * 2, 0))
        for name, source in sources.items():
            for member, content in ((name, source), (name + '.bin', self.images[name])):
                encoded = member.encode('ascii')
                raw += struct.pack('<3Q', len(encoded), 0o400, len(content)) + encoded + content
        return bytes(raw)

    def prepare_stub(self, bootstrap, compiler, cold):
        self.assertEqual((bootstrap, compiler, cold), (self.bootstrap, self.compiler, self.cold))
        bootstrap.mkdir(mode=0o700)
        executable = b'data-only retained builder fixture'
        kit = b'data-only sourcekit fixture'
        report = {
            'schema': 'hepta.hia.source-build-bootstrap.v1',
            'status': 'NATIVE_SOURCE_BUILDER_BUILT',
            'compiler_sha256': custody.pin(compiler.read_bytes())['sha256'],
            'cold_report_sha256': custody.pin(cold.read_bytes())['sha256'],
            'executable_sha256': custody.pin(executable)['sha256'],
            'sourcekit_sha256': custody.pin(kit)['sha256'],
            'published_native_generation': 2,
            'native_self_repack_equal': True, 'native_compiler_self_rebuild_equal': True,
        }
        for name, raw in (
                ('build.json', custody.wire(report)),
                ('hia-source-build', executable),
                ('sourcekit.bin', kit),
                ('captured-compiler.image.bin', compiler.read_bytes())):
            (bootstrap / name).write_bytes(raw)
            (bootstrap / name).chmod(0o400)
        return bootstrap / 'hia-source-build', executable

    def call(self):
        return custody.compile_recorded_batch(
            self.bootstrap, self.compiler, self.cold, self.sources,
            expected_compiler=self.compiler.read_bytes(), expected_cold=self.cold.read_bytes())

    def report(self):
        return json.loads((self.retained / custody.RECORD_NAME).read_bytes())

    def test_complete_request_reply_and_source_image_pairs_are_retained(self):
        reply = self.bundle()
        with patch.object(custody, '_build_captured', side_effect=self.prepare_stub), \
                patch.object(custody, '_run_captured',
                             return_value=SimpleNamespace(returncode=0, stdout=reply, stderr=b'')) as run:
            images, path, raw_record = self.call()
        run.assert_called_once_with(
            b'data-only retained builder fixture', 'sources', _named_source_request(self.sources),
            self.bootstrap, timeout=120)
        self.assertEqual(images, self.images)
        self.assertEqual(path.read_bytes(), raw_record)
        report = self.report()
        self.assertTrue(report['success'])
        self.assertEqual(len(report['retained_files']), 9)
        self.assertEqual((self.retained / 'request.bin').read_bytes(), _named_source_request(self.sources))
        self.assertEqual((self.retained / 'stdout.bin').read_bytes(), reply)
        self.assertEqual(report['images'], {name: custody.pin(raw) for name, raw in self.images.items()})
        self.assertFalse(report['descendant_cleanup_confirmed_by_this_record'])
        self.assertFalse(report['all_input_equivalence_proved'])

    def test_changed_source_in_complete_reply_is_preserved_and_rejected(self):
        changed = dict(self.sources)
        changed[next(iter(changed))] = b'different source bytes'
        reply = self.bundle(changed)
        with patch.object(custody, '_build_captured', side_effect=self.prepare_stub), \
                patch.object(custody, '_run_captured',
                             return_value=SimpleNamespace(returncode=0, stdout=reply, stderr=b'')):
            with self.assertRaisesRegex(ValueError, 'exact supplied sources'):
                self.call()
        self.assertEqual((self.retained / 'stdout.bin').read_bytes(), reply)
        report = self.report()
        self.assertFalse(report['success'])
        self.assertTrue(report['complete_stdout_observed'])
        self.assertIsNone(report['images'])

    def test_nonzero_exit_keeps_both_complete_original_streams(self):
        with patch.object(custody, '_build_captured', side_effect=self.prepare_stub), \
                patch.object(custody, '_run_captured', return_value=SimpleNamespace(
                    returncode=17, stdout=b'complete refused output', stderr=b'original diagnostic')):
            with self.assertRaisesRegex(ValueError, 'complete native batch: 17'):
                self.call()
        report = self.report()
        self.assertEqual(report['returncode'], 17)
        self.assertFalse(report['success'])
        self.assertEqual((self.retained / 'stdout.bin').read_bytes(), b'complete refused output')
        self.assertEqual((self.retained / 'stderr.bin').read_bytes(), b'original diagnostic')

    def test_timeout_partial_streams_do_not_become_a_terminal_success(self):
        timeout = subprocess.TimeoutExpired(
            ['data-only process double'], 120, output=b'partial stdout', stderr=b'partial stderr')
        with patch.object(custody, '_build_captured', side_effect=self.prepare_stub), \
                patch.object(custody, '_run_captured', side_effect=timeout):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.call()
        report = self.report()
        self.assertTrue(report['timed_out'])
        self.assertTrue(report['operation_invocation_attempted'])
        self.assertFalse(report['native_operation_returned'])
        self.assertFalse(report['complete_stdout_observed'])
        self.assertFalse(report['complete_stderr_observed'])
        self.assertIsNone(report['returncode'])
        self.assertFalse(report['success'])
        self.assertEqual((self.retained / 'stdout.bin').read_bytes(), b'partial stdout')
        self.assertEqual((self.retained / 'stderr.bin').read_bytes(), b'partial stderr')

    def test_builder_compiler_mismatch_refuses_before_the_sources_operation(self):
        def altered_builder(*args):
            result = self.prepare_stub(*args)
            report_path = self.bootstrap / 'build.json'
            report = json.loads(report_path.read_bytes())
            report['compiler_sha256'] = '0' * 64
            report_path.chmod(0o600)
            report_path.write_bytes(custody.wire(report))
            report_path.chmod(0o400)
            return result
        with patch.object(custody, '_build_captured', side_effect=altered_builder), \
                patch.object(custody, '_run_captured') as run:
            with self.assertRaisesRegex(ValueError, 'captured compiler'):
                self.call()
        run.assert_not_called()
        report = self.report()
        self.assertFalse(report['operation_invocation_attempted'])
        self.assertFalse(report['success'])
        self.assertTrue((self.retained / 'bootstrap-report.json').is_file())
        self.assertTrue((self.retained / 'request.bin').is_file())

    def test_one_retention_failure_does_not_discard_later_originals(self):
        original_create = custody.create
        def create_except_request(path, raw, maximum):
            if path.name == 'request.bin':
                raise OSError('data-only controlled retention failure')
            return original_create(path, raw, maximum)
        with patch.object(custody, '_build_captured', side_effect=self.prepare_stub), \
                patch.object(custody, '_run_captured', return_value=SimpleNamespace(
                    returncode=0, stdout=self.bundle(), stderr=b'')), \
                patch.object(custody, 'create', side_effect=create_except_request):
            with self.assertRaisesRegex(ValueError, 'original custody incomplete'):
                self.call()
        report = self.report()
        self.assertFalse(report['success'])
        self.assertEqual(set(report['retention_errors']), {'request.bin'})
        self.assertEqual(len(report['retained_files']), 8)
        self.assertEqual((self.retained / 'stdout.bin').read_bytes(), self.bundle())
        self.assertEqual((self.retained / 'stderr.bin').read_bytes(), b'')

    def test_complete_cold_rejection_precedes_any_output_creation(self):
        output = self.root / 'component-output'
        with patch.object(custody.normal, 'admit_cold_build',
                          side_effect=ValueError('completed matching cold required')) as admission, \
                patch.object(custody, '_build_captured') as builder:
            with self.assertRaisesRegex(ValueError, 'completed matching cold required'):
                custody.build_current_components(output, self.compiler, self.cold)
        admission.assert_called_once_with(self.compiler.read_bytes(), self.cold.read_bytes())
        builder.assert_not_called()
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
