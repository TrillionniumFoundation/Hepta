"""Finite hosted composition controls; no compiled or native target execution."""
from contextvars import copy_context
from dataclasses import replace
from pathlib import Path
import threading
import types
import unittest
if __package__:
    from ._hia_clock_composition_fixture import Fixture, CANDIDATE, base
else:
    from _hia_clock_composition_fixture import Fixture, CANDIDATE, base


class CompositionControls(unittest.TestCase):
    def fixture(self, route='reference', **options):
        f = Fixture(route, **options)
        self.addCleanup(f.close)
        return f

    def no_terminal(self, f, *, epoch=0):
        state = f.observe_reopened()
        self.assertEqual(state['epoch'], epoch)
        self.assertEqual(state['costs'], 0)
        self.assertEqual(f.service.error_calls, 0)
        self.assertNotIn('finish', f.native.calls)
        self.assertEqual(f.tokens(), (None, None, None))
        return state

    def success(self, route):
        f = self.fixture(route)
        result = f.call()
        state, row = f.observe_reopened(), f.atomic_row()
        self.assertEqual(result['status'], 'completed')
        self.assertEqual((state['epoch'], state['costs']), (1, 1))
        self.assertEqual(state['request']['response'], base.wire(result).decode())
        self.assertEqual(row['response'], state['request']['response'])
        self.assertEqual(row['state'], 'committed')
        self.assertEqual(row['sample_count'], 4)
        self.assertEqual(row['inline_ack_returned'], int(route == 'native'))
        self.assertEqual(f.observation_count(), 0)
        self.assertEqual(f.inner_remaining, [100, 100])
        self.assertEqual(f.tokens(), (None, None, None))
        self.assertEqual(f.store.db.trace.count('BEGIN IMMEDIATE'), 6)
        self.assertEqual(f.store.db.trace.count('COMMIT'), 6)
        for start, stop in f.effect_trace_ranges:
            self.assertFalse({'BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK'} & set(f.store.db.trace[start:stop]))
        if route == 'native':
            self.assertEqual(f.native.calls, ['prepare', 'lookup', 'reserved-ack', 'effect', 'inline', 'inline-ack', 'finish'])

    def expiry_before_commit(self, route):
        f = self.fixture(route)
        def expire(sample):
            if sample == 5:
                f.clock.ticks = f.anchor.deadline_ns
        f.clock.hook = expire
        with self.assertRaises(f.atomic.AtomicClockFenced):
            f.call()
        state = self.no_terminal(f)
        self.assertEqual((state['request']['state'], state['request']['response']), ('running', None))
        self.assertEqual(f.atomic_row()['state'], 'fenced')
        self.assertEqual(f.observation_count(), 0)
        self.assertEqual(f.clock.samples, 5)
        if route == 'native':
            self.assertEqual(f.native.calls.count('inline-ack'), 1)

    def known_body_failure(self, route):
        f = self.fixture(route)
        def failure():
            raise ValueError('fixed domain failure after slot SQL')
        f.effect_hook = failure
        with self.assertRaises(f.atomic.AtomicClockIncomplete):
            f.call()
        state = self.no_terminal(f)
        self.assertEqual((state['request']['state'], state['request']['response']), ('running', None))
        self.assertEqual(f.atomic_row()['state'], 'intent')
        self.assertEqual(f.observation_count(), 1)

    def asynchronous_response_update(self, route):
        f = self.fixture(route)
        f.fault("UPDATE requests SET state='completed',response=? WHERE key=?", ordinal=1,
                after=True, error=KeyboardInterrupt('fixed interruption after exact response UPDATE'))
        with self.assertRaises(KeyboardInterrupt):
            f.call()
        state = self.no_terminal(f)
        self.assertEqual((state['request']['state'], state['request']['response']), ('running', None))
        self.assertEqual(f.atomic_row()['state'], 'intent')
        self.assertNotIn('inline-ack', f.native.calls)

    def unknown_commit(self, route, stage, after):
        f = self.fixture(route)
        ordinal = {'ordinary_clock': 2, 'atomic_intent': 4, 'atomic_effect': 5}[stage]
        f.fault('COMMIT', ordinal=ordinal, after=after)
        with self.assertRaises(base.Unknown):
            f.call()
        committed_effect = stage == 'atomic_effect' and after
        state = self.no_terminal(f, epoch=int(committed_effect))
        self.assertTrue(f.store._transaction_unknown)
        if committed_effect:
            self.assertEqual(state['request']['state'], 'completed')
            self.assertEqual(f.atomic_row()['state'], 'committed')
            self.assertIsNotNone(state['request']['response'])
        else:
            self.assertEqual((state['request']['state'], state['request']['response']), ('running', None))
        before = list(f.store.db.trace)
        with self.assertRaises(base.Unknown):
            f.call()
        self.assertEqual(before, f.store.db.trace)
        self.assertEqual(f.tokens(), (None, None, None))

    def rejected_profile(self, route, profile, code):
        f = self.fixture(route)
        f.profile(profile)
        response = f.call()
        self.assertEqual((response['status'], response['error']['code']), ('rejected', code))
        self.assertEqual(f.service.effects, 0)
        self.assertIsNone(f.atomic_row())
        self.assertEqual(f.observation_count(), 0)
        self.assertEqual(f.clock.samples, 1)
        self.assertEqual(f.observe_reopened()['epoch'], 0)
        self.assertEqual(f.tokens(), (None, None, None))

    def rollback_preserved(self, route):
        f = self.fixture(route)
        f.select_tool('hia_rollback')
        f.clock.ticks = f.anchor.deadline_ns + 999_000_000
        response = f.call()
        self.assertEqual(response['status'], 'completed')
        self.assertEqual(f.clock.samples, 0)
        self.assertIsNone(f.atomic_row())
        self.assertEqual(f.observation_count(), 0)
        self.assertEqual(f.store.db.trace.count('BEGIN IMMEDIATE'), 3)
        self.assertEqual(f.store.db.trace.count('COMMIT'), 3)
        self.assertEqual(f.observe_reopened()['epoch'], 1)
        self.assertEqual(f.tokens(), (None, None, None))

    def cached_proof_after_lookup(self, route):
        f = self.fixture(route, cached=True)
        response = f.call()
        self.assertEqual(response, f.cached_response)
        self.assertEqual(f.replay_remaining, [100])
        self.assertEqual(f.service.proof_checks, 1)
        self.assertEqual(f.observe_reopened()['costs'], 0)
        self.assertIsNone(f.atomic_row())
        self.assertEqual(f.store.db.trace.count('BEGIN IMMEDIATE'), 3)
        self.assertEqual(f.store.db.trace.count('COMMIT'), 3)
        self.assertEqual(f.tokens(), (None, None, None))

    def wrong_binding(self, route, field):
        f = self.fixture(route)
        def fail():
            service = f.service
            context = service._context(f.arguments['context'])
            if field == 'context':
                context = {'ref': {**context['ref'], 'sha256': 'ef' * 32}}
                return service._remaining_ms(context)
            if field == 'call':
                variable, value = service._clock_call_identity, object()
            elif field == 'request':
                variable = service._clock_request_binding
                identity, request = variable.get()
                value = (identity, replace(request, request_digest='ef' * 32))
            else:
                variable, value = service._clock_effect_scope, ('invalid-tuple',)
            token = variable.set(value)
            try:
                service._remaining_ms(context)
            finally:
                variable.reset(token)
        f.effect_hook = fail
        with self.assertRaises(f.atomic.AtomicClockIncomplete) as caught:
            f.call()
        self.assertIsInstance(caught.exception.__cause__, f.atomic.AtomicClockUsageError)
        self.no_terminal(f)
        self.assertEqual(f.atomic_row()['state'], 'intent')

    def nested_public_call_isolation(self, route):
        f = self.fixture(route)
        observations = []
        def nested():
            service = f.service
            outer = f.tokens()
            self.assertTrue(all(value is not None for value in outer))
            old_reference = service._reference_call
            old_environ = f.public_namespace['os'].environ
            def observe(tool, args):
                current = f.tokens()
                self.assertIsNot(current[0], outer[0])
                self.assertEqual(current[1:], (None, None))
                observations.append('fresh-call-with-no-inherited-request-or-scope')
                return {'fixed_data_only': True}
            service._reference_call = observe
            f.public_namespace['os'].environ = {}
            try:
                self.assertEqual(service.call('fixed-nested-observation', {}), {'fixed_data_only': True})
            finally:
                service._reference_call = old_reference
                f.public_namespace['os'].environ = old_environ
            self.assertEqual(f.tokens(), outer)
        f.effect_hook = nested
        self.assertEqual(f.call()['status'], 'completed')
        self.assertEqual(len(observations), 1)
        self.assertEqual(f.tokens(), (None, None, None))

    def copied_context_other_thread_rejected(self, route):
        f = self.fixture(route)
        errors = []
        def probe():
            context = copy_context()
            def wrong_thread():
                try:
                    context.run(f.service._remaining_ms, f.service._context(f.arguments['context']))
                except BaseException as error:
                    errors.append(error)
            thread = threading.Thread(target=wrong_thread)
            thread.start()
            thread.join(2)
            self.assertFalse(thread.is_alive())
        f.effect_hook = probe
        self.assertEqual(f.call()['status'], 'completed')
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], f.atomic.AtomicClockUsageError)
        self.assertEqual(f.tokens(), (None, None, None))

    def test_native_ack_failure_has_no_finish_or_fence(self):
        f = self.fixture('native')
        def fail():
            f.native.calls.append('inline-ack-failed')
            raise ValueError('fixed ACK callback failure')
        f.native.committed_inline = fail
        with self.assertRaises(f.atomic.AtomicClockIncomplete):
            f.call()
        self.no_terminal(f)
        self.assertEqual(f.native.calls.count('inline-ack-failed'), 1)
        self.assertEqual(f.atomic_row()['state'], 'intent')
        self.assertEqual(f.observation_count(), 1)

    def constructor(self, cleanup_failure):
        f = self.fixture()
        closed = []
        f.store.close = lambda: closed.append('store-close')
        constructor_names = {
            'hia_scalar_call_execution_scope': {'selected_scalar_call_execution': lambda: None},
            'hia_candidate_budget_native': {'selected_candidate_budget': lambda: None,
                                            'NativeCandidateBudgetStore': object},
            'hia_slot_ledger_native': {'selected_slot_ledger': lambda: None, 'NativeSlotLedgerStore': object},
            'hia_slot_result_native': {'selected_slot_result': lambda: None},
        }
        for name, attributes in constructor_names.items():
            module = types.ModuleType(f.package + '.' + name)
            module.__dict__.update(attributes)
            f.install(module)
        namespace = dict(f.public_namespace, AgentStore=lambda state_root: f.store,
            catalog=lambda: ({'tools': []}, 'fixed-catalog'), Path=Path)
        base.selected_nodes(CANDIDATE / 'hia_agent_service.py', ['__init__'], namespace)
        def profiles(service):
            if cleanup_failure:
                raise ValueError('fixed profile setup failure')
        cls = type('ConstructorOnly', (), {'__init__': namespace['__init__'], '_profiles': profiles})
        if cleanup_failure:
            with self.assertRaisesRegex(ValueError, 'fixed profile setup failure'):
                cls('fixed-data-store', context_clock=f.clock)
            self.assertEqual(closed, ['store-close'])
        else:
            service = cls('fixed-data-store', context_clock=f.clock)
            self.assertIs(service._context_clock.store, f.store)
            self.assertIs(service._context_clock.clock, f.clock)
            self.assertIs(service._context_clock.db, f.store.db)
            self.assertIs(service._context_clock.lock, f.store.lock)
            self.assertIs(service._clock_coordinator.store, f.store)
            self.assertEqual([service._clock_call_identity.get(), service._clock_request_binding.get(),
                              service._clock_effect_scope.get()], [None, None, None])
            self.assertEqual(closed, [])

    def test_constructor_binds_one_store_lock_and_explicit_clock(self):
        self.constructor(False)

    def test_constructor_retains_original_cleanup_on_later_failure(self):
        self.constructor(True)


