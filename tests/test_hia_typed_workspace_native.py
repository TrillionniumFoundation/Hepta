"""Explicit development native controls; no implicit build or semantic fallback.

The 68 fixed input/result vectors came from an independently written test-only
symbolic oracle. This module never imports that oracle into a product path.
Every admitted example continues through actual nominal and primitive owners.
"""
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
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_typed_workspace_native as typed
from hepta.hia_core_admission_native import installed_core_admission
from hepta.hia_core_module_graph_native import (
    CoreModuleRejected, encode_workspace, installed_module_graph,
)
from hepta.hia_nominal_program_native import SELECTOR, PIN_SELECTOR
from hepta.hia_program import HIAProgramRejected
from tests.hia_typed_workspace_cases import positive_cases, negative_cases, ordinary

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / 'tests/fixtures/hia_typed_workspace_vectors_v1.json'
VECTOR_SHA256 = '4f31356e692945b9309c980a320b21dc0f646c3d4de437505c0075e7abd69e9d'
COMPONENT = None
OBSERVATIONS = []
TYPE_STAGE_OBSERVATIONS = []
CONTROL_COUNT = 9
NOMINAL_DIAGNOSTICS = {
    'same_layout_different_nominal_argument': ('E_HIA_CALL', 'nominal call argument types differ'),
    'two_empty_records_are_distinct': ('E_HIA_CALL', 'nominal call argument types differ'),
    'unused_nominal_return_mismatch': ('E_HIA_TYPE', 'nominal return types differ'),
}


