"""Finite native workspace-v6 coordinator tests; no host semantic fallback.

The 34 unchanged v6 documents are passed as raw JSON to the new executable.
Seventeen additional controls bind its new container, source selection and
actual nominal process closure. Prior v6/362 evidence is only a golden source.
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
import unittest
from unittest.mock import patch

from hepta import hia_typed_native_coordinator as coordinator
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program_selfhost import _read
from tools.build_hia_typed_native_coordinator import pack_frame
from tests.hia_typed_native_coordinator_owner import run_owned, write_new, write_json, pin

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'tests/fixtures/hia_chain_workspace_vectors_v1.json'
VECTOR_SHA256 = '79eee777356a2e772e28715c20ffb03c6a5c41b8dd77bfa5b844466e1743a895'
NOMINAL_PINS = ROOT / 'tests/fixtures/hia_typed_native_coordinator_nominal_pins_v1.json'
COMPONENT = None
OBSERVATIONS = []
CONTROL_COUNT = 17


def wire(document):
    return json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def rows():
    captured = _read(VECTOR, 2 << 20)
    if sha256(captured.raw).hexdigest() != VECTOR_SHA256:
        raise ValueError('fixed original v6 vector bytes changed')
    value = json.loads(captured.raw)
    result = value['cases']
    if value['count'] != 34 or len(result) != 34 or len({r['name'] for r in result}) != 34:
        raise ValueError('original complete 34-document inventory required')
    for row in result:
        if pin(wire(row['document'])) != {'bytes': row['input_bytes'], 'sha256': row['input_sha256']}:
            raise ValueError('original JSON representation changed: ' + row['name'])
    return result


def refusal(raw):
    if len(raw) < 32:
        raise ValueError('truncated native refusal frame')
    magic, stage, status, length = struct.unpack_from('<8s3Q', raw)
    if magic != b'HIATERR1' or not 1 <= stage <= 7 or length != len(raw) - 32:
        raise ValueError('invalid exact native refusal frame')
    return stage, status, raw[32:]


class NativeCoordinatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'manifest', 'manifest_sha256', 'packer_image', 'packer_image_sha256',
                'observations', 'nominal_pins_sha256'}:
            raise ValueError('exact independently built coordinator component required')
        cls.selection = coordinator.NativeTypedCoordinatorSelection(
            COMPONENT['manifest'], COMPONENT['manifest_sha256'])
        cls.packer_capture = _read(COMPONENT['packer_image'], 1 << 20)
        cls.assert_packer_pin = sha256(cls.packer_capture.raw).hexdigest()
        if (cls.assert_packer_pin != COMPONENT['packer_image_sha256']
                or cls.assert_packer_pin != cls.selection.value['packer_image_sha256']):
            raise ValueError('actual packer differs from admitted build')
        cls.packer = NativeHiaJsonImage(cls.packer_capture.raw, cls.assert_packer_pin)
        cls.output = Path(COMPONENT['observations'])
        cls.output.mkdir(mode=0o700)
        cls.documents = rows()
        cls.accepted = next(r for r in cls.documents if r['name'] == 'three_module_nested_chain_roundtrip')
        nominal_raw = _read(NOMINAL_PINS, 65536)
        if sha256(nominal_raw.raw).hexdigest() != COMPONENT['nominal_pins_sha256']:
            raise ValueError('fixed original actual nominal diagnostics changed')
        cls.golden_diagnostics = json.loads(nominal_raw.raw)
        if (cls.golden_diagnostics['vectors_sha256'] != VECTOR_SHA256
                or len(cls.golden_diagnostics['cases']) != 18):
            raise ValueError('incomplete original nominal diagnostic inventory')
        cls.sources = {name: _read(coordinator._source_path(name), 4 << 20).raw
                       for name in coordinator.SOURCE_FILES}
        nominal_path = Path(COMPONENT['manifest']).parent / cls.selection.value['nominal_manifest_path']
        cls.nominal_raw = _read(nominal_path, 32768).raw
        cls.nominal = json.loads(cls.nominal_raw)
        cls.parts = {}
        last = 0
        for role, _, _ in coordinator.ROLES:
            row = cls.selection.value['roles'][role]
            last = row['offset'] + row['image_bytes']
            cls.parts[role] = cls.selection.executable[row['offset']:last]
        cls.nominal_bytes = cls.selection.executable[last:]
        cls.selection.check()

    def tearDown(self):
        self.selection.check()
        self.assertEqual(_read(self.packer_capture.path, 1 << 20), self.packer_capture)

    def invoke(self, raw, **kwargs):
        self.selection.check()
        try:
            stdout, stderr, record = run_owned(self.selection.executable, raw,
                self.output / self._testMethodName, **kwargs)
            OBSERVATIONS.append({'method': self.id(), 'kind': 'actual-native-executable',
                                 'record': record})
            return stdout, stderr, record
        finally:
            self.selection.check()

    def check_case(self, row):
        stdout, stderr, record = self.invoke(wire(row['document']))
        stage = row['expected_stage']
        if stage is None:
            expected = base64.b64decode(row['expected_core_base64'], validate=True)
            self.assertEqual(pin(expected), {'bytes': row['expected_core_bytes'],
                                           'sha256': row['expected_core_sha256']})
            self.assertEqual((record['returncode'], stderr, stdout), (0, b'', expected))
            self.assertEqual(json.loads(stdout)['exports'], ['main'])
        elif stage in ('framing', 'types'):
            self.assertEqual((record['returncode'], stdout), (2, b''))
            self.assertEqual(refusal(stderr),
                             (1 if stage == 'framing' else 2, row['expected_code'], b''))
        elif stage == 'nominal':
            self.assertEqual((record['returncode'], stdout), (2, b''))
            observed_stage, status, diagnostic = refusal(stderr)
            self.assertEqual(observed_stage, 5)
            self.assertIn(status, (2, 3))
            golden = self.golden_diagnostics['cases'][row['name']]
            self.assertEqual(golden['input_sha256'], row['input_sha256'])
            self.assertEqual(pin(diagnostic), golden['raw_diagnostic'])
            expected = row['expected_diagnostic']
            self.assertEqual(json.loads(diagnostic), {'ok': False, 'status': 'error',
                'diagnostics': [{'code': 'E_DRIVER', 'phase': 'driver',
                    'message': expected['code'] + ': ' + expected['message']}]})
        else:
            self.fail('unrecognized fixed v6 fixture boundary: ' + repr(stage))

    def packer_refusal(self, payload):
        # This exercises the newly compiled HIA packer, without executing any
        # refused or altered resulting program. Keep its complete canary body.
        output = self.output / self._testMethodName
        output.mkdir(mode=0o700)
        write_new(output / 'packer-input.bin', payload)
        source = ctypes.create_string_buffer(payload, len(payload))
        canary = b'\xa7' * coordinator.EXECUTABLE_LIMIT
        destination = ctypes.create_string_buffer(canary, len(canary))
        scratch = ctypes.create_string_buffer(1)
        status = int(self.packer._entry(source, len(payload), destination, len(canary), scratch, 0))
        actual = destination.raw
        write_new(output / 'packer-output.bin', actual)
        record = {'method': self.id(), 'kind': 'actual-native-packer-refusal',
                  'return_u32': status, 'input': pin(payload), 'complete_output': pin(actual),
                  'output_capacity': len(canary), 'output_unchanged': actual == canary}
        write_json(output / 'RESULT.json', record)
        OBSERVATIONS.append(record)
        self.assertEqual(status, 0xffffffff)
        self.assertEqual(actual, canary)

    def private_selection(self, change=None):
        """Test-only isolated byte copies; never mutate the product checkout."""
        root = self.output / self._testMethodName
        root.mkdir(mode=0o700)
        source_root = root / 'source'
        source_root.mkdir(mode=0o700)
        for name, raw in self.sources.items():
            path = source_root / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            write_new(path, raw)
        value = copy.deepcopy(self.selection.value)
        write_new(root / value['executable_path'], self.selection.executable, mode=0o500)
        write_new(root / value['nominal_manifest_path'], self.nominal_raw)
        if change is not None:
            change(value)
        manifest = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
        path = root / 'coordinator-manifest.json'
        write_new(path, manifest)
        return root, source_root, path, sha256(manifest).hexdigest()

    def check_private_selection(self, change):
        root, source_root, path, expected = self.private_selection(change)
        with patch.object(coordinator, '_source_path', lambda name: source_root / name):
            with self.assertRaises(ValueError):
                coordinator.NativeTypedCoordinatorSelection(path, expected)
        OBSERVATIONS.append({'method': self.id(), 'kind': 'source-selection-refusal-before-execution',
                             'private_manifest': pin(path.read_bytes())})

    def test_control_01_empty_input(self):
        out, err, record = self.invoke(b'')
        self.assertEqual((record['returncode'], out), (2, b''))
        self.assertEqual(refusal(err), (1, 0xffffffff, b''))

    def test_control_02_input_bound(self):
        out, err, record = self.invoke(b' ' * ((8 << 20) + 1))
        self.assertEqual((record['returncode'], out), (3, b''))
        self.assertEqual(refusal(err), (1, 0xfffffffe, b''))

    def test_control_03_no_extra_arguments(self):
        out, err, record = self.invoke(b'{}', arguments=('--unknown',))
        self.assertEqual((record['returncode'], out, err), (64, b'', b''))

    def test_control_04_old_container_magic(self):
        payload = bytearray(pack_frame(self.parts, self.nominal_bytes))
        payload[:8] = b'HIAWCP02'
        self.packer_refusal(bytes(payload))

    def test_control_05_reserved_container_word(self):
        payload = bytearray(pack_frame(self.parts, self.nominal_bytes))
        struct.pack_into('<Q', payload, 120, 1)
        self.packer_refusal(bytes(payload))

    def test_control_06_truncated_role_body(self):
        self.packer_refusal(pack_frame(self.parts, self.nominal_bytes)[:-1])

    def test_control_07_original_individual_image_limit(self):
        payload = bytearray(pack_frame(self.parts, self.nominal_bytes))
        struct.pack_into('<Q', payload, 32, (1 << 20) + 1)
        self.packer_refusal(bytes(payload))

    def test_control_08_role_swap_not_executed(self):
        roles = copy.deepcopy(self.selection.value['roles'])
        roles['facts'], roles['types'] = roles['types'], roles['facts']
        with self.assertRaises(ValueError):
            coordinator.inspect_placement(self.selection.executable, roles=roles,
                nominal=self.nominal, sources=self.sources)
        OBSERVATIONS.append({'method': self.id(), 'kind': 'placement-refusal-before-execution'})

    def test_control_09_nominal_byte_change_not_executed(self):
        binary = bytearray(self.selection.executable)
        binary[-1] ^= 1
        with self.assertRaises(ValueError):
            coordinator.inspect_placement(bytes(binary), roles=self.selection.value['roles'],
                nominal=self.nominal, sources=self.sources)
        OBSERVATIONS.append({'method': self.id(), 'kind': 'placement-refusal-before-execution'})

    def test_control_10_nominal_compiler_mismatch(self):
        nominal = copy.deepcopy(self.nominal)
        nominal['compiler_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            coordinator.validate_nominal(nominal, self.selection.value['compiler_sha256'],
                                         self.selection.value['source_sha256'])
        OBSERVATIONS.append({'method': self.id(), 'kind': 'nominal-contract-refusal-before-execution'})

    def test_control_11_partial_optional_nominal_inventory(self):
        nominal = copy.deepcopy(self.nominal)
        nominal['semantic_image_sha256'] = {next(iter(coordinator.SEMANTIC_SOURCES)): '0' * 64}
        with self.assertRaises(ValueError):
            coordinator.validate_nominal(nominal, self.selection.value['compiler_sha256'],
                                         self.selection.value['source_sha256'])
        OBSERVATIONS.append({'method': self.id(), 'kind': 'nominal-contract-refusal-before-execution'})

    def test_control_12_wrong_current_source(self):
        def change(value):
            value['source_sha256'][coordinator.ADAPTER] = '0' * 64
        self.check_private_selection(change)

    def test_control_13_future_profile(self):
        def change(value):
            value['workspace_schema'] = 'hepta.hia.core-workspace.v7'
        self.check_private_selection(change)

    def test_control_14_late_source_change(self):
        root, source_root, path, expected = self.private_selection()
        with patch.object(coordinator, '_source_path', lambda name: source_root / name):
            selected = coordinator.NativeTypedCoordinatorSelection(path, expected)
            changed = source_root / coordinator.ADAPTER
            with changed.open('ab') as stream:
                stream.write(b'\n/* late test-only source change */\n')
            with self.assertRaises(ValueError):
                selected.check()
        OBSERVATIONS.append({'method': self.id(), 'kind': 'late-source-custody-refusal'})

    def test_control_15_late_executable_change(self):
        root, source_root, path, expected = self.private_selection()
        with patch.object(coordinator, '_source_path', lambda name: source_root / name):
            selected = coordinator.NativeTypedCoordinatorSelection(path, expected)
            changed = root / selected.value['executable_path']
            os.chmod(changed, 0o600)
            with changed.open('r+b') as stream:
                first = stream.read(1)
                stream.seek(0)
                stream.write(bytes([first[0] ^ 1]))
            with self.assertRaises(ValueError):
                selected.check()
        OBSERVATIONS.append({'method': self.id(), 'kind': 'late-executable-custody-refusal'})

    def test_control_16_postfork_pidfd_failure_reaps_nominal(self):
        out, err, record = self.invoke(wire(self.accepted['document']), fd_limit=9)
        self.assertEqual((record['returncode'], out), (4, b''))
        self.assertEqual(refusal(err), (5, (-24) & ((1 << 64) - 1), b''))
        self.assertEqual(record['process_owner']['live_children_killed'], [])

    def test_control_17_actual_nominal_absolute_deadline(self):
        out, err, record = self.invoke(wire(self.accepted['document']), stop_nominal=True)
        self.assertEqual((record['returncode'], out), (4, b''))
        self.assertEqual(refusal(err), (5, (-110) & ((1 << 64) - 1), b''))
        self.assertEqual(record['stopped_actual_child']['argv0'], 'hia-admit-agent-json')
        self.assertGreaterEqual(record['wall_seconds'], 29)
        self.assertLess(record['wall_seconds'], 35)
        self.assertEqual(record['process_owner']['live_children_killed'], [])


def main():
    global COMPONENT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    COMPONENT = json.loads(_read(args.component, 65536).raw)
    original = rows()
    for row in original:
        def case(self, row=row):
            self.check_case(row)
        setattr(NativeCoordinatorTests, 'test_case_' + row['name'], case)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeCoordinatorTests)
    expected = len(original) + CONTROL_COUNT
    assert suite.countTestCases() == expected == 51
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'schema': 'hia.typed-native-coordinator-native-tests.v1',
        'passed': result.wasSuccessful(), 'tests_run': result.testsRun, 'expected_methods': expected,
        'native_workspace_documents': 34, 'native_acceptances_expected': 7,
        'nominal_exact_diagnostics_expected': 18, 'additional_controls': CONTROL_COUNT,
        'failures': [name.id() for name, _ in result.failures],
        'errors': [name.id() for name, _ in result.errors], 'skipped': result.skipped,
        'expected_failures': result.expectedFailures, 'unexpected_successes': result.unexpectedSuccesses,
        'observations': OBSERVATIONS, 'old362_reexecuted': False,
        'matching_source_cold_qualified': False, 'production_activated': False,
        'adapter_is_explicit_TCB': True, 'whole_language_qualified': False}
    write_json(args.report, report)
    if result.testsRun != expected or not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
