"""Current integration custody and the unchanged complete prior source gates."""
import ast
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests import hia_branch_integration_history as history

ROOT = Path(__file__).resolve().parents[1]


class BranchIntegrationHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = (ROOT / history.FIXTURE).read_bytes()
        cls.rows = history.records(cls.frozen)

    def test_original_machine_authority_is_still_the_exact_complete_source(self):
        from tests.hia_independent_vm import IndependentMachine
        from tests.hia_slot_operations_observer import _independent_machine
        self.assertEqual(history.pin((ROOT / history.VM).read_bytes()), history.VM_PIN)
        self.assertIs(_independent_machine(ROOT), IndependentMachine)

    def test_each_physical_current_source_recovers_its_complete_declared_predecessor(self):
        self.assertEqual(set(self.rows), set(history.FILES))
        for name, row in self.rows.items():
            with self.subTest(path=name):
                current = (ROOT / name).read_bytes()
                self.assertEqual(history.pin(current), row['current'])
                restored = history.restore(current, row)
                self.assertEqual(history.pin(restored), row['prior'])
                self.assertEqual(history.predecessor(name, current, root=ROOT), restored)
                self.assertEqual(history.predecessor(name, restored, root=ROOT), restored)
                self.assertEqual((ROOT / name).read_bytes(), current)

    def test_current_corruption_truncation_and_extra_bytes_are_not_projected(self):
        for name, row in self.rows.items():
            raw = (ROOT / name).read_bytes()
            changes = [raw[:-1], raw + b'\n']
            changes.extend(raw[:at] + bytes([raw[at] ^ 1]) + raw[at + 1:]
                           for at in (0, len(raw) // 2, len(raw) - 1))
            for changed in changes:
                with self.subTest(path=name, size=len(changed)):
                    with self.assertRaisesRegex(ValueError, 'complete integration successor'):
                        history.restore(changed, row)

    def test_changed_old_identity_or_splice_cannot_reconstruct_an_authority(self):
        name = 'tools/build_hia_slot_operations.py'
        raw, record = (ROOT / name).read_bytes(), self.rows[name]
        for kind in ('old-digest', 'offset', 'bytes', 'omitted-splice'):
            row = copy.deepcopy(record)
            if kind == 'old-digest':
                row['prior']['sha256'] = '0' * 64
            elif kind == 'offset':
                row['splices'][0]['current_offset'] += 1
            elif kind == 'bytes':
                row['splices'][0]['prior_hex'] += '00'
            else:
                row['splices'].pop()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                history.restore(raw, row)

    def test_fixed_fixture_and_normalized_paths_are_required(self):
        for frozen in (self.frozen + b'\n', self.frozen[:-1]):
            with self.assertRaisesRegex(ValueError, 'fixed complete integration history'):
                history.records(frozen)
        for name in ('/tmp/source', '../source', 'tests//source', './tests/source'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'normalized'):
                history.predecessor(name, b'x', root=ROOT)

    def test_terminal_source_reaches_both_unchanged_independent_inverse_readers(self):
        from tests import hia_slot_worker_terminal as producer
        from tools import read_hia_slot_worker_terminal as reader
        name = 'tools/build_hia_slot_operations.py'
        current = (ROOT / name).read_bytes()
        physical = history.pin(current)
        prior = history.predecessor(name, current, root=ROOT)
        relations = json.loads(producer.CURRENT_RELATIONS_JSON)['files']
        expected = json.loads((ROOT / producer.AUTHORITY).read_bytes())['source_successors'][name]
        left = producer.inverse(producer.inverse(prior, relations[name]), expected)
        right = reader.original_source(reader.original_source(prior, relations[name]), expected)
        self.assertEqual(left, right)
        self.assertEqual(history.pin(left), expected['original'])
        self.assertEqual(history.pin((ROOT / name).read_bytes()), physical)
        for changed in (current + b'\n', current[:-1]):
            untouched = history.predecessor(name, changed, root=ROOT)
            self.assertEqual(untouched, changed)
            with self.assertRaises(ValueError):
                producer.inverse(untouched, relations[name])
            with self.assertRaises(ValueError):
                reader.original_source(untouched, relations[name])

    def test_all_original_static_block_test_methods_are_preserved(self):
        name = 'tests/test_hia_slot_vm_oracle_independence.py'
        current = (ROOT / name).read_bytes()
        prior = history.restore(current, self.rows[name])
        methods = lambda raw: {n.name: ast.dump(n, include_attributes=False)
                               for n in ast.walk(ast.parse(raw))
                               if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
        self.assertGreater(len(methods(prior)), 0)
        self.assertEqual(methods(current), methods(prior))

    def test_historical_bootstrap_controls_keep_every_original_assertion(self):
        name = 'tests/test_hia_bootstrap_observer_exception_retention.py'
        current = ast.parse((ROOT / name).read_bytes())
        prior = ast.parse(history.restore((ROOT / name).read_bytes(), self.rows[name]))
        assertions = lambda tree: [ast.dump(n, include_attributes=False) for n in ast.walk(tree)
                                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                                  and n.func.attr.startswith('assert')]
        self.assertEqual(assertions(current), assertions(prior))

    def test_redirected_source_and_terminal_capture_change_are_rejected(self):
        name = 'tools/build_hia_slot_operations.py'
        raw = (ROOT / name).read_bytes()
        with TemporaryDirectory(prefix='hia-integration-history-control-') as directory:
            root = Path(directory).resolve()
            for relative in (history.SELF, history.VM, history.FIXTURE, name):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / relative).read_bytes())
            target = root / name
            target.unlink()
            target.symlink_to(ROOT / name)
            with self.assertRaisesRegex(ValueError, 'physical regular source'):
                history.predecessor(name, raw, root=root)
            target.unlink()
            target.write_bytes(raw)
            reads = {}

            def take(path):
                reads[path] = reads.get(path, 0) + 1
                value = path.read_bytes()
                if path == root / history.FIXTURE and reads[path] > 1:
                    return value + b'\n'
                return value

            with self.assertRaisesRegex(ValueError, 'changed between captures'):
                history.predecessor(name, raw, root=root, take=take)


if __name__ == '__main__':
    unittest.main()
