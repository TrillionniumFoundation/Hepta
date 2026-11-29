"""Current caller input views and their exact historical-source custody."""
from contextlib import contextmanager
from hashlib import sha256
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_caller_view_source_history as history
from tests import hia_caller_terminal_admission as terminal
from tests import hia_native_transport_worker_successor as delivery
from tools import qualify_hia_service_read_callers as callers

ROOT = Path(__file__).resolve().parents[1]


class CallerViewSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = (*history.CURRENT, history.SELF, history.FIXTURE)
        cls.actual = {name: (ROOT / name).read_bytes() for name in cls.names}
        for name, expected in history.CURRENT.items():
            if history.pin(cls.actual[name]) != expected:
                raise AssertionError('current caller control source differs')

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-view-') as directory:
            root = Path(directory)
            for name, raw in self.actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_exact_complete_predecessors_and_original_budget_cases_are_retained(self):
        with self.tree() as root:
            supplied = {name: self.actual[name] for name in history.CURRENT}
            old, proof = history.prepare(root, supplied)
            self.assertEqual({name: history.pin(raw) for name, raw in old.items()}, history.PRIOR)
            self.assertEqual(proof['captures'], proof['_state']._initial)
            for name, raw in supplied.items():
                self.assertEqual((root / name).read_bytes(), raw)
            name = 'tests/test_hia_execution_budget_native.py'
            def cases(raw):
                module = ast.parse(raw)
                return {(owner.name, node.name): ast.dump(node, include_attributes=False)
                    for owner in module.body if isinstance(owner, ast.ClassDef)
                    for node in owner.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}
            self.assertEqual(cases(old[name]), cases(supplied[name]))
            history.verify_unchanged(proof)
            self.assertTrue(proof['review']['terminal_reread_identical'])
            self.assertFalse(proof['review']['whole_native_delivery_qualified'])

    def test_every_captured_dependency_rejects_late_changes(self):
        for name in self.names:
            with self.subTest(path=name), self.tree() as root:
                supplied = {n: self.actual[n] for n in history.CURRENT}
                _, proof = history.prepare(root, supplied)
                (root / name).write_bytes(self.actual[name] + b'\n')
                with self.assertRaises(ValueError):
                    history.verify_unchanged(proof)

    def test_current_argument_cannot_be_replaced_by_a_prior_view(self):
        with self.tree() as root:
            current = {name: self.actual[name] for name in history.CURRENT}
            old, proof = history.prepare(root, current)
            for name in current:
                supplied = dict(current)
                supplied[name] = old[name]
                with self.subTest(path=name), self.assertRaises(ValueError):
                    history.prepare(root, supplied)
            history.verify_unchanged(proof)

    def test_authorities_must_exist_and_equal_the_executed_fixed_reader(self):
        for name in (history.SELF, history.FIXTURE):
            for missing in (False, True):
                with self.subTest(path=name, missing=missing), self.tree() as root:
                    path = root / name
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.actual[name] + b'\n')
                    with self.assertRaises((ValueError, OSError)):
                        history.prepare(root, {n: self.actual[n] for n in history.CURRENT})

    def test_source_view_cannot_escape_or_rewrite_its_retained_capture(self):
        with self.tree() as root:
            _, proof = history.prepare(root, {n: self.actual[n] for n in history.CURRENT})
            with self.assertRaises(ValueError):
                proof['prior_take'](root / '..' / 'outside.py')
            name = next(iter(history.CURRENT))
            proof['captures'][name] = b'forged capture'
            with self.assertRaises(ValueError):
                history.verify_unchanged(proof)

    def test_legacy_or_unknown_input_borrows_no_new_authority(self):
        def forbidden(path):
            self.fail('unselected legacy input read a new authority')
        supplied = {'unlisted.py': b'legacy source'}
        self.assertEqual(history.prepare(ROOT, supplied, take=forbidden), (supplied, None))

    def test_current_caller_uses_explicit_root_not_delivery_default_root(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        with tempfile.TemporaryDirectory(prefix='hia-wrong-caller-root-') as directory:
            wrong = Path(directory)
            proof = []
            with patch.object(delivery, 'ROOT', wrong):
                callers.admit_original_sources(ROOT, inventory, terminal_evidence=proof)
            self.assertEqual(list(wrong.iterdir()), [])
        self.assertEqual(len(proof), 1)
        self.assertTrue(proof[0]['terminal_reread_identical'])
        self.assertEqual(proof[0]['production_source_exceptions'], [])

    def test_single_source_view_keeps_all_other_dependencies_physical(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        records = {row['path']: row['sha256'] for row in inventory['callers'].values()}
        subject = terminal.capture_caller_terminal_admission(ROOT, records, authority=callers.FIXTURE_NAME)
        name = terminal.TRANSPORT
        self.assertNotEqual(subject._physical[name], subject._captured[name])
        take = subject._source_view(name)
        self.assertEqual(take(ROOT / name), subject._captured[name])
        other = 'hepta/hia_agent_service.py'
        self.assertEqual(take(ROOT / other), (ROOT / other).read_bytes())
        with self.assertRaises(ValueError):
            take(ROOT.parent / 'escaped.py')

    def test_single_source_view_rereads_after_factory_creation(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        records = {row['path']: row['sha256'] for row in inventory['callers'].values()}
        actual = terminal.capture_caller_terminal_admission(ROOT, records, authority=callers.FIXTURE_NAME)
        with tempfile.TemporaryDirectory(prefix='hia-caller-physical-copy-') as directory:
            root = Path(directory)
            for name, raw in actual._physical.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            subject = terminal.capture_caller_terminal_admission(root, records, authority=callers.FIXTURE_NAME)
            name = terminal.TRANSPORT
            take = subject._source_view(name)
            (root / name).write_bytes(subject._physical[name] + b'\n')
            with self.assertRaises(ValueError):
                take(root / name)


if __name__ == '__main__':
    unittest.main()