def install(name, method, *arguments):
    def test(self):
        return getattr(self, method)(*arguments)
    test.__name__ = name
    setattr(CompositionControls, name, test)


for route in ('reference', 'native'):
    for method in ('success', 'expiry_before_commit', 'known_body_failure', 'asynchronous_response_update',
                   'rollback_preserved', 'cached_proof_after_lookup', 'nested_public_call_isolation',
                   'copied_context_other_thread_rejected'):
        install('test_' + route + '_' + method, method, route)
    for stage in ('ordinary_clock', 'atomic_intent', 'atomic_effect'):
        for after in (False, True):
            install('test_' + route + '_unknown_' + stage + ('_after' if after else '_before'),
                    'unknown_commit', route, stage, after)
    for profile, code in [('module', 'E_HIA_MODULE_V9_PROFILE'), ('complete', 'E_HIA_COMPLETE_PIPELINE_PROFILE'),
                          ('typed', 'E_HIA_TYPED_WORKSPACE_PROFILE'), ('hosted', 'E_HIA_HOSTED_SCALAR_PROFILE'),
                          ('shared', 'E_HIA_EXECUTION_PROFILE'), ('leaf', 'E_HIA_EXECUTION_PROFILE')]:
        install('test_' + route + '_profile_' + profile, 'rejected_profile', route, profile, code)
    for field in ('context', 'call', 'request', 'scope'):
        install('test_' + route + '_wrong_' + field, 'wrong_binding', route, field)


if __name__ == '__main__':
    unittest.main(verbosity=2)
