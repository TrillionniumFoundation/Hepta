"""Physical hosted-input bounds; synthetic images never claim cold qualification."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_cold_compiler as reader
from tests import hia_artifact_delivery_fixture as delivery


HOSTED_LIMIT = 64 * 1024 * 1024
ORIGINAL_LIMIT = 16 * 1024 * 1024


class HostedColdInputDomainTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-hosted-input-domain-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.report = self.root / 'cold.json'
        self.nested = self.root / 'qualification.json'
        self.image = b'physical-input-control-only; never executable or cold-qualified'
        self.rows = []
        for name in ('B1', 'B2', 'B3'):
            path = self.root / (name + '.flat')
            path.write_bytes(self.image)
            self.rows.append({'produced_image': str(path),
                              'produced_sha256': sha256(self.image).hexdigest()})

    def hosted(self, size=None, *, nested=None):
        value = {'schema': 'test-only-not-a-qualification', 'generations': self.rows}
        if nested is not None:
            value = nested
        raw = json.dumps(value, separators=(',', ':')).encode()
        if size is not None:
            self.assertGreaterEqual(size, len(raw))
            raw += b' ' * (size - len(raw))
        self.nested.write_bytes(raw)
        outer = {'schema': 'hepta.hia.selfhost-cold-replay.v1',
                 'nested_report': str(self.nested),
                 'nested_report_sha256': sha256(raw).hexdigest()}
        self.report.write_bytes(json.dumps(outer, separators=(',', ':')).encode())
        return raw

    def sparse(self, path, size):
        with path.open('wb') as stream:
            stream.truncate(size)

    def test_complete_hosted_limit_is_inclusive_and_all_bytes_are_retained(self):
        raw = self.hosted(HOSTED_LIMIT)
        outer = self.report.read_bytes()
        # Only the final qualification decision is doubled. All descriptor
        # reads, sizes, JSON parsing, hashes, paths and terminal reads are real.
        with patch('tools.build_hia_json_preflight.admit_cold_build', return_value={}) as gate:
            captured = reader.read_cold_build_inputs(self.report)
        gate.assert_called_once_with(self.image, outer)
        self.assertFalse(captured.native)
        self.assertEqual(captured.location_bytes, raw)
        self.assertEqual(captured.report_bytes, outer)
        self.assertEqual(captured.generations,
                         tuple((Path(row['produced_image']), self.image) for row in self.rows))
        self.assertEqual(len(captured.files), 5)
        captured.unchanged()

    def test_hosted_limit_plus_one_is_rejected_before_qualification(self):
        self.hosted()
        self.sparse(self.nested, HOSTED_LIMIT + 1)
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'bounded regular file'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_not_called()

    def test_outer_reports_keep_the_original_bound_in_both_domains(self):
        self.assertEqual(reader.MAX_REPORT_BYTES, ORIGINAL_LIMIT)
        for schema in ('hepta.hia.selfhost-cold-replay.v1', reader.NATIVE_SCHEMA):
            with self.subTest(schema=schema):
                raw = json.dumps({'schema': schema}).encode()
                self.report.write_bytes(raw + b' ' * (ORIGINAL_LIMIT + 1 - len(raw)))
                with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
                    with self.assertRaisesRegex(ValueError, 'bounded regular file'):
                        reader.read_cold_build_inputs(self.report)
                gate.assert_not_called()

    def test_native_location_index_keeps_the_original_bound(self):
        self.report.write_text(json.dumps({'schema': reader.NATIVE_SCHEMA}))
        index = self.report.with_suffix('.generations.json')
        self.sparse(index, ORIGINAL_LIMIT + 1)
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'bounded regular file'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_not_called()

    def test_large_hosted_input_still_reaches_the_complete_original_gate(self):
        self.hosted(ORIGINAL_LIMIT + 1)
        outer = self.report.read_bytes()
        with patch('tools.build_hia_json_preflight.admit_cold_build',
                   side_effect=ValueError('complete actual cold report required')) as gate:
            with self.assertRaisesRegex(ValueError, 'complete actual cold report required'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_called_once_with(self.image, outer)

    def test_large_complete_nested_hash_is_verified_before_qualification(self):
        raw = self.hosted(ORIGINAL_LIMIT + 1)
        self.nested.write_bytes(raw[:-1] + b'\n')
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'nested cold report bytes differ'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_not_called()

    def test_late_drift_of_every_complete_hosted_input_is_rejected(self):
        self.hosted(ORIGINAL_LIMIT + 1)
        paths = [self.report, self.nested, *(Path(row['produced_image']) for row in self.rows)]
        for path in paths:
            original = path.read_bytes()
            def change(*_):
                path.write_bytes(original + b' ')
                return {}
            with self.subTest(path=path.name, phase='admission'), \
                    patch('tools.build_hia_json_preflight.admit_cold_build', side_effect=change), \
                    self.assertRaisesRegex(ValueError, 'inputs changed'):
                reader.read_cold_build_inputs(self.report)
            path.write_bytes(original)
            with patch('tools.build_hia_json_preflight.admit_cold_build', return_value={}):
                captured = reader.read_cold_build_inputs(self.report)
            path.write_bytes(original + b' ')
            with self.subTest(path=path.name, phase='use'), self.assertRaisesRegex(ValueError, 'inputs changed'):
                captured.unchanged()
            path.write_bytes(original)
        with patch('tools.build_hia_json_preflight.admit_cold_build', return_value={}):
            captured = reader.read_cold_build_inputs(self.report)
        self.sparse(self.nested, HOSTED_LIMIT + 1)
        with self.assertRaisesRegex(ValueError, 'bounded regular file'):
            captured.unchanged()

    def test_three_distinct_identical_physical_generations_remain_required(self):
        cases = (self.rows[:-1], [self.rows[0], self.rows[1], self.rows[1]])
        for rows in cases:
            with self.subTest(rows=rows):
                self.hosted(nested={'generations': rows})
                with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
                    with self.assertRaises(ValueError):
                        reader.read_cold_build_inputs(self.report)
                gate.assert_not_called()
        other = self.image + b'!'
        Path(self.rows[1]['produced_image']).write_bytes(other)
        rows = [dict(row) for row in self.rows]
        rows[1]['produced_sha256'] = sha256(other).hexdigest()
        self.hosted(nested={'generations': rows})
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'not distinct identical outputs'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_not_called()

    def test_unknown_or_mixed_report_domains_cannot_select_the_hosted_limit(self):
        self.hosted()
        outer = json.loads(self.report.read_bytes())
        outer['schema'] = 'hepta.hia.selfhost-cold-replay.unreviewed'
        self.report.write_text(json.dumps(outer))
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'unrecognized cold source domain'):
                reader.read_cold_build_inputs(self.report)
        gate.assert_not_called()
        self.hosted()
        with patch('tools.build_hia_json_preflight.admit_cold_build') as gate:
            with self.assertRaisesRegex(ValueError, 'unrecognized cold source domain'):
                reader.read_cold_build_inputs(self.report, generation_index=self.root / 'index.json')
        gate.assert_not_called()


class ArtifactReferenceEnvironmentTests(unittest.TestCase):
    def test_only_the_three_explicit_reference_inputs_are_forwarded(self):
        expected = {'PATH': '/usr/bin', 'TMPDIR': '/tmp/fixture',
                    'HEPTA_HIA_TEST_PACKAGING_PYTHON': '/reference/python',
                    'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/reference/package.whl',
                    'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': 'a' * 64}
        environment = {**expected, 'PYTHONPATH': '/untrusted', 'PYTHONHOME': '/untrusted',
                       'HEPTA_HIA_ARTIFACT_DELIVERY_DEVELOPMENT_COMPILER': '/untrusted',
                       'HEPTA_HIA_ARTIFACT_DELIVERY_COLD_REPORT': '/untrusted',
                       'HEPTA_HIA_SERVICE_MANIFEST': '/untrusted'}
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(delivery.clean_environment(), expected)
            self.assertEqual(dict(os.environ), environment)

    def test_reference_path_and_hash_must_be_present_together(self):
        for name, value in (('HEPTA_HIA_TEST_DISTRIBUTION_WHEEL', '/reference/package.whl'),
                            ('HEPTA_HIA_TEST_DISTRIBUTION_SHA256', 'a' * 64)):
            with self.subTest(name=name), patch.dict(os.environ, {name: value}, clear=True):
                with self.assertRaisesRegex(ValueError, 'path and SHA-256 together'):
                    delivery.clean_environment()

    def test_reference_hash_must_be_full_lowercase_hex(self):
        for digest in ('a' * 63, 'a' * 65, 'A' * 64, 'g' * 64, ''):
            with self.subTest(digest=digest), patch.dict(os.environ, {
                    'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/reference/package.whl',
                    'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': digest}, clear=True):
                with self.assertRaisesRegex(ValueError, 'lowercase full SHA-256'):
                    delivery.clean_environment()

    def test_absent_reference_inputs_do_not_enable_any_provider(self):
        with patch.dict(os.environ, {'PATH': '/usr/bin', 'HEPTA_HIA_DEFAULT': 'unreviewed'}, clear=True):
            self.assertEqual(delivery.clean_environment(), {'PATH': '/usr/bin'})


if __name__ == '__main__':
    unittest.main()
