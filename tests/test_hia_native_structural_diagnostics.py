"""Real HIA-owned refusal locations, shared across native and public consumers."""
import copy
from contextlib import contextmanager, ExitStack, redirect_stdout
import io
import os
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
        cls.compiler = compiler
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


    def test_native_related_values_name_only_the_failed_loan_obligation(self):
        from tests.test_hia_program import b, f, i, m, ret
        parent = m(f('calculate', [('n', 'usize')], [], ['alloc', 'trap'], [
            b('start', [('n', 'usize')], [
                i('buffer.new', ['n'], [('owner', 'buffer')]),
                i('borrow.mut', ['owner'], [('parent', 'mutbuf')]),
                i('borrow.read', ['parent'], [('child', 'readbuf')]),
                i('loan.end', ['parent'], [])], ret())]))
        fn = f('calculate', [('left', 'readbuf'), ('right', 'readbuf'), ('spare', 'readbuf')],
               ['readbuf'], [], [
                   b('start', [('left', 'readbuf'), ('right', 'readbuf'), ('spare', 'readbuf')],
                     [], ret('right'))])
        fn['return_loans'] = ['left']
        returned = m(fn)
        edge = m(f('calculate', [('n', 'usize')], [], ['alloc', 'trap'], [
            b('start', [('n', 'usize')], [
                i('buffer.new', ['n'], [('owner', 'buffer')]),
                i('borrow.read', ['owner'], [('reader', 'readbuf')])],
              {'op': 'jump', 'target': 'next', 'args': ['owner']}),
            b('next', [('moved', 'buffer')], [i('owner.drop', ['moved'], [])], ret())]))
        several = copy.deepcopy(edge)
        several['functions'][0]['blocks'][0]['ops'].extend([
            i('buffer.new', ['n'], [('other_owner', 'buffer')]),
            i('borrow.read', ['other_owner'], [('other_reader', 'readbuf')])])
        cases = [
            ('parent-end', parent, 'E_HIA_LOAN', {'parent', 'child'}, '/functions/0/blocks/0/ops/3'),
            ('declared-return', returned, 'E_HIA_LOAN', {'right', 'left'}, '/functions/0/blocks/0/term'),
            ('dropped-edge', edge, 'E_HIA_RESOURCE', {'reader'}, '/functions/0/blocks/0/term'),
            ('several-dropped', several, 'E_HIA_RESOURCE',
             {'reader', 'other_owner', 'other_reader'}, '/functions/0/blocks/0/term'),
        ]
        for label, document, code, values, path in cases:
            document['schema'] = 'hepta.hia.program.v9'
            with self.subTest(case=label):
                error = self.refusal('core', document, code)
                self.assertEqual(set(error.related_values), values)
                self.assertEqual(len(error.related_values), len(values))
                self.assertEqual(error.location['path'], path)
                self.assertEqual(error.location['function'], 'calculate')
                self.assertEqual(error.location['block'], 'start')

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
        for offset, replacement in [(0, 0), (16, 0), (104, 65),
                                    (88, (1 << 64) - 1), (48, (1 << 64) - 2),
                                    (40, (1 << 64) - 2), (80, (1 << 64) - 2),
                                    (40, None), (80, None)]:
            with self.subTest(offset=offset):
                def corrupted(source, size, state, state_size, arena, arena_size):
                    result = original(source, size, state, state_size, arena, arena_size)
                    # None is the actual arena's first invalid node number.
                    # The observation follows a real execution of this image.
                    value = struct.unpack_from('<Q', arena, 8)[0] if replacement is None else replacement
                    struct.pack_into('<Q', state, state_size - TRAILER_BYTES + offset, value)
                    return result
                with patch.object(image, '_entry', corrupted):
                    with self.assertRaisesRegex(RuntimeError, 'native structural diagnostic'):
                        image.admit(wire(borrowed_owner()))



    @contextmanager
    def selected(self, name):
        from hepta import hia_function_shape_native as function
        from hepta import hia_program_shape_native as program
        from hepta import hia_core_admission_native as core
        modules = {'function': function, 'program': program, 'core': core}
        factories = {'function': function.NativeFunctionShape,
                     'program': program.NativeProgramShape,
                     'core': core.NativeCoreAdmission}
        blocked = {'function': ('_reference_function_shape',),
                   'program': ('_reference_primitive_structure',),
                   'core': ('_primitive_structure', '_verify_function')}
        original = factories[name].admit
        calls = []

        def observed(image, raw, **features):
            calls.append(sha256(raw).hexdigest())
            return original(image, raw, **features)

        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ, {}, clear=False))
            for module in modules.values():
                os.environ.pop(module.SELECTOR, None)
            os.environ[modules[name].SELECTOR] = str(self.manifests[name])
            stack.enter_context(patch.object(factories[name], 'admit', observed))
            for method in blocked[name]:
                stack.enter_context(patch('hepta.hia_program.' + method,
                    side_effect=AssertionError('retained host policy ' + method)))
            yield calls

    def public_diagnostic(self, case, *, native_cli=None):
        from hepta import cli
        from hepta.hia_agent_assembly import (
            assemble_program, assemble_program_with_map, HIAAssemblyRejected,
        )
        from hepta.hia_diagnostics import program_diagnostic
        from tests.test_hia_rejection_diagnostics import sdk_diagnostic, checked_span
        from tests.test_hia_cli_native import entry_outcome
        path = self.folder / 'refused-source.hia'
        path.write_bytes(case['source'])
        expected = sdk_diagnostic(case['source'], str(path))
        self.assertEqual(expected['code'], case['code'])
        checked_span(self, case['source'], expected, case['line'])
        if 'path' in case:
            self.assertEqual(expected['span']['path'], case['path'])
        if 'related' in case:
            self.assertEqual([row['path'] for row in expected['related']], case['related'])
        if 'values' in case:
            self.assertEqual({row.get('value') for row in expected['related']}, case['values'])
        for assemble in (assemble_program, assemble_program_with_map):
            with self.assertRaises(HIAAssemblyRejected) as refusal:
                assemble(case['source'], source_name=str(path))
            self.assertEqual(program_diagnostic(refusal.exception), expected)
        for action in ('check-assembly', 'import-assembly', 'verify'):
            output = io.StringIO()
            with redirect_stdout(output):
                result = cli._reference_hia_main([action, str(path)])
            self.assertEqual(result, 1 if action == 'check-assembly' else 2)
            document = json.loads(output.getvalue())
            observed = document['diagnostic'] if action == 'check-assembly' else document['diagnostics'][0]
            self.assertEqual(observed, expected)
            if native_cli is not None:
                actual = entry_outcome([action, str(path)], owner=native_cli)
                self.assertEqual(actual, (('return', result), output.getvalue(), ''))

    def test_actual_selected_shapes_keep_exact_sdk_and_hosted_cli_source_positions(self):
        from tests.test_hia_source_map import structural_refusal_sources
        for name in ('function', 'program', 'core'):
            with self.selected(name) as calls:
                for version in (1, 2):
                    for case in structural_refusal_sources(version):
                        with self.subTest(image=name, version=version, case=case['label']):
                            count = len(calls)
                            self.public_diagnostic(case)
                            self.assertGreater(len(calls), count)

    def test_actual_core_loan_and_function_positions_reach_native_cli(self):
        from tools.build_hia_cli_native import build_development
        from hepta.hia_cli_native import installed_cli
        from tests.test_hia_source_map import loan_refusal_sources, duplicate_function_source
        manifest = build_development(self.folder / 'cli-development', self.compiler)
        owner = installed_cli(str(manifest))
        # This is the explicit development bundle compiled by fresh B2 above;
        # it is not a matching-source cold or whole-release qualification.
        with self.selected('core') as calls:
            for version in (1, 2):
                cases = list(loan_refusal_sources(version))
                for invalid_type in (False, True):
                    source, line = duplicate_function_source(version, invalid_type=invalid_type)
                    cases.append({'source': source, 'line': line,
                        'code': 'E_HIA_TYPE' if invalid_type else 'E_HIA_NAME',
                        'path': '/functions/1/params/0' if invalid_type else '/functions/1'})
                for case in cases:
                    with self.subTest(version=version, code=case['code'], line=case['line']):
                        count = len(calls)
                        self.public_diagnostic(case, native_cli=owner)
                        self.assertGreater(len(calls), count)

    def test_actual_core_positions_survive_agent_artifact_paging_and_replay(self):
        from tests.test_hia_rejection_diagnostics import AgentRejectionDiagnosticTests, checked_span
        from tests.test_hia_source_map import structural_refusal_sources, loan_refusal_sources
        harness = AgentRejectionDiagnosticTests(
            'test_core_refusal_details_are_readable_and_replayable_for_both_assembly_versions')
        harness.setUp()
        try:
            with self.selected('core') as calls:
                for version in (1, 2):
                    cases = [*structural_refusal_sources(version), *loan_refusal_sources(version)]
                    for case in cases:
                        with self.subTest(version=version, case=case['label']):
                            count = len(calls)
                            result, details, expected = harness.rejected_import(case['source'], version)
                            self.assertEqual(result['error']['code'], case['code'])
                            self.assertEqual(details['diagnostic'], expected)
                            checked_span(self, case['source'], expected, case['line'])
                            self.assertEqual(details['related_locations']['total_count'], len(expected['related']))
                            self.assertTrue(details['related_locations']['complete'])
                            self.assertGreater(len(calls), count)
        finally:
            harness.tearDown()

    def test_selected_native_core_keeps_raw_agent_diagnostics_and_canonical_bytes(self):
        from hepta.hia_program import verify_program
        from tests.test_hia_program import b, f, i, m, ret
        from tests.test_hia_rejection_diagnostics import (
            AgentRejectionDiagnosticTests, core_refusal_documents,
        )
        valid = m(f('calculate', [('x', 'u8')], ['u8'], [], [
            b('entry', [('x', 'u8')], [], ret('x'))]))
        valid['schema'] = 'hepta.hia.program.v9'
        canonical = verify_program(valid).canonical_bytes
        returned = m(f('calculate', [('left', 'readbuf'), ('right', 'readbuf')],
                       ['readbuf'], [], [
                           b('entry', [('left', 'readbuf'), ('right', 'readbuf')],
                             [], ret('right'))]))
        returned['functions'][0]['return_loans'] = ['left']
        returned['schema'] = 'hepta.hia.program.v9'
        names = ['owner_' + str(index) for index in range(64)]
        edge = m(f('calculate', [('n', 'usize')], [], ['alloc', 'trap'], [
            b('entry', [('n', 'usize')], [
                i('buffer.new', ['n'], [(name, 'buffer')]) for name in names],
              {'op': 'jump', 'target': 'next', 'args': []}),
            b('next', [], [], ret())]))
        edge['schema'] = 'hepta.hia.program.v9'
        cases = [*core_refusal_documents(), ('declared-return', returned),
                 ('omitted-edge-values', edge)]
        harness = AgentRejectionDiagnosticTests(
            'test_core_json_preserves_actual_function_value_and_loan_contexts')
        harness.setUp()
        try:
            with self.selected('core') as calls:
                self.assertEqual(verify_program(valid).canonical_bytes, canonical)
                harness.session.freeze({'schema': 'hepta.hia.agent.workload.v1',
                    'cases': [{'function': 'calculate', 'arguments': [0]}],
                    'warmup_iterations': 0, 'repetitions': 1})
                candidate = harness.session.import_program(valid)
                self.assertEqual(harness.session.read(candidate), canonical)
                for label, document in cases:
                    with self.subTest(case=label):
                        before = len(calls)
                        details, expected = harness.rejected_core_import(document)
                        self.assertGreaterEqual(len(calls) - before, 2)
                        self.assertEqual(details['diagnostic']['core_location'], expected.location)
                        rows = list(details['diagnostic']['core_related_values'])
                        for reference in details['core_related_values']['pages']:
                            page = harness.session.read_json(reference)
                            self.assertFalse(page['diagnostic_grants_admission'])
                            self.assertEqual(page['source_sha256'], details['source_sha256'])
                            rows.extend(page['core_related_values'])
                        self.assertEqual(rows, list(expected.related_values))
                        self.assertEqual(details['core_related_values']['total_count'], len(rows))
                        self.assertTrue(details['core_related_values']['complete'])
                        if label == 'declared-return':
                            self.assertEqual(set(rows), {'right', 'left'})
                        elif label == 'omitted-edge-values':
                            self.assertEqual(set(rows), set(names))
                            self.assertEqual(len(rows), 64)
                            self.assertEqual(details['core_related_values']['inline_count'], 16)
                            self.assertTrue(details['core_related_values']['pages'])
        finally:
            harness.tearDown()
