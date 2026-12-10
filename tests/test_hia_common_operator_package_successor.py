"""Complete C source composition, physical custody and pending-production refusal."""
import ast
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import hia_current_caller_input_profile as custody
from tools import hia_common_operator_package_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class CommonOperatorPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        captured = custody.Capture(ROOT)
        cls.selected = successor.profile(captured.read)
        captured.verify()
        cls.physical = {name: row[0] for name, row in captured.rows.items()}
        cls.before = staticmethod(successor.retained_reader(cls.physical.__getitem__, cls.selected))

    def test_all_complete_relations_recover_frozen_B_git_objects(self):
        self.assertEqual(len(self.selected['source_relations']), 30)
        for name, row in self.selected['source_relations'].items():
            with self.subTest(path=name):
                raw = subprocess.check_output(['git', '--no-replace-objects', 'show',
                    successor.BASE_COMMIT + ':' + name], cwd=ROOT, timeout=30)
                self.assertEqual(self.before(name), raw)
                self.assertEqual(successor.forward(raw, row), self.physical[name])
        self.assertEqual(successor.compose_registration(self.before,
            self.selected['feature_inventory_relation']),
            {name: self.physical[name] for name in successor.REGISTRATION})

    def test_semantic_inventory_change_survives_package_registration(self):
        feature = subprocess.check_output(['git', '--no-replace-objects', 'show',
            successor.FEATURE_COMMIT + ':' + successor.INVENTORY], cwd=ROOT, timeout=30)
        self.assertEqual(successor.forward(self.before(successor.INVENTORY),
            self.selected['feature_inventory_relation']), feature)
        current = ast.parse(self.physical[successor.INVENTORY])
        original = ast.parse(feature)
        for tree in (current, original):
            tree.body = [node for node in tree.body if not (isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                        for target in node.targets))]
        self.assertEqual(ast.dump(current), ast.dump(original))
        self.assertIn(b"'native_static_elf_linker'", feature)

    def test_nine_native_inputs_and_original_receipt_are_separate_from_B_production(self):
        state = self.selected['native_state']
        self.assertEqual(state['reviewed_changed_native_sources'], list(successor.NATIVE_CHANGES))
        self.assertEqual((state['authority_count'], state['cold_count']), (1924, 1923))
        self.assertIsNone(state['production_record'])
        self.assertIs(state['existing_contract_qualifies_current_sources'], False)
        self.assertIs(state['historical_production_reused'], False)
        self.assertEqual(self.physical[successor.CONTRACT], self.before(successor.CONTRACT))
        receipt = successor.current.RECEIPT_PATH
        self.assertEqual(self.physical[receipt], self.before(receipt))
        self.assertEqual(len(self.physical[receipt]), 5404)
        self.assertFalse(set(self.physical).intersection(successor.CHECKOUT_ONLY))
        self.assertFalse(set(successor.ADDITIONAL_SUPPORT).intersection(state['source_pins']))
        self.assertEqual(len(successor.ADDITIONAL_SUPPORT), 12)
        self.assertIn('tools/generate_hia_common_source_phase_plans.py',
                      successor.ADDITIONAL_SUPPORT)

    def test_package_caller_retains_history_and_marks_C_pending(self):
        captured = custody.Capture(ROOT)
        actual = custody.profile(captured, current_package=True)
        captured.verify()
        row = actual['common_operator_package_successor']
        self.assertIs(row['native_production_pending'], True)
        self.assertIs(row['prior_B_production_is_current_authority'], False)
        self.assertIs(row['whole_cold_qualified'], False)
        self.assertIs(row['whole_native_delivery_qualified'], False)
        self.assertIs(actual['typed_native_package_successor']
            ['actual_native_production']['native_contract_provenance_bound'], True)
        self.assertEqual(actual['current_manifest'], successor.pin(self.physical[successor.MANIFEST]))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(actual['additional_sdist_support']))
        self.assertFalse(set(captured.rows).intersection(successor.CHECKOUT_ONLY))

    def test_every_relation_and_support_refuses_byte_substitution(self):
        for target in sorted(set(successor.RELATION_PATHS) | set(successor.ADDITIONAL_SUPPORT)):
            with self.subTest(path=target):
                def altered(name):
                    return self.physical[name] + (b'\n' if name == target else b'')
                with self.assertRaises(ValueError):
                    successor.profile(altered)

    def test_current_producer_claim_is_explicitly_refused(self):
        with self.assertRaisesRegex(ValueError, 'pending its actual same-source native producer'):
            successor.require_current_native_production(self.physical.__getitem__)

    def test_complete_feature_inverse_and_terminal_mutations_are_refused(self):
        calls = {}
        def altered(name):
            calls[name] = calls.get(name, 0) + 1
            return self.physical[name] + (b'\n' if name == successor.SELF and calls[name] > 1 else b'')
        with self.assertRaisesRegex(ValueError, 'terminal readback'):
            successor.profile(altered)
        mutable = dict(self.physical)
        retained = successor.retained_reader(mutable.__getitem__, self.selected)
        mutable[successor.METADATA] += b'\n'
        with self.assertRaisesRegex(ValueError, 'current C package input changed'):
            retained(successor.METADATA)
        with tempfile.TemporaryDirectory(prefix='hia-common-package-custody-') as directory:
            root = Path(directory)
            path = root / 'source'
            path.write_bytes(b'complete physical source\n')
            captured = custody.Capture(root)
            captured.read(path.name)
            other = root / 'replacement'
            other.write_bytes(path.read_bytes())
            other.replace(path)
            with self.assertRaisesRegex(ValueError, 'terminal physical source differs'):
                captured.verify()


if __name__ == '__main__':
    unittest.main()
