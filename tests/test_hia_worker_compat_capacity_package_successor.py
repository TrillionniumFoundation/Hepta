"""Complete C inverses, exact capacity-author edits and physical source custody."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import hia_current_caller_input_profile as custody
from tools import hia_worker_compat_capacity_package_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class WorkerCompatCapacityPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        captured = custody.Capture(ROOT)
        cls.selected = successor.profile(captured.read)
        captured.verify()
        cls.physical = {name: row[0] for name, row in captured.rows.items()}
        cls.before = staticmethod(successor.retained_reader(cls.physical.__getitem__, cls.selected))

    def test_every_complete_relation_recovers_exact_C_git_bytes(self):
        self.assertEqual(len(self.selected['source_relations']), 11)
        for name, row in self.selected['source_relations'].items():
            with self.subTest(path=name):
                original = subprocess.check_output(['git', '--no-replace-objects', 'show',
                    successor.BASE_COMMIT + ':' + name], cwd=ROOT, timeout=30)
                self.assertEqual(self.before(name), original)
                self.assertEqual(successor.forward(original, row), self.physical[name])
        self.assertEqual(successor.compose_registration(self.before),
                         {name: self.physical[name] for name in successor.REGISTRATION})
        historical = successor.previous.profile(self.before)
        self.assertEqual(historical['native_production']['changed_sources'],
                         list(successor.previous.NATIVE_OUTPUTS))
        self.assertIs(historical['native_production']['native_contract_provenance_bound'], True)

    def test_complete_author_has_only_its_two_exact_edits(self):
        actual = successor.author_relation(self.physical.__getitem__, self.before)
        self.assertEqual(actual, self.selected['author_relation'])
        self.assertEqual(actual['statement_edits'], 2)
        self.assertIs(actual['compiler_limits_changed'], False)
        self.assertIs(actual['uncompacted_equivalence_control_retained'], True)
        for suffix in (b'\n', b'# altered author\n'):
            def changed(name):
                return self.physical[name] + (suffix if name == successor.OWNER_AUTHOR else b'')
            with self.assertRaisesRegex(ValueError, 'another complete source byte'):
                successor.author_relation(changed, self.before)

    def test_complete_gate_alias_matches_verified_C_product_outside_native_authority(self):
        relation = successor.alias_relation(self.physical.__getitem__, self.before)
        self.assertEqual(relation, self.selected['alias_relation'])
        self.assertEqual(self.physical[successor.GATE_ALIAS], self.physical[successor.GATE_PRODUCT])
        self.assertIs(relation['alias_is_native_authority_member'], False)
        self.assertIs(relation['native_execution_claimed'], False)
        self.assertNotIn(successor.GATE_ALIAS, self.selected['native_state']['source_pins'])
        self.assertEqual(self.selected['native_state']['reviewed_changed_nonnative_aliases'],
                         [successor.GATE_ALIAS])
        self.assertNotEqual(relation['before'], relation['after'])
        for target in (successor.GATE_ALIAS, successor.GATE_PRODUCT):
            def altered(name):
                return self.physical[name] + (b'\n' if name == target else b'')
            with self.subTest(path=target), self.assertRaisesRegex(ValueError, 'complete non-authority gate alias'):
                successor.alias_relation(altered, self.before)

    def test_two_repaired_inputs_and_component_evidence_do_not_admit_B_or_C_contract(self):
        state = self.selected['native_state']
        self.assertEqual(state['reviewed_changed_native_sources'], list(successor.NATIVE_CHANGES))
        self.assertEqual(len(state['retained_C_native_outputs']), 2)
        self.assertEqual(len(state['retained_C_support']), 6)
        self.assertIs(state['retained_C_production']['native_contract_provenance_bound'], True)
        self.assertEqual(state['retained_C_production']['native_contract'],
                         successor.pin(self.physical[successor.CONTRACT]))
        self.assertEqual(state['retained_C_production_evidence'],
                         {'path': successor.previous.EVIDENCE,
                          **successor.pin(self.physical[successor.previous.EVIDENCE])})
        for name, expected in {**state['retained_C_native_outputs'], **state['retained_C_support']}.items():
            self.assertEqual(self.physical[name], self.before(name))
            self.assertEqual(successor.pin(self.physical[name]), expected)
        self.assertEqual((state['authority_count'], state['cold_count']), (1924, 1923))
        self.assertEqual(len(state['source_pins']), 1923)
        self.assertIsNone(state['production_record'])
        self.assertIs(state['existing_contract_qualifies_current_sources'], False)
        self.assertIs(state['historical_production_reused'], False)
        self.assertEqual(self.physical[successor.CONTRACT], self.before(successor.CONTRACT))
        self.assertEqual(successor.component_evidence(self.physical.__getitem__, self.before),
                         self.selected['component_evidence'])
        self.assertIs(self.selected['component_evidence']['native_producer_for_current_package'], False)
        self.assertFalse(set(self.physical).intersection(successor.CHECKOUT_ONLY))
        self.assertFalse(set(successor.ADDITIONAL_SUPPORT).intersection(state['source_pins']))
        self.assertEqual(len(successor.ADDITIONAL_SUPPORT), 7)

    def test_complete_caller_retains_previous_profiles_and_marks_the_repair_pending(self):
        captured = custody.Capture(ROOT)
        actual = custody.profile(captured, current_package=True)
        captured.verify()
        row = actual['worker_compat_capacity_package_successor']
        self.assertIs(row['native_production_pending'], True)
        self.assertIs(row['prior_B_or_C_production_is_current_authority'], False)
        self.assertIs(row['whole_cold_qualified'], False)
        self.assertIs(row['whole_native_delivery_qualified'], False)
        self.assertIs(actual['common_operator_package_successor']['native_production_pending'], True)
        self.assertIs(actual['typed_native_package_successor']
                      ['actual_native_production']['native_contract_provenance_bound'], True)
        self.assertIs(actual['common_native_package_successor']
                      ['actual_native_production']['native_contract_provenance_bound'], True)
        self.assertEqual(actual['current_manifest'], successor.pin(self.physical[successor.MANIFEST]))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(actual['additional_sdist_support']))
        self.assertFalse(set(captured.rows).intersection(successor.CHECKOUT_ONLY))

    def test_every_relation_and_support_refuses_a_byte_substitution(self):
        targets = (set(successor.RELATION_PATHS) | set(successor.ADDITIONAL_SUPPORT)
                   | set(successor.previous.NATIVE_OUTPUTS) | set(successor.previous.ADDITIONAL_SUPPORT))
        for target in sorted(targets):
            with self.subTest(path=target):
                def altered(name):
                    return self.physical[name] + (b'\n' if name == target else b'')
                with self.assertRaises(ValueError):
                    successor.profile(altered)

    def test_actual_native_production_claim_and_late_source_substitution_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'pending its actual same-source native producer'):
            successor.require_current_native_production(self.physical.__getitem__)
        calls = {}
        def changed(name):
            calls[name] = calls.get(name, 0) + 1
            return self.physical[name] + (b'\n' if name == successor.SELF and calls[name] > 1 else b'')
        with self.assertRaisesRegex(ValueError, 'terminal readback'):
            successor.profile(changed)
        mutable = dict(self.physical)
        retained = successor.retained_reader(mutable.__getitem__, self.selected)
        mutable[successor.NATIVE_CHANGES[0]] += b'\n'
        with self.assertRaisesRegex(ValueError, 'current capacity package input changed'):
            retained(successor.NATIVE_CHANGES[0])

    def test_same_byte_inode_replacement_and_redirected_physical_source_are_refused(self):
        with tempfile.TemporaryDirectory(prefix='hia-capacity-package-custody-') as directory:
            root = Path(directory)
            source = root / 'source'
            source.write_bytes(b'complete current source\n')
            captured = custody.Capture(root)
            captured.read('source')
            replacement = root / 'replacement'
            replacement.write_bytes(source.read_bytes())
            replacement.replace(source)
            with self.assertRaisesRegex(ValueError, 'terminal physical source differs'):
                captured.verify()
            retained = root / 'retained'
            source.rename(retained)
            source.symlink_to(retained.name)
            with self.assertRaisesRegex(ValueError, 'redirected'):
                custody.Capture(root).read('source')
            source.unlink()
            source.hardlink_to(retained)
            with self.assertRaisesRegex(ValueError, 'single-link'):
                custody.Capture(root).read('source')


if __name__ == '__main__':
    unittest.main()
