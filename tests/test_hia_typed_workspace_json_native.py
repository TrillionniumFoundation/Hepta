"""Finite raw-JSON native development controls, with no implicit image build."""
from __future__ import annotations

import argparse
import base64
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_typed_workspace_json_native as pipeline
from hepta import hia_typed_workspace_native as previous
from hepta.hia_core_admission_native import installed_core_admission
from hepta.hia_core_module_graph_native import CoreModuleRejected, installed_module_graph
from hepta.hia_nominal_program_native import SELECTOR, PIN_SELECTOR
from hepta.hia_program import HIAProgramRejected
from tests.hia_typed_workspace_cases import ordinary

ROOT = Path(__file__).resolve().parents[1]
VECTOR_PATH = ROOT / 'tests/fixtures/hia_typed_workspace_vectors_v1.json'
VECTOR_SHA256 = '4f31356e692945b9309c980a320b21dc0f646c3d4de437505c0075e7abd69e9d'
COMPONENT = None
CASE_OBSERVATIONS = []
CONTROL_COUNT = 14
DIAGNOSTICS = {
    'same_layout_different_nominal_argument': ('E_HIA_CALL', 'nominal call argument types differ'),
    'two_empty_records_are_distinct': ('E_HIA_CALL', 'nominal call argument types differ'),
    'unused_nominal_return_mismatch': ('E_HIA_TYPE', 'nominal return types differ'),
}


