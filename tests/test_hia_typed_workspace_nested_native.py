"""Finite native v3 nested-record controls; never build or select implicit images."""
from __future__ import annotations

import argparse
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from hepta import hia_typed_workspace_json_native as pipeline
from hepta import hia_typed_workspace_native as policy
from hepta.hia_nominal_program_native import PIN_SELECTOR, SELECTOR
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_composite import _Types
from tests import test_hia_typed_workspace_json_native as original_json
from tests.hia_typed_workspace_cases import ordinary
from tests.hia_typed_workspace_nested_cases import three_modules

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'tests/fixtures/hia_typed_workspace_nested_vectors_v1.json'
VECTOR_SHA256 = 'd91c3dc705255b5d3d50dbeb2b995a6155b8a1d21994fbc69f278ccb3944a974'
COMPONENT = None
OBSERVATIONS = []
CONTROL_OBSERVATIONS = []
CONTROL_COUNT = 6


def _wire(document):
    return json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def _json(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode()


def _write(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw)


def _rows():
    raw = VECTOR.read_bytes()
    if sha256(raw).hexdigest() != VECTOR_SHA256:
        raise ValueError('fixed nested-record vectors changed')
    value = json.loads(raw)
    rows = value['cases']
    if value['count'] != 44 or len(rows) != 44 or len({r['name'] for r in rows}) != 44:
        raise ValueError('incomplete nested-record vector inventory')
    return rows


def _mechanical_expected_facts(document):
    # The unchanged original encoder frames every occurrence but resolves none.
    # Its v2 schema guard is satisfied only on this independent test copy.
    # Restoring the explicit v3 magic does not run a host type/name resolver.
    copied = copy.deepcopy(document)
    copied['schema'] = 'hepta.hia.core-workspace.v2'
    types, functions = policy.encode_typed_workspace(copied)
    if document['schema'] == 'hepta.hia.core-workspace.v3':
        types = b'HIATYP03' + types[8:]
    return types, functions


def _allocation(wire):
    _, nm, nt, ni, nx, nr, nf, ne, nd, nfield, *_ = struct.unpack_from('<16Q', wire)
    size = 80 + 8 * (nm + nt + ni + nr + ne)
    scratch = size + 8 * (nt + nf + nm + nd)
    return size, scratch


class NestedRecordNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original_json.COMPONENT = COMPONENT
        # Reuse the exact original explicit six-owner installation contract.
        original_json.TypedJsonNativeTests.setUpClass.__func__(cls)

    def _link(self, raw):
        return pipeline.link_typed_json(raw, **self.owners, nominal_timeout_seconds=30)

    def _parts(self, raw):
        typed, functions = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(functions)
        composite, selector = self.owners['native_materializer'].materialize(raw, tr, gr)
        return typed, functions, tr, gr, composite, selector

    def _identities(self, typed_reply):
        magic, nm, nt = struct.unpack_from('<8s2Q', typed_reply)
        self.assertIn(magic, (b'HIATYR02', b'HIATYR03'))
        self.assertEqual(struct.unpack_from('<' + str(nt) + 'Q', typed_reply, 80 + 8 * nm),
                         tuple(4096 + i for i in range(nt)))

    def _reference_widths(self, definitions, expected):
        self.assertEqual(len(definitions), len(expected))
        # Fresh independent reference state for each root prevents a shorter
        # prior cached path from hiding the complete structural depth.
        actual = [len(_Types(definitions).resolve(d['name']).flat) for d in definitions]
        self.assertEqual(actual, expected)
        return actual

    def _case(self, row):
        raw = _wire(row['document'])
        stage = row['expected_stage']
        actual = {'name': row['name'], 'scope': row['scope'], 'expected_stage': stage,
                  'input_sha256': sha256(raw).hexdigest(), 'native_stages': []}
        buffers = {}
        facts = self.owners['native_facts']
        types = self.owners['native_types']
        functions = self.owners['native_functions']
        materializer = self.owners['native_materializer']
        real_capture, real_type = facts.capture, types._entry
        real_function, real_materialize = functions._entry, materializer.materialize

        def capture(data):
            actual['native_stages'].append('framing')
            tr, gr = real_capture(data)
            buffers['types.bin'], buffers['functions.bin'] = tr, gr
            return tr, gr

        def type_entry(*args):
            actual['native_stages'].append('types')
            status = int(real_type(*args))
            actual['first_type_returncode'] = status
            output = ctypes.string_at(args[2], args[3])
            actual['first_type_full_output_sha256'] = sha256(output).hexdigest()
            if 0 < status <= len(output):
                buffers['types-result.bin'] = output[:status]
            else:
                actual['type_refusal_output_unchanged'] = output == b'\0' * len(output)
            return status

        def function_entry(*args):
            actual['native_stages'].append('functions')
            status = int(real_function(*args))
            actual['function_returncode'] = status
            if 0 < status <= args[3]:
                buffers['functions-result.bin'] = ctypes.string_at(args[2], status)
            return status

        def materialize(*args):
            actual['native_stages'].append('materializer')
            composite, selector = real_materialize(*args)
            buffers['nominal-input.json'], buffers['entry-selector.bin'] = composite, selector
            return composite, selector

        try:
            with patch.object(facts, 'capture', capture), patch.object(types, '_entry', type_entry), \
                    patch.object(functions, '_entry', function_entry), \
                    patch.object(materializer, 'materialize', materialize):
                if stage == 'framing':
                    with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.stage, 'framing')
                    self.assertNotIn('first_type_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif row['scope'] == 'TYPE_POLICY_ONLY':
                    typed, functions_wire = facts.capture(raw)
                    if stage == 'types':
                        with self.assertRaises(policy.TypedWorkspaceRejected) as caught:
                            types.run(typed)
                        self.assertEqual(actual['first_type_returncode'], row['expected_code'])
                        self.assertTrue(actual['type_refusal_output_unchanged'])
                        actual['refusal'] = str(caught.exception)
                    else:
                        self.assertIsNone(stage)
                        reply = types.run(typed)
                        self.assertEqual(reply[:8], b'HIATYR03')
                        self._identities(reply)
                        actual['reference_flat_widths'] = self._reference_widths(
                            row['document']['modules'][0]['core']['types'], row['expected_flat_widths'])
                        actual['status'] = 'NATIVE_TYPE_POLICY_ACCEPTED_ONLY'
                    self.assertNotIn('function_returncode', actual)
                    self.assertNotIn('nominal-input.json', buffers)
                elif stage == 'types':
                    with self.assertRaises(policy.TypedWorkspaceRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'types')
                    self.assertEqual(actual['first_type_returncode'], row['expected_code'])
                    self.assertTrue(actual['type_refusal_output_unchanged'])
                    self.assertNotIn('function_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'nominal':
                    with self.assertRaises(HIAProgramRejected) as caught:
                        self._link(raw)
                    expected = row['expected_diagnostic']
                    self.assertEqual(str(caught.exception), expected['code'] + ': ' + expected['message'])
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'nominal')
                    self.assertNotEqual(caught.exception.capture['admission']['returncode'], 0)
                    self.assertEqual(caught.exception.capture['diagnostic']['returncode'], 2)
                    actual['refusal'] = str(caught.exception)
                    actual['native_nominal_capture'] = caught.exception.capture
                    actual['native_stages'].append('nominal-refusal')
                else:
                    self.assertIsNone(stage)
                    core, receipt = self._link(raw)
                    self.assertEqual([r['stage'] for r in receipt['stages']],
                                     ['framing', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive'])
                    self.assertEqual(json.loads(core)['exports'], ['main'])
                    self.assertEqual(json.loads(buffers['nominal-input.json'])['types'],
                                     row['expected_materialized_types'])
                    actual['reference_flat_widths'] = self._reference_widths(
                        json.loads(buffers['nominal-input.json'])['types'], row['expected_flat_widths'])
                    self.assertTrue(receipt['native_type_identity_checked_before_erasure'])
                    self.assertFalse(receipt['host_type_or_function_resolver'])
                    self.assertFalse(receipt['fresh_cold_qualified'])
                    self.assertFalse(receipt['production_activated'])
                    buffers['linked-core.json'], buffers['link-receipt.json'] = core, _json(receipt)
                    actual['status'] = receipt['status']
                    actual['native_stages'].extend(['nominal', 'exports', 'primitive'])
            if stage != 'framing':
                expected_types, expected_functions = _mechanical_expected_facts(row['document'])
                self.assertEqual(buffers['types.bin'], expected_types)
                self.assertEqual(buffers['functions.bin'], expected_functions)
                actual['independent_mechanical_facts_equal'] = True
                if stage != 'types':
                    self.assertEqual(buffers['types-result.bin'][:8], b'HIATYR03')
                    self._identities(buffers['types-result.bin'])
            actual['completed_expected_boundary'] = True
        finally:
            directory = self.output / row['name']
            directory.mkdir(mode=0o700)
            _write(directory / 'input.json', raw)
            for name, data in buffers.items():
                _write(directory / name, data)
            actual['captured_outputs'] = {name: {'bytes': len(data), 'sha256': sha256(data).hexdigest()}
                                          for name, data in buffers.items()}
            _write(directory / 'observation.json', _json(actual))
            OBSERVATIONS.append(actual)

    def test_reply_version_is_bound_to_recaptured_json_in_both_directions(self):
        for doc, wrong in ((ordinary(), b'HIATYR03'), (three_modules(), b'HIATYR02')):
            with self.subTest(schema=doc['schema']):
                raw = _wire(doc)
                typed, functions, tr, gr, _, _ = self._parts(raw)
                changed = wrong + tr[8:]
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self.owners['native_materializer'].materialize(raw, changed, gr)
                self.assertEqual(caught.exception.stage, 'materializer')
                CONTROL_OBSERVATIONS.append({'control': 'reply-version', 'schema': doc['schema'],
                                             'wrong_magic': wrong.decode(), 'refused': True})

    def test_all_type_refusals_leave_full_caller_output_untouched(self):
        rows = [row for row in _rows() if row['expected_stage'] == 'types']
        self.assertEqual(len(rows), 20)
        for row in rows:
            with self.subTest(case=row['name']):
                wire, _ = self.owners['native_facts'].capture(_wire(row['document']))
                size, scratch = _allocation(wire)
                source = ctypes.create_string_buffer(wire, len(wire))
                output = ctypes.create_string_buffer(b'\xa5' * (size + 64), size + 64)
                state = ctypes.create_string_buffer(b'\x6b' * (scratch + 64), scratch + 64)
                code = int(self.owners['native_types']._entry(source, len(wire), output, size, state, scratch))
                self.assertEqual(code, row['expected_code'])
                self.assertEqual(output.raw, b'\xa5' * (size + 64))
                self.assertEqual(state.raw[scratch:], b'\x6b' * 64)
                self.assertEqual(source.raw, wire)
                CONTROL_OBSERVATIONS.append({'control': 'refusal-output', 'case': row['name'],
                                             'returncode': code, 'output_bytes_unchanged': size + 64})

    def test_layout_memos_are_private_and_success_publishes_only_original_identities(self):
        rows = [row for row in _rows() if row['name'] in {
            'three_module_nested_record', 'unused_flat_layout_512', 'unused_empty_chain_depth_32'}]
        self.assertEqual(len(rows), 3)
        for row in rows:
            with self.subTest(case=row['name']):
                wire, _ = self.owners['native_facts'].capture(_wire(row['document']))
                size, scratch = _allocation(wire)
                source = ctypes.create_string_buffer(wire, len(wire))
                output = ctypes.create_string_buffer(b'\xa5' * (size + 64), size + 64)
                state = ctypes.create_string_buffer(b'\x6b' * (scratch + 64), scratch + 64)
                code = int(self.owners['native_types']._entry(source, len(wire), output, size, state, scratch))
                self.assertEqual(code, size)
                self._identities(output.raw[:size])
                self.assertEqual(output.raw[size:], b'\xa5' * 64)
                self.assertEqual(state.raw[scratch:], b'\x6b' * 64)
                self.assertEqual(source.raw, wire)
                CONTROL_OBSERVATIONS.append({'control': 'private-layout-memo', 'case': row['name'],
                                             'returncode': code, 'guard_bytes_unchanged': 128})

    def test_nested_type_occurrence_rewrite_does_not_change_field_names(self):
        doc = three_modules()
        doc['modules'][1]['core']['types'][0]['fields'][0]['name'] = 'ImportedLeaf'
        doc['modules'][1]['core']['functions'][0]['blocks'][0]['ops'][0]['attrs']['field'] = 'ImportedLeaf'
        raw = _wire(doc)
        _, _, _, _, composite, _ = self._parts(raw)
        value = json.loads(composite)
        self.assertEqual(value['types'][0]['fields'][0], {'name': 'ImportedLeaf', 'type': 't1'})
        self.assertEqual(value['functions'][1]['blocks'][0]['ops'][0]['attrs'], {'field': 'ImportedLeaf'})
        core, _ = self._link(raw)
        self.assertEqual(json.loads(core)['exports'], ['main'])

    def test_v3_equivalent_json_and_decoded_duplicate_keys(self):
        doc = three_modules()
        original = _wire(doc)
        expected = self.owners['native_facts'].capture(original)
        variants = [json.dumps(doc, indent=3).encode(), b'\r\n' + original + b'\t ',
                    original.replace(b'"inner"', b'"\\u0069nner"')]
        for raw in variants:
            with self.subTest(sha256=sha256(raw).hexdigest()):
                self.assertEqual(self.owners['native_facts'].capture(raw), expected)
        for raw in (b'{"entry":"app",' + original[1:], b'{"\\u0065ntry":"app",' + original[1:]):
            with self.subTest(sha256=sha256(raw).hexdigest()), \
                    patch.object(self.owners['native_types'], 'run', side_effect=AssertionError('type policy reached')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self._link(raw)
                self.assertEqual(caught.exception.stage, 'framing')

    def test_unknown_future_schema_and_fact_version_are_refused(self):
        doc = three_modules()
        doc['schema'] = 'hepta.hia.core-workspace.v4'
        with self.assertRaises(pipeline.TypedJsonRejected) as caught:
            self._link(_wire(doc))
        self.assertEqual(caught.exception.stage, 'framing')
        typed, _ = self.owners['native_facts'].capture(_wire(three_modules()))
        changed = b'HIATYP04' + typed[8:]
        with self.assertRaisesRegex(policy.TypedWorkspaceRejected, 'invalid normalized typed facts'):
            self.owners['native_types'].run(changed)


def _method(row):
    def run(self):
        self._case(row)
    run.__name__ = 'test_case_' + row['name']
    return run


for _row in _rows():
    setattr(NestedRecordNativeTests, 'test_case_' + _row['name'], _method(_row))


def main():
    global COMPONENT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    args = parser.parse_args()
    inherited = [k for k in os.environ if k.startswith(('HEPTA_HIA_', 'HIA_SAFE_CORE_ARTIFACT_'))]
    if inherited:
        raise ValueError('inherited HIA selections are forbidden: ' + ','.join(sorted(inherited)))
    COMPONENT = json.loads(args.component.read_bytes())
    if sha256(Path(COMPONENT['nominal']).read_bytes()).hexdigest() != COMPONENT['nominal_sha256']:
        raise ValueError('explicit complete nominal selection pin changed')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NestedRecordNativeTests)
    expected = 44 + CONTROL_COUNT
    if suite.countTestCases() != expected:
        raise ValueError('empty or incomplete nested-record test inventory')
    with patch.dict(os.environ, {SELECTOR: COMPONENT['nominal'], PIN_SELECTOR: COMPONENT['nominal_sha256']}):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = (result.wasSuccessful() and result.testsRun == expected and not result.skipped
              and not result.expectedFailures and not result.unexpectedSuccesses
              and len(OBSERVATIONS) == 44 and len({r['name'] for r in OBSERVATIONS}) == 44
              and all(r.get('completed_expected_boundary') is True for r in OBSERVATIONS)
              and sum('first_type_returncode' in r for r in OBSERVATIONS) == 40
              and sum('function_returncode' in r for r in OBSERVATIONS) == 12
              and sum(r.get('status') == 'NATIVE_ADMITTED_UNPUBLISHED' for r in OBSERVATIONS) == 7
              and sum(r.get('status') == 'NATIVE_TYPE_POLICY_ACCEPTED_ONLY' for r in OBSERVATIONS) == 8)
    report = {'schema': 'hepta.hia.nested-record-native-development-tests.v1', 'passed': passed,
              'scope': 'FINITE_DEVELOPMENT_COMPONENT_ONLY', 'expected_methods': expected,
              'tests_run': result.testsRun, 'skipped': result.skipped,
              'failures': [(str(t), text) for t, text in result.failures],
              'errors': [(str(t), text) for t, text in result.errors],
              'expected_failures': result.expectedFailures,
              'unexpected_successes': [str(t) for t in result.unexpectedSuccesses],
              'cases': OBSERVATIONS, 'controls': CONTROL_OBSERVATIONS,
              'vectors_sha256': VECTOR_SHA256, 'native_json_case_count': 44,
              'complete_chain_acceptances_expected': 7, 'type_only_acceptances_expected': 8,
              'fresh_cold_qualified': False, 'single_native_executable_qualified': False,
              'production_activated': False, 'whole_language_qualified': False}
    _write(args.result, _json(report))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
