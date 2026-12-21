"""Real HIA-owned refusal locations, shared across native and public consumers."""
import copy
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import HIAProgramRejected
from hepta.hia_core_diagnostic_protocol import TRAILER_BYTES
from tests.test_hia_core_admission_native import VALID, borrowed_owner, wire


class NativeStructuralDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        from hepta import hia_function_shape_native as function
        from hepta import hia_program_shape_native as program
        from hepta import hia_core_admission_native as core
        cls.temp = tempfile.TemporaryDirectory(prefix='hia-native-diagnostics-')
        cls.folder = Path(cls.temp.name)
        seed, _ = build_seed(cls.folder)
        source = core.SOURCE.with_name('selfhost.hepta').read_bytes()
        first, _ = compile_stage(cls.folder, 'B1', seed, source, image_format='seed-shared')
        compiler, _ = compile_stage(cls.folder, 'B2', first, source)
        assert first.read_bytes() == compiler.read_bytes()
        cls.images, cls.manifests = {}, {}
        for name, module, factory in [('function', function, function.NativeFunctionShape),
                                      ('program', program, program.NativeProgramShape),
                                      ('core', core, core.NativeCoreAdmission)]:
            image, receipt = compile_stage(cls.folder, name, compiler, module.SOURCE.read_bytes())
            assert receipt['forbidden_compiler_modules_loaded'] == []
            raw = image.read_bytes()
            cls.images[name] = factory(raw, sha256(raw).hexdigest())
            manifest = cls.folder / (name + '.json')
            manifest.write_text(json.dumps(dict(schema=module.SCHEMA,
                source_sha256=sha256(module.SOURCE.read_bytes()).hexdigest(),
                image_path=image.name, image_sha256=sha256(raw).hexdigest(),
                compiler_sha256=sha256(compiler.read_bytes()).hexdigest())))
            cls.manifests[name] = manifest

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def refusal(self, name, value, code):
        raw = wire(value)
        with (patch('hepta.hia_program._primitive_structure', side_effect=AssertionError('host structure')),
              patch('hepta.hia_program._function_shape', side_effect=AssertionError('host function')),
              patch('hepta.hia_program._verify_function', side_effect=AssertionError('host body')),
              patch('json.loads', side_effect=AssertionError('host JSON'))):
            with self.assertRaises(HIAProgramRejected) as caught:
                self.images[name].admit(raw)
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_function_value_and_duplicate_definition_paths_are_native(self):
        fn = copy.deepcopy(VALID['functions'][0])
        fn['params'] = [{'name': 'x', 'type': 'u32'}, {'name': 'y', 'type': 'bogus'}]
        error = self.refusal('function', fn, 'E_HIA_TYPE')
        self.assertEqual(error.location['relative_path'], '/params/1')
        self.assertEqual(error.location['value'], 'y')
        self.assertEqual(error.location['kind'], 'value_definition')
        fn['params'][1] = {'name': 'x', 'type': 'u32'}
        error = self.refusal('function', fn, 'E_HIA_SSA')
        self.assertEqual(error.location['relative_path'], '/params/1')
        self.assertEqual(error.location['previous_relative_path'], '/params/0')
        self.assertEqual(error.location['kind'], 'duplicate_definition')
        fn = copy.deepcopy(VALID['functions'][0])
        fn['blocks'][0]['params'] = [{'name': 'x', 'type': 'u32'}]
        fn['blocks'][0]['ops'] = [{'op': 'const', 'args': [],
            'out': [{'name': 'x', 'type': 'u32'}], 'attrs': {'value': 1}}]
        error = self.refusal('function', fn, 'E_HIA_SSA')
        self.assertEqual(error.location['relative_path'], '/blocks/0/ops/0/out/0')
        self.assertEqual(error.location['previous_relative_path'], '/blocks/0/params/0')

    def test_duplicate_block_and_second_same_named_function_keep_rejection_order(self):
        fn = copy.deepcopy(VALID['functions'][0])
        fn['blocks'].append(copy.deepcopy(fn['blocks'][0]))
        error = self.refusal('function', fn, 'E_HIA_CFG')
        self.assertEqual(error.location['relative_path'], '/blocks/1')
        self.assertEqual(error.location['previous_relative_path'], '/blocks/0')
        self.assertEqual(error.location['block_index'], 1)
        value = copy.deepcopy(VALID)
        value['functions'].append(copy.deepcopy(value['functions'][0]))
        for image in ('program', 'core'):
            with self.subTest(image=image):
                value['functions'][1]['returns'] = ['bogus']
                error = self.refusal(image, value, 'E_HIA_TYPE')
                self.assertEqual(error.location['path'], '/functions/1')
                self.assertEqual(error.location['function_index'], 1)
                value['functions'][1]['returns'] = []
                error = self.refusal(image, value, 'E_HIA_NAME')
                self.assertEqual(error.location['path'], '/functions/1')
                self.assertEqual(error.location['previous_path'], '/functions/0')
                self.assertEqual(error.location['kind'], 'duplicate_function')

    def test_actual_core_operation_and_related_loan_are_image_owned(self):
        value = borrowed_owner()
        value['functions'][0]['name'] = 'bad'
        value['functions'].insert(0, copy.deepcopy(VALID['functions'][0]))
        error = self.refusal('core', value, 'E_HIA_LOAN')
        self.assertEqual(error.location, {'kind': 'instruction', 'path': '/functions/1/blocks/0/ops/1',
            'function': 'bad', 'block': 'entry', 'operation': 1, 'function_index': 1, 'block_index': 0})
        self.assertEqual(set(error.related_values), {'owner', 'view'})
        value['functions'][1]['blocks'][0]['ops'].pop()
        error = self.refusal('core', value, 'E_HIA_RESOURCE')
        self.assertEqual(error.location['kind'], 'terminator')
        self.assertEqual(error.location['path'], '/functions/1/blocks/0/term')
        self.assertEqual(set(error.related_values), {'owner', 'view'})

    def test_no_previous_location_leaks_to_document_rejection_or_success(self):
        self.refusal('core', borrowed_owner(), 'E_HIA_LOAN')
        for name in ('program', 'core'):
            with self.subTest(image=name):
                value = copy.deepcopy(VALID); value['schema'] = 'bogus'
                error = self.refusal(name, value, 'E_HIA_SCHEMA')
                self.assertEqual(error.location, {'kind': 'program', 'path': ''})
                self.assertEqual(error.related_values, ())
                self.assertEqual(self.images[name].status(wire(VALID)), 0)
        self.assertEqual(self.images['function'].status(wire(VALID['functions'][0])), 0)

    def test_malformed_native_trailers_fail_closed_after_the_real_image(self):
        image = self.images['core']; original = image._entry
        for offset, replacement in [(0, 0), (16, 0), (104, 65), (88, (1 << 64) - 1), (48, (1 << 64) - 2)]:
            with self.subTest(offset=offset):
                def corrupted(source, size, state, state_size, arena, arena_size):
                    result = original(source, size, state, state_size, arena, arena_size)
                    struct.pack_into('<Q', state, state_size - TRAILER_BYTES + offset, replacement)
                    return result
                with patch.object(image, '_entry', corrupted):
                    with self.assertRaisesRegex(RuntimeError, 'native structural diagnostic'):
                        image.admit(wire(borrowed_owner()))

