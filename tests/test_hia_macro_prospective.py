"""Functional controls only. Authored providers/native fakes are not AI evidence."""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_macro_policy import digest, ledger_totals
from tests.hia_ndu_scalar_fixture import fixture_rank
from tools import hia_macro_prospective_policy as policy
from tools import qualify_hia_macro_prospective as campaign
from tools.qualify_hia_macro_campaign import CapturingSession, Evidence


def observation(action=policy.TRANSFORMS[0], *, wall=25_000_000_000, tokens=1000,
                quality=False, settled=True, marker='attempt'):
    return {'action': action, 'wall_ns': wall, 'model_tokens': tokens,
        'quality_complete': quality, 'settled': settled, 'receipt_sha256': digest(marker)}


def state(*, attempts=None, qualified=False, ledger=None, remaining=180_000_000_000, calibration=None):
    return policy.make_state(budget={'wall_ns': 180_000_000_000, 'model_tokens': 32768},
        ledger=ledger or [], remaining_wall_ns=remaining, calibration=calibration or [],
        attempts=attempts or [], qualified_candidate=qualified, use_wall_ns=1_000_000,
        objective_sha256='a'*64)


class ProspectivePolicyTests(unittest.TestCase):
    def test_native_observer_decimal_clock_is_normalized_exactly(self):
        self.assertEqual(campaign.native_wall_ns({'wall_ns': '123456789'}), 123456789)
        self.assertEqual(campaign.native_wall_ns({'wall_ns': 0}), 0)
        for value in ('01', '-1', '1.0', True, None, '9'*17):
            with self.subTest(value=value), self.assertRaises(ValueError):
                campaign.native_wall_ns({'wall_ns': value})

    def test_every_future_plan_is_available_before_any_search(self):
        rows = policy.plan_table(state())
        self.assertEqual(len(rows), 15)
        self.assertEqual([sum(len(r['actions']) == n for r in rows) for n in range(4)], [1, 2, 4, 8])
        self.assertTrue(all(r['forecast_is_observed_cost'] is False for r in rows))

    def test_failed_calibration_changes_next_class_without_future_inputs(self):
        failed = observation(wall=110_000_000_000)
        decision = policy.select(state(attempts=[failed]), 'ordinary')
        self.assertEqual(decision['first_action'], policy.TRANSFORMS[1])
        self.assertTrue(decision['selected_id'].startswith('plan.s'))
        model = policy.fit_forecast([], [failed])['actions'][policy.TRANSFORMS[0]]
        self.assertEqual(model['wall_ns'], failed['wall_ns'])
        self.assertEqual((model['success_numerator'], model['success_denominator']), (1, 3))

    def test_checked_completion_stops_but_fixed_retains_registered_schedule(self):
        value = state(attempts=[observation(quality=True)], qualified=True)
        self.assertEqual(policy.select(value, 'ordinary')['first_action'], 'stop')
        self.assertEqual(policy.select(value, 'greedy')['first_action'], 'stop')
        self.assertEqual(policy.select(value, 'fixed')['first_action'], policy.TRANSFORMS[1])

    def test_native_receives_all_same_future_costs_not_completed_candidates(self):
        value = state()
        with patch.object(policy, '_native_rank', side_effect=fixture_rank) as native:
            decision = policy.select(value, 'ndu', bridge={'test_only': True})
        request = native.call_args.args[1]
        self.assertEqual(len(request['candidates']), 15)
        self.assertEqual(decision['selected_id'], policy.select(value, 'ordinary')['selected_id'])
        self.assertTrue(decision['native_ndu_evaluated'])
        self.assertFalse(decision['economic_benefit_established'])
        self.assertFalse(decision['counterfactual_is_a_measured_ordinary_arm'])
        # The penalty is decision value, not a resource debit or elapsed bill.
        stop = request['candidates'][0]
        self.assertGreater(stop['cost_q32'], 0)
        self.assertEqual(stop['resource_q32'], 0)

    def test_unknown_cost_freezes_without_invoking_native(self):
        for attempt in (observation(tokens=None), observation(settled=False)):
            with self.subTest(attempt=attempt), patch.object(policy, '_native_rank') as native:
                result = policy.select(state(attempts=[attempt]), 'ndu', bridge={})
                self.assertEqual(result['status'], 'BLOCKED')
                native.assert_not_called()

    def test_full_plan_not_just_first_step_must_fit(self):
        value = state(remaining=30_000_000_000)
        result = policy.select(value, 'ordinary')
        selected = next(r for r in result['plan_table'] if r['id'] == result['selected_id'])
        self.assertEqual(len(selected['actions']), 1)
        self.assertTrue(all(not r['feasible'] for r in result['plan_table'] if len(r['actions']) > 1))

    def test_final_dispatch_counts_controller_cost_and_keeps_exact_boundary(self):
        value = state()
        advice = policy.select(value, 'ordinary')
        chosen = next(r for r in advice['plan_table'] if r['id'] == advice['selected_id'])
        for delta, allowed in ((0, True), (-1, False)):
            remaining = chosen['wall_reservation_ns']+delta
            observed = ledger_totals([{'id': 'controller', 'phase': 'controller', 'status': 'completed',
                'wall_ns': value['budget']['wall_ns']-remaining, 'model_tokens': 0, 'receipt_sha256': 'b'*64}])
            admitted = policy.dispatch_admission(value, advice, remaining_wall_ns=remaining, observed_costs=observed)
            self.assertEqual(admitted['allowed'], allowed)
            self.assertFalse(admitted['budget_increased'])

    def test_no_native_fake_incumbent_when_finishing_no_longer_fits(self):
        with patch.object(policy, '_native_rank') as native:
            result = policy.select(state(qualified=True, remaining=1), 'ndu', bridge={})
            self.assertEqual(result['status'], 'BLOCKED')
            native.assert_not_called()

    def test_duplicate_history_and_derived_forecast_tamper_refuse(self):
        row = observation()
        with self.assertRaises(ValueError):
            policy.fit_forecast([], [row, row])
        altered = state()
        altered['forecast']['actions'][policy.TRANSFORMS[0]]['wall_ns'] = 0
        with self.assertRaises(ValueError):
            policy.plan_table(altered)

    def test_past_costs_cannot_be_refunded_and_no_fourth_search_plan_exists(self):
        ledger = [{'id': 'failed', 'phase': 'model', 'status': 'failed', 'wall_ns': 100,
            'model_tokens': 100, 'receipt_sha256': 'c'*64}]
        with self.assertRaises(ValueError):
            state(ledger=ledger)
        value = state(attempts=[observation(marker=str(i)) for i in range(3)])
        self.assertEqual(len(policy.plan_table(value)), 1)
        self.assertEqual(policy.select(value, 'ordinary')['first_action'], 'stop')


