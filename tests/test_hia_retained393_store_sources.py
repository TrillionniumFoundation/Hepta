"""Strict retained-393 Store views over separately retained physical sources."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import json
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import qualify_hia_current_source_generation as qualifier

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('hepta/hia_agent_store.py', 'examples/hia_bootstrap/agent_journal.hepta',
         'hepta/hia_execution_budget_native.py', 'hepta/hia_store_lifecycle_selection.py')
EXPECTED_PRIORS = {
    NAMES[0]: {'bytes': 54363, 'sha256': 'b66af50d2b6a7459b849ac6263186c57cad1c0940822219366845b1391cfadfd'},
    NAMES[1]: {'bytes': 420035, 'sha256': '393583b11dd990236ba499ada950b62e5e30daf3806c2dd7d2e042c147cda870'},
    NAMES[2]: {'bytes': 24934, 'sha256': '5e8465ae1c7b293f1a48437683a2ddd4b5b70b67d988cedf5bb2ca6464dcf67f'},
    NAMES[3]: {'bytes': 1916, 'sha256': '6f56b91061c0be019ea5dceb86613d307793a4bf691228101776a46885887c7b'},
}


class Retained393StoreSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ExitStack() as scope:
            fixture_root = ROOT
            if generation._merged_source(ROOT):
                from tools import hia_merge_source_history as merged
                fixture_root, _, _ = scope.enter_context(
                    merged.retained_source_root(ROOT, names=NAMES))
            directory = scope.enter_context(
                tempfile.TemporaryDirectory(prefix='hia-retained393-reference-'))
            with generation.original_source_view(
                    fixture_root, Path(directory) / 'view', NAMES,
                    project_store_sources=True) as (view, report, history):
                cls.physical = dict(history.captures)
                cls.prior = {name: (view / name).read_bytes() for name in NAMES}
                if {name: generation.pin(raw) for name, raw in cls.prior.items()} != EXPECTED_PRIORS:
                    raise AssertionError('retained Store fixture did not restore its original whole files')
            if not report['terminal_reread_identical']:
                raise AssertionError('retained Store fixture omitted physical terminal readback')

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-retained393-control-') as directory:
            root = Path(directory) / 'source'
            root.mkdir()
            for name, raw in self.physical.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(0o644)
            yield root, Path(directory) / 'view'

    def test_explicit_domain_restores_whole_files_and_keeps_physical_custody(self):
        with self.tree() as (root, destination):
            with generation.original_source_view(
                    root, destination, NAMES, project_store_sources=True) as (view, report, history):
                retained = report['retained_store_source_history']
                self.assertEqual(retained['complete_predecessors'], EXPECTED_PRIORS)
                self.assertEqual(retained['complete_current'],
                                 {name: generation.pin(self.physical[name]) for name in NAMES})
                self.assertTrue(retained['complete_inverse_and_forward_replay_verified'])
                self.assertFalse(retained['physical_capture_rewritten'])
                self.assertFalse(retained['prior_projection_is_physical_source'])
                self.assertFalse(retained['current_product_execution_qualified'])
                self.assertFalse(retained['whole_native_stack_qualified'])
                self.assertFalse(retained['terminal_reread_identical'])
                for name in NAMES:
                    self.assertEqual((view / name).read_bytes(), self.prior[name])
                    self.assertEqual(history.captures[name], self.physical[name])
                    self.assertEqual((root / name).read_bytes(), self.physical[name])
            self.assertTrue(report['terminal_reread_identical'])
            self.assertTrue(retained['terminal_reread_identical'])
            self.assertEqual({name: (root / name).read_bytes() for name in NAMES},
                             {name: self.physical[name] for name in NAMES})

    def test_projection_is_explicit_and_default_view_keeps_all_current_sources(self):
        with self.tree() as (root, destination):
            (root / generation.RETAINED_STORE_FIXTURE).unlink()
            with generation.original_source_view(root, destination, NAMES) as (view, report, history):
                self.assertIsNone(report['retained_store_source_history'])
                self.assertNotIn(generation.RETAINED_STORE_FIXTURE, history.captures)
                for name in NAMES:
                    self.assertEqual((view / name).read_bytes(), self.physical[name])
            self.assertTrue(report['terminal_reread_identical'])

    def test_unknown_truncated_or_reverted_current_source_never_creates_a_view(self):
        for name in NAMES:
            for label, raw in (
                    ('unknown', self.physical[name] + b'\n'),
                    ('truncated', self.physical[name][:-1]),
                    ('reverted', self.prior[name])):
                with self.subTest(path=name, fault=label), self.tree() as (root, destination):
                    (root / name).write_bytes(raw)
                    with self.assertRaises(ValueError):
                        with generation.original_source_view(
                                root, destination, NAMES, project_store_sources=True):
                            self.fail('unreviewed source obtained a retained view')
                    self.assertFalse(destination.exists())
                    self.assertEqual((root / name).read_bytes(), raw)

    def test_fixed_authorities_and_executing_readers_are_required_before_output(self):
        names = (generation.RETAINED_STORE_FIXTURE, generation.SELF, generation.ENGINE,
                 *generation.RETAINED_STORE_AUTHORITIES)
        for name in names:
            for missing in (False, True):
                with self.subTest(path=name, missing=missing), self.tree() as (root, destination):
                    path = root / name
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(path.read_bytes() + b'\n')
                    with self.assertRaises((ValueError, OSError)):
                        with generation.original_source_view(
                                root, destination, NAMES, project_store_sources=True):
                            self.fail('changed source authority obtained a retained view')
                    self.assertFalse(destination.exists())

    def test_every_new_source_authority_and_reader_is_reread_at_terminal(self):
        names = (*NAMES, generation.RETAINED_STORE_FIXTURE, generation.SELF,
                 generation.ENGINE, *generation.RETAINED_STORE_AUTHORITIES)
        for name in names:
            with self.subTest(path=name), self.tree() as (root, destination):
                with self.assertRaises((ValueError, OSError)):
                    with generation.original_source_view(
                            root, destination, NAMES,
                            project_store_sources=True) as (view, report, history):
                        path = root / name
                        path.write_bytes(path.read_bytes() + b'\n')
                self.assertFalse(report['terminal_reread_identical'])
                self.assertFalse(report['retained_store_source_history']['terminal_reread_identical'])

    def test_materialized_sources_and_review_cannot_be_changed_after_admission(self):
        for changed in (*NAMES, 'review'):
            with self.subTest(changed=changed), self.tree() as (root, destination):
                with self.assertRaises(ValueError):
                    with generation.original_source_view(
                            root, destination, NAMES,
                            project_store_sources=True) as (view, report, history):
                        if changed == 'review':
                            report['retained_store_source_history']['whole_native_stack_qualified'] = True
                        else:
                            path = view / changed
                            path.write_bytes(path.read_bytes() + b'\n')
                self.assertFalse(report['terminal_reread_identical'])

    def test_selected_sources_are_complete_and_projection_flag_is_boolean(self):
        for names, flag in ((NAMES[:1], True), (NAMES[1:], True), (NAMES, 1), (NAMES, None)):
            with self.subTest(names=names, flag=flag), self.tree() as (root, destination):
                with self.assertRaises(ValueError):
                    with generation.original_source_view(
                            root, destination, names, project_store_sources=flag):
                        self.fail('incomplete or implicit retained scope obtained a view')
                self.assertFalse(destination.exists())

    def test_original_relations_and_complete_393_program_are_unchanged(self):
        self.assertEqual(qualifier.EXPECTED_TESTS, 393)
        self.assertEqual(qualifier.ORIGINAL_TIMEOUT, 900)
        self.assertEqual(len(qualifier.SELECTORS), 47)
        ordered = json.dumps(list(qualifier.SELECTORS), separators=(',', ':')).encode()
        self.assertEqual(generation.pin(ordered)['sha256'], 'b07f9f65c099ab7be7d7bb77cea627fa988e22b99e0ad280eabbd06930e0bc2f')
        expected = {
            generation.FIXTURE: {'bytes': 92106, 'sha256': '0f425262209c2408a387c00bae2d6698cbfaa614e90c9ad4401e5857cf743467'},
            'tests/fixtures/hia_sqlite_connection_source_successor_v1.json':
                {'bytes': 94712, 'sha256': '24c6e255f78bde29de07abca245936e537d6edee064b0e4ffde1e6216e2612a3'},
        }
        for name, pin in expected.items():
            self.assertEqual(generation.pin(self.physical[name]), pin)
        for name, pin in generation.RETAINED_STORE_AUTHORITIES.items():
            self.assertEqual(generation.pin(self.physical[name]), pin)


if __name__ == '__main__':
    unittest.main()
