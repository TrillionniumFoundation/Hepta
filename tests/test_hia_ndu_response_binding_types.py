"""Current native response-type controls reconstructed after scratch loss.

This is newly written test source, not a claim to recover the former five
methods byte-for-byte. Every check calls the normal installed/source-bound
validate_native_rank_response API, which admits the actual engine, extracts
its r1/r12 bytes and executes them. There is no mocked role, policy fallback,
or skip when the current native product is missing. Authored replies below
are adversarial parser/binding inputs, not claimed evaluator observations.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from hepta.hia_ndu_native_policy import validate_native_rank_response
from hepta.hia_ndu_optimizer import OptimizationRejected, _bytes


UPSTREAM = 'd3c2d760eca5065fc966820379c35c6e8d56e855'
IDENTITY = {'upstream_commit': UPSTREAM}
BINDING_ERROR = 'E_HIA_NDU: native evaluator response does not bind the exact request'
DIGEST_ERROR = 'E_HIA_NDU: native evaluator returned a malformed digest'
CHOICE_ERROR = 'E_HIA_NDU: native evaluator recommended an unavailable or unproved candidate'


def request(generation=1):
    return {
        'schema': 'hepta.hia.ndu-request.v1',
        'objective_sha256': '1' * 64,
        'generation': generation,
        'resource_cap_q32': 1000,
        'candidates': [
            {'id': 'abstain', 'cost_q32': 400, 'uncertainty_q32': 10,
             'resource_q32': 0, 'hard_violation': False, 'support_sha256': '2' * 64},
            {'id': 'A', 'cost_q32': 200, 'uncertainty_q32': 20,
             'resource_q32': 10, 'hard_violation': False, 'support_sha256': '3' * 64},
            {'id': 'B', 'cost_q32': 100, 'uncertainty_q32': 0,
             'resource_q32': 20, 'hard_violation': True, 'support_sha256': '4' * 64},
        ],
    }


def response(value):
    return {
        'schema': 'hepta.hia.ndu-native-response.v1',
        'upstream_commit': UPSTREAM,
        'entry_point': 'hepta.hia.ndu_evaluator.v1',
        'reference_entry_point': 'codex_hepta_ndu::evaluate_candidates_with_policy',
        'authority': 'ADVISORY_ONLY',
        'objective_sha256': value['objective_sha256'],
        'generation': value['generation'],
        'request_sha256': sha256(_bytes(value)).hexdigest(),
        'proves_program_safety': False,
        'global_optimality_established': False,
        'evaluation_digest_v2': '5' * 64,
        'evaluation_policy_digest': '6' * 64,
        'utility_profile_digest': '7' * 64,
        'advisory_recommendation': 'A',
    }


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def with_number_token(value, field, token):
    changed = deepcopy(value)
    changed[field] = '__EXACT_JSON_NUMBER_TOKEN__'
    raw = encoded(changed)
    marker = b'"__EXACT_JSON_NUMBER_TOKEN__"'
    if raw.count(marker) != 1:
        raise AssertionError('numeric control marker must occur exactly once')
    return raw.replace(marker, token)


class NativeResponseExactTypeTests(unittest.TestCase):
    def invoke(self, value, answer=None, *, raw=None):
        if (answer is None) == (raw is None):
            raise AssertionError('exactly one response representation required')
        wire = encoded(answer) if raw is None else raw
        before = deepcopy(value)
        data = _bytes(value)
        try:
            return validate_native_rank_response(value, data, wire, dict(IDENTITY))
        finally:
            self.assertEqual(value, before, 'native binding changed its request object')
            self.assertEqual(_bytes(value), data)

    def accept(self, value, answer):
        observed = self.invoke(value, answer)
        self.assertEqual(observed, answer)
        self.assertIs(type(observed['generation']), int)
        self.assertIs(observed['proves_program_safety'], False)
        self.assertIs(observed['global_optimality_established'], False)
        return observed

    def refuse(self, value, answer=None, *, raw=None, message=BINDING_ERROR):
        with self.assertRaises(OptimizationRejected) as failure:
            self.invoke(value, answer, raw=raw)
        self.assertEqual(str(failure.exception), message)

    def test_generation_uses_exact_u64_json_integer_not_numeric_equality(self):
        # Matching floats and booleans must not inherit Python's numeric
        # equality, including binary64's adjacent-integer precision boundary.
        for generation in (1, (1 << 32) - 1, 1 << 32, (1 << 53) - 1,
                           1 << 53, (1 << 53) + 1, (1 << 63) - 1, (1 << 64) - 1):
            value = request(generation)
            answer = response(value)
            with self.subTest(generation=generation, exact=True):
                self.accept(value, answer)
            for different in (float(generation), True, False):
                with self.subTest(generation=generation, type=type(different).__name__):
                    self.refuse(value, {**answer, 'generation': different})
        value = request()
        answer = response(value)
        for different in (0, -1, 2, 1 << 64, (1 << 128) - 1, None, '1', [], {}):
            with self.subTest(invalid_generation=repr(different)):
                self.refuse(value, {**answer, 'generation': different})
        for token in (b'1.0', b'1e0', b'1E+0', b'1e309', b'-1e309'):
            with self.subTest(json_generation=token):
                self.refuse(value, raw=with_number_token(answer, 'generation', token))
        missing = deepcopy(answer)
        del missing['generation']
        self.refuse(value, missing)

    def test_safety_declarations_require_present_exact_false_tags(self):
        value = request()
        answer = response(value)
        self.accept(value, answer)
        for field in ('proves_program_safety', 'global_optimality_established'):
            missing = deepcopy(answer)
            del missing[field]
            with self.subTest(field=field, missing=True):
                self.refuse(value, missing)
            for different in (None, True, 0, 1, 0.0, -0.0, 'false', [], {}):
                with self.subTest(field=field, value=repr(different)):
                    self.refuse(value, {**answer, field: different})
            for token in (b'-0', b'0.0', b'-0.0', b'0e0', b'1e-9999', b'1e309'):
                with self.subTest(field=field, json_number=token):
                    self.refuse(value, raw=with_number_token(answer, field, token))

    def test_recommendation_missing_null_and_non_string_domains(self):
        value = request()
        answer = response(value)
        self.accept(value, {**answer, 'advisory_recommendation': None})
        missing = deepcopy(answer)
        del missing['advisory_recommendation']
        self.refuse(value, missing)
        for different in (False, True, 0, 1, 0.0, [], ['A'], {}, {'id': 'A'}):
            with self.subTest(recommendation=repr(different)):
                # Lists/dicts used to expose Python's dict-key TypeError.
                # Current native policy has the same closed rejection domain
                # for every non-string, non-null recommendation.
                self.refuse(value, {**answer, 'advisory_recommendation': different}, message=CHOICE_ERROR)

    def test_recommendation_requires_available_exact_false_candidate(self):
        value = request()
        answer = response(value)
        for choice in ('A', 'abstain'):
            with self.subTest(available_choice=choice):
                self.accept(value, {**answer, 'advisory_recommendation': choice})
        for choice in ('B', 'missing', ''):
            with self.subTest(refused_choice=choice):
                self.refuse(value, {**answer, 'advisory_recommendation': choice}, message=CHOICE_ERROR)
        for violation in (True, None, 0, 1, 0.0, 'false', [], {}):
            altered = request()
            altered['candidates'][1]['hard_violation'] = violation
            with self.subTest(hard_violation=repr(violation)):
                self.refuse(altered, response(altered), message=CHOICE_ERROR)
        missing = request()
        del missing['candidates'][1]['hard_violation']
        self.refuse(missing, response(missing), message=CHOICE_ERROR)

    def test_binding_digest_and_recommendation_error_order_remains_fixed(self):
        value = request()
        answer = response(value)
        for field in ('schema', 'upstream_commit', 'entry_point', 'reference_entry_point',
                      'authority', 'objective_sha256', 'request_sha256'):
            changed = {**answer, field: 'wrong', 'evaluation_digest_v2': 'bad',
                       'advisory_recommendation': []}
            with self.subTest(binding_first=field):
                self.refuse(value, changed, message=BINDING_ERROR)
        self.refuse(value, {**answer, 'generation': 1.0, 'evaluation_digest_v2': 'bad',
                            'advisory_recommendation': {}}, message=BINDING_ERROR)
        for field in ('evaluation_digest_v2', 'evaluation_policy_digest', 'utility_profile_digest'):
            for recommendation in ([], {}, 'B'):
                with self.subTest(digest_first=field, recommendation=repr(recommendation)):
                    self.refuse(value, {**answer, field: 'bad', 'advisory_recommendation': recommendation},
                                message=DIGEST_ERROR)
        missing = {**answer, 'evaluation_digest_v2': 'bad'}
        del missing['advisory_recommendation']
        self.refuse(value, missing, message=DIGEST_ERROR)


if __name__ == '__main__':
    unittest.main(verbosity=2)
