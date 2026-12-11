"""Verification preparation spends the same remaining context interval as search."""
from __future__ import annotations

from unittest.mock import patch
import unittest

from hepta import hia_agent_service as service
from hepta.hia_program import VerifiedProgram, verify_program
from tools.hia_agent_native_qualification import add_program


class VerificationDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.owner = object.__new__(service.HIAAgentService)
        self.now = 1_000_000_000
        timer = patch.object(service.time, 'monotonic_ns', side_effect=lambda: self.now)
        timer.start()
        self.addCleanup(timer.stop)

    def pair(self, typ='u8'):
        return (verify_program(add_program(typ=typ)),
                verify_program(add_program(typ=typ, optimized=True)))

    def test_expired_input_budget_does_not_enter_checker_imports(self):
        original, revised = self.pair()
        import builtins
        real_import = builtins.__import__

        def guarded(name, *args, **kwargs):
            if name == 'hia_optimization':
                raise AssertionError('expired request entered checker initialization')
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, '__import__', guarded):
            result = self.owner._behavior_equivalence(original, revised, 0)
        self.assertEqual(result[0], 'unknown')
        self.assertEqual(result[2]['method'], 'context_budget_exhausted')

    def test_domain_decoding_cannot_renew_the_search_deadline(self):
        original, revised = self.pair()
        decode = VerifiedProgram.as_dict

        def delayed(program):
            result = decode(program)
            self.now += 100_000_000
            return result

        with patch.object(VerifiedProgram, 'as_dict', delayed), \
                patch.object(service, '_vm_observation', side_effect=AssertionError('late VM entry')):
            result = self.owner._behavior_equivalence(original, revised, 100)
        self.assertEqual(result[0], 'unknown')
        self.assertEqual(result[2]['method'], 'context_budget_exhausted')

    def test_one_late_observation_does_not_start_the_other_program(self):
        original, revised = self.pair()

        def observed(*args, **kwargs):
            self.now += 100_000_000
            return {'status': 'returned', 'values': [7], 'ledger': {'resources': {}}}

        with patch.object(service, '_vm_observation', side_effect=observed) as observer:
            result = self.owner._behavior_equivalence(original, revised, 100)
        self.assertEqual(observer.call_count, 1)
        self.assertEqual(result[0], 'unknown')
        self.assertFalse(result[2]['complete'])
        self.assertFalse(result[2]['deadline_met'])

    def test_compositional_verifier_receives_only_unspent_preparation_budget(self):
        original, revised = self.pair('u16')
        decode = VerifiedProgram.as_dict
        first = True

        def delayed(program):
            nonlocal first
            result = decode(program)
            if first:
                self.now += 40_000_000
                first = False
            return result

        with patch.object(VerifiedProgram, 'as_dict', delayed), \
                patch('hepta.hia_optimization.verify_optimization', return_value={'status': 'unknown'}) as checker:
            result = self.owner._behavior_equivalence(original, revised, 100)
        self.assertEqual(result[0], 'unknown')
        self.assertEqual(checker.call_count, 1)
        self.assertGreater(checker.call_args.args[2]['timeout_ms'], 0)
        self.assertLessEqual(checker.call_args.args[2]['timeout_ms'], 60)

    def test_final_finite_evidence_identity_is_charged_before_completion(self):
        original, revised = self.pair()
        identity = VerifiedProgram.sha256.fget

        def delayed(program):
            result = identity(program)
            self.now += 100_000_000
            return result

        observation = {'status': 'returned', 'values': [7], 'ledger': {'resources': {}}}
        with patch.object(VerifiedProgram, 'sha256', property(delayed)), \
                patch.object(service, '_vm_observation', return_value=observation):
            result = self.owner._behavior_equivalence(original, revised, 100)
        self.assertEqual(result[0], 'unknown')
        self.assertEqual(result[2]['checked'], result[2]['required'])
        self.assertFalse(result[2]['complete'])
        self.assertFalse(result[2]['deadline_met'])

    def test_late_compositional_conclusion_is_retained_without_qualification(self):
        original, revised = self.pair('u16')
        report = {'status': 'verified', 'verification_sha256': 'retained-original-report'}

        def delayed(*args):
            self.now += 100_000_000
            return report

        with patch('hepta.hia_optimization.verify_optimization', side_effect=delayed):
            result = self.owner._behavior_equivalence(original, revised, 100)
        self.assertEqual(result[0], 'unknown')
        self.assertEqual(result[2]['method'], 'context_budget_exhausted')
        self.assertIs(result[2]['completed_checker_report'], report)


if __name__ == '__main__':
    unittest.main()