def _json(raw):
    return (json.dumps(raw, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()


def _write(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw)


def _vectors():
    raw = VECTORS.read_bytes()
    if sha256(raw).hexdigest() != VECTOR_SHA256:
        raise ValueError('independent test vector bytes changed')
    value = json.loads(raw)
    if (value['schema'] != 'hepta.hia.typed-workspace-test-vectors.v1'
            or value['count'] != 68 or len(value['cases']) != 68
            or len({row['name'] for row in value['cases']}) != 68):
        raise ValueError('independent test vector inventory changed')
    authors = [(name, None, None, doc) for name, doc in positive_cases()] + negative_cases()
    if len(authors) != 42:
        raise ValueError('original explicit example inventory changed')
    for (name, stage, code, doc), row in zip(authors, value['cases'][:42], strict=True):
        if (name, stage, code, doc) != (row['name'], row['expected_stage'], row['expected_code'], row['document']):
            raise ValueError('independent vector differs from original explicit example')
    return value['cases']


class TypedWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'types', 'functions', 'primitive', 'nominal', 'nominal_sha256', 'observations'}:
            raise ValueError('explicit complete native component selection is required')
        cls.types = typed.installed_typed_workspace(COMPONENT['types'])
        cls.functions = installed_module_graph(COMPONENT['functions'])
        cls.primitive = installed_core_admission(COMPONENT['primitive'])
        cls.observations = Path(COMPONENT['observations'])
        cls.observations.mkdir(mode=0o700)
        cls.type_observations = cls.observations / '_type-stage'
        cls.type_observations.mkdir(mode=0o700)
        cls.native_images = {
            'types': cls.types.image_sha256, 'functions': cls.functions.image_sha256,
            'primitive': cls.primitive.image_sha256,
        }

    def _link(self, doc, **replacements):
        owners = {'native_types': self.types, 'native_graph': self.functions,
                  'native_admission': self.primitive, 'nominal_timeout_seconds': 30}
        owners.update(replacements)
        return typed.link_typed_workspace(doc, **owners)

    def _raw(self, wire, *, capacity=1 << 20, workspace=1 << 20):
        # Fixed independent, disjoint canaries. Refusals must publish no bytes.
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        output = ctypes.create_string_buffer(b'\xa5' * capacity, max(1, capacity))
        state = ctypes.create_string_buffer(workspace)
        status = int(self.types._entry(source, len(wire), output, capacity, state, workspace))
        self.assertEqual(source.raw[:len(wire)], wire)
        return status, output.raw[:capacity]

    def _record_type_stage(self, name, wire, status, output):
        # Save the actual first native type result before any subsequent owner.
        # Full refusal buffers are fixed canaries; preserve their complete hash.
        folder = self.type_observations / name
        folder.mkdir(mode=0o700)
        _write(folder / 'actual-facts.bin', wire)
        has_result = 0 < status <= len(output)
        result = output[:status] if has_result else None
        if result is not None:
            _write(folder / 'actual-types.bin', result)
        value = {'name': name, 'native_image_sha256': self.types.image_sha256,
                 'native_source_sha256': self.types.admitted_source_sha256,
                 'facts_bytes': len(wire), 'facts_sha256': sha256(wire).hexdigest(),
                 'native_returncode': status, 'output_capacity': len(output),
                 'full_output_sha256': sha256(output).hexdigest(),
                 'returned_prefix_saved': has_result,
                 'output_unchanged': output == b'\xa5' * len(output),
                 'result_bytes': len(result) if result is not None else None,
                 'result_sha256': sha256(result).hexdigest() if result is not None else None,
                 'scope': 'ACTUAL_FIRST_NATIVE_TYPE_CALL_BEFORE_DOWNSTREAM_LINK'}
        _write(folder / 'observation.json', _json(value))
        TYPE_STAGE_OBSERVATIONS.append(value)

    def _record(self, name, value, wire=None, result=None, core=None, receipt=None):
        folder = self.observations / name
        folder.mkdir(mode=0o700)
        if wire is not None:
            _write(folder / 'actual-facts.bin', wire)
        if result is not None:
            _write(folder / 'actual-types.bin', result)
        if core is not None:
            _write(folder / 'linked-core.json', core)
        if receipt is not None:
            _write(folder / 'link-receipt.json', _json(receipt))
        value = {'name': name, 'native_images': self.native_images, **value}
        _write(folder / 'observation.json', _json(value))
        OBSERVATIONS.append(value)

    def _case(self, row):
        name, stage = row['name'], row['expected_stage']
        doc = copy.deepcopy(row['document'])
        before = copy.deepcopy(doc)
        if stage == 'framing':
            with self.assertRaises(typed.TypedWorkspaceRejected):
                typed.encode_typed_workspace(doc)
            self.assertEqual(doc, before)
            self._record(name, {'expected_stage': stage, 'framing_refused': True,
                                'native_semantics_executed': False})
            return
        wire, graph = typed.encode_typed_workspace(doc)
        self.assertEqual(wire, base64.b64decode(row['types_base64'], validate=True))
        self.assertEqual(graph, base64.b64decode(row['functions_base64'], validate=True))
        status, output = self._raw(wire)
        self._record_type_stage(name, wire, status, output)
        self.assertEqual(status, row['independent_type_return_code'])
        if stage == 'types':
            self.assertEqual(status, row['expected_code'])
            self.assertEqual(output, b'\xa5' * len(output))
            with self.assertRaises(typed.TypedWorkspaceRejected):
                self._link(doc)
            self.assertEqual(doc, before)
            self._record(name, {'expected_stage': stage, 'native_returncode': status,
                                'output_unchanged': True}, wire=wire)
            return
        expected = base64.b64decode(row['expected-types_base64'], validate=True)
        self.assertEqual((status, output[:status]), (len(expected), expected))
        self.assertEqual(output[status:], b'\xa5' * (len(output) - status))
        if stage == 'functions':
            with self.assertRaises(CoreModuleRejected):
                self._link(doc)
            self._record(name, {'expected_stage': stage, 'native_type_returncode': status,
                                'native_function_refused': True}, wire=wire, result=expected)
        elif stage == 'nominal':
            with self.assertRaises(HIAProgramRejected) as rejected:
                self._link(doc)
            expected_code, expected_message = NOMINAL_DIAGNOSTICS[name]
            self.assertEqual(str(rejected.exception), expected_code + ': ' + expected_message)
            capture = getattr(rejected.exception, 'capture', None)
            self.assertIsInstance(capture, dict)
            self.assertEqual(set(capture), {'admission', 'diagnostic', 'executable_sha256'})
            self.assertNotEqual(capture['admission']['returncode'], 0)
            self.assertEqual(capture['diagnostic']['returncode'], 2)
            self._record(name, {'expected_stage': stage, 'native_type_returncode': status,
                                'expected_nominal_code': expected_code,
                                'expected_nominal_message': expected_message,
                                'native_nominal_refusal': str(rejected.exception),
                                'native_nominal_capture': capture}, wire=wire, result=expected)
        else:
            self.assertIsNone(stage)
            core, receipt = self._link(doc)
            value = json.loads(core)
            entry = next(module for module in doc['modules'] if module['core']['module'] == doc['entry'])
            self.assertEqual(value['exports'], entry['exports'])
            self.assertEqual(receipt['public_export_names'], entry['exports'])
            self.assertEqual(receipt['typed_result_sha256'], sha256(expected).hexdigest())
            self.assertTrue(receipt['native_type_identity_checked_before_erasure'])
            for key in ('reference_type_or_function_resolver_fallback',
                        'reference_nominal_or_primitive_checker_fallback', 'whole_native_workspace_qualified',
                        'fresh_cold_qualified', 'production_activated', 'whole_host_code_or_environment_freshness_proved'):
                self.assertIs(receipt[key], False)
            self.assertEqual(set(receipt['native_owner_source_bindings']), {'types', 'functions', 'primitive'})
            for role, binding in receipt['native_owner_source_bindings'].items():
                self.assertEqual(binding['source_sha256'], binding['admitted_source_sha256'])
                self.assertEqual(binding['image_sha256'], self.native_images[role])
            self._record(name, {'expected_stage': None, 'native_type_returncode': status,
                                'status': receipt['status'], 'entry_exports': value['exports']},
                         wire=wire, result=expected, core=core, receipt=receipt)
        self.assertEqual(doc, before)

    def test_control_header_and_complete_byte_coverage(self):
        wire, _ = typed.encode_typed_workspace(ordinary())
        mutations = [wire[:7], wire[:127], wire[:-1], wire + b'!', b'BADTYP02' + wire[8:]]
        for offset, value in ((8, 0), (16, 129), (32, 129), (40, 65537), (104, 1), (112, 1), (120, 1)):
            changed = bytearray(wire);struct.pack_into('<Q', changed, offset, value);mutations.append(bytes(changed))
        for index, changed in enumerate(mutations):
            with self.subTest(index=index):
                code, out = self._raw(changed)
                self.assertEqual(code, 0xffffffff)
                self.assertEqual(out, b'\xa5' * len(out))

    def test_control_field_occurrence_correspondence_is_native(self):
        wire, _ = typed.encode_typed_workspace(ordinary())
        h = struct.unpack_from('<16Q', wire)
        widths = (2, 7, 7, 3, 3, 7, 3, 3, 4)
        starts, cursor = [], 128
        for count, width in zip(h[1:10], widths, strict=True):
            starts.append(cursor);cursor += count * width * 8
        # Declaration range, exact field ref prefix, and origin module are
        # independent facts. None may conceal an unused occurrence.
        mutations = [(starts[1] + 5 * 8, 1), (starts[8] + 3 * 8, 1),
                     (starts[4], 0), (starts[8], 1)]
        for offset, value in mutations:
            with self.subTest(offset=offset):
                changed = bytearray(wire);struct.pack_into('<Q', changed, offset, value)
                code, out = self._raw(bytes(changed))
                self.assertEqual(code, 0xffffffff)
                self.assertEqual(out, b'\xa5' * len(out))

    def test_control_short_output_and_scratch_never_publish(self):
        wire, _ = typed.encode_typed_workspace(ordinary())
        for capacity, workspace in ((16, 1 << 20), (1 << 20, 16)):
            with self.subTest(capacity=capacity, workspace=workspace):
                code, out = self._raw(wire, capacity=capacity, workspace=workspace)
                self.assertEqual(code, 0xfffffffe)
                self.assertEqual(out, b'\xa5' * len(out))

    def test_control_every_native_owner_is_mandatory(self):
        for key in ('native_types', 'native_graph', 'native_admission'):
            with self.subTest(owner=key), self.assertRaises(typed.TypedWorkspaceRejected):
                self._link(ordinary(), **{key: None})

    def test_control_wrong_first_source_admission_is_not_current_source(self):
        image = ctypes.string_at(self.types._image_address, self.types._image_size)
        other = typed.NativeTypedWorkspace(image, sha256(image).hexdigest())
        other.admitted_source_sha256 = '0' * 64
        with self.assertRaisesRegex(typed.TypedWorkspaceRejected, 'does not admit the current source'):
            self._link(ordinary(), native_types=other)

    def test_control_late_actual_source_drift_is_rejected(self):
        # Only this test-owned source copy changes. The real checkout remains
        # frozen, and the admitted owner initially has the exact same bytes.
        original = typed.SOURCE.read_bytes()
        with tempfile.TemporaryDirectory(prefix='typed-source-control-') as directory:
            path = Path(directory) / 'owner.hepta';path.write_bytes(original);path.chmod(0o600)
            run = typed.NativeTypedWorkspace.run
            calls = []
            def after_native(owner, wire):
                result = run(owner, wire)
                calls.append(sha256(result).hexdigest())
                path.write_bytes(original + b'\n# explicit late test-only source change\n')
                return result
            with patch.object(typed, 'SOURCE', path), patch.object(typed.NativeTypedWorkspace, 'run', after_native):
                with self.assertRaisesRegex(typed.TypedWorkspaceRejected, 'source changed during typed linking'):
                    self._link(ordinary())
            self.assertEqual(len(calls), 1)
            path.write_bytes(original)
            with patch.object(typed, 'SOURCE', path):
                _, receipt = self._link(ordinary())
            self.assertEqual(receipt['native_owner_source_bindings']['types']['source_sha256'], sha256(original).hexdigest())

    def test_control_host_semantic_resolvers_cannot_supply_acceptance(self):
        from hepta.hia_program_composite import _Elaborator, _Types
        with patch.object(_Elaborator, '_reference_lower', side_effect=AssertionError('host lowering forbidden')), \
                patch.object(_Types, 'resolve', side_effect=AssertionError('host nominal resolver forbidden')):
            _, receipt = self._link(ordinary())
        self.assertFalse(receipt['reference_nominal_or_primitive_checker_fallback'])

    def test_control_v1_original_independent_complete_packet_is_unchanged(self):
        # Exact existing v1 independent witness, without starting its VM/seed
        # test class or claiming its entire original test domain passed here.
        from tests.test_hia_core_module_graph_native import independent_case
        raw, expected = independent_case()
        self.assertEqual(self.functions.run(raw), expected)

    def test_control_v1_still_rejects_nominal_workspace_framing(self):
        doc = ordinary();doc['schema'] = 'hepta.hia.core-workspace.v1'
        with self.assertRaises(CoreModuleRejected):
            encode_workspace(doc)


def _make_case(row):
    def run(self):
        self._case(row)
    run.__name__ = 'test_case_' + row['name']
    return run


for _row in _vectors():
    setattr(TypedWorkspaceNativeTests, 'test_case_' + _row['name'], _make_case(_row))


def main():
    global COMPONENT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    args = parser.parse_args()
    inherited = [key for key in os.environ if key.startswith(('HEPTA_HIA_', 'HIA_SAFE_CORE_ARTIFACT_'))]
    if inherited:
        raise ValueError('unselected inherited HIA overrides: ' + ','.join(sorted(inherited)))
    COMPONENT = json.loads(args.component.read_bytes())
    nominal = Path(COMPONENT['nominal']).read_bytes()
    if sha256(nominal).hexdigest() != COMPONENT['nominal_sha256']:
        raise ValueError('explicit nominal selection pin differs')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TypedWorkspaceNativeTests)
    expected = 68 + CONTROL_COUNT
    if suite.countTestCases() != expected:
        raise ValueError('empty or incomplete native test inventory')
    with patch.dict(os.environ, {SELECTOR: COMPONENT['nominal'], PIN_SELECTOR: COMPONENT['nominal_sha256']}):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = (result.wasSuccessful() and result.testsRun == expected and not result.skipped
              and not result.expectedFailures and not result.unexpectedSuccesses
              and len(OBSERVATIONS) == 68 and len({v['name'] for v in OBSERVATIONS}) == 68
              and len(TYPE_STAGE_OBSERVATIONS) == 66
              and len({v['name'] for v in TYPE_STAGE_OBSERVATIONS}) == 66)
    report = {'schema': 'hepta.hia.typed-workspace-native-component-tests.v2',
              'scope': 'FINITE_DEVELOPMENT_COMPONENT_ONLY', 'passed': passed,
              'expected_methods': expected, 'tests_run': result.testsRun,
              'failures': [(str(test), detail) for test, detail in result.failures],
              'errors': [(str(test), detail) for test, detail in result.errors],
              'skipped': result.skipped, 'expected_failures': result.expectedFailures,
              'unexpected_successes': [str(test) for test in result.unexpectedSuccesses],
              'native_case_observations': OBSERVATIONS,
              'actual_first_native_type_observations': TYPE_STAGE_OBSERVATIONS,
              'nominal_diagnostic_contracts': NOMINAL_DIAGNOSTICS,
              'independent_vectors_sha256': VECTOR_SHA256,
              'fresh_cold_qualified': False, 'whole_native_workspace_qualified': False,
              'production_activated': False}
    _write(args.result, _json(report))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
