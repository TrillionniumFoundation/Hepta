"""Keep every original producer custody control for the explicit public domain."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

from tests import test_hia_typed_native_package_successor as original
from tools import hia_public_typed_produced_package_successor as successor
from tools import hia_public_typed_native_contract_production as production
from tools import generate_hia_public_typed_produced_package_successor as author
from tools import hia_public_typed_native_prepare as preparation
from tools.hia_current_native_prepare import _replace_statements

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_PIN = (12167, 'cd005f7a4527aef6589e5d2f30eb8626f4868ff8d922888139acc1d87790c56e')
# These expectations are frozen from the independent producer observation.
# This draft cannot pass the actual-source tests while they remain unbound.
EXPECTED_RELATION_COUNT = 7
EXPECTED_NATIVE_OUTPUT_COUNT = 1
ACTUAL_CONTRACT = {'bytes': 378932, 'sha256': 'd20acb805a6fe528c1d24ade9783ba075a0721a5eaca3933b78471bc7124eece'}
ACTUAL_SOURCE_MANIFEST = {'bytes': 193897, 'sha256': '4fcf0ef863a3aeb9a38a74308f76326f3fe389babc3cd89eacac1f451c9d9317'}


def controls(raw):
    production.require(production.current.pin(raw) == ORIGINAL_PIN
                       and raw == Path(original.__file__).read_bytes(),
                       'complete original native provenance control differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.ClassDef) and node.name == 'TypedNativePackageSourceTests']
    production.require(len(nodes) == 1, 'complete original provenance test class differs')
    initial = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(initial)
    changes = (
        ('self.assertEqual(len(self.selected["source_relations"]), 29)',
         'self.assertIsNotNone(EXPECTED_RELATION_COUNT)\n'
         'self.assertEqual(len(self.selected["source_relations"]), EXPECTED_RELATION_COUNT)'),
        ('self.assertEqual(len(successor.NATIVE_OUTPUTS), 24)',
         'self.assertIsNotNone(EXPECTED_NATIVE_OUTPUT_COUNT)\n'
         'self.assertEqual(len(successor.NATIVE_OUTPUTS), EXPECTED_NATIVE_OUTPUT_COUNT)'),
        ("self.assertEqual(actual['native_contract'], {'bytes': 376111, "
         "'sha256': 'cc39b7bc05e3f4b5bc4f5f25f89a5834d9a04c82c41968606ad163c71ad5cd4a'})",
         'self.assertIsNotNone(ACTUAL_CONTRACT)\n'
         'self.assertEqual(actual["native_contract"], ACTUAL_CONTRACT)'),
        ("self.assertEqual(actual['source_manifest'], {'bytes': 192903, "
         "'sha256': '80613cc07ff63af623d0ec9909e52e87f345761de97c622397146168c1d43c2f'})",
         'self.assertIsNotNone(ACTUAL_SOURCE_MANIFEST)\n'
         'self.assertEqual(actual["source_manifest"], ACTUAL_SOURCE_MANIFEST)'),
        ('self.assertEqual((actual["native_source_count"], actual["cold_source_count"]), (1924, 1923))',
         'self.assertEqual((actual["native_source_count"], actual["cold_source_count"]), (1934, 1933))'),
        ('self.assertEqual(len(old["source_identity"]["files"]), 1911)',
         'self.assertEqual(len(old["source_identity"]["files"]), 1923)'),
        ('self.assertEqual(len(current["source_identity"]["files"]), 1923)',
         'self.assertEqual(len(current["source_identity"]["files"]), 1933)'),
        ('current = actual["typed_native_package_successor"]',
         'self.assertIs(actual["common_operator_package_successor"]["native_production_pending"], True)\n'
         'self.assertIs(actual["public_typed_native_package_successor"]["native_production_pending"], True)\n'
         'current = actual["public_typed_produced_package_successor"]'),
        ('current["source_identity"]["files"] = old["source_identity"]["files"]\n'
         'self.assertEqual(current, old)',
         'metadata = production.unique(self.physical["docs/HIA_NATIVE_SELFHOST_METADATA.json"])\n'
         'self.assertNotEqual(current, old)\n'
         'current["source_identity"]["files"] = metadata["source_identity"]["files"]\n'
         'self.assertEqual(current, metadata)'),
        ('self.assertIn("tools/derive_hia_typed_current_publication.py", self.record["source_snapshots"])',
         'self.assertIn("tools/derive_hia_public_typed_publication.py", self.record["source_snapshots"])'),
    )
    for before, after in changes:
        _replace_statements(selected, ast.parse(before).body, ast.parse(after).body, 1)
    restored = deepcopy(selected)
    for before, after in reversed(changes):
        _replace_statements(restored, ast.parse(after).body, ast.parse(before).body, 1)
    production.require(ast.dump(restored, include_attributes=False)
                       == ast.dump(initial, include_attributes=False),
                       'complete original native provenance controls inverse differs')
    selected.body[0].name = 'PublicTypedProducedPackageSourceTests'
    for node in selected.body[0].body:
        if isinstance(node, ast.FunctionDef):
            node.name = node.name.replace('_frozen_A_git_object', '_frozen_public_pending_git_object')
            node.name = node.name.replace('_1924_1923_domain_', '_1934_1933_domain_')
    scope = dict(vars(original), ROOT=ROOT, successor=successor, production=production,
                 EXPECTED_RELATION_COUNT=EXPECTED_RELATION_COUNT,
                 EXPECTED_NATIVE_OUTPUT_COUNT=EXPECTED_NATIVE_OUTPUT_COUNT,
                 ACTUAL_CONTRACT=ACTUAL_CONTRACT, ACTUAL_SOURCE_MANIFEST=ACTUAL_SOURCE_MANIFEST,
                 __name__=__name__)
    exec(compile(ast.fix_missing_locations(selected), '<complete-public-typed-provenance-controls>', 'exec'), scope)
    production.require(Path(original.__file__).read_bytes() == raw,
                       'original native provenance controls changed during selection')
    return scope['PublicTypedProducedPackageSourceTests']


PublicTypedProducedPackageSourceTests = controls(Path(original.__file__).read_bytes())


class PublicTypedProductionSelectionTests(unittest.TestCase):
    def test_all_complete_readers_and_controls_refuse_unreviewed_predecessor_bytes(self):
        for selected in (production, successor, author):
            with self.subTest(source=selected.SELF):
                raw = Path(selected.original.__file__).read_bytes()
                selected.selected_program(raw)
                with self.assertRaises(ValueError):
                    selected.selected_program(raw + b'\n')
        raw = Path(original.__file__).read_bytes()
        self.assertEqual(len([n for n in vars(controls(raw)) if n.startswith('test_')]), 10)
        with self.assertRaises(ValueError):
            controls(raw + b'\n')

    def test_common_selection_binds_full_metadata_and_unchanged_receipt(self):
        read = lambda name: (ROOT / name).read_bytes()
        value = successor.decode_production(read(successor.EVIDENCE))
        prep = production.unique(bytes.fromhex(value['raw_files']['observation/preparation/report.json']))
        record = prep[preparation.COMMON_RECORD]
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

    def test_production_freeze_keeps_complete_unbound_selector_inverse(self):
        captured = original.custody.Capture(ROOT)
        selected = successor.profile(captured.read)
        retained = successor.retained_reader(captured.read, selected)
        raw = retained(production.SELF)
        fields = {node.targets[0].id: ast.literal_eval(node.value)
                  for node in ast.parse(raw).body if isinstance(node, ast.Assign)
                  and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                  and node.targets[0].id in ('SOURCE_HEAD', 'SOURCE_TREE', 'NATIVE_OUTPUTS')}
        self.assertEqual(fields, {'SOURCE_HEAD': None, 'SOURCE_TREE': None, 'NATIVE_OUTPUTS': ()})
        self.assertIn(production.SELF, successor.RELATION_PATHS)
        self.assertNotIn(production.SELF, successor.ADDITIONAL_SUPPORT)
        self.assertEqual(selected['source_relations'][production.SELF]['before'], successor.pin(raw))
        production.bound_source()
        captured.verify()


if __name__ == '__main__':
    unittest.main()
