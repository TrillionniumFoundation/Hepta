"""Retained Bootstrap matrices keep their full bytes and current source custody."""
import ast
from pathlib import Path
import tempfile
import unittest

from tests import hia_bootstrap_historical_matrix as matrix
from tools import hia_current_source_generation as generation
from tools import qualify_hia_current_source_generation as qualifier
from tools import qualify_hia_service_bootstrap_callers as producer
from tools import read_hia_service_bootstrap as reader

ROOT = Path(__file__).resolve().parents[1]


class ServiceBootstrapHistoricalMatrixTests(unittest.TestCase):
    def stage(self, root, paths):
        paths = tuple(paths)
        if set(paths).intersection(matrix.PAIR_SOURCES):
            from tools import hia_merge_source_history as merged
            paths += (merged.SELF, merged.FIXTURE, generation.SELF)
        for name in paths:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())

    def matrix_paths(self):
        return (matrix.SELF, matrix.MATRIX_FIXTURE, *matrix.MATRIX_SOURCES)

    def test_complete_matrix_inverse_retains_every_original_test_method_and_authority(self):
        prior, review = matrix.matrix_source_predecessors(ROOT, matrix.MATRIX_SOURCES)
        self.assertEqual(set(prior), set(matrix.MATRIX_SOURCES))
        self.assertEqual(review['authority'], {'path': matrix.MATRIX_FIXTURE, **matrix.MATRIX_FIXTURE_PIN})
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        methods = 0
        for name, old in prior.items():
            current = (ROOT / name).read_bytes()
            def test_sources(raw):
                lines = raw.splitlines(keepends=True)
                return {(cls.name, node.name): b''.join(lines[node.lineno - 1:node.end_lineno])
                        for cls in ast.parse(raw).body if isinstance(cls, ast.ClassDef)
                        for node in cls.body if isinstance(node, ast.FunctionDef)
                        and node.name.startswith('test_')}
            self.assertEqual(test_sources(current), test_sources(old))
            methods += len(test_sources(old))
            self.assertEqual(matrix.pin(current), review['complete_physical_sources'][name])
            self.assertEqual(matrix.pin(old), review['complete_original_sources'][name])
        self.assertEqual(methods, 11)
        self.assertEqual(matrix.pin((ROOT / matrix.AUTHORITY).read_bytes()), matrix.AUTHORITY_PIN)
        for module, (length, digest) in matrix.READERS.items():
            self.assertEqual(matrix.pin((ROOT / (module.replace('.', '/') + '.py')).read_bytes()),
                             {'bytes': length, 'sha256': digest})
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in (matrix.SELF, matrix.MATRIX_FIXTURE, matrix.PAIR_FIXTURE,
                     'tests/test_hia_service_bootstrap_historical_matrix.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)

    def test_current_proof_condition_preserves_historical_inputs_and_rejects_unknown_physical(self):
        from tests import test_hia_service_bootstrap_caller_readback as retained
        retained.ServiceBootstrapCallerReadbackTests.setUpClass()
        case = retained.ServiceBootstrapCallerReadbackTests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            case.stage(root)
            scope, proof = producer.admit_original_scope(root, 'ordinary')
            self.assertEqual(scope['count'], 112)
            self.assertEqual(scope['outer_seconds'], 1800)
            self.assertNotIn(matrix.PROOF, proof.get('reviewed_scope_predecessors', {}))
            inner, _ = case.inner(root, 'ordinary')
            observed, captures = case.read(root, 'ordinary', inner)
            self.assertEqual(observed, inner['caller_source_admission'])
            reader.unchanged(captures)
            target = root / matrix.PROOF
            original = target.read_bytes()
            physical = (ROOT / matrix.PROOF).read_bytes()
            variants = (original + b'\n', physical + b'\n', physical[:-1] + bytes([physical[-1] ^ 1]))
            for raw in variants:
                with self.subTest(pin=matrix.pin(raw)):
                    target.write_bytes(raw)
                    resigned, _ = case.inner(root, 'ordinary')
                    with self.assertRaises((ValueError, OSError)):
                        producer.admit_original_scope(root, 'ordinary')
                    with self.assertRaises((ValueError, OSError)):
                        case.read(root, 'ordinary', resigned)
            target.write_bytes(original)

    def test_unknown_matrix_source_reader_or_authority_is_rejected_before_projection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, self.matrix_paths())
            for name in self.matrix_paths():
                path = root / name
                raw = path.read_bytes()
                with self.subTest(path=name):
                    path.write_bytes(raw + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            matrix.matrix_source_predecessors(root, matrix.MATRIX_SOURCES)
                    finally:
                        path.write_bytes(raw)
            target = root / matrix.MATRIX_SOURCES[0]
            original = target.read_bytes()
            target.unlink()
            target.symlink_to(ROOT / matrix.MATRIX_SOURCES[0])
            with self.assertRaises(ValueError):
                matrix.matrix_source_predecessors(root, matrix.MATRIX_SOURCES)
            target.unlink()
            target.write_bytes(original)

    def test_late_current_source_mutation_is_rejected_at_terminal_capture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, self.matrix_paths())
            changed = False
            first = root / matrix.MATRIX_SOURCES[0]
            last = root / matrix.MATRIX_SOURCES[-1]
            def take(path):
                nonlocal changed
                raw = path.read_bytes()
                if path == last and not changed:
                    changed = True
                    first.write_bytes(first.read_bytes() + b'\n')
                return raw
            with self.assertRaises(ValueError):
                matrix.matrix_source_predecessors(root, matrix.MATRIX_SOURCES, take=take)
            self.assertTrue(changed)

    def test_complete_producer_reader_pair_replays_and_mixed_pair_is_rejected(self):
        prior, review = matrix.caller_pair_source_predecessors(ROOT, matrix.PAIR_SOURCES)
        self.assertEqual({name: matrix.pin(raw) for name, raw in prior.items()}, {
            matrix.PAIR_SOURCES[0]: {'bytes': 29337, 'sha256': '02fde5240bbb9c4905e2a284d406733c2d7e93f68428ba74db76d13fb10bac36'},
            matrix.PAIR_SOURCES[1]: {'bytes': 134716, 'sha256': '4789a2208277664d9e3cbe568a991c1fb214881d015548aa53c5e307f802de36'},
        })
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['current_product_execution_qualified'])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, (matrix.SELF, matrix.PAIR_FIXTURE, *matrix.PAIR_SOURCES))
            for name in matrix.PAIR_SOURCES:
                path = root / name
                physical = path.read_bytes()
                for replacement in (prior[name], physical + b'\n'):
                    with self.subTest(path=name, replacement=matrix.pin(replacement)):
                        path.write_bytes(replacement)
                        try:
                            with self.assertRaises(ValueError):
                                matrix.caller_pair_source_predecessors(root, matrix.PAIR_SOURCES)
                        finally:
                            path.write_bytes(physical)
            with self.assertRaises(ValueError):
                matrix.caller_pair_source_predecessors(root, matrix.PAIR_SOURCES[:1])

    def test_retained_source_preflight_preserves_the_six_exact_original_methods(self):
        from tests import hia_caller_original_preparation as entry
        expected = qualifier.CORE_SOURCE_METHODS['core-caller-inventory']
        modules = {row['path']: (ROOT / row['path']).read_bytes() for row in expected.values()}
        for name, raw in tuple(modules.items()):
            if name in entry.ENTRIES:
                modules[name] = entry.original_control_source(name, raw)
        with self.assertRaises(ValueError):
            qualifier.verify_core_source_domain('core-caller-inventory', modules)
        physical = generation.PhysicalHistory(ROOT, Path.read_bytes)
        prior, review = generation.bootstrap_matrix_source_predecessors(physical, modules)
        modules.update(prior)
        checked = qualifier.verify_core_source_domain('core-caller-inventory', modules)
        self.assertEqual(checked['method_ids'], list(expected))
        self.assertEqual(len(checked['method_ids']), 6)
        self.assertTrue(checked['original_method_bytes_verified'])
        self.assertEqual(qualifier.DOMAINS['core-caller-inventory'][1:3], (6, 900))
        self.assertEqual(review['complete_physical_sources'][matrix.MATRIX_SOURCES[-1]],
                         matrix.pin((ROOT / matrix.MATRIX_SOURCES[-1]).read_bytes()))
        generation._terminal_physical(physical)

    def test_actual_materialized_view_uses_full_predecessors_and_retains_current_capture(self):
        prior, _ = matrix.matrix_source_predecessors(ROOT, matrix.MATRIX_SOURCES)
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'view'
            with generation.original_source_view(
                    ROOT, destination, (*matrix.MATRIX_SOURCES, matrix.TOOLS),
                    project_bootstrap_matrix=True) as (view, review, physical):
                self.assertEqual(view, destination)
                for name, old in prior.items():
                    self.assertEqual((view / name).read_bytes(), old)
                    self.assertEqual(physical.captures[name], (ROOT / name).read_bytes())
                    self.assertNotEqual(physical.captures[name], old)
                self.assertFalse(review['current_product_execution_qualified'])
                self.assertFalse(review['physical_capture_rewritten'])
                self.assertIsNotNone(review['retained_bootstrap_matrix_source_history'])
                self.assertEqual(matrix.pin((view / matrix.TOOLS).read_bytes()),
                                 generation.DEADLINE_CALLER_RETAINED_PIN)
                self.assertEqual(matrix.pin(physical.captures[matrix.TOOLS]), matrix.CURRENT[matrix.TOOLS])
                self.assertIsNotNone(review['retained_deadline_caller_source_history'])
            self.assertTrue(review['terminal_reread_identical'])

    def test_materialized_view_and_review_mutation_never_returns_success(self):
        for kind in ('view', 'review'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(ValueError):
                    with generation.original_source_view(
                            ROOT, Path(temporary) / 'view', matrix.MATRIX_SOURCES,
                            project_bootstrap_matrix=True) as (view, review, physical):
                        if kind == 'view':
                            path = view / matrix.MATRIX_SOURCES[-1]
                            path.write_bytes(path.read_bytes() + b'\n')
                        else:
                            review['retained_bootstrap_matrix_source_history']['physical_capture_rewritten'] = True

    def deadline_inputs(self):
        capture = matrix._Capture(ROOT)
        actual = capture.current(matrix.TOOLS, (ROOT / matrix.TOOLS).read_bytes())
        prior = matrix._additive_predecessor(capture, matrix.TOOLS, actual)
        capture.verify()
        self.assertEqual(matrix.pin(prior), matrix.REVIEWED[matrix.TOOLS])
        return dict(capture.saved), prior

    def test_deadline_fixture_successor_keeps_actual_capture_and_exact_D_endpoint(self):
        physical, prior = self.deadline_inputs()
        actual = physical[matrix.TOOLS]
        self.assertEqual(matrix.pin(actual), matrix.CURRENT[matrix.TOOLS])
        self.assertEqual(matrix.diagnostic_predecessor(ROOT, actual), prior)
        from tools import hia_agent_deadline_fixture_source_history as fixture
        from tools import hia_agent_deadline_source_history as original
        self.assertEqual(matrix.pin(physical[fixture.SELF]), {
            'bytes': 4697, 'sha256': 'dca374a29554acfa0fd3768c43771fc1acfd4716a212bca39e8c699015efb9f5'})
        self.assertEqual(matrix.pin(physical[original.SELF]), {
            'bytes': 13604, 'sha256': 'f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8'})
        with self.assertRaises(ValueError):
            original.predecessor(actual)
        retained, review = fixture.predecessor(actual)
        self.assertEqual(matrix.pin(retained), matrix.DEADLINE_CURRENT)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['current_product_execution_qualified'])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, physical)
            (root / matrix.TOOLS).write_bytes(retained)
            self.assertEqual(matrix.diagnostic_predecessor(root, retained), prior)
            self.assertEqual((root / matrix.TOOLS).read_bytes(), retained)

    def test_unknown_deadline_fixture_caller_or_reader_is_refused(self):
        physical, _ = self.deadline_inputs()
        helper = matrix.DEADLINE_FIXTURE_READER.replace('.', '/') + '.py'
        for name in (matrix.TOOLS, helper):
            for kind in ('append', 'same_length', 'symlink'):
                with self.subTest(path=name, kind=kind), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    self.stage(root, physical)
                    path = root / name
                    raw = path.read_bytes()
                    if kind == 'append':
                        path.write_bytes(raw + b'\n')
                    elif kind == 'same_length':
                        path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                    else:
                        path.unlink()
                        path.symlink_to(ROOT / name)
                    with self.assertRaises(ValueError):
                        matrix.diagnostic_predecessor(root, (root / matrix.TOOLS).read_bytes())

    def test_late_deadline_fixture_relation_mutation_is_caught_by_physical_reread(self):
        physical, _ = self.deadline_inputs()
        helper = matrix.DEADLINE_FIXTURE_READER.replace('.', '/') + '.py'
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, physical)
            capture = matrix._Capture(root)
            actual = capture.current(matrix.TOOLS, physical[matrix.TOOLS])
            matrix._additive_predecessor(capture, matrix.TOOLS, actual)
            path = root / helper
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                capture.verify()

    def test_merged_pair_keeps_both_actual_sources_and_the_complete_fixed_relation(self):
        before = {name: (ROOT / name).read_bytes() for name in matrix.PAIR_SOURCES}
        prior, review = matrix.caller_pair_source_predecessors(ROOT, matrix.PAIR_SOURCES)
        self.assertEqual(review['complete_physical_sources'],
                         {name: matrix.pin(raw) for name, raw in before.items()})
        self.assertEqual(set(review['merged_source_data']['complete_file_relations']),
                         set(matrix.PAIR_SOURCES))
        self.assertEqual(set(prior), set(matrix.PAIR_SOURCES))
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertEqual(before, {name: (ROOT / name).read_bytes() for name in matrix.PAIR_SOURCES})

    def test_merged_pair_rejects_current_and_D_mixtures_and_late_authority_changes(self):
        import json
        from tools import hia_merge_source_history as merged
        before = {name: (ROOT / name).read_bytes() for name in matrix.PAIR_SOURCES}
        fixed = json.loads((ROOT / matrix.PAIR_FIXTURE).read_bytes())['files']
        predecessor, custody = merged.source_predecessors(
            ROOT, before, {name: fixed[name]['current'] for name in matrix.PAIR_SOURCES})
        merged.verify_source_predecessors(custody)
        for name in matrix.PAIR_SOURCES:
            with self.subTest(path=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.stage(root, (matrix.SELF, matrix.PAIR_FIXTURE, *matrix.PAIR_SOURCES))
                (root / name).write_bytes(predecessor[name])
                with self.assertRaisesRegex(ValueError, 'mixed or unreviewed'):
                    matrix.caller_pair_source_predecessors(root, matrix.PAIR_SOURCES)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root, (matrix.SELF, matrix.PAIR_FIXTURE, *matrix.PAIR_SOURCES))
            trigger = root / matrix.PAIR_SOURCES[-1]
            changed = False
            def take(path):
                nonlocal changed
                raw = path.read_bytes()
                if path == trigger and not changed:
                    changed = True
                    target = root / merged.FIXTURE
                    target.write_bytes(target.read_bytes() + b'\n')
                return raw
            with self.assertRaises(ValueError):
                matrix.caller_pair_source_predecessors(root, matrix.PAIR_SOURCES, take=take)
            self.assertTrue(changed)
