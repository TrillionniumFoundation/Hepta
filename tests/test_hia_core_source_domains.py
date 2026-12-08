"""Real Core workflow discovery and exact retained-source partition controls."""
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_current_source_generation as gate

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/hia-core.yml'


class CoreSourceDomainTests(unittest.TestCase):
    def test_actual_workflow_preserves_every_original_method_once_across_domains(self):
        proof = gate.audit_core_source_partition(WORKFLOW)
        self.assertTrue(proof['complete_disjoint_partition'])
        self.assertEqual(len(proof['original_method_ids']), 32)
        self.assertEqual(len(proof['physical_method_ids']), 9)
        self.assertEqual(len(proof['retained_method_ids']), 23)
        self.assertEqual(set(proof['original_method_ids']),
                         set(proof['physical_method_ids']) | set(proof['retained_method_ids']))
        self.assertFalse(set(proof['physical_method_ids']) & set(proof['retained_method_ids']))
        self.assertTrue(any('independent_VM' in name for name in proof['physical_method_ids']))
        self.assertTrue(any('unselected' in name for name in proof['physical_method_ids']))
        self.assertIn('tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests.test_96_frozen_original_bridge_observations_and_reentrant_paths_match', proof['physical_method_ids'])
        self.assertIn('tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests.test_original_complete_63_ids_bodies_and_public_policy_are_preserved', proof['retained_method_ids'])

    def test_real_workflow_omission_duplicate_overlap_and_absent_domain_are_rejected(self):
        proof = gate.audit_core_source_partition(WORKFLOW)
        raw = WORKFLOW.read_text()
        line = "              " + repr(proof['physical_selectors'][0]) + ",\n"
        self.assertEqual(raw.count(line), 1)
        restored = "              'tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests',\n"
        cases = (
            raw.replace(line, '', 1),
            raw.replace(line, line + line, 1),
            raw.replace(line, line + restored, 1),
            raw.replace(line, line + "              'tests.test_hia_native_transport_failures',\n", 1),
            raw.replace('--domain core-caller-inventory ', '--domain original393 ', 1),
            raw.replace('--domain core-delivery-source ', '--domain original393 ', 1),
            raw.replace(line, line + "              'tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests',\n", 1),
        )
        with tempfile.TemporaryDirectory(prefix='hia-core-source-partition-') as temporary:
            path = Path(temporary) / 'workflow.yml'
            for index, changed in enumerate(cases):
                path.write_text(changed)
                with self.subTest(index=index), self.assertRaises((ValueError, AssertionError)):
                    gate.audit_core_source_partition(path)

    def test_complete_physical_modules_and_all_selected_method_bytes_are_bound(self):
        from tools import hia_current_source_generation as history
        # Use the public supervisor's complete matrix predecessor as data;
        # keep current physical inputs in separate terminal custody.
        custody = history.PhysicalHistory(ROOT, Path.read_bytes)
        self.addCleanup(history._terminal_physical, custody)
        for domain, methods in gate.CORE_SOURCE_METHODS.items():
            sources = {row['path']: (ROOT / row['path']).read_bytes() for row in methods.values()}
            projected, _ = history.bootstrap_matrix_source_predecessors(custody, sources)
            sources.update(projected)
            review = gate.verify_core_source_domain(domain, sources)
            self.assertEqual(review['method_ids'], list(methods))
            self.assertTrue(review['original_method_bytes_verified'])
            for name, raw in sources.items():
                for replacement in (raw + b'\n', raw[:-1], bytearray(raw), None):
                    changed = dict(sources, **{name: replacement})
                    with self.subTest(domain=domain, path=name, replacement=type(replacement).__name__), \
                            self.assertRaises(ValueError):
                        gate.verify_core_source_domain(domain, changed)
                changed = dict(sources)
                del changed[name]
                with self.subTest(domain=domain, omitted=name), self.assertRaises(ValueError):
                    gate.verify_core_source_domain(domain, changed)

    def test_core_domain_matrix_data_keeps_actual_sources_and_rejects_late_callback_drift(self):
        from tools import hia_current_source_generation as history
        from tests import hia_bootstrap_historical_matrix as matrix
        methods = gate.CORE_SOURCE_METHODS['core-caller-inventory']
        name = 'tests/test_hia_service_bootstrap_journal_preparation.py'
        actual = (ROOT / name).read_bytes()
        drift = [False]

        def take(path):
            raw = path.read_bytes()
            return raw + b'\n' if drift[0] and path == ROOT / name else raw

        custody = history.PhysicalHistory(ROOT, take)
        self.addCleanup(history._terminal_physical, custody)
        sources = {row['path']: (ROOT / row['path']).read_bytes() for row in methods.values()}
        projected, review = history.bootstrap_matrix_source_predecessors(custody, sources)
        self.assertEqual(set(projected), {name})
        self.assertEqual(custody.captures[name], actual)
        self.assertEqual(custody._initial[name], (actual, (ROOT / name).stat().st_mode & 0o777))
        self.assertEqual(review['complete_physical_sources'][name], history.pin(actual))
        expected = next(row['physical_module'] for row in methods.values() if row['path'] == name)
        self.assertEqual(history.pin(projected[name]), expected)
        self.assertNotEqual(projected[name], actual)
        self.assertIn(matrix.MATRIX_FIXTURE, custody._initial)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        history._terminal_physical(custody)
        drift[0] = True
        try:
            with self.assertRaises(ValueError):
                history.bootstrap_matrix_source_predecessors(custody, sources)
        finally:
            drift[0] = False
        history._terminal_physical(custody)
        self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_complete_cold_support_predecessor_preserves_original_fixture_identity(self):
        from tools import hia_current_source_generation as history
        raw = (ROOT / history.COLD_COMPILER_SOURCE).read_bytes()
        original = history.cold_compiler_source_predecessor(raw)
        self.assertEqual(history.pin(original), {
            'bytes': 10691,
            'sha256': '849366a2dba026adac77aa6f5105698982362d84c31d3f434e8cd4bdce802f0c'})
        old_body = "def compiler_from_cold_report(cold_report, *, generation_index=None):\n    \"\"\"Return physical B3 only after complete admission and input readback.\"\"\"\n    return read_cold_build_inputs(cold_report, generation_index=generation_index).compiler\n"
        new_body = "def compiler_from_cold_report(cold_report, *, generation_index=None):\n    \"\"\"Return physical B3 only after complete admission and input readback.\"\"\"\n    try:\n        return read_cold_build_inputs(cold_report, generation_index=generation_index).compiler\n    except ValueError as error:\n        raise ValueError('a completed matching native cold qualification is required: '\n                         + str(error)) from error\n"
        self.assertEqual(original.count(old_body.encode()), 1)
        self.assertEqual(original.replace(old_body.encode(), new_body.encode(), 1), raw)
        self.assertEqual((ROOT / history.COLD_COMPILER_SOURCE).read_bytes(), raw)

    def test_cold_support_unknown_partial_and_reverted_sources_cannot_claim_current(self):
        from tools import hia_current_source_generation as history
        raw = (ROOT / history.COLD_COMPILER_SOURCE).read_bytes()
        original = history.cold_compiler_source_predecessor(raw)
        for changed in (raw + b'\n', raw[:-1], raw[:101] + b'X' + raw[102:],
                        bytearray(raw), original):
            with self.subTest(kind=type(changed).__name__, length=len(changed)), \
                    self.assertRaises(ValueError):
                history.cold_compiler_source_predecessor(changed)
