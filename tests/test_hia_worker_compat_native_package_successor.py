"""Retain every native provenance control for the exact COMMON producer."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

from tests import test_hia_typed_native_package_successor as original
from tools import hia_worker_compat_native_package_successor as successor
from tools import hia_worker_compat_native_contract_production as production
from tools import generate_hia_worker_compat_native_package_successor as author
from tools.hia_current_native_prepare import _replace_statements

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_PIN = (12167, 'cd005f7a4527aef6589e5d2f30eb8626f4868ff8d922888139acc1d87790c56e')


def controls():
    raw = Path(original.__file__).read_bytes()
    production.require(production.current.pin(raw) == ORIGINAL_PIN,
                       'complete original native provenance control differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.ClassDef) and node.name == 'TypedNativePackageSourceTests']
    production.require(len(nodes) == 1, 'complete original provenance test class differs')
    initial = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(initial)
    changes = (
        ('self.assertEqual(len(self.selected["source_relations"]), 29)',
         'self.assertEqual(len(self.selected["source_relations"]), 6)'),
        ('self.assertEqual(len(successor.NATIVE_OUTPUTS), 24)',
         'self.assertEqual(len(successor.NATIVE_OUTPUTS), 1)'),
        ('self.assertEqual(len(old["source_identity"]["files"]), 1911)',
         'self.assertEqual(len(old["source_identity"]["files"]), 1923)'),
        ('current = actual["typed_native_package_successor"]',
         'self.assertIs(actual["common_operator_package_successor"]["native_production_pending"], True)\n'
         'current = actual["worker_compat_native_package_successor"]'),
        ('current["source_identity"]["files"] = old["source_identity"]["files"]\n'
         'self.assertEqual(current, old)',
         'metadata = production.unique(self.physical["docs/HIA_NATIVE_SELFHOST_METADATA.json"])\n'
         'self.assertNotEqual(current, old)\n'
         'current["source_identity"]["files"] = metadata["source_identity"]["files"]\n'
         'self.assertEqual(current, metadata)'),
    )
    constants = (
        (376111, 377718, 1),
        ('cc39b7bc05e3f4b5bc4f5f25f89a5834d9a04c82c41968606ad163c71ad5cd4a',
         '0aa2680da4331a67f4f5d888aa21a9905c7675fdc84f96ca19809025d6978d92', 1),
        ('80613cc07ff63af623d0ec9909e52e87f345761de97c622397146168c1d43c2f',
         '5cff158d67a379163bbfcc5f9177982a8dbe9cf96d272a2707e8e55bca900897', 1),
    )
    for before, after in changes:
        _replace_statements(selected, ast.parse(before).body, ast.parse(after).body, 1)
    replace = production.current.SERVICE.replace_constants
    selected = replace(selected, constants)
    restored = replace(selected, tuple((after, before, count)
                                       for before, after, count in reversed(constants)))
    for before, after in reversed(changes):
        _replace_statements(restored, ast.parse(after).body, ast.parse(before).body, 1)
    production.require(ast.dump(restored, include_attributes=False)
                       == ast.dump(initial, include_attributes=False),
                       'complete original native provenance controls inverse differs')
    selected.body[0].name = 'WorkerCompatNativePackageSourceTests'
    for node in selected.body[0].body:
        if isinstance(node, ast.FunctionDef) and node.name.endswith('_frozen_A_git_object'):
            node.name = node.name.replace('_frozen_A_git_object', '_frozen_C_git_object')
    scope = dict(vars(original), ROOT=ROOT, successor=successor, production=production,
                 __name__=__name__)
    exec(compile(ast.fix_missing_locations(selected), '<complete-common-provenance-controls>', 'exec'), scope)
    return scope['WorkerCompatNativePackageSourceTests']


WorkerCompatNativePackageSourceTests = controls()


class WorkerCompatProductionSelectionTests(unittest.TestCase):
    def test_all_three_complete_readers_refuse_unreviewed_predecessor_bytes(self):
        for selected in (production, successor, author):
            with self.subTest(source=selected.SELF):
                raw = Path(selected.original.__file__).read_bytes()
                selected.selected_program(raw)
                with self.assertRaises(ValueError):
                    selected.selected_program(raw + b'\n')

    def test_common_selection_binds_full_metadata_and_unchanged_receipt(self):
        read = lambda name: (ROOT / name).read_bytes()
        value = successor.decode_production(read(successor.EVIDENCE))
        prep = production.unique(bytes.fromhex(value['raw_files']['observation/preparation/report.json']))
        record = prep['common_operator_source_successor']
        source = lambda name: bytes.fromhex(value['source_snapshots'][name])
        production.validate_common_record(record, source)
        for field in ('metadata', 'operator_metadata_predecessor', 'retained_receipt'):
            changed = deepcopy(record)
            changed[field]['sha256'] = '0' * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                production.validate_common_record(changed, source)
        changed = deepcopy(record)
        del changed['selection_sources']['tools/generate_hia_common_source_phase_plans.py']
        with self.assertRaises(ValueError):
            production.validate_common_record(changed, source)


if __name__ == '__main__':
    unittest.main()
