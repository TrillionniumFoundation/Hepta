"""Current atomic regressions: real SQLite and fixed ACK data only.
Historical vulnerable implementations and native images are not loaded.
"""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import tempfile
import unittest

if __package__:
    from ._hia_clock_atomic_fixture import (
        clock, atomic, StoreFixture, FaultConnection, DataClock,
        open_db, BASE_SCHEMA, ID, SHA, MS, REQUEST_DIGEST, EXACT_WIRE,
        AgentStoreTransactionUnknown,
    )
else:
    from _hia_clock_atomic_fixture import (
        clock, atomic, StoreFixture, FaultConnection, DataClock,
        open_db, BASE_SCHEMA, ID, SHA, MS, REQUEST_DIGEST, EXACT_WIRE,
        AgentStoreTransactionUnknown,
    )

OBSERVATIONS = []


@contextmanager
def fixture(module, label, *, ack=False):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "data.sqlite3"
        raw = open_db(path)
        raw.executescript(BASE_SCHEMA)
        proxy, source = FaultConnection(raw), DataClock()
        store = StoreFixture(proxy)
        journal = clock.ContextClockJournal(proxy, source, lock=store.lock)
        anchor = clock.ContextAnchor.freeze(ID, SHA, 100, source.sample())
        journal.reserve_pending(anchor, "{}")
        raw.execute("INSERT INTO execution_budgets VALUES(?,'0',NULL)", (ID,))
        journal.make_ready(ID, SHA)
        coordinator = module.AtomicClockCoordinator(store, journal)
        raw.execute("INSERT INTO requests VALUES('adopt-1',?,'hia_adopt','running',NULL,'1700000000000000000')",
                    (REQUEST_DIGEST,))
        request = module.AtomicRequest("adopt-1", REQUEST_DIGEST, ID, SHA, inline_ack_required=ack)
        proxy.reset(); source.samples = 0
        data = {"module": module, "path": path, "raw": raw, "proxy": proxy,
                "clock": source, "store": store, "journal": journal,
                "coordinator": coordinator, "request": request, "anchor": anchor,
                "label": label}
        try:
            yield data
        finally:
            raw.close()


def query(data, sql):
    observer = open_db(data["path"])
    try:
        return observer.execute(sql).fetchall()
    finally:
        observer.close()


def response(data, scope):
    data["raw"].execute("UPDATE slots SET generation=2")
    data["raw"].execute("UPDATE requests SET state='completed',response=?", (EXACT_WIRE.decode(),))
    scope.bind_response(EXACT_WIRE)


def observe(data, error, **extra):
    row = {"case": data["label"], "implementation": "current-repository",
           "exception": None if error is None else type(error).__name__,
           "exception_code": None if error is None else getattr(error, "code", None),
           "store_unusable": bool(getattr(data["store"], "_transaction_unknown", False)),
           "generation": query(data, "SELECT generation FROM slots")[0][0],
           "request": list(query(data, "SELECT state,response FROM requests")[0]),
           "intent_count": query(data, "SELECT COUNT(*) FROM context_clock_observations")[0][0],
           "atomic_record": query(data, "SELECT state,reason FROM context_clock_atomic_scopes")[0],
           "provider_calls": data["clock"].samples, "sql_events": data["proxy"].events,
           **extra}
    OBSERVATIONS.append(row)
    return row