class OriginalReceiptCollectorTests(unittest.TestCase):
    def test_actual_public_catalog_schemas_are_not_artifact_references(self):
        collector = CapturingSession.__new__(CapturingSession)
        collector.captured = set()
        catalog = json.loads((Path(__file__).resolve().parents[1]/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        with patch.object(collector, 'read', side_effect=AssertionError('schema became an artifact read')) as read:
            collector.harvest(catalog)
            read.assert_not_called()

    def test_typed_issued_reference_still_uses_original_reader_once(self):
        collector = CapturingSession.__new__(CapturingSession)
        collector.captured = set()
        artifact = {'id': 'issued-reference', 'sha256': 'a'*64, 'uri': 'hia://artifacts/issued-reference'}
        schema = {'id': {'type': 'string'}, 'sha256': {'type': 'string'}, 'uri': {'type': 'string'}}
        def read(value):
            self.assertEqual(value, artifact)
            collector.captured.add(value['sha256'])
            return b'original binary bytes, not JSON'
        with patch.object(collector, 'read', side_effect=read) as observed:
            collector.harvest({'properties': schema, 'original': artifact, 'duplicate': artifact})
            self.assertEqual(observed.call_count, 1)


class ProspectiveFlowTests(unittest.TestCase):
    def fixture_cell(self, output, arm, provider, *, invalid_first=False, unsettled_native_at=None):
        """Authored controller-flow fixture; no actual provider or native execution."""
        evidence = Evidence(output)
        trace = []
        images = {'baseline': b'BASELINE', 'candidate': b'NEW'}

        def ref(name):
            return {'id': name, 'sha256': sha256(images.get(name, name.encode())).hexdigest(), 'uri': 'hia://artifacts/'+name}

        class Client:
            def __init__(self): self.records = []
            def result(self, tool, arguments):
                trace.append(tool)
                if tool == 'hia_adopt':
                    return {'current': {'generation': '1', 'epoch': '1'}, 'previous': {'generation': '0', 'epoch': '0'}}
                return {'current': {'generation': '0', 'epoch': '2'}}
        client = Client()

        class Session:
            def __init__(self, *args, **kwargs):
                self.client, self.discovery, self.imported = client, {'authored_fixture': True}, 0
            def freeze(self, *args, **kwargs): return {'authored_fixture': True}
            def import_program(self, *args):
                self.imported += 1
                return ref('baseline' if self.imported == 1 else 'candidate')
            def verify(self, *args, **kwargs): return {'checks': [{'status': 'proved'}], 'verification_receipt': ref('proof')}
            def emit(self, program, **kwargs): return {'native_artifact': program, 'build_receipt': ref('build')}
            def encoding(self, *args): return {'checks': [{'status': 'proved'}], 'verification_receipt': ref('encoding')}
            def evaluate(self, *args, **kwargs):
                return {'planned_workload_complete': True, 'outcome': 'improved', 'evaluation_receipt': ref('evaluation')}
            def read(self, artifact): return images[artifact['id']]
            def harvest(self, *args): pass
            def arguments(self, **kwargs): return kwargs

        public = {'id': 'authored-control', 'instruction': 'fixture', 'specification': {}, 'baseline': {},
            'baseline_assembly': 'fixture', 'objective': {}, 'provenance': {'authored_test_only': True}}
        hidden = {'cases': [{'function': 'transform', 'arguments': [x]} for x in range(256)]}
        registration = {'budget': {'wall_ns': 180_000_000_000, 'model_tokens': 32768},
            'installation': {'authored_fixture': True}, 'tool_objective': {}, 'objective_sha256': 'a'*64}
        original = policy.select

        def decision(value, kind, **kwargs):
            trace.append(('decision', len(value['attempts']), provider.calls))
            return original(value, kind, **kwargs)

        def assemble(text):
            if invalid_first and text == 'INVALID':
                raise ValueError('authored parser refusal')
            return SimpleNamespace(as_dict=lambda: {'authored_fixture': True})

        native_calls = 0
        def native_observation(*args, **kwargs):
            nonlocal native_calls
            native_calls += 1
            return {'termination_confirmed': native_calls != unsettled_native_at,
                'wall_ns': '1', 'report': {'total_native_ns': '1'}}

        with ExitStack() as stack:
            stack.enter_context(patch.object(campaign, 'HIAAgentService', return_value=SimpleNamespace(
                identities={'authored_fixture': True}, call=None, close=lambda: None)))
            stack.enter_context(patch.object(campaign, 'ToolClient', return_value=client))
            stack.enter_context(patch.object(campaign, 'CapturingSession', Session))
            stack.enter_context(patch.object(campaign, 'assemble_program', side_effect=assemble))
            stack.enter_context(patch.object(campaign, '_native_result_correct', return_value=True))
            stack.enter_context(patch.object(campaign, 'run_native_batch', side_effect=native_observation))
            stack.enter_context(patch.object(policy, '_native_rank', side_effect=fixture_rank))
            stack.enter_context(patch.object(campaign, 'select', side_effect=decision))
            row, summary = campaign.run_cell(evidence, public, hidden,
                {'public_sha256': 'b'*64, 'hidden_sha256': 'c'*64}, arm, registration,
                provider=provider, bridge={'authored_fixture': True}, state_parent=Path(output)/'unused', calibration=[])
        result = json.loads((evidence.root/'objects'/row['result_receipt_sha256']).read_bytes())
        return row, result, trace

    @staticmethod
    def provider(*, invalid_first=False, unknown=False):
        class Provider:
            blocked_reason = None
            calls = 0
            def invoke(self, request, *args, **kwargs):
                self.calls += 1
                if unknown:
                    return {'status': 'failed', 'charged_model_tokens': None, 'answer': None}
                return {'status': 'completed', 'charged_model_tokens': 1000,
                    'answer': {'assembly': 'INVALID' if invalid_first and self.calls == 1 else 'fixture'}}
        return Provider()

    def test_native_and_ordinary_decide_before_model_and_stop_after_success(self):
        for arm in ('ordinary', 'ndu'):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as directory:
                provider = self.provider()
                row, result, trace = self.fixture_cell(Path(directory)/'evidence', arm, provider)
                self.assertTrue(row['correct'], result['failure'])
                self.assertEqual(provider.calls, 1)
                self.assertEqual([x for x in trace if isinstance(x, tuple)], [('decision', 0, 0), ('decision', 1, 1)])
                self.assertEqual(result['rounds'][0]['action'], policy.TRANSFORMS[0])
                self.assertIn('hia_adopt', trace)
                self.assertIn('hia_rollback', trace)
                self.assertEqual(result['p2_acceptance'], 'HOLD')

    def test_parser_failure_consumes_search_and_budget_before_next_decision(self):
        with tempfile.TemporaryDirectory() as directory:
            provider = self.provider(invalid_first=True)
            row, result, trace = self.fixture_cell(Path(directory)/'evidence', 'ordinary', provider, invalid_first=True)
            self.assertTrue(row['correct'], result['failure'])
            self.assertEqual(provider.calls, 2)
            self.assertFalse(result['attempts'][0]['quality_complete'])
            self.assertGreater(result['attempts'][0]['wall_ns'], 0)
            self.assertEqual(result['attempts'][0]['model_tokens'], 1000)
            self.assertEqual(ledger_totals(row['ledger'])['observed_model_tokens'], 2000)
            self.assertEqual([x for x in trace if isinstance(x, tuple)], [('decision', 0, 0), ('decision', 1, 1), ('decision', 2, 2)])

    def test_unsettled_baseline_and_final_use_freeze_later_cells(self):
        for stage in (1, 3):
            with self.subTest(native_stage=stage), tempfile.TemporaryDirectory() as directory:
                provider = self.provider()
                first, result, trace = self.fixture_cell(Path(directory)/'first', 'ordinary', provider,
                    unsettled_native_at=stage)
                self.assertFalse(first['correct'])
                self.assertIsNotNone(result['failure'])
                self.assertEqual(provider.blocked_reason, 'original_native_execution_settlement_unknown')
                calls = provider.calls
                second, second_result, later = self.fixture_cell(Path(directory)/'second', 'ordinary', provider)
                self.assertFalse(second['correct'])
                self.assertEqual(provider.calls, calls)
                self.assertEqual(later, [])
                self.assertEqual(len(second['ledger']), 1)
                if stage == 3:
                    self.assertIn('hia_rollback', trace)

    def test_unknown_provider_cost_freezes_later_cells_not_free_work(self):
        with tempfile.TemporaryDirectory() as directory:
            provider = self.provider(unknown=True)
            first, result, _ = self.fixture_cell(Path(directory)/'first', 'ordinary', provider)
            self.assertFalse(first['correct'])
            self.assertIsNone(result['attempts'][0]['model_tokens'])
            self.assertFalse(ledger_totals(first['ledger'])['complete'])
            self.assertIsNotNone(provider.blocked_reason)
            later, _, trace = self.fixture_cell(Path(directory)/'later', 'ordinary', provider)
            self.assertEqual(provider.calls, 1)
            self.assertFalse(later['correct'])
            self.assertEqual(trace, [])

    def test_fixed_keeps_three_actual_opportunities_without_refund(self):
        with tempfile.TemporaryDirectory() as directory:
            provider = self.provider()
            row, result, _ = self.fixture_cell(Path(directory)/'evidence', 'fixed', provider)
            self.assertTrue(row['correct'], result['failure'])
            self.assertEqual(provider.calls, 3)
            self.assertEqual([r['action'] for r in result['rounds']], [policy.TRANSFORMS[0], policy.TRANSFORMS[1], policy.TRANSFORMS[0]])
            self.assertEqual(ledger_totals(row['ledger'])['observed_model_tokens'], 3000)


if __name__ == '__main__':
    unittest.main()
