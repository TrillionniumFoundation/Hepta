"""Complete discovery source inverses and unchanged original-domain controls."""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from tools import hia_bootstrap_source_history as bootstrap
from tools import hia_current_source_generation as generation
from tools import hia_frozen_component_sources as engine

ROOT = Path(__file__).resolve().parents[1]


class DiscoverySourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, history = generation.prepare(ROOT)
        generation.verify_unchanged(history)
        cls.sources = dict(history._initial)
        cls.prior = dict(history.discovery_predecessors)

    def stage(self):
        directory = TemporaryDirectory(prefix='hia-discovery-source-control-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        for name, (raw, mode) in self.sources.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    def test_complete_inverse_replays_every_current_byte_and_keeps_old_pins(self):
        for name, row in generation.DISCOVERY_SOURCE_RELATION['files'].items():
            raw = self.sources[name][0]
            restored = engine.history_inverse(raw, row['record'], row['prior'])
            self.assertEqual(restored, self.prior[name])
            self.assertEqual(generation._forward_source_relation(restored, row['record'], engine), raw)
            self.assertEqual(self.sources[name][1], row['current_mode'])
            for field in ('new_sha256', 'old_sha256'):
                changed = deepcopy(row['record'])
                changed[field] = '0' * 64
                with self.subTest(path=name, field=field), self.assertRaises(ValueError):
                    engine.history_inverse(raw, changed, row['prior'])
        self.assertEqual(generation.pin(self.prior[generation.SERVICE]),
                         generation.CURRENT[generation.SERVICE])
        self.assertEqual(sha256(self.prior[generation.BOOTSTRAP]).hexdigest(),
                         generation.BOOTSTRAP_SHA256)

    def test_bootstrap_admits_the_full_new_group_without_relabeling_history(self):
        historical, proof, saved = bootstrap.capture(ROOT)
        self.assertEqual(bootstrap.identity(historical), bootstrap.HISTORICAL)
        self.assertEqual(bootstrap.identity(saved[bootstrap.SOURCE]), bootstrap.DISCOVERY_SERVICE)
        self.assertNotEqual(saved[bootstrap.SOURCE], self.prior[bootstrap.SOURCE])
        self.assertEqual(proof['schema'], 'hepta.hia.bootstrap-historical-source-admission.v5')
        relation = proof['current_source_preparation']['physical_predecessor_preparation']
        discovery = relation['discovery_service_source_history']
        self.assertEqual(discovery['prepared_source'], bootstrap.CURRENT_SERVICE)
        self.assertTrue(discovery['complete_inverse_verified'])
        self.assertTrue(discovery['complete_forward_replay_verified'])
        self.assertFalse(discovery['qualification_granted'])
        self.assertFalse(relation['whole_native_stack_qualified'])
        bootstrap.unchanged(ROOT, saved)

    def test_graph_binding_requires_the_same_complete_inverse_and_keeps_current_code(self):
        from tools import hia_bootstrap_carrier_predecessor as carrier
        historical, _, saved = bootstrap.capture(ROOT)
        physical = saved[bootstrap.SOURCE]
        with mock.patch.object(carrier, 'discovery_service_predecessor',
                               wraps=carrier.discovery_service_predecessor) as inverse:
            binding = bootstrap.graph_bindings(physical, historical)
        inverse.assert_called_once_with(physical)
        self.assertEqual(binding['current_code'], bootstrap.code_bindings(physical))
        self.assertEqual(binding['historical_code'], bootstrap.code_bindings(historical))
        self.assertEqual(binding['import_port_count'], 40)
        with mock.patch.object(carrier, 'discovery_service_predecessor',
                               side_effect=ValueError('complete inverse refused')):
            with self.assertRaisesRegex(ValueError, 'complete inverse refused'):
                bootstrap.graph_bindings(physical, historical)
        for offset in (0, len(physical) // 2, len(physical) - 1):
            changed = bytearray(physical)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                bootstrap.graph_bindings(bytes(changed), historical)
        bootstrap.unchanged(ROOT, saved)

    def test_every_current_source_is_required_and_partial_reversions_are_refused(self):
        root = self.stage()
        for name in self.prior:
            path = root / name
            raw, mode = self.sources[name]
            for replacement in (None, raw + b'\n', self.prior[name]):
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(path=name, missing=replacement is None), self.assertRaises((ValueError, OSError)):
                        generation.prepare(root)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_terminal_bytes_modes_and_projected_capture_cannot_be_substituted(self):
        root = self.stage()
        _, history = generation.prepare(root)
        for name in self.prior:
            path = root / name
            raw, mode = self.sources[name]
            try:
                path.write_bytes(raw + b'\n')
                with self.subTest(path=name, change='bytes'), self.assertRaises(ValueError):
                    generation.verify_unchanged(history)
                path.write_bytes(raw)
                path.chmod(mode ^ 0o100)
                with self.subTest(path=name, change='mode'), self.assertRaises(ValueError):
                    generation.verify_unchanged(history)
            finally:
                path.write_bytes(raw)
                path.chmod(mode)
        with self.assertRaises(ValueError):
            generation.prepare(root, {generation.SERVICE: self.prior[generation.SERVICE]})
        cached = {name: row[0] for name, row in self.sources.items()}
        cached[generation.SERVICE] = self.prior[generation.SERVICE]
        with self.assertRaises(ValueError):
            generation.prepare(root, take=lambda path: cached[path.relative_to(root).as_posix()])
        generation.verify_unchanged(history)

    def test_predecessor_view_and_qualification_fields_are_not_mutable_authority(self):
        for change in ('bytes', 'mode', 'claim'):
            with TemporaryDirectory(prefix='hia-discovery-view-refusal-') as directory:
                with self.subTest(change=change), self.assertRaises(ValueError):
                    with generation.discovery_source_view(
                            ROOT, Path(directory) / 'view', (generation.SERVICE,)) as (view, review, actual):
                        path = view / generation.SERVICE
                        if change == 'bytes':
                            path.write_bytes(path.read_bytes() + b'\n')
                        elif change == 'mode':
                            path.chmod(0o600)
                        else:
                            review['current_product_execution_qualified'] = True
                self.assertEqual((ROOT / generation.SERVICE).read_bytes(),
                                 self.sources[generation.SERVICE][0])

    def test_unchanged_original_controls_execute_in_the_explicit_complete_prior_view(self):
        from tools import build_hia_service_bootstrap as builder
        from tests import hia_service_bootstrap_support as support
        selectors = (
            'tests.test_hia_bootstrap_source_history.BootstrapSourceHistoryTests',
            'tests.test_hia_bootstrap_current_service_history.BootstrapCurrentServiceTests',
            'tests.test_hia_bootstrap_carrier_predecessor.BootstrapCarrierPredecessorTests',
            'tests.test_hia_current_source_generation.CurrentSourceGenerationTests',
        )
        extra = ('tests/__init__.py', 'tools/run_hia_unittest_gate.py',
                 'tools/hia_caller_view_source_history.py',
                 *(name.rsplit('.', 1)[0].replace('.', '/') + '.py' for name in selectors))
        from tools import hia_current_store_source_history as store
        supplied = {name: (ROOT / name).read_bytes() for name in engine.CURRENT}
        _, retained = store.restore(supplied, root=ROOT)
        store.verify_unchanged(retained)
        captures = dict(retained['captures'])
        def take_registry(path):
            name = path.relative_to(ROOT).as_posix()
            raw = path.read_bytes()
            if name in captures and captures[name] != raw:
                raise ValueError('discovery original registry capture changed')
            captures[name] = raw
            return raw
        store.reviewed_source(ROOT, generation.REGISTRY,
            (ROOT / generation.REGISTRY).read_bytes(), take=take_registry)
        extra += ('tests/fixtures/store_evaluate_delivery_successor.json',
                  'tests/fixtures/store_retained_read_successor.json',
                  'tests/fixtures/store_delivery_composition_successor.json')
        names = tuple(sorted(set(builder.INPUTS) | set(support.OBSERVATION_INPUTS)
                             | set(captures) | set(extra)))
        with TemporaryDirectory(prefix='hia-discovery-original-controls-') as directory:
            with generation.discovery_source_view(ROOT, Path(directory) / 'view', names) as (view, review, actual):
                self.assertEqual((view / generation.SERVICE).read_bytes(), self.prior[generation.SERVICE])
                self.assertEqual(actual.captures[generation.SERVICE], self.sources[generation.SERVICE][0])
                self.assertFalse(review['current_product_execution_qualified'])
                environment = {key: value for key, value in os.environ.items()
                               if not key.startswith('HEPTA_') and key != 'PYTHONPATH'}
                result = subprocess.run(
                    [sys.executable, '-B', str(view / 'tools/run_hia_unittest_gate.py'), *selectors],
                    cwd=view, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=900, check=False,
                )
                sys.stderr.write(result.stderr.decode('utf-8', 'replace'))
                self.assertEqual(result.returncode, 0, result.stdout.decode('utf-8', 'replace'))


if __name__ == '__main__':
    unittest.main()
