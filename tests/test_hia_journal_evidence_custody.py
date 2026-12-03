"""Persistent caller evidence and real development compiler input custody.

The retention controls deliberately use recording providers and require an
incomplete caller result. The development controls execute the actual compiler
and stop at the first selector manifest, before any ordinary service effect.
"""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


class JournalEvidenceRetentionTests(unittest.TestCase):
    def test_recording_build_is_retained_only_in_the_requested_fresh_directory(self):
        from tools import qualify_hia_agent_journal_callers as qualifier
        import hepta

        class RecordingCase(unittest.TestCase):
            def runTest(self):
                # No selected tool is entered; the actual caller gate must fail.
                self.assertTrue(True)

        class Service:
            def _reference_call(self, *args, **kwargs):
                raise AssertionError('recording retention test executed a service')

        class Session:
            def _run(self, *args, **kwargs):
                raise AssertionError('recording retention test executed a native stage')

        native = ModuleType('hepta.hia_agent_journal_native')
        native.SELECTOR = 'HEPTA_HIA_RECORDING_JOURNAL_TEST_MANIFEST'
        native.TOOLS = tuple('recording-' + str(n) for n in range(12))
        native.JournalSession = Session
        native.installed_agent_journal = lambda path: SimpleNamespace(image_sha256='0' * 64)
        native.call_with_native_journal = lambda *args, **kwargs: None
        service = ModuleType('hepta.hia_agent_service')
        service.HIAAgentService = Service
        builder = ModuleType('tools.build_hia_json_preflight')
        cold = ModuleType('tools.hia_cold_compiler')
        with tempfile.TemporaryDirectory(prefix='hia-journal-evidence-control-') as directory:
            root = Path(directory)
            compiler = root / 'recording-compiler'
            compiler.write_bytes(b'recording only; never executable')
            report = root / 'recording-cold-report.json'
            report.write_text('{}\n')
            cold.compiler_from_cold_report = lambda path: compiler
            source_names = ('hepta/hia_agent_journal_native.py', 'hepta/hia_agent_service.py',
                            'hepta/hia_agent_store.py', 'hepta/hia_agent_contract.py',
                            'tools/generate_hia_agent_journal.py',
                            'tools/qualify_hia_agent_journal_callers.py',
                            'examples/hia_bootstrap/agent_journal.hepta')
            for name in source_names:
                path = root / 'recording-source' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(('recording input: ' + name).encode())
            for retain in (False, True):
                case = root / ('retained' if retain else 'temporary')
                case.mkdir()
                output = case / 'result.json'
                evidence = case / 'evidence'
                builds = []
                def build(folder, selected_compiler, selected_report, *, candidate):
                    self.assertEqual(selected_compiler, compiler)
                    self.assertEqual(selected_report, report)
                    self.assertEqual(candidate, 'agent-journal')
                    folder.mkdir(parents=True)
                    (folder / 'recording.image').write_bytes(b'recording build bytes')
                    manifest = folder / 'manifest.json'
                    manifest.write_text(json.dumps({'recording_only': True,
                                                    'image_path': 'recording.image'}) + '\n')
                    builds.append(manifest)
                    return manifest
                builder.build = build
                argv = ['qualify_hia_agent_journal_callers.py', '--cold-report', str(report),
                        '--output', str(output), '--module', 'recording-only-caller']
                if retain:
                    argv += ['--evidence-directory', str(evidence)]
                with ExitStack() as stack:
                    stack.enter_context(patch.dict(sys.modules, {
                        native.__name__: native, service.__name__: service,
                        builder.__name__: builder, cold.__name__: cold}))
                    stack.enter_context(patch.object(hepta, 'hia_agent_journal_native', native, create=True))
                    stack.enter_context(patch.object(qualifier, 'ROOT', root / 'recording-source'))
                    stack.enter_context(patch.object(sys, 'argv', argv))
                    stack.enter_context(patch.object(unittest.defaultTestLoader, 'loadTestsFromName',
                        side_effect=lambda name: unittest.TestSuite([RecordingCase()])))
                    stack.enter_context(redirect_stdout(io.StringIO()))
                    stack.enter_context(redirect_stderr(io.StringIO()))
                    status = qualifier.main()
                self.assertEqual(status, 1)
                record = json.loads(output.read_text())
                self.assertEqual(record['status'], 'FAIL_OR_INCOMPLETE')
                self.assertEqual(record['tests_run'], 1)
                self.assertFalse(record['all_eleven_tools_entered_selected_driver'])
                self.assertEqual(record['selected_driver_calls'], {})
                self.assertEqual(record['actual_native_stage_returns'], {})
                self.assertEqual(len(builds), 1)
                if retain:
                    self.assertEqual(record['retained_evidence_directory'], str(evidence.resolve()))
                    self.assertEqual(builds[0].parent, evidence / 'build')
                    self.assertEqual((builds[0].parent / 'recording.image').read_bytes(),
                                     b'recording build bytes')
                    self.assertEqual(record['manifest'], json.loads(builds[0].read_bytes()))
                    self.assertEqual(record['manifest_sha256'], sha256(builds[0].read_bytes()).hexdigest())
                else:
                    self.assertIsNone(record['retained_evidence_directory'])
                    self.assertFalse(builds[0].exists())

    def test_existing_evidence_and_output_refuse_without_touching_prior_observations(self):
        from tools import qualify_hia_agent_journal_callers as qualifier
        with tempfile.TemporaryDirectory(prefix='hia-journal-evidence-existing-') as directory:
            root = Path(directory)
            evidence = root / 'evidence'
            evidence.mkdir()
            (evidence / 'sentinel').write_bytes(b'prior retained evidence')
            output = root / 'result.json'
            for existing_output in (False, True):
                if existing_output:
                    output.write_bytes(b'prior output')
                argv = ['qualify_hia_agent_journal_callers.py', '--cold-report', str(root / 'not-read'),
                        '--output', str(output), '--evidence-directory', str(evidence)]
                with patch.object(sys, 'argv', argv), redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as stopped:
                        qualifier.main()
                self.assertEqual(stopped.exception.code, 2)
                self.assertEqual((evidence / 'sentinel').read_bytes(), b'prior retained evidence')
                self.assertEqual(sorted(path.name for path in evidence.iterdir()), ['sentinel'])
                if existing_output:
                    self.assertEqual(output.read_bytes(), b'prior output')
                else:
                    self.assertFalse(output.exists())


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine().lower() in ('x86_64', 'amd64')
                    and shutil.which('ld'), 'Linux x86-64 bootstrap required')
class JournalDevelopmentInputCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import SOURCE, build_seed, compile_stage
        cls.temp = tempfile.TemporaryDirectory(prefix='hia-journal-development-custody-')
        cls.root = Path(cls.temp.name)
        seed, _ = build_seed(cls.root)
        cls.compiler, cls.receipt = compile_stage(cls.root, 'B1', seed, SOURCE.read_bytes(),
                                                  image_format='seed-shared')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_real_development_compilation_binds_source_input_and_compiler_before_manifest(self):
        from hepta import hia_agent_data_json_native as data
        from tests import test_hia_agent_journal_native as original
        from tools import qualify_hia_selfhost as compiler
        source_bytes = data.SOURCE.read_bytes()
        compiler_bytes = self.compiler.read_bytes()
        real_compile = compiler.compile_stage
        write_text = Path.write_text

        class ManifestReached(Exception):
            pass

        for fault in ('unchanged', 'source', 'input', 'compiler'):
            with self.subTest(fault=fault):
                root = self.root / fault
                root.mkdir()
                source = root / 'data-source.hepta'
                source.write_bytes(source_bytes)
                selected_compiler = root / 'compiler.bin'
                selected_compiler.write_bytes(compiler_bytes)
                test = original.JournalNativeTests('test_cached_explicit_selectors_are_readmitted_after_argument_snapshot')
                test.case = root / 'case'
                test.case.mkdir()
                test.manifest = root / 'development-selection.json'
                test.manifest.write_text(json.dumps({'compiler_sha256': sha256(compiler_bytes).hexdigest()}))
                (root / 'agent-journal.request.json').write_text(json.dumps({'image': str(selected_compiler)}))
                manifest = test.case / 'build-data' / 'manifest.json'
                compilations, published = [], []
                def observed_compile(*args, **kwargs):
                    image, receipt = real_compile(*args, **kwargs)
                    compilations.append((image, dict(receipt)))
                    changed = {'source': source, 'compiler': selected_compiler,
                               'input': test.case / 'build-data' / 'agent-data-json.input.bin'}.get(fault)
                    if changed is not None:
                        changed.write_bytes(changed.read_bytes() + b'\n')
                    return image, receipt
                def manifest_boundary(path, value, *args, **kwargs):
                    result = write_text(path, value, *args, **kwargs)
                    if path == manifest:
                        published.append(json.loads(path.read_bytes()))
                        raise ManifestReached('first selector manifest reached; ordinary effects not entered')
                    return result
                with patch.object(data, 'SOURCE', source), patch.object(
                        compiler, 'compile_stage', observed_compile), patch.object(
                        Path, 'write_text', manifest_boundary), patch.dict(os.environ, {original.COLD: ''}):
                    if fault == 'unchanged':
                        with self.assertRaises(ManifestReached):
                            test.test_cached_explicit_selectors_are_readmitted_after_argument_snapshot()
                    else:
                        with self.assertRaisesRegex(AssertionError, 'development selector inputs changed'):
                            test.test_cached_explicit_selectors_are_readmitted_after_argument_snapshot()
                self.assertEqual(len(compilations), 1)
                image, receipt = compilations[0]
                self.assertEqual(receipt['status'], 'returned')
                self.assertEqual(receipt['input_sha256'], sha256(source_bytes).hexdigest())
                self.assertEqual(receipt['artifact_sha256'], sha256(compiler_bytes).hexdigest())
                self.assertEqual(receipt['produced_sha256'], sha256(image.read_bytes()).hexdigest())
                if fault == 'unchanged':
                    self.assertEqual(len(published), 1)
                    self.assertEqual(published[0]['source_sha256'], sha256(source_bytes).hexdigest())
                    self.assertEqual(published[0]['compiler_sha256'], sha256(compiler_bytes).hexdigest())
                    self.assertEqual(published[0]['image_sha256'], sha256(image.read_bytes()).hexdigest())
                else:
                    self.assertEqual(published, [])
                    self.assertFalse(manifest.exists())


if __name__ == '__main__':
    unittest.main()
