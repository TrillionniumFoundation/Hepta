"""Narrow two-route public context admission checks; no service source edits."""
import json
import unittest
if __package__:
    from ._hia_clock_context_fixture import Fixture, MS, base
else:
    from _hia_clock_context_fixture import Fixture, MS, base

OBSERVATIONS = []


class ContextCompositionTests(unittest.TestCase):
    def fixture(self, route):
        value = Fixture(route)
        self.addCleanup(value.close)
        return value

    def capture(self, fixture, case, *, call=True):
        response = error = None
        if call:
            try:
                response = fixture.call()
            except BaseException as caught:
                error = caught
        row = fixture.observation(response, error)
        row['case'] = case
        OBSERVATIONS.append(row)
        self.assertEqual(row['call_contextvars'], [True, True, True])
        return row, error

    def normal(self, route):
        f = self.fixture(route)
        f.publication_ns, f.creation_ns = 20 * MS, 15 * MS
        origin = f.clock.ticks
        row, error = self.capture(f, 'normal')
        self.assertIsNone(error)
        self.assertEqual(row['returned_response']['status'], 'completed')
        self.assertFalse(row['returned_response']['result']['context_is_execution_authority'])
        self.assertEqual(row['anchors'][0]['state'], 'ready')
        anchor = json.loads(row['anchors'][0]['anchor_json'])
        self.assertEqual((anchor['origin_ns'], anchor['deadline_ns']), (origin, origin + 100 * MS))
        self.assertEqual(row['anchors'][0]['last_sample_ns'], str(origin + 35 * MS))
        self.assertEqual((len(row['budget_calls']), len(row['budgets']), len(row['costs'])), (1, 1, 1))
        self.assertEqual(row['intents'], [])
        self.assertFalse(row['store_unusable'])
        if route == 'native':
            self.assertEqual(row['native_data_calls'], [['prepare', 'lookup', 'reserved-ack', 'effect', 'finish']])

    def external_domain_failure(self, route):
        for after in (False, True):
            with self.subTest(external_commit_applied=after):
                f = self.fixture(route)
                f.budget.db.failure, f.budget.db.after = OSError('fixed external COMMIT acknowledgement failure'), after
                row, error = self.capture(f, 'external-domain-' + ('after' if after else 'before'))
                self.assertIsNone(error)
                self.assertEqual(row['returned_response']['status'], 'rejected')
                self.assertEqual(row['anchors'][0]['state'], 'pending')
                self.assertEqual(len(row['budgets']), int(after))
                self.assertEqual(row['intents'], [])
                self.assertEqual(row['request']['state'], 'completed')
                self.assertEqual(json.loads(row['request']['response']), row['returned_response'])
                self.assertEqual((len(row['costs']), len(row['budget_calls'])), (1, 1))
                self.assertEqual(row['budget_fences'], ['OSError'])
                self.assertFalse(row['store_unusable'])
                retry = f.call()
                replay = f.observation(retry)
                row['same_key_replay'] = replay
                self.assertEqual(retry, row['returned_response'])
                self.assertEqual((len(replay['costs']), len(replay['budget_calls']), replay['publication_calls']), (1, 1, 1))
                self.assertEqual(replay['anchors'][0]['state'], 'pending')
                self.assertEqual(len(replay['budgets']), int(after))
                if route == 'native':
                    self.assertEqual(replay['native_data_calls'][-1], ['prepare', 'lookup', 'cached', 'finish'])

    def external_async_failure(self, route):
        for after in (False, True):
            with self.subTest(external_commit_applied=after):
                f = self.fixture(route)
                f.budget.db.failure, f.budget.db.after = KeyboardInterrupt('fixed external COMMIT interruption'), after
                row, error = self.capture(f, 'external-async-' + ('after' if after else 'before'))
                self.assertIsInstance(error, KeyboardInterrupt)
                self.assertIsNone(row['returned_response'])
                self.assertEqual(row['anchors'][0]['state'], 'pending')
                self.assertEqual(len(row['budgets']), int(after))
                self.assertEqual(row['request']['state'], 'running')
                self.assertIsNone(row['request']['response'])
                self.assertEqual(row['costs'], [])
                self.assertFalse(row['store_unusable'])
                self.assertFalse(any('finish' in calls for calls in row['native_data_calls']))

    def official_commit_failure(self, route, phase):
        ordinal = {'reserve': 2, 'admit-intent': 3, 'ready': 4}[phase]
        for after in (False, True):
            with self.subTest(phase=phase, commit_applied=after):
                f = self.fixture(route)
                f.fault('COMMIT', ordinal=ordinal, after=after)
                row, error = self.capture(f, 'official-' + phase + '-' + ('after' if after else 'before'))
                self.assertIsInstance(error, base.Unknown)
                self.assertTrue(row['store_unusable'])
                self.assertIsNone(row['returned_response'])
                self.assertEqual(row['request']['state'], 'running')
                self.assertIsNone(row['request']['response'])
                self.assertEqual(row['costs'], [])
                self.assertFalse(any('finish' in calls for calls in row['native_data_calls']))
                if phase == 'reserve':
                    self.assertEqual(len(row['anchors']), int(after))
                    self.assertEqual(row['budget_calls'], [])
                    self.assertEqual(row['budgets'], [])
                else:
                    self.assertEqual((len(row['anchors']), len(row['budget_calls']), len(row['budgets'])), (1, 1, 1))
                    self.assertEqual(row['anchors'][0]['state'], 'ready' if phase == 'ready' and after else 'pending')
                    self.assertEqual(len(row['intents']), int(after) if phase == 'admit-intent' else int(not after))
                before = len(f.budget.calls)
                with self.assertRaises(base.Unknown):
                    f.call()
                self.assertEqual(len(f.budget.calls), before)

    def official_invalidation_during_external(self, route):
        f = self.fixture(route)
        def invalidate_then_return():
            try:
                f.store._invalidate_transaction(OSError('controlled official invalidation'), 'test external interval')
            except base.Unknown:
                pass
        f.budget.after_confirmed_commit = invalidate_then_return
        row, error = self.capture(f, 'official-guard-invalidated-during-external')
        self.assertIsInstance(error, base.Unknown)
        self.assertTrue(row['store_unusable'])
        self.assertEqual(row['anchors'][0]['state'], 'pending')
        self.assertEqual(len(row['budgets']), 1)
        self.assertEqual(row['request']['state'], 'running')
        self.assertIsNone(row['request']['response'])
        self.assertEqual(row['costs'], [])
        self.assertFalse(any('finish' in calls for calls in row['native_data_calls']))


def make_case(route, method, *arguments):
    def test(self):
        getattr(self, method)(route, *arguments)
    return test


for route in ('reference', 'native'):
    for method in ('normal', 'external_domain_failure', 'external_async_failure', 'official_invalidation_during_external'):
        setattr(ContextCompositionTests, 'test_' + route + '_' + method, make_case(route, method))
    for phase in ('reserve', 'admit-intent', 'ready'):
        setattr(ContextCompositionTests, 'test_' + route + '_unknown_' + phase.replace('-', '_'),
                make_case(route, 'official_commit_failure', phase))


if __name__ == '__main__':
    unittest.main()
