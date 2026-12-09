"""Finite native v4 resource controls with a separate, exact owner selection."""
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

from hepta import hia_resource_workspace_json_native as pipeline
from hepta import hia_typed_workspace_native as policy
from hepta.hia_nominal_program_native import PIN_SELECTOR, SELECTOR
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_composite import _Types
from tests import test_hia_typed_workspace_json_native as original_json
from tests.hia_typed_workspace_cases import ordinary
from tests.hia_typed_workspace_nested_cases import three_modules as nested_example
from tests.hia_resource_workspace_cases import three_modules

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'tests/fixtures/hia_resource_workspace_vectors_v1.json'
VECTOR_SHA256 = '71a6c3008af36c82ebab2e0cb1fd64a80f6cf32087013cd287e06f9ff72d7f6f'
COMPONENT = None
OBSERVATIONS = []
CONTROL_OBSERVATIONS = []
CONTROL_COUNT = 9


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
        raise ValueError('fixed resource-workspace vectors changed')
    value = json.loads(raw)
    rows = value['cases']
    if value['count'] != 41 or len(rows) != 41 or len({r['name'] for r in rows}) != 41:
        raise ValueError('incomplete resource-workspace vector inventory')
    return rows


def _mechanical_expected_facts(document):
    # The unchanged original encoder frames every occurrence but resolves none.
    # Its v2 schema guard is satisfied only on this independent test copy.
    # Restoring the explicit v3/v4 magic does not run a host type/name resolver.
    copied = copy.deepcopy(document)
    copied['schema'] = 'hepta.hia.core-workspace.v2'
    types, functions = policy.encode_typed_workspace(copied)
    if document['schema'] == 'hepta.hia.core-workspace.v3':
        types = b'HIATYP03' + types[8:]
    if document['schema'] == 'hepta.hia.core-workspace.v4':
        types = b'HIATYP04' + types[8:]
    return types, functions


def _allocation(wire):
    _, nm, nt, ni, nx, nr, nf, ne, nd, nfield, *_ = struct.unpack_from('<16Q', wire)
    size = 80 + 8 * (nm + nt + ni + nr + ne)
    scratch = size + 8 * (nt + nf + nm + nd)
    return size, scratch


class ResourceWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'framing', 'types', 'functions', 'materializer', 'exports', 'primitive',
                'nominal', 'nominal_sha256', 'observations', 'legacy_types'}:
            raise ValueError('exact resource component and separately bound legacy type owner required')
        cls.owners = {
            'native_facts': pipeline.installed_typed_json_facts(COMPONENT['framing']),
            'native_types': pipeline.installed_resource_types(COMPONENT['types']),
            'native_functions': original_json.installed_module_graph(COMPONENT['functions']),
            'native_materializer': pipeline.installed_typed_json_materializer(COMPONENT['materializer']),
            'native_projector': pipeline.installed_typed_json_projector(COMPONENT['exports']),
            'native_admission': original_json.installed_core_admission(COMPONENT['primitive']),
        }
        cls.output = Path(COMPONENT['observations'])
        cls.output.mkdir(mode=0o700)

    def _link(self, raw):
        return pipeline.link_resource_workspace_json(raw, **self.owners, nominal_timeout_seconds=30)

    def _parts(self, raw):
        typed, functions = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(functions)
        composite, selector = self.owners['native_materializer'].materialize(raw, tr, gr)
        return typed, functions, tr, gr, composite, selector

    def _identities(self, typed_reply):
        magic, nm, nt = struct.unpack_from('<8s2Q', typed_reply)
        self.assertIn(magic, (b'HIATYR02', b'HIATYR03', b'HIATYR04'))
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
                                     row['reference_composite']['types'])
                    actual['reference_flat_widths'] = self._reference_widths(
                        json.loads(buffers['nominal-input.json'])['types'], row['expected_flat_widths'])
                    self.assertTrue(receipt['native_type_identity_checked_before_erasure'])
                    self.assertFalse(receipt['host_type_or_function_resolver'])
                    self.assertFalse(receipt['fresh_cold_qualified'])
                    self.assertFalse(receipt['production_activated'])
                    buffers['linked-core.json'], buffers['link-receipt.json'] = core, _json(receipt)
                    actual['status'] = receipt['status']
                    actual['native_stages'].extend(['nominal', 'exports', 'primitive'])
            if 'reference_composite' in row:
                self.assertEqual(json.loads(buffers['nominal-input.json']), row['reference_composite'])
            if stage != 'framing':
                expected_types, expected_functions = _mechanical_expected_facts(row['document'])
                self.assertEqual(buffers['types.bin'], expected_types)
                self.assertEqual(buffers['functions.bin'], expected_functions)
                actual['independent_mechanical_facts_equal'] = True
                if stage != 'types':
                    self.assertEqual(buffers['types-result.bin'][:8], b'HIATYR04')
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







    def test_reply_versions_are_bound_in_all_six_directions(self):
        examples = ((ordinary(), b'HIATYR02'), (nested_example(), b'HIATYR03'),
                    (three_modules(), b'HIATYR04'))
        for document, right in examples:
            raw = _wire(document)
            typed, graph, tr, gr, _, _ = self._parts(raw)
            self.assertEqual(tr[:8], right)
            for wrong in (b'HIATYR02', b'HIATYR03', b'HIATYR04'):
                if wrong == right:
                    continue
                with self.subTest(schema=document['schema'], wrong=wrong):
                    with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                        self.owners['native_materializer'].materialize(raw, wrong + tr[8:], gr)
                    self.assertEqual(caught.exception.stage, 'materializer')
                    CONTROL_OBSERVATIONS.append({'control': 'version-pair',
                        'schema': document['schema'], 'wrong_magic': wrong.decode(), 'refused': True})

    def test_materializer_enforces_each_version_primitive_identity_range(self):
        for document, bad_ids in ((ordinary(), (13, 14, 15)),
                                  (nested_example(), (13, 14, 15)),
                                  (three_modules(), (0, 16, 4095))):
            raw = _wire(document)
            _, _, tr, gr, _, _ = self._parts(raw)
            _, nm, nt, ni = struct.unpack_from('<8s3Q', tr)
            at = 80 + 8 * (nm + nt + ni)
            for bad in bad_ids:
                changed = bytearray(tr)
                struct.pack_into('<Q', changed, at, bad)
                with self.subTest(schema=document['schema'], bad=bad):
                    with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                        self.owners['native_materializer'].materialize(raw, bytes(changed), gr)
                    self.assertEqual(caught.exception.stage, 'materializer')
                    CONTROL_OBSERVATIONS.append({'control': 'primitive-range',
                        'schema': document['schema'], 'identity': bad, 'refused': True})

    def test_old_type_source_cannot_be_mistaken_for_new_resource_owner(self):
        old = policy.installed_typed_workspace(COMPONENT['legacy_types'])
        self.assertNotEqual(old.admitted_source_sha256, self.owners['native_types'].admitted_source_sha256)
        with patch.object(self.owners['native_facts'], 'capture',
                          side_effect=AssertionError('native framing reached before source binding')):
            with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                pipeline.link_resource_workspace_json(_wire(three_modules()),
                    **{**self.owners, 'native_types': old}, nominal_timeout_seconds=30)
        self.assertEqual(caught.exception.stage, 'owners')
        self.assertIn('types does not admit the current source bytes', str(caught.exception))
        CONTROL_OBSERVATIONS.append({'control': 'old-source-misuse', 'native_stages_started': False})

    def test_all_type_refusals_preserve_output_input_and_scratch_guards(self):
        rows = [row for row in _rows() if row['expected_stage'] == 'types']
        self.assertEqual(len(rows), 17)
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
                CONTROL_OBSERVATIONS.append({'control': 'refusal-canaries', 'case': row['name'],
                    'returncode': code, 'complete_output_unchanged': size + 64})

    def test_resource_success_publishes_nominal_ids_without_layout_memos(self):
        wire, _ = self.owners['native_facts'].capture(_wire(three_modules()))
        size, scratch = _allocation(wire)
        source = ctypes.create_string_buffer(wire, len(wire))
        output = ctypes.create_string_buffer(b'\xa5' * (size + 64), size + 64)
        state = ctypes.create_string_buffer(b'\x6b' * (scratch + 64), scratch + 64)
        code = int(self.owners['native_types']._entry(source, len(wire), output, size, state, scratch))
        self.assertEqual(code, size)
        reply = output.raw[:size]
        self.assertEqual(reply[:8], b'HIATYR04')
        self._identities(reply)
        self.assertEqual(output.raw[size:], b'\xa5' * 64)
        self.assertEqual(state.raw[scratch:], b'\x6b' * 64)
        self.assertEqual(source.raw, wire)
        nm, nt, ni, nx, nr = struct.unpack_from('<5Q', reply, 8)
        refs = struct.unpack_from('<' + str(nr) + 'Q', reply, 80 + 8 * (nm + nt + ni))
        self.assertTrue({13, 14, 15}.issubset(set(refs)))
        self.assertTrue(all(1 <= x <= 15 or 4096 <= x < 4096 + nt for x in refs))
        CONTROL_OBSERVATIONS.append({'control': 'success-identities', 'returncode': code,
            'resource_primitive_ids': [13, 14, 15], 'guard_bytes_unchanged': 128})

    def test_resource_name_strings_outside_type_occurrences_are_preserved(self):
        doc = three_modules()
        doc['modules'][2]['core']['types'][0]['fields'][0]['name'] = 'buffer'
        for instruction in doc['modules'][1]['core']['functions'][0]['blocks'][0]['ops']:
            if instruction['op'] == 'record.borrow' and instruction['attrs']['field'] == 'storage':
                instruction['attrs']['field'] = 'buffer'
        _, _, _, _, composite, _ = self._parts(_wire(doc))
        value = json.loads(composite)
        self.assertEqual(value['types'][1]['fields'], [{'name': 'buffer', 'type': 'buffer'}])
        borrows = [instruction for instruction in value['functions'][1]['blocks'][0]['ops']
                   if instruction['op'] == 'record.borrow']
        self.assertEqual([instruction['attrs']['field'] for instruction in borrows], ['buffer', 'buffer'])
        core, receipt = self._link(_wire(doc))
        self.assertEqual(json.loads(core)['exports'], ['main'])
        self.assertEqual(receipt['status'], 'NATIVE_ADMITTED_UNPUBLISHED')
        CONTROL_OBSERVATIONS.append({'control': 'occurrence-only-rewrite', 'complete_chain_accepted': True})

    def test_equivalent_resource_json_and_decoded_duplicate_key_refusal(self):
        doc = three_modules()
        raw = _wire(doc)
        expected = self.owners['native_facts'].capture(raw)
        variants = [json.dumps(doc, indent=2).encode(), b'\r\n' + raw + b'\t',
                    raw.replace(b'"buffer"', b'"\\u0062uffer"')]
        for variant in variants:
            with self.subTest(sha256=sha256(variant).hexdigest()):
                self.assertEqual(self.owners['native_facts'].capture(variant), expected)
        for duplicate in (b'{"entry":"app",' + raw[1:], b'{"\\u0065ntry":"app",' + raw[1:]):
            with self.subTest(sha256=sha256(duplicate).hexdigest()), \
                    patch.object(self.owners['native_types'], 'run', side_effect=AssertionError('type owner reached')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self._link(duplicate)
                self.assertEqual(caught.exception.stage, 'framing')
        CONTROL_OBSERVATIONS.append({'control': 'json-equivalence-and-duplicates',
            'equivalent_facts': len(variants), 'duplicate_refusals': 2})

    def test_unknown_future_protocol_remains_refused_without_changing_old_owner(self):
        doc = three_modules();doc['schema'] = 'hepta.hia.core-workspace.v5'
        with self.assertRaises(pipeline.TypedJsonRejected) as caught:
            self._link(_wire(doc))
        self.assertEqual(caught.exception.stage, 'framing')
        typed, _ = self.owners['native_facts'].capture(_wire(three_modules()))
        with self.assertRaisesRegex(policy.TypedWorkspaceRejected, 'invalid normalized typed facts'):
            self.owners['native_types'].run(b'HIATYP05' + typed[8:])
        old = policy.installed_typed_workspace(COMPONENT['legacy_types'])
        with self.assertRaisesRegex(policy.TypedWorkspaceRejected, 'invalid normalized typed facts'):
            old.run(typed)
        CONTROL_OBSERVATIONS.append({'control': 'separate-version-boundaries',
            'old_owner_refused_v4': True, 'resource_owner_refused_v5': True})

    def test_resource_slots_keep_original_signature_occurrence_and_width_limits(self):
        from tests.hia_typed_workspace_cases import function, parameter, record
        for width in (16, 17):
            doc = three_modules()
            definitions = doc['modules'][2]['core']['types']
            definitions.append(record('Wide', [(f'v{i}', 'readbuf') for i in range(16)]))
            selected = 'Wide'
            if width == 17:
                definitions.append(record('TooWide', [('whole', 'Wide'), ('extra', 'readbuf')]))
                selected = 'TooWide'
            doc['modules'][2]['core']['functions'].append(
                function('unused_width', [parameter('value', selected)], [], [], []))
            wire, _ = self.owners['native_facts'].capture(_wire(doc))
            if width == 16:
                reply = self.owners['native_types'].run(wire)
                self.assertEqual(reply[:8], b'HIATYR04')
            else:
                size, scratch = _allocation(wire)
                source = ctypes.create_string_buffer(wire, len(wire))
                output = ctypes.create_string_buffer(b'\xa5' * size, size)
                state = ctypes.create_string_buffer(scratch)
                code = int(self.owners['native_types']._entry(source, len(wire), output, size, state, scratch))
                self.assertEqual(code, 0xffffffec)
                self.assertEqual(output.raw, b'\xa5' * size)
            CONTROL_OBSERVATIONS.append({'control': 'recursive-resource-width',
                'width': width, 'scope': 'TYPE_POLICY_ONLY', 'accepted': width == 16})
        doc = three_modules()
        doc['modules'][2]['core']['functions'].append(function('too_many',
            [parameter(f'x{i}', 'readbuf') for i in range(17)], [], [], []))
        with self.assertRaises(pipeline.TypedJsonRejected) as caught:
            self.owners['native_facts'].capture(_wire(doc))
        self.assertEqual(caught.exception.stage, 'framing')
        CONTROL_OBSERVATIONS.append({'control': 'parameter-occurrence-limit', 'count': 17, 'refused': True})


def _method(row):
    def run(self):
        self._case(row)
    run.__name__ = 'test_case_' + row['name']
    return run


for _row in _rows():
    setattr(ResourceWorkspaceNativeTests, 'test_case_' + _row['name'], _method(_row))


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
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ResourceWorkspaceNativeTests)
    expected = 41 + CONTROL_COUNT
    if suite.countTestCases() != expected:
        raise ValueError('empty or incomplete resource-workspace test inventory')
    with patch.dict(os.environ, {SELECTOR: COMPONENT['nominal'], PIN_SELECTOR: COMPONENT['nominal_sha256']}):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = (result.wasSuccessful() and result.testsRun == expected and not result.skipped
              and not result.expectedFailures and not result.unexpectedSuccesses
              and len(OBSERVATIONS) == 41 and len({r['name'] for r in OBSERVATIONS}) == 41
              and all(r.get('completed_expected_boundary') is True for r in OBSERVATIONS)
              and sum('first_type_returncode' in r for r in OBSERVATIONS) == 38
              and sum('function_returncode' in r for r in OBSERVATIONS) == 21
              and sum(r.get('status') == 'NATIVE_ADMITTED_UNPUBLISHED' for r in OBSERVATIONS) == 5)
    report = {'schema': 'hepta.hia.resource-workspace-native-development-tests.v1', 'passed': passed,
              'scope': 'FINITE_DEVELOPMENT_COMPONENT_ONLY', 'expected_methods': expected,
              'tests_run': result.testsRun, 'skipped': result.skipped,
              'failures': [(str(t), text) for t, text in result.failures],
              'errors': [(str(t), text) for t, text in result.errors],
              'expected_failures': result.expectedFailures,
              'unexpected_successes': [str(t) for t in result.unexpectedSuccesses],
              'cases': OBSERVATIONS, 'controls': CONTROL_OBSERVATIONS,
              'vectors_sha256': VECTOR_SHA256, 'native_json_case_count': 41,
              'complete_chain_acceptances_expected': 5, 'type_only_case_acceptances_expected': 0,
              'legacy_209_are_tests_of_resource_owners': False,
              'fresh_cold_qualified': False, 'single_native_executable_qualified': False,
              'production_activated': False, 'whole_language_qualified': False}
    _write(args.result, _json(report))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
