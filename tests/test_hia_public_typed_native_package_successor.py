"""Reject source substitutions and false qualification across the complete CP inverse."""
from pathlib import Path
import subprocess
import unittest

from tests import hia_current_caller_input_profile as custody
from tools import hia_public_typed_native_package_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class PublicTypedNativePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        captured = custody.Capture(ROOT)
        cls.selected = successor.profile(captured.read)
        captured.verify()
        cls.physical = {name: row[0] for name, row in captured.rows.items()}
        cls.before = staticmethod(successor.retained_reader(cls.physical.__getitem__, cls.selected))

    def test_every_relation_recovers_the_complete_original_git_source(self):
        self.assertEqual(set(self.selected['source_relations']), set(successor.RELATION_PATHS))
        for name, row in self.selected['source_relations'].items():
            with self.subTest(path=name):
                original = subprocess.check_output(
                    ['git', '--no-replace-objects', 'show', successor.BASE_COMMIT + ':' + name],
                    cwd=ROOT, timeout=30)
                self.assertEqual(self.before(name), original)
                self.assertEqual(successor.previous.previous.forward(original, row), self.physical[name])
        self.assertEqual(successor.compose_registration(self.before),
                         {n: self.physical[n] for n in successor.REGISTRATION})

    def test_complete_domain_is_explicit_and_recovers_both_original_catalogs(self):
        state = self.selected['native_state']
        self.assertEqual(successor.domain.inverse_authority(self.physical[successor.AUTHORITY]),
                         self.before(successor.AUTHORITY))
        self.assertEqual(successor.domain.inverse_cold(self.physical[successor.COLD_FILES]),
                         self.before(successor.COLD_FILES))
        self.assertEqual(state['authority_count'], successor.domain.SOURCE_COUNT)
        self.assertEqual(state['cold_count'], successor.domain.SOURCE_COUNT - 1)
        self.assertEqual(set(state['added_native_sources']), set(successor.domain.ADDITIONS))
        self.assertEqual(state['reviewed_changed_native_sources'], list(successor.NATIVE_CHANGES))
        self.assertEqual(len(state['source_pins']), successor.domain.SOURCE_COUNT - 1)
        self.assertNotIn(successor.CONTRACT, state['source_pins'])
        for name in successor.domain.ADDITIONS:
            self.assertEqual(state['added_native_sources'][name], successor.pin(self.physical[name]))
            self.assertIn(name, successor.ADDITIONAL_SUPPORT)
        for name, inverse in ((successor.AUTHORITY, successor.domain.inverse_authority),
                              (successor.COLD_FILES, successor.domain.inverse_cold)):
            with self.subTest(path=name), self.assertRaises(ValueError):
                inverse(self.physical[name] + b'\n')

    def test_historical_CP_production_cannot_qualify_the_new_native_domain(self):
        state = self.selected['native_state']
        old = successor.previous.profile(self.before)
        self.assertEqual(old['native_production'], state['retained_CP_production'])
        self.assertIs(state['retained_CP_production']['native_contract_provenance_bound'], True)
        self.assertEqual(self.physical[successor.CONTRACT], self.before(successor.CONTRACT))
        self.assertIsNone(state['production_record'])
        self.assertIs(state['existing_contract_qualifies_current_sources'], False)
        self.assertIs(state['historical_production_reused'], False)
        for name in (*successor.previous.NATIVE_OUTPUTS, *successor.previous.ADDITIONAL_SUPPORT):
            self.assertEqual(self.physical[name], self.before(name))
        with self.assertRaisesRegex(ValueError, 'pending its actual same-source native producer'):
            successor.require_current_native_production(self.physical.__getitem__)

    def test_complete_caller_keeps_old_history_and_requires_the_new_producer(self):
        captured = custody.Capture(ROOT)
        value = custody.profile(captured, current_package=True)
        captured.verify()
        selected = value['public_typed_native_package_successor']
        self.assertIs(selected['native_production_pending'], True)
        self.assertIs(selected['prior_CP_production_is_current_authority'], False)
        self.assertIs(selected['whole_cold_qualified'], False)
        self.assertIs(selected['whole_native_delivery_qualified'], False)
        self.assertEqual(selected['native_authority_count'], successor.domain.SOURCE_COUNT)
        self.assertEqual(value['current_manifest'], successor.pin(self.physical[successor.MANIFEST]))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(value['additional_sdist_support']))
        self.assertFalse(set(captured.rows).intersection(successor.CHECKOUT_ONLY))

    def test_relation_substitution_and_late_retained_read_are_rejected(self):
        for target in successor.RELATION_PATHS:
            with self.subTest(path=target):
                row = self.selected['source_relations'][target]
                with self.assertRaises(ValueError):
                    successor.roundtrip(self.physical[target] + b'\n', row)
        mutable = dict(self.physical)
        retained = successor.retained_reader(mutable.__getitem__, self.selected)
        target = successor.NATIVE_CHANGES[0]
        mutable[target] += b'\n'
        with self.assertRaisesRegex(ValueError, 'current public/typed source changed'):
            retained(target)

    def test_source_contract_new_support_and_registration_substitutions_are_rejected(self):
        targets = (successor.CONTRACT, successor.domain.ADDITIONS[0], successor.CALLER,
                   'hepta/hia_public_selfhost_native.py', successor.SELF)
        for target in targets:
            with self.subTest(path=target):
                def altered(name):
                    return self.physical[name] + (b'\n' if name == target else b'')
                with self.assertRaises(ValueError):
                    successor.profile(altered)

    def test_terminal_readback_rejects_a_late_change(self):
        calls = {}
        def altered(name):
            calls[name] = calls.get(name, 0) + 1
            return self.physical[name] + (
                b'\n' if name == successor.SELF and calls[name] > 1 else b'')
        with self.assertRaisesRegex(ValueError, 'terminal readback'):
            successor.profile(altered)


if __name__ == '__main__':
    unittest.main()

