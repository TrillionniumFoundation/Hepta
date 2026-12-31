"""Fixed compiler records: explicit source fixtures and separate real cold controls."""
from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_selfhost_compiler_observation as observation
from tools import hia_selfhost_native_observer as native
from tools import qualify_hia_selfhost as qualification

ROOT = Path(__file__).resolve().parents[1]
CAPACITY = qualification.CAPACITY


class CompilerFunctionObservationSourceTests(unittest.TestCase):
    def test_current_function_boundary_and_legacy_layout_substitution(self):
        compiler = b'nonexecutable current-layout boundary fixture'

        def source(count):
            rows = ['hia-asm.v1 hepta.hia.program.v8 observation_boundary']
            for index in range(count):
                params = 'v0:readbuf,v1:mutbuf,v2:mutbuf' if index == 0 else ''
                value = 'v3' if index == 0 else 'v0'
                rows.extend((f'fn f{index}({params}) -> (u32) effects(read,write,trap) entry(b0)',
                             f'block b0({params})',
                             f'  {value}:u32 = const() {{"value":0}}',
                             f'  ret({value})', 'end'))
            return ('\n'.join(rows) + '\n').encode()

        accepted = source(160)
        captured = observation.capture(compiler, accepted)
        self.assertEqual(len(captured.functions), 160)
        self.assertEqual(captured.functions[-1], ('f159', 0, 1, 1))
        self.assertEqual(captured.request['layout']['maximum_functions'], 160)
        observation.validate_capture(captured, compiler, accepted,
                                     'flat-x86-64', CAPACITY, CAPACITY)
        with self.assertRaisesRegex(ValueError, 'function inventory exceeds the fixed limit'):
            observation.capture(compiler, source(161))
        changed = captured.request
        changed['layout']['maximum_functions'] = 128
        rebound = replace(captured, request_bytes=observation.encoded(changed))
        with self.assertRaisesRegex(ValueError, 'layout or captured source identity differs'):
            observation.validate_capture(rebound, compiler, accepted,
                                         'flat-x86-64', CAPACITY, CAPACITY)

    def test_closed_selection_refuses_arbitrary_offsets_and_non_boolean_values(self):
        with patch.object(qualification, 'invoke') as invoke:
            for value in (None, 0, 1, (), [], {}, 'true'):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                                                compiler_function_observation=value)
            with self.assertRaises(TypeError):
                qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                                            compiler_function_offsets=(4096,))
            with self.assertRaises(ValueError):
                qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                                            image_format='seed-shared', compiler_function_observation=True)
            invoke.assert_not_called()
        for capacity, workspace in ((0, CAPACITY), (CAPACITY, 8), (True, CAPACITY)):
            with self.assertRaises(ValueError):
                observation.validate_selection(True, 'flat-x86-64', capacity, workspace)

    def test_capture_is_bound_to_actual_source_symbols_and_private_definition(self):
        source = qualification.SAMPLE.read_bytes()
        captured = observation.capture(b'explicit source-only compiler fixture', source)
        changed = captured.request
        changed['layout']['function_base'] = CAPACITY + 1
        self.assertEqual(captured.request['layout']['function_base'], 4096)
        rebound = replace(captured, request_bytes=observation.encoded(changed))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, observer = root / 'compiler.fixture', root / 'observer.fixture'
            compiler.write_bytes(b'explicit source-only compiler fixture')
            observer.write_bytes(b'explicit source-only observer fixture')
            with patch.object(native, 'execute') as execute, self.assertRaises(ValueError):
                native.invoke(root, 'refused', observer, compiler, source, capacity=CAPACITY,
                    workspace_size=CAPACITY, workspace_fill=0, compiler_observation=rebound)
            execute.assert_not_called()
            self.assertFalse((root / 'refused.request.json').exists())
        from tools import generate_hia_selfhost as generator
        names = dict(generator.function_names())
        names['get'] = 'f0'
        with patch.object(generator, 'function_names', return_value=names), self.assertRaises(ValueError):
            observation.capture(b'explicit source-only compiler fixture', source)

    @staticmethod
    def fixture(root, label='observed'):
        """Synthetic protocol bytes exercise evidence checks, never qualify native code."""
        source = qualification.SAMPLE.read_bytes()
        compiler = root / 'compiler.fixture'
        compiler.write_bytes(b'nonexecutable compiler fixture')
        observer = root / 'observer.fixture'
        observer.write_bytes(b'nonexecutable observer fixture')
        captured = observation.capture(compiler.read_bytes(), source)
        output, workspace = bytearray(b'\xa5' * CAPACITY), bytearray(CAPACITY)
        size = 96 + 64 * len(captured.functions)
        for at, value in ((64, len(captured.functions)), (1024, len(captured.functions)), (56, size)):
            struct.pack_into('<Q', workspace, at, value)
        for index, (_, params, blocks, results) in enumerate(captured.functions):
            start, base = 96 + index * 64, 4096 + index * 320
            output[start:start + 4] = b'\x55\x48\x89\xe5'
            for offset, value in ((0, start), (16, blocks), (24, params), (184, results)):
                struct.pack_into('<Q', workspace, base + offset, value)
        raw = b'HIAOBR02' + struct.pack('<2Q', size, 17) + source + output + workspace
        process = SimpleNamespace(returncode=0, stdout=raw, stderr=b'')
        with patch.object(native, 'execute', return_value=process):
            result, actual = native.invoke(root, label, observer, compiler, source,
                capacity=CAPACITY, workspace_size=CAPACITY, workspace_fill=0,
                compiler_observation=captured)
        return compiler, source, captured, result, actual

    def test_original_response_and_independent_source_records_gate_publication(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, source, captured, result, output = self.fixture(root)
            metadata = observation.verify(root, 'observed', captured, result, source, output)
            self.assertTrue(metadata['fixed_layout_independently_checked'])
            self.assertFalse(metadata['compiler_admission_authority'])
            self.assertFalse(metadata['native_store_qualified'])
            with patch.object(qualification, 'invoke', return_value=(result, output)):
                image, receipt = qualification.compile_stage(root, 'observed', compiler, source,
                    compiler_function_observation=True)
            self.assertEqual(image.read_bytes(), output[:result['core_u32']])
            self.assertEqual(receipt['compiler_function_observation'], metadata)

    def test_changed_records_and_transport_evidence_never_publish(self):
        for mode in ('workspace', 'response', 'request', 'count', 'start', 'blocks', 'order', 'mode'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                compiler, source, _, result, output = self.fixture(root)
                workspace_path = root / 'observed.compiler-workspace.bin'
                response_path = root / 'observed.compiler-response.bin'
                if mode == 'response':
                    raw = bytearray(response_path.read_bytes())
                    raw[-1] ^= 1
                    response_path.write_bytes(raw)
                elif mode == 'request':
                    path = root / 'observed.request.json'
                    request = json.loads(path.read_bytes())
                    request['compiler_function_observation']['layout']['function_base'] += 8
                    path.write_text(json.dumps(request))
                else:
                    workspace = bytearray(workspace_path.read_bytes())
                    if mode == 'workspace':
                        workspace[-1] ^= 1
                    elif mode == 'order':
                        workspace[4096:4104], workspace[4416:4424] = workspace[4416:4424], workspace[4096:4104]
                    else:
                        offset = {'count': 1024, 'start': 4096, 'blocks': 4112, 'mode': 232}[mode]
                        struct.pack_into('<Q', workspace, offset, struct.unpack_from('<Q', workspace, offset)[0] + 1)
                    workspace_path.write_bytes(workspace)
                    if mode != 'workspace':
                        # Even coordinated receipt edits cannot override independent source semantics.
                        result['compiler_workspace_capture']['sha256'] = observation.digest(workspace)
                        response_path.write_bytes(response_path.read_bytes()[:-CAPACITY] + workspace)
                with patch.object(qualification, 'invoke', return_value=(result, output)):
                    with self.assertRaises(ValueError):
                        qualification.compile_stage(root, 'observed', compiler, source,
                            compiler_function_observation=True)
                self.assertFalse((root / 'observed.image.bin').exists())

    def test_child_refuses_unbound_layout_before_loading_fixture_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, source, captured, _, _ = self.fixture(root)
            descriptor = captured.request
            descriptor['layout']['function_base'] = 1 << 30
            request = {'format': 'flat-x86-64', 'image': str(compiler),
                'image_sha256': observation.digest(compiler.read_bytes()),
                'source': str(root / 'observed.input.bin'), 'source_sha256': observation.digest(source),
                'output': str(root / 'refused.output.bin'), 'capacity': CAPACITY,
                'workspace_size': CAPACITY, 'workspace_fill': 0,
                'compiler_function_observation': descriptor}
            request_path = root / 'refused.request.json'
            request_path.write_text(json.dumps(request))
            for optimized in ([], ['-O']):
                process = subprocess.run([sys.executable, '-I', '-S', '-B', *optimized,
                    str(qualification.CHILD), str(request_path)], capture_output=True, timeout=20)
                self.assertNotEqual(process.returncode, 0)
                self.assertIn(b'compiler observation layout or source identity differs', process.stderr)
                self.assertFalse((root / 'refused.output.bin').exists())


class CompilerFunctionObservationNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_json_preflight import admit_cold_build
        cold_selection = os.environ.get('HEPTA_HIA_COMPILER_OBSERVATION_COLD_REPORT')
        if not cold_selection:
            raise ValueError('native compiler observation requires a matching cold report')
        cold_path = Path(cold_selection).resolve()
        cold = json.loads(cold_path.read_bytes())
        nested_path = Path(cold['nested_report'])
        nested_raw = nested_path.read_bytes()
        if observation.digest(nested_raw) != cold['nested_report_sha256']:
            raise AssertionError('cold qualification bytes differ')
        nested = json.loads(nested_raw)
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        admit_cold_build(cls.compiler.read_bytes(), cold_path.read_bytes())
        cls.observer = nested_path.with_suffix('.evidence') / 'native-observer.elf'
        if observation.digest(cls.observer.read_bytes()) != nested['native_observer_build']['executable_sha256']:
            raise AssertionError('cold observer bytes differ')
        evidence = os.environ.get('HEPTA_HIA_COMPILER_OBSERVATION_EVIDENCE')
        if evidence:
            cls.evidence = Path(evidence).resolve()
            cls.evidence.mkdir(mode=0o700, parents=True)
        else:
            temporary = tempfile.TemporaryDirectory(prefix='hia-compiler-observation-native-')
            cls.addClassCleanup(temporary.cleanup)
            cls.evidence = Path(temporary.name)

    def setUp(self):
        self.folder = self.evidence / self._testMethodName
        self.folder.mkdir(mode=0o700)

    def test_real_disposable_child_and_sealed_observer_agree(self):
        root = self.folder
        with patch.object(qualification, 'NATIVE_OBSERVER', None):
            child, left = qualification.compile_stage(root, 'child', self.compiler,
                qualification.SAMPLE.read_bytes(), compiler_function_observation=True)
        with patch.object(qualification, 'NATIVE_OBSERVER', self.observer):
            sealed, right = qualification.compile_stage(root, 'sealed', self.compiler,
                qualification.SAMPLE.read_bytes(), compiler_function_observation=True)
        self.assertEqual(child.read_bytes(), sealed.read_bytes())
        self.assertEqual(left['compiler_function_observation']['functions'],
                         right['compiler_function_observation']['functions'])
        (root / 'checked-observations.json').write_text(json.dumps({'child': left,
            'sealed': right, 'native_store_qualified': False}, sort_keys=True, indent=2) + '\n')

    def test_real_native_workspace_change_is_rejected_before_publication(self):
        root = self.folder
        actual = qualification.invoke
        def changed(*args, **kwargs):
            result, output = actual(*args, **kwargs)
            path = root / 'changed.compiler-workspace.bin'
            original = path.read_bytes()
            (root / 'changed.original-workspace.bin').write_bytes(original)
            workspace = bytearray(original)
            workspace[4096] ^= 1
            path.write_bytes(workspace)
            (root / 'injected-mutation.json').write_text(json.dumps({
                'kind': 'negative-control-after-actual-native-execution', 'byte_offset': 4096,
                'original_sha256': observation.digest(original),
                'changed_sha256': observation.digest(workspace)}, sort_keys=True) + '\n')
            return result, output
        with patch.object(qualification, 'NATIVE_OBSERVER', self.observer), patch.object(qualification, 'invoke', side_effect=changed):
            with self.assertRaises(ValueError):
                qualification.compile_stage(root, 'changed', self.compiler,
                    qualification.SAMPLE.read_bytes(), compiler_function_observation=True)
        self.assertFalse((root / 'changed.image.bin').exists())


if __name__ == '__main__':
    unittest.main()