class V2CounterexampleTests(unittest.TestCase):
    def assert_incomplete(self, row):
        self.assertEqual((row["generation"], row["request"], row["intent_count"], tuple(row["atomic_record"])),
                         (1, ["running", None], 1, ("intent", None)))
        self.assertFalse(row["store_unusable"])

    def run_caught_sample(self, error_type):
        for module in (atomic,):
            with self.subTest(module=module.__name__), fixture(module, "caught-sample-" + error_type.__name__) as data:
                error, caught = None, []
                try:
                    with data["coordinator"].effect(data["request"]) as scope:
                        def fail_once(number):
                            if number == 2:
                                raise error_type("interrupted inner sample")
                        data["clock"].hook = fail_once
                        try:
                            scope.remaining_ms(ID, SHA)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                        data["clock"].hook = None
                        # Try both re-sampling and binding/normal completion.
                        try:
                            scope.remaining_ms(ID, SHA)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                        try:
                            response(data, scope)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                except BaseException as outer:
                    error = outer
                row = observe(data, error, caught=caught)
                self.assertIsInstance(error, atomic.AtomicClockIncomplete)
                self.assert_incomplete(row)
                self.assertEqual(row["provider_calls"], 2)

    def test_caught_keyboardinterrupt_keeps_intent(self):
        self.run_caught_sample(KeyboardInterrupt)

    def test_caught_systemexit_keeps_intent(self):
        self.run_caught_sample(SystemExit)

    def test_reentrant_provider_cannot_clear_an_inflight_sample(self):
        for module in (atomic,):
            with self.subTest(module=module.__name__), fixture(module, "reentrant-sampling") as data:
                error, caught = None, []
                try:
                    with data["coordinator"].effect(data["request"]) as scope:
                        def recurse_once(number):
                            if number == 2:
                                scope.remaining_ns(ID, SHA)
                        data["clock"].hook = recurse_once
                        try:
                            scope.remaining_ms(ID, SHA)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                        data["clock"].hook = None
                        try:
                            response(data, scope)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                except BaseException as outer:
                    error = outer
                row = observe(data, error, caught=caught)
                self.assertIsInstance(error, atomic.AtomicClockIncomplete)
                self.assert_incomplete(row)
                self.assertEqual(row["provider_calls"], 2)

    def test_caught_ack_failure_cannot_issue_a_second_ack(self):
        for error_type in (ValueError, KeyboardInterrupt):
            for module in (atomic,):
                with self.subTest(module=module.__name__, error=error_type.__name__), fixture(
                        module, "caught-ACK-retry-" + error_type.__name__, ack=True) as data:
                    error, callbacks, caught = None, [], []
                    try:
                        with data["coordinator"].effect(data["request"]) as scope:
                            response(data, scope)
                            def first():
                                callbacks.append("may-have-advanced")
                                raise error_type("after fixed protocol advancement")
                            for callback in (first, lambda: callbacks.append("second-ACK")):
                                try:
                                    scope.acknowledge_inline(callback)
                                except BaseException as inner:
                                    caught.append(type(inner).__name__)
                    except BaseException as outer:
                        error = outer
                    row = observe(data, error, callback_events=callbacks, caught=caught)
                    self.assertIsInstance(error, atomic.AtomicClockIncomplete)
                    self.assertEqual(callbacks, ["may-have-advanced"])
                    self.assert_incomplete(row)

    def test_unknown_ack_dominates_later_deadline_or_domain_refusal(self):
        for later in ("deadline", "domain"):
            for module in (atomic,):
                with self.subTest(module=module.__name__, later=later), fixture(module, "unknown-ACK-then-" + later, ack=True) as data:
                    error, callbacks, caught = None, [], []
                    try:
                        with data["coordinator"].effect(data["request"]) as scope:
                            response(data, scope)
                            def ack():
                                callbacks.append("may-have-advanced")
                                raise ValueError("unknown ACK completion")
                            try:
                                scope.acknowledge_inline(ack)
                            except BaseException as inner:
                                caught.append(type(inner).__name__)
                            if later == "deadline":
                                data["clock"].ticks = data["anchor"].deadline_ns
                            else:
                                data["clock"].domain = "later-different-domain"
                            try:
                                scope.remaining_ns(ID, SHA)
                            except BaseException as inner:
                                caught.append(type(inner).__name__)
                    except BaseException as outer:
                        error = outer
                    row = observe(data, error, callback_events=callbacks, caught=caught)
                    self.assertIsInstance(error, atomic.AtomicClockIncomplete)
                    self.assert_incomplete(row)
                    self.assertEqual(row["provider_calls"], 1)

    def test_reentrant_ack_cannot_be_caught_and_committed(self):
        for module in (atomic,):
            with self.subTest(module=module.__name__), fixture(module, "reentrant-ACK", ack=True) as data:
                error, callbacks, caught = None, [], []
                try:
                    with data["coordinator"].effect(data["request"]) as scope:
                        response(data, scope)
                        def outer_ack():
                            callbacks.append("outer-ACK")
                            try:
                                scope.acknowledge_inline(lambda: callbacks.append("inner-ACK"))
                            except BaseException as inner:
                                caught.append(type(inner).__name__)
                        try:
                            scope.acknowledge_inline(outer_ack)
                        except BaseException as inner:
                            caught.append(type(inner).__name__)
                except BaseException as outer:
                    error = outer
                row = observe(data, error, callback_events=callbacks, caught=caught)
                self.assertIsInstance(error, atomic.AtomicClockIncomplete)
                self.assertEqual(callbacks, ["outer-ACK"])
                self.assert_incomplete(row)

    def test_lost_transaction_on_every_exceptional_body_and_ack_exit(self):
        for site in ("body", "ACK"):
            for replacement in (False, True):
                for error_type in (ValueError, KeyboardInterrupt):
                    for module in (atomic,):
                        label = "lost-boundary-" + site + ("-replacement" if replacement else "-no-TX") + "-" + error_type.__name__
                        with self.subTest(module=module.__name__, label=label), fixture(module, label, ack=site == "ACK") as data:
                            error = None
                            try:
                                with data["coordinator"].effect(data["request"]) as scope:
                                    response(data, scope)
                                    def lose_and_raise():
                                        data["raw"].execute("COMMIT")
                                        if replacement:
                                            data["raw"].execute("BEGIN IMMEDIATE")
                                        raise error_type("body left the original transaction")
                                    if site == "ACK":
                                        scope.acknowledge_inline(lose_and_raise)
                                    else:
                                        lose_and_raise()
                            except BaseException as outer:
                                error = outer
                            row = observe(data, error)
                            # Early COMMIT is not undone by the repair.
                            self.assertEqual((row["generation"], row["request"]), (2, ["completed", EXACT_WIRE.decode()]))
                            finalizer_wrote = False
                            try:
                                data["store"]._require_transaction_connection()
                                data["proxy"].execute("UPDATE requests SET response='unconfirmed-error-overwrite'")
                                finalizer_wrote = True
                            except AgentStoreTransactionUnknown:
                                pass
                            row["guarded_data_finalizer_wrote"] = finalizer_wrote
                            self.assertIsInstance(error, AgentStoreTransactionUnknown)
                            self.assertTrue(row["store_unusable"])
                            self.assertTrue(data["journal"]._connection_broken)
                            self.assertFalse(finalizer_wrote)

    def test_valid_marker_is_checked_before_known_body_rollback(self):
        with fixture(atomic, "known-rollback-marker-order") as data:
            error = None
            try:
                with data["coordinator"].effect(data["request"]) as scope:
                    response(data, scope)
                    raise ValueError("ordinary known data rejection")
            except BaseException as outer:
                error = outer
            row = observe(data, error)
            self.assertIsInstance(error, atomic.AtomicClockIncomplete)
            self.assert_incomplete(row)
            sql = [item[0] for item in data["proxy"].events]
            marker = next(i for i, s in enumerate(sql) if s.startswith("ROLLBACK TO SAVEPOINT CLOCK_ATOMIC_"))
            self.assertLess(marker, sql.index("ROLLBACK"))

    def test_completion_sql_failure_uses_rearmed_marker_without_false_poison(self):
        with fixture(atomic, "failure-after-normal-marker-check") as data:
            original_execute = data["proxy"].execute
            def execute(sql, parameters=()):
                result = original_execute(sql, parameters)
                if "SET state='committed',final_sample_ns=" in sql:
                    raise ValueError("injected after completion row UPDATE")
                return result
            data["proxy"].execute = execute
            error = None
            try:
                with data["coordinator"].effect(data["request"]) as scope:
                    response(data, scope)
            except BaseException as outer:
                error = outer
            row = observe(data, error)
            self.assertIsInstance(error, atomic.AtomicClockIncomplete)
            self.assert_incomplete(row)
            sql = [item[0] for item in data["proxy"].events]
            self.assertEqual(sum(s.startswith("SAVEPOINT CLOCK_ATOMIC_") for s in sql), 2)
            self.assertTrue(any(s.startswith("ROLLBACK TO SAVEPOINT CLOCK_ATOMIC_") for s in sql))

    def test_interrupted_exception_marker_probe_poisons_instead_of_assuming_rollback(self):
        with fixture(atomic, "interrupted-marker-probe") as data:
            original_execute = data["proxy"].execute
            def execute(sql, parameters=()):
                result = original_execute(sql, parameters)
                if sql.startswith("ROLLBACK TO SAVEPOINT "):
                    raise KeyboardInterrupt("marker proof interrupted after SQLite returned")
                return result
            data["proxy"].execute = execute
            error = None
            try:
                with data["coordinator"].effect(data["request"]) as scope:
                    response(data, scope)
                    raise ValueError("ordinary body failure")
            except BaseException as outer:
                error = outer
            row = observe(data, error)
            self.assertIsInstance(error, AgentStoreTransactionUnknown)
            self.assertTrue(row["store_unusable"])
            self.assertEqual((row["generation"], row["intent_count"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
