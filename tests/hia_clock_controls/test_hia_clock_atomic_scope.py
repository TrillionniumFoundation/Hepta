"""Narrow real-SQLite fault controls; fixed clock values, no HIA/native runs."""
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest

if __package__:
    from ._hia_clock_atomic_fixture import (
        ROOT, clock, atomic, AgentStoreTransactionUnknown, STORE_GLOBALS, StoreFixture,
        DataClock, FaultConnection, opened_fixture, open_db, reserve, write_effect, inject,
        ID, SHA, MS, EXACT_WIRE,
    )
else:
    from _hia_clock_atomic_fixture import (
        ROOT, clock, atomic, AgentStoreTransactionUnknown, STORE_GLOBALS, StoreFixture,
        DataClock, FaultConnection, opened_fixture, open_db, reserve, write_effect, inject,
        ID, SHA, MS, EXACT_WIRE,
    )


class AtomicScopeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "official.sqlite3"
        self.source = DataClock()
        self.raw, self.proxy, self.store, self.journal, self.coordinator = opened_fixture(
            self.path, self.source, initialize=True)
        self.request = reserve(self.raw)
        self.original_deadline = self.journal._bound(ID, SHA)[0].deadline_ns

    def tearDown(self):
        STORE_GLOBALS["AgentStoreTransactionUnknown"] = AgentStoreTransactionUnknown
        try:
            self.raw.close()
        finally:
            self.directory.cleanup()

    def reopen(self):
        self.raw.close()
        self.raw, self.proxy, self.store, self.journal, self.coordinator = opened_fixture(
            self.path, self.source)

    def query_fresh(self, sql, parameters=()):
        db = open_db(self.path)
        try:
            return db.execute(sql, parameters).fetchall()
        finally:
            db.close()

    def generation(self):
        return self.query_fresh("SELECT generation FROM slots")[0][0]

    def original_request(self):
        return self.query_fresh("SELECT state,response FROM requests WHERE key=?", (self.request.request_key,))[0]

    def intent_count(self):
        return self.query_fresh("SELECT COUNT(*) FROM context_clock_observations")[0][0]

    def assert_unknown_guard(self):
        self.assertTrue(self.store._transaction_unknown)
        self.assertTrue(self.journal._connection_broken)
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.store._require_transaction_connection()
        # This is the exact Store guard used before an outer domain response.
        wrote = []
        try:
            self.store._require_transaction_connection()
            wrote.append("error/cost/FINISH would be attempted")
        except AgentStoreTransactionUnknown:
            pass
        self.assertEqual(wrote, [])

    def test_intent_is_committed_before_any_sample_or_effect(self):
        observed = []
        def on_sample(number):
            if number == 1:
                observed.append(self.intent_count())
                observed.append(self.query_fresh("SELECT state FROM context_clock_atomic_scopes")[0][0])
                observed.append(self.original_request())
                observed.append(self.generation())
                self.assertTrue(self.proxy.in_transaction)
        self.source.hook = on_sample
        with self.coordinator.effect(self.request) as scope:
            write_effect(self.raw, scope)
        self.assertEqual(observed, [1, "intent", ("running", None), 1])
        self.assertEqual(self.proxy.counts["BEGIN IMMEDIATE"], 2)
        self.assertEqual(self.proxy.counts["COMMIT"], 2)

    def test_two_inner_remaining_reads_share_anchor_and_do_not_nest(self):
        with self.coordinator.effect(self.request) as scope:
            self.assertEqual(scope.absolute_deadline[2], self.original_deadline)
            self.source.ticks += 20 * MS
            self.assertEqual(scope.remaining_ms(ID, SHA), 80)
            self.source.ticks += 10 * MS
            self.source.wall -= 10**18
            self.assertEqual(scope.remaining_ms(ID, SHA), 70)
            write_effect(self.raw, scope)
            self.source.ticks += 10 * MS
        self.assertEqual((self.proxy.counts["BEGIN IMMEDIATE"], self.proxy.counts["COMMIT"]), (2, 2))
        self.assertEqual((self.generation(), self.original_request()), (2, ("completed", EXACT_WIRE.decode())))
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["sample_count"], 4)
        self.assertEqual(result["final_sample_ns"], self.original_deadline - 60 * MS)
        self.assertEqual(result["response"].encode(), EXACT_WIRE)
        self.assertFalse(result["physical_commit_within_deadline_proved"])

    def test_native_ack_callback_order_is_update_then_ack_then_precommit(self):
        self.request = replace(self.request, inline_ack_required=True)
        events = []
        self.source.hook = lambda n: events.append("sample-" + str(n))
        self.proxy.hooks[("COMMIT", 2, "before")] = lambda: events.append("effect-COMMIT")
        with self.coordinator.effect(self.request) as scope:
            write_effect(self.raw, scope)
            events.append("response-UPDATE")
            def ack():
                self.assertEqual(self.raw.execute("SELECT response FROM requests").fetchone()[0], EXACT_WIRE.decode())
                self.raw.execute("INSERT INTO ack_data VALUES(?)", (self.request.request_key,))
                events.append("inline-ACK")
                return "fixed-protocol-return"
            self.assertEqual(scope.acknowledge_inline(ack), "fixed-protocol-return")
        self.assertEqual(events, ["sample-1", "response-UPDATE", "inline-ACK", "sample-2", "effect-COMMIT"])
        self.assertTrue(self.coordinator.reconcile(self.request)["inline_ack_callback_returned"])

    def test_missing_or_failed_ack_cannot_commit(self):
        self.request = replace(self.request, inline_ack_required=True)
        with self.assertRaises(atomic.AtomicClockIncomplete):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
        self.assertEqual((self.generation(), self.original_request(), self.intent_count()),
                         (1, ("running", None), 1))
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_ack_exception_retains_intent_and_is_not_domain_failure(self):
        self.request = replace(self.request, inline_ack_required=True)
        with self.assertRaises(atomic.AtomicClockIncomplete) as caught:
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                scope.acknowledge_inline(inject(ValueError("fixed ACK refusal")))
        self.assertNotIsInstance(caught.exception, ValueError)
        self.assertEqual(self.generation(), 1)
        self.assertEqual(self.intent_count(), 1)

    def test_late_precommit_after_ack_rolls_back_and_fences_without_finish(self):
        self.request = replace(self.request, inline_ack_required=True)
        callbacks = []
        with self.assertRaises(atomic.AtomicClockFenced) as caught:
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                scope.acknowledge_inline(lambda: callbacks.append("original-ACK"))
                self.source.ticks = self.original_deadline
        self.assertEqual(caught.exception.clock_reason, "E_HIA_BUDGET")
        self.assertNotIsInstance(caught.exception, ValueError)
        self.assertEqual(callbacks, ["original-ACK"])
        self.assertEqual((self.generation(), self.original_request(), self.intent_count()),
                         (1, ("running", None), 0))
        result = self.coordinator.reconcile(self.request)
        self.assertEqual((result["status"], result["reason"]), ("FENCED", "E_HIA_BUDGET"))

    def test_domain_failure_cannot_be_caught_and_forgotten_inside_effect(self):
        with self.assertRaises(atomic.AtomicClockFenced) as caught:
            with self.coordinator.effect(self.request) as scope:
                self.source.domain = "another-domain"
                with self.assertRaises(clock.ContextClockRejected):
                    scope.remaining_ms(ID, SHA)
                self.source.domain = scope.anchor.clock_domain
                self.raw.execute("UPDATE slots SET generation=9")
                self.raw.execute("UPDATE requests SET state='completed',response=?", (EXACT_WIRE.decode(),))
                # A latched refusal also prevents binding a tentative response.
                with self.assertRaises(clock.ContextClockRejected):
                    scope.bind_response(EXACT_WIRE)
        self.assertEqual(caught.exception.clock_reason, "E_HIA_CLOCK_DOMAIN")
        self.assertEqual(self.generation(), 1)
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "FENCED")

    def test_regression_between_inner_reads_fences_and_preserves_last_good(self):
        with self.assertRaises(atomic.AtomicClockFenced) as caught:
            with self.coordinator.effect(self.request) as scope:
                self.source.ticks += 20 * MS
                scope.remaining_ms(ID, SHA)
                self.source.ticks -= 10 * MS
                scope.remaining_ms(ID, SHA)
        self.assertEqual(caught.exception.clock_reason, "E_HIA_CLOCK_REGRESSION")
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["final_sample_ns"], self.original_deadline - 80 * MS)

    def test_expired_entry_never_yields_effect(self):
        self.source.ticks = self.original_deadline
        body = []
        with self.assertRaises(atomic.AtomicClockFenced):
            with self.coordinator.effect(self.request):
                body.append(True)
        self.assertEqual(body, [])
        self.assertEqual(self.generation(), 1)

    def test_provider_ordinary_error_fences_without_wall_fallback(self):
        self.source.hook = lambda n: (_ for _ in ()).throw(OSError("data clock unavailable"))
        with self.assertRaises(atomic.AtomicClockFenced) as caught:
            with self.coordinator.effect(self.request):
                self.fail("provider failure must precede the body")
        self.assertEqual(caught.exception.clock_reason, "E_HIA_CLOCK_UNAVAILABLE")
        self.assertEqual(self.intent_count(), 0)

    def test_async_sampling_retains_original_intent_on_reopen(self):
        self.source.hook = lambda n: (_ for _ in ()).throw(KeyboardInterrupt("sample interrupted"))
        with self.assertRaises(KeyboardInterrupt):
            with self.coordinator.effect(self.request):
                self.fail("interrupted provider must precede the body")
        self.source.hook = None
        self.reopen()
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["status"], "INCOMPLETE")
        with self.assertRaises(clock.ContextClockRejected) as caught:
            self.journal.remaining_ns(ID, SHA)
        self.assertEqual(caught.exception.code, "E_HIA_CLOCK_INCOMPLETE")

    def test_async_after_response_and_ack_does_not_finalize_tentative_success(self):
        self.request = replace(self.request, inline_ack_required=True)
        with self.assertRaises(KeyboardInterrupt):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                scope.acknowledge_inline(lambda: None)
                raise KeyboardInterrupt("after response and ACK")
        self.assertEqual((self.generation(), self.original_request(), self.intent_count()),
                         (1, ("running", None), 1))
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_known_body_rollback_keeps_context_blocked_without_implicit_takeover(self):
        with self.assertRaises(atomic.AtomicClockIncomplete):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                raise ValueError("ordinary data rejection")
        self.assertFalse(getattr(self.store, "_transaction_unknown", False))
        with self.assertRaises(clock.ContextClockRejected) as caught:
            with self.coordinator.effect(self.request):
                self.fail("same request must not be retried")
        self.assertEqual(caught.exception.code, "E_HIA_CLOCK_INCOMPLETE")
        self.assertEqual(self.generation(), 1)

    def test_claim_commit_failure_before_persistence_poisoned_without_sampling(self):
        self.proxy.hooks[("COMMIT", 1, "before")] = inject(sqlite3.OperationalError("claim before"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request):
                self.fail("claim never committed")
        self.assertEqual(self.source.samples, 0)
        self.assert_unknown_guard()
        self.assertEqual(self.intent_count(), 0)
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "NO_ATOMIC_RECORD")

    def test_claim_commit_failure_after_persistence_retains_unclaimed_intent(self):
        self.proxy.hooks[("COMMIT", 1, "after")] = inject(sqlite3.OperationalError("claim after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request):
                self.fail("uncertain claim must not start the effect")
        self.assertEqual(self.source.samples, 0)
        self.assert_unknown_guard()
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_effect_commit_failure_before_persistence_keeps_original_request(self):
        self.proxy.hooks[("COMMIT", 2, "before")] = inject(sqlite3.OperationalError("effect before"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
        self.assert_unknown_guard()
        self.assertEqual((self.generation(), self.original_request()), (1, ("running", None)))
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_effect_commit_failure_after_persistence_reconciles_exact_response(self):
        self.proxy.hooks[("COMMIT", 2, "after")] = inject(sqlite3.OperationalError("effect after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
        self.assert_unknown_guard()
        self.assertEqual((self.generation(), self.original_request()), (2, ("completed", EXACT_WIRE.decode())))
        self.reopen()
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["status"], "COMMITTED")
        self.assertEqual(result["response"].encode(), EXACT_WIRE)
        for field in ("retry_authorized", "execution_authorized", "cached_replay_authorized"):
            self.assertFalse(result[field])

    def test_fence_commit_failure_before_persistence_cannot_forget_bad_sample(self):
        self.proxy.hooks[("COMMIT", 2, "before")] = inject(sqlite3.OperationalError("fence before"))
        # The effect has ROLLBACK, so the fence is the second actual COMMIT.
        self.source.domain = "other"
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request):
                self.fail("bad clock does not yield")
        self.assert_unknown_guard()
        self.source.domain = "data-only-boot-and-namespace"
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_fence_commit_failure_after_persistence_remains_fenced(self):
        self.proxy.hooks[("COMMIT", 2, "after")] = inject(sqlite3.OperationalError("fence after"))
        self.source.domain = "other"
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request):
                self.fail("bad clock does not yield")
        self.assert_unknown_guard()
        self.source.domain = "data-only-boot-and-namespace"
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "FENCED")

    def test_rollback_failure_poisoned_before_error_finalization(self):
        self.proxy.hooks[("ROLLBACK", 1, "before")] = inject(sqlite3.OperationalError("rollback before"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                raise ValueError("body failure")
        self.assert_unknown_guard()
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_rollback_failure_after_application_is_still_unknown(self):
        self.proxy.hooks[("ROLLBACK", 1, "after")] = inject(sqlite3.OperationalError("rollback after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                raise ValueError("body failure")
        self.assert_unknown_guard()
        self.assertEqual(self.generation(), 1)

    def test_unknown_exception_constructor_interrupt_preserves_store_guard(self):
        def interrupted_constructor(*args):
            raise KeyboardInterrupt("unknown exception constructor")
        STORE_GLOBALS["AgentStoreTransactionUnknown"] = interrupted_constructor
        self.proxy.hooks[("COMMIT", 2, "after")] = inject(sqlite3.OperationalError("after"))
        with self.assertRaises(KeyboardInterrupt):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
        self.assertTrue(self.store._transaction_unknown)
        self.assertTrue(self.journal._connection_broken)
        STORE_GLOBALS["AgentStoreTransactionUnknown"] = AgentStoreTransactionUnknown
        self.assert_unknown_guard()
        self.assertEqual(self.original_request(), ("completed", EXACT_WIRE.decode()))

    def test_close_failure_cannot_restore_a_poisoned_connection(self):
        self.proxy.hooks[("COMMIT", 2, "after")] = inject(sqlite3.OperationalError("after"))
        self.proxy.hooks[("CLOSE", 1, "before")] = inject(OSError("close before"))
        with self.assertRaises(AgentStoreTransactionUnknown) as caught:
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
        self.assertTrue(any("close failed" in note for note in caught.exception.__notes__))
        self.assert_unknown_guard()
        self.assertFalse(self.raw.in_transaction)
        self.assertEqual(self.original_request(), ("completed", EXACT_WIRE.decode()))

    def test_old_broken_clock_journal_promotes_store_guard(self):
        self.journal._connection_broken = True
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request):
                self.fail("broken clock cannot enter effect")
        self.assert_unknown_guard()
        self.assertEqual(self.source.samples, 0)

    def test_request_context_response_and_profile_scope_are_exact(self):
        for request in (replace(self.request, request_digest="ef" * 32),
                        replace(self.request, context_sha256="ef" * 32),
                        replace(self.request, tool="hia_rollback")):
            with self.subTest(request=request), self.assertRaises((clock.ContextClockRejected, atomic.AtomicClockUsageError)):
                with self.coordinator.effect(request):
                    self.fail("wrong binding must not enter")
        self.assertEqual(self.intent_count(), 0)
        self.assertEqual(self.source.samples, 0)
        with self.assertRaises(atomic.AtomicClockIncomplete):
            with self.coordinator.effect(self.request) as scope:
                self.raw.execute("UPDATE slots SET generation=2")
                self.raw.execute("UPDATE requests SET state='completed',response='different'")
                scope.bind_response(EXACT_WIRE)
        self.assertEqual(self.generation(), 1)

    def test_token_other_thread_other_context_and_after_exit_refuse(self):
        failures = []
        with self.coordinator.effect(self.request) as scope:
            def other_thread():
                try:
                    scope.remaining_ms(ID, SHA)
                except BaseException as error:
                    failures.append(error)
            thread = threading.Thread(target=other_thread)
            thread.start(); thread.join(2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(failures), 1)
            self.assertIsInstance(failures[0], atomic.AtomicClockUsageError)
            with self.assertRaises(atomic.AtomicClockUsageError):
                scope.remaining_ms("other-context", SHA)
            write_effect(self.raw, scope)
        with self.assertRaises(atomic.AtomicClockUsageError):
            scope.remaining_ms(ID, SHA)

    def test_nested_scope_refuses_without_a_third_begin(self):
        with self.coordinator.effect(self.request) as scope:
            with self.assertRaises(atomic.AtomicClockUsageError):
                with self.coordinator.effect(self.request):
                    self.fail("nested scope")
            write_effect(self.raw, scope)
        self.assertEqual(self.proxy.counts["BEGIN IMMEDIATE"], 2)

    def test_callback_ending_the_effect_transaction_poisoned_as_unknown(self):
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                # Deliberate contract violation: this is not an allowed ACK.
                self.raw.execute("COMMIT")
        self.assert_unknown_guard()
        self.assertEqual(self.original_request(), ("completed", EXACT_WIRE.decode()))
        self.reopen()
        with self.assertRaises(clock.ContextClockRejected):
            self.coordinator.reconcile(self.request)

    def test_transaction_replacement_cannot_forge_a_successful_scope(self):
        with self.assertRaises(AgentStoreTransactionUnknown):
            with self.coordinator.effect(self.request) as scope:
                write_effect(self.raw, scope)
                self.raw.execute("COMMIT")
                self.raw.execute("BEGIN IMMEDIATE")
        self.assert_unknown_guard()
        self.assertEqual(self.original_request(), ("completed", EXACT_WIRE.decode()))
        self.assertEqual(self.intent_count(), 1)

    def test_frozen_v3_call_inside_effect_still_refuses_nested_begin(self):
        # This is the actual integration problem; token calls are the new path.
        with self.coordinator.effect(self.request) as scope:
            with self.assertRaises(clock.ContextClockRejected) as caught:
                self.journal.remaining_ms(ID, SHA)
            self.assertEqual(caught.exception.code, "E_HIA_CLOCK_TRANSACTION")
            self.assertEqual(scope.remaining_ms(ID, SHA), 100)
            write_effect(self.raw, scope)
        self.assertEqual(self.proxy.counts["BEGIN IMMEDIATE"], 2)

    def test_distinct_connection_or_lock_is_not_an_official_scope(self):
        wrong = StoreFixture(self.proxy)
        with self.assertRaises(atomic.AtomicClockUsageError):
            atomic.AtomicClockCoordinator(wrong, self.journal)
        other = open_db(self.path)
        try:
            wrong.db, wrong.lock = other, self.store.lock
            with self.assertRaises(atomic.AtomicClockUsageError):
                atomic.AtomicClockCoordinator(wrong, self.journal)
        finally:
            other.close()

    def test_separate_connection_cannot_take_over_durable_intent(self):
        entered, release = threading.Event(), threading.Event()
        failures = []
        def pause():
            entered.set()
            if not release.wait(3):
                raise TimeoutError("effect BEGIN not released")
        self.proxy.hooks[("BEGIN IMMEDIATE", 2, "before")] = pause
        other_clock = DataClock()
        other_raw, other_proxy, other_store, other_journal, other_coord = opened_fixture(self.path, other_clock)
        def first():
            try:
                with self.coordinator.effect(self.request) as scope:
                    write_effect(self.raw, scope)
            except BaseException as error:
                failures.append(error)
        thread = threading.Thread(target=first)
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            with self.assertRaises(clock.ContextClockRejected) as caught:
                with other_coord.effect(self.request):
                    self.fail("durable intent cannot be taken over")
            self.assertEqual(caught.exception.code, "E_HIA_CLOCK_INCOMPLETE")
            self.assertEqual(other_clock.samples, 0)
        finally:
            release.set(); thread.join(3); other_raw.close()
        self.assertFalse(thread.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(self.generation(), 2)

    def test_shared_official_rlock_serializes_two_threads(self):
        second_request = reserve(self.raw, "adopt-2")
        first_entered, release, second_entered = threading.Event(), threading.Event(), threading.Event()
        failures = []
        def first():
            try:
                with self.coordinator.effect(self.request) as scope:
                    first_entered.set()
                    if not release.wait(3):
                        raise TimeoutError("first effect release")
                    write_effect(self.raw, scope)
            except BaseException as error:
                failures.append(error)
        def second():
            try:
                with self.coordinator.effect(second_request) as scope:
                    second_entered.set(); write_effect(self.raw, scope)
            except BaseException as error:
                failures.append(error)
        t1, t2 = threading.Thread(target=first), threading.Thread(target=second)
        t1.start()
        self.assertTrue(first_entered.wait(2))
        t2.start()
        try:
            self.assertFalse(second_entered.wait(.03))
            self.assertEqual(self.query_fresh("SELECT COUNT(*) FROM context_clock_atomic_scopes")[0][0], 1)
        finally:
            release.set(); t1.join(3); t2.join(3)
        self.assertFalse(t1.is_alive() or t2.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(self.generation(), 3)

    def test_later_physical_commit_is_not_misrepresented_as_deadline_proof(self):
        self.proxy.hooks[("COMMIT", 2, "before")] = lambda: setattr(self.source, "ticks", self.original_deadline + MS)
        with self.coordinator.effect(self.request) as scope:
            write_effect(self.raw, scope)
        self.assertGreater(self.source.ticks, self.original_deadline)
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["status"], "COMMITTED")
        self.assertLess(result["final_sample_ns"], result["anchor"]["deadline_ns"])
        self.assertFalse(result["physical_commit_within_deadline_proved"])

    def test_reconciliation_does_not_sample_clear_retry_or_publish(self):
        with self.assertRaises(KeyboardInterrupt):
            with self.coordinator.effect(self.request):
                raise KeyboardInterrupt("retain")
        self.reopen()
        before = self.source.samples
        self.proxy.reset()
        result = self.coordinator.reconcile(self.request)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(self.source.samples, before)
        for statement, _ in self.proxy.events:
            self.assertTrue(statement.startswith("SELECT") or statement in {"BEGIN IMMEDIATE", "COMMIT"}, statement)
        self.assertEqual(self.intent_count(), 1)

    def test_reconciliation_rejects_response_replacement(self):
        with self.coordinator.effect(self.request) as scope:
            write_effect(self.raw, scope)
        self.raw.execute("UPDATE requests SET response='forged later response'")
        with self.assertRaises(clock.ContextClockRejected) as caught:
            self.coordinator.reconcile(self.request)
        self.assertEqual(caught.exception.code, "E_HIA_CLOCK_REQUEST_BINDING")

    def test_binding_trigger_prevents_context_or_request_migration(self):
        with self.assertRaises(KeyboardInterrupt):
            with self.coordinator.effect(self.request):
                raise KeyboardInterrupt("retain")
        with self.assertRaises(sqlite3.IntegrityError):
            self.raw.execute("UPDATE context_clock_atomic_scopes SET context_id='other'")
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")

    def test_process_exit_after_intent_and_effect_leaves_no_committed_response(self):
        script = """
import sys, os
sys.path.insert(0,sys.argv[1])
from _hia_clock_atomic_fixture import *
source=DataClock()
raw,proxy,store,journal,coordinator=opened_fixture(sys.argv[2],source)
request=atomic.AtomicRequest('adopt-1',REQUEST_DIGEST,ID,SHA,inline_ack_required=True)
with coordinator.effect(request) as scope:
    write_effect(raw,scope)
    scope.acknowledge_inline(lambda:None)
    os._exit(73)
raise SystemExit(74)
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                 str(Path(__file__).resolve().parent), str(self.path)], capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (73, b"", b""))
        self.request = replace(self.request, inline_ack_required=True)
        self.assertEqual((self.generation(), self.original_request()), (1, ("running", None)))
        self.reopen()
        self.assertEqual(self.coordinator.reconcile(self.request)["status"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