def _document(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def _report(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def _write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)


def _vectors():
    raw = VECTOR_PATH.read_bytes()
    if sha256(raw).hexdigest() != VECTOR_SHA256:
        raise ValueError('original independent typed vectors changed')
    value = json.loads(raw)
    rows = value['cases']
    if value['count'] != 68 or len(rows) != 68 or len({r['name'] for r in rows}) != 68:
        raise ValueError('original independent typed case inventory changed')
    return rows


class TypedJsonNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'framing', 'types', 'functions', 'materializer', 'exports', 'primitive',
                'nominal', 'nominal_sha256', 'observations'}:
            raise ValueError('complete explicit native JSON component required')
        cls.owners = {
            'native_facts': pipeline.installed_typed_json_facts(COMPONENT['framing']),
            'native_types': previous.installed_typed_workspace(COMPONENT['types']),
            'native_functions': installed_module_graph(COMPONENT['functions']),
            'native_materializer': pipeline.installed_typed_json_materializer(COMPONENT['materializer']),
            'native_projector': pipeline.installed_typed_json_projector(COMPONENT['exports']),
            'native_admission': installed_core_admission(COMPONENT['primitive']),
        }
        cls.output = Path(COMPONENT['observations'])
        cls.output.mkdir(mode=0o700)

    def _link(self, raw, **replace):
        return pipeline.link_typed_json(raw, **{**self.owners, **replace}, nominal_timeout_seconds=30)

    def _accepted_parts(self, raw):
        typed, functions = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(functions)
        composite, selector = self.owners['native_materializer'].materialize(raw, tr, gr)
        return typed, functions, tr, gr, composite, selector

    def _case(self, row):
        raw = _document(row['document'])
        stage = row['expected_stage']
        actual = {'name': row['name'], 'expected_stage': stage, 'input_sha256': sha256(raw).hexdigest()}
        facts = self.owners['native_facts']
        types = self.owners['native_types']
        functions = self.owners['native_functions']
        real_capture = facts.capture
        real_type = types._entry
        real_function = functions._entry
        buffers = {}

        def capture(data):
            typed, graph = real_capture(data)
            buffers['types.bin'], buffers['functions.bin'] = typed, graph
            return typed, graph

        def type_entry(*args):
            status = int(real_type(*args))
            actual['first_type_returncode'] = status
            out = ctypes.string_at(args[2], args[3])
            actual['first_type_output_bytes'] = len(out)
            actual['first_type_full_output_sha256'] = sha256(out).hexdigest()
            if 0 < status <= len(out):
                buffers['types-result.bin'] = out[:status]
            else:
                actual['type_refusal_output_unchanged'] = out == b'\0' * len(out)
            return status

        def function_entry(*args):
            status = int(real_function(*args))
            actual['function_returncode'] = status
            if 0 < status <= args[3]:
                buffers['functions-result.bin'] = ctypes.string_at(args[2], status)
            return status

        try:
            with patch.object(facts, 'capture', capture), patch.object(types, '_entry', type_entry), \
                    patch.object(functions, '_entry', function_entry):
                if stage == 'framing':
                    with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.stage, 'framing')
                    self.assertNotIn('first_type_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'types':
                    with self.assertRaises(previous.TypedWorkspaceRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], stage)
                    self.assertEqual(actual['first_type_returncode'], row['expected_code'])
                    self.assertTrue(actual['type_refusal_output_unchanged'])
                    self.assertNotIn('function_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'functions':
                    with self.assertRaises(CoreModuleRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], stage)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'nominal':
                    with self.assertRaises(HIAProgramRejected) as caught:
                        self._link(raw)
                    code, message = DIAGNOSTICS[row['name']]
                    self.assertEqual(str(caught.exception), code + ': ' + message)
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], stage)
                    self.assertNotEqual(caught.exception.capture['admission']['returncode'], 0)
                    self.assertEqual(caught.exception.capture['diagnostic']['returncode'], 2)
                    actual['refusal'] = str(caught.exception)
                    actual['native_nominal_capture'] = caught.exception.capture
                else:
                    self.assertIsNone(stage)
                    core, receipt = self._link(raw)
                    entry = next(m for m in row['document']['modules'] if m['core']['module'] == row['document']['entry'])
                    self.assertEqual(json.loads(core)['exports'], entry['exports'])
                    self.assertEqual([r['stage'] for r in receipt['stages']],
                                     ['framing', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive'])
                    self.assertEqual(set(receipt['native_owner_source_bindings']),
                                     {'framing', 'types', 'functions', 'materializer', 'exports', 'primitive'})
                    for r in receipt['native_owner_source_bindings'].values():
                        self.assertEqual(r['source_sha256'], r['admitted_source_sha256'])
                    for key in ('raw_json_decoded_by_hia', 'facts_captured_by_hia',
                                'materialization_and_entry_exports_by_hia', 'native_type_identity_checked_before_erasure'):
                        self.assertIs(receipt[key], True)
                    for key in ('host_json_value_graph', 'host_type_or_function_resolver',
                                'host_nominal_or_primitive_fallback', 'single_native_executable_pipeline',
                                'whole_host_code_or_environment_freshness_proved', 'fresh_cold_qualified', 'production_activated'):
                        self.assertIs(receipt[key], False)
                    buffers['linked-core.json'] = core
                    buffers['link-receipt.json'] = _report(receipt)
                    actual['status'] = receipt['status']
            if stage != 'framing':
                self.assertEqual(buffers['types.bin'], base64.b64decode(row['types_base64'], validate=True))
                self.assertEqual(buffers['functions.bin'], base64.b64decode(row['functions_base64'], validate=True))
                self.assertEqual(actual['first_type_returncode'], row['independent_type_return_code'])
                if stage != 'types':
                    self.assertEqual(buffers['types-result.bin'], base64.b64decode(row['expected-types_base64'], validate=True))
        finally:
            folder = self.output / row['name']
            folder.mkdir(mode=0o700)
            _write(folder / 'input.json', raw)
            for name, data in buffers.items():
                _write(folder / name, data)
            actual['captured_outputs'] = {n: {'bytes': len(b), 'sha256': sha256(b).hexdigest()} for n, b in buffers.items()}
            _write(folder / 'observation.json', _report(actual))
            CASE_OBSERVATIONS.append(actual)

    def test_json_whitespace_key_order_and_unicode_escapes_preserve_native_facts(self):
        doc = ordinary()
        def reverse(value):
            if type(value) is dict:
                return {k: reverse(v) for k, v in reversed(list(value.items()))}
            if type(value) is list:
                return [reverse(v) for v in value]
            return value
        original = _document(doc)
        variants = [json.dumps(reverse(doc), ensure_ascii=False, indent=3).encode(),
                    original.replace(b'"modules"', b'"\\u006dodules"').replace(b'"u64"', b'"\\u007564"'),
                    b'\r\n\t ' + original + b' \t\n']
        expected_facts = self.owners['native_facts'].capture(original)
        expected_core, _ = self._link(original)
        for raw in variants:
            with self.subTest(sha256=sha256(raw).hexdigest()):
                self.assertEqual(self.owners['native_facts'].capture(raw), expected_facts)
                core, _ = self._link(raw)
                self.assertEqual(core, expected_core)

    def test_duplicate_keys_including_decoded_spelling_are_refused_before_policies(self):
        raw = _document(ordinary())
        variants = [b'{"entry":"app",' + raw[1:], b'{"\\u0065ntry":"app",' + raw[1:],
                    raw.replace(b'"field":"n"', b'"field":"n","\\u0066ield":"n"')]
        for wire in variants:
            with self.subTest(sha256=sha256(wire).hexdigest()), \
                    patch.object(self.owners['native_types'], 'run', side_effect=AssertionError('type policy reached')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self._link(wire)
                self.assertEqual(caught.exception.stage, 'framing')

    def test_malformed_json_utf8_and_trailing_values_do_not_reach_policies(self):
        raw = _document(ordinary())
        for wire in (raw[:-1], raw + b'{}', b'\xff' + raw, raw.replace(b'"app"', b'"\\ud800"', 1),
                     raw.replace(b'23', b'NaN', 1)):
            with self.subTest(sha256=sha256(wire).hexdigest()), \
                    patch.object(self.owners['native_types'], 'run', side_effect=AssertionError('type policy reached')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self._link(wire)
                self.assertEqual(caught.exception.stage, 'framing')

    def test_only_grammatical_type_occurrences_are_rewritten(self):
        doc = ordinary()
        model = doc['modules'][1]['core']
        model['types'][0]['fields'][0]['name'] = 'Cell'
        unwrap = model['functions'][0]
        unwrap['params'][0]['name'] = 'Cell'
        unwrap['blocks'][0]['params'][0]['name'] = 'Cell'
        unwrap['blocks'][0]['ops'][0]['args'] = ['Cell']
        unwrap['blocks'][0]['ops'][0]['attrs']['field'] = 'Cell'
        raw = _document(doc)
        _, _, _, _, composite, _ = self._accepted_parts(raw)
        value = json.loads(composite)
        self.assertEqual(value['types'][0]['name'], 't0')
        self.assertEqual(value['types'][0]['fields'][0]['name'], 'Cell')
        lowered_input = value['functions'][1]
        self.assertEqual(lowered_input['params'][0], {'name': 'Cell', 'type': 't0'})
        self.assertEqual(lowered_input['blocks'][0]['ops'][0]['args'], ['Cell'])
        self.assertEqual(lowered_input['blocks'][0]['ops'][0]['attrs']['field'], 'Cell')
        self._link(raw)

    def test_private_generated_names_do_not_capture_public_names_or_type_names(self):
        doc = ordinary()
        doc['modules'][0]['core']['functions'][0]['name'] = 'f1'
        doc['modules'][0]['exports'] = ['f1']
        model = doc['modules'][1]
        model['core']['types'][0]['name'] = 't0'
        model['type_exports'] = ['t0']
        model['core']['functions'][0]['params'][0]['type'] = 't0'
        model['core']['functions'][0]['blocks'][0]['params'][0]['type'] = 't0'
        doc['modules'][0]['type_imports'][0]['symbol'] = 't0'
        raw = _document(doc)
        _, _, _, _, composite, _ = self._accepted_parts(raw)
        names = [f['name'] for f in json.loads(composite)['functions']]
        self.assertEqual(names[0], 'f1')
        self.assertEqual(len(names), len(set(names)))
        core, _ = self._link(raw)
        self.assertEqual(json.loads(core)['exports'], ['f1'])

    def test_all_six_source_bound_native_owners_are_mandatory(self):
        for key in self.owners:
            with self.subTest(owner=key), self.assertRaises(pipeline.TypedJsonRejected):
                self._link(_document(ordinary()), **{key: None})

    def test_wrong_first_source_binding_for_each_role_is_refused_before_execution(self):
        for key, owner in self.owners.items():
            with self.subTest(owner=key):
                image = ctypes.string_at(owner._image_address, owner._image_size)
                other = type(owner)(image, sha256(image).hexdigest())
                other.admitted_source_sha256 = '0' * 64
                with patch.object(self.owners['native_facts'], 'capture', side_effect=AssertionError('native stage reached')):
                    with self.assertRaisesRegex(pipeline.TypedJsonRejected, 'current source bytes'):
                        self._link(_document(ordinary()), **{key: other})

    def test_late_actual_source_change_is_refused_for_each_role(self):
        for constant in ('FACTS_SOURCE', 'TYPE_SOURCE', 'GRAPH_SOURCE', 'MATERIAL_SOURCE', 'PROJECT_SOURCE', 'CORE_SOURCE'):
            with self.subTest(source=constant), tempfile.TemporaryDirectory(prefix='typed-json-source-') as directory:
                original = getattr(pipeline, constant).read_bytes()
                path = Path(directory) / 'source.hepta'
                path.write_bytes(original)
                path.chmod(0o600)
                actual = self.owners['native_admission'].admit
                calls = []
                def drift(raw):
                    result = actual(raw)
                    calls.append(sha256(raw).hexdigest())
                    path.write_bytes(original + b'\n# explicit source-custody negative control\n')
                    return result
                with patch.object(pipeline, constant, path), patch.object(self.owners['native_admission'], 'admit', drift):
                    with self.assertRaisesRegex(pipeline.TypedJsonRejected, 'source changed during typed JSON linking'):
                        self._link(_document(ordinary()))
                self.assertEqual(len(calls), 1)
                path.write_bytes(original)
                with patch.object(pipeline, constant, path):
                    self._link(_document(ordinary()))

    def test_host_json_transport_and_semantic_resolvers_cannot_supply_acceptance(self):
        from contextlib import ExitStack
        from hepta import hia_program
        from hepta.hia_program_composite import _Elaborator, _Types
        forbidden = AssertionError('host JSON graph or semantic fallback forbidden')
        with ExitStack() as stack:
            for name in ('_capture', '_type_result', '_graph_result', 'decode_json', 'bounded_json_wire', '_link_bound_document'):
                stack.enter_context(patch.object(previous, name, side_effect=forbidden))
            stack.enter_context(patch.object(_Elaborator, '_reference_lower', side_effect=forbidden))
            stack.enter_context(patch.object(_Types, 'resolve', side_effect=forbidden))
            stack.enter_context(patch.object(hia_program, '_verify_program_reference', side_effect=forbidden))
            core, receipt = self._link(_document(ordinary()))
        self.assertEqual(json.loads(core)['exports'], ['main'])
        self.assertFalse(receipt['host_json_value_graph'])

    def test_private_materializer_rejects_malformed_native_reply_frames(self):
        raw = _document(ordinary())
        typed, functions = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(functions)
        mutations = []
        for offset, value in ((0, 0), (8, 999), (64, 999), (72, 1), (80, 999)):
            changed = bytearray(tr)
            struct.pack_into('<Q', changed, offset, value)
            mutations.append((bytes(changed), gr))
        for offset, value in ((0, 0), (8, 999), (48, 999), (56, 1), (64, 999)):
            changed = bytearray(gr)
            struct.pack_into('<Q', changed, offset, value)
            mutations.append((tr, bytes(changed)))
        for index, (a, b) in enumerate(mutations):
            with self.subTest(index=index), self.assertRaises(pipeline.TypedJsonRejected) as caught:
                self.owners['native_materializer'].materialize(raw, a, b)
            self.assertEqual(caught.exception.stage, 'materializer')

    def test_private_export_projector_rejects_unknown_duplicate_and_malformed_selectors(self):
        raw = _document(ordinary())
        _, _, _, _, composite, selector = self._accepted_parts(raw)
        _, lowered, profile, _ = pipeline.lower_nominal(composite, timeout_seconds=30)
        self.assertEqual(profile, 1)
        bad = []
        for offset, value in ((0, 0), (8, 129), (16, 1), (24, 1), (32, 1)):
            changed = bytearray(selector)
            struct.pack_into('<Q', changed, offset, value)
            bad.append(bytes(changed))
        def select(names):
            encoded = [name.encode() for name in names]
            header = struct.pack('<8s3Q', b'HIAJXP01', len(encoded), sum(map(len, encoded)), 0)
            cursor, rows = 0, []
            for name in encoded:
                rows.append(struct.pack('<2Q', cursor, len(name)))
                cursor += len(name)
            return header + b''.join(rows) + b''.join(encoded)
        bad.extend((select(['absent']), select(['main', 'main'])))
        for index, packet in enumerate(bad):
            with self.subTest(index=index), self.assertRaises(pipeline.TypedJsonRejected) as caught:
                self.owners['native_projector'].project(lowered, packet)
            self.assertEqual(caught.exception.stage, 'exports')

    def test_unknown_function_fields_are_preserved_for_complete_nominal_refusal(self):
        doc = ordinary()
        doc['modules'][1]['core']['functions'][1]['not_a_language_field'] = 'Remote'
        raw = _document(doc)
        _, _, _, _, composite, _ = self._accepted_parts(raw)
        self.assertEqual(json.loads(composite)['functions'][2]['not_a_language_field'], 'Remote')
        with self.assertRaises(HIAProgramRejected) as caught:
            self._link(raw)
        self.assertTrue(str(caught.exception).startswith('E_HIA_FORMAT:'))
        self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'nominal')

    def test_short_native_output_and_state_are_refused_before_writes(self):
        raw = _document(ordinary())
        source = ctypes.create_string_buffer(raw, len(raw))
        for key in ('native_facts', 'native_materializer', 'native_projector'):
            with self.subTest(owner=key):
                output = ctypes.create_string_buffer(b'\xa5' * 64, 64)
                state = ctypes.create_string_buffer(b'\x6b' * 64, 64)
                status = self.owners[key]._entry(source, len(raw), output, 64, state, 64)
                self.assertEqual(status, 0xfffffffe)
                self.assertEqual(output.raw, b'\xa5' * 64)
                self.assertEqual(state.raw, b'\x6b' * 64)
                self.assertEqual(source.raw, raw)

    def test_public_json_bridge_accepts_only_immutable_raw_bytes(self):
        raw = _document(ordinary())
        for value in (ordinary(), raw.decode(), bytearray(raw), memoryview(raw), b''):
            with self.subTest(type=type(value).__name__), self.assertRaises(pipeline.TypedJsonRejected):
                self._link(value)


def _case_method(row):
    def run(self):
        self._case(row)
    run.__name__ = 'test_case_' + row['name']
    return run


for _row in _vectors():
    setattr(TypedJsonNativeTests, 'test_case_' + _row['name'], _case_method(_row))


def main():
    global COMPONENT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--component', type=Path, required=True)
    p.add_argument('--result', type=Path, required=True)
    a = p.parse_args()
    inherited = [k for k in os.environ if k.startswith(('HEPTA_HIA_', 'HIA_SAFE_CORE_ARTIFACT_'))]
    if inherited:
        raise ValueError('inherited HIA selections are forbidden: ' + ','.join(sorted(inherited)))
    COMPONENT = json.loads(a.component.read_bytes())
    raw = Path(COMPONENT['nominal']).read_bytes()
    if sha256(raw).hexdigest() != COMPONENT['nominal_sha256']:
        raise ValueError('explicit complete nominal selection pin changed')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TypedJsonNativeTests)
    expected = 68 + CONTROL_COUNT
    if suite.countTestCases() != expected:
        raise ValueError('empty or incomplete native JSON test inventory')
    with patch.dict(os.environ, {SELECTOR: COMPONENT['nominal'], PIN_SELECTOR: COMPONENT['nominal_sha256']}):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = (result.wasSuccessful() and result.testsRun == expected and not result.skipped
              and not result.expectedFailures and not result.unexpectedSuccesses
              and len(CASE_OBSERVATIONS) == 68 and len({r['name'] for r in CASE_OBSERVATIONS}) == 68
              and sum('first_type_returncode' in r for r in CASE_OBSERVATIONS) == 66
              and sum('function_returncode' in r for r in CASE_OBSERVATIONS) == 28
              and sum(r.get('status') == 'NATIVE_ADMITTED_UNPUBLISHED' for r in CASE_OBSERVATIONS) == 22)
    report = {'schema': 'hepta.hia.typed-json-native-development-tests.v1', 'passed': passed,
              'scope': 'FINITE_DEVELOPMENT_COMPONENT_ONLY', 'expected_methods': expected,
              'tests_run': result.testsRun, 'skipped': result.skipped,
              'failures': [(str(t), d) for t, d in result.failures],
              'errors': [(str(t), d) for t, d in result.errors],
              'expected_failures': result.expectedFailures,
              'unexpected_successes': [str(t) for t in result.unexpectedSuccesses],
              'cases': CASE_OBSERVATIONS, 'independent_vectors_sha256': VECTOR_SHA256,
              'fresh_cold_qualified': False, 'single_native_executable_qualified': False,
              'production_activated': False}
    _write(a.result, _report(report))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
