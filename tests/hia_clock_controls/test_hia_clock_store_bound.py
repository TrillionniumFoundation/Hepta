"""Ordinary v3 clock operations delegated to exact Store v2 transactions."""
from pathlib import Path
import sqlite3
import tempfile
import unittest

if __package__:
    from ._hia_clock_atomic_fixture import (
        clock, atomic, StoreFixture, FaultConnection, DataClock, open_db,
        AgentStoreTransactionUnknown, BASE_SCHEMA, ID, SHA, MS, inject,
    )
else:
    from _hia_clock_atomic_fixture import (
        clock, atomic, StoreFixture, FaultConnection, DataClock, open_db,
        AgentStoreTransactionUnknown, BASE_SCHEMA, ID, SHA, MS, inject,
    )


class StoreBoundClockTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "ordinary.sqlite3"
        self.raw = open_db(self.path)
        self.raw.executescript(BASE_SCHEMA)
        self.proxy = FaultConnection(self.raw)
        self.store = StoreFixture(self.proxy)
        self.source = DataClock()
        self.journal = atomic.StoreBoundClockJournal(self.store, self.source)
        self.anchor = clock.ContextAnchor.freeze(ID, SHA, 100, self.source.sample())
        self.proxy.reset()
        self.source.samples = 0

    def tearDown(self):
        self.raw.close()
        self.directory.cleanup()

    def prepare_ready(self):
        self.journal.reserve_pending(self.anchor, "{}")
        self.assertFalse(self.raw.in_transaction)
        # Fixed SQL budget data only; no execution-budget producer is run.
        self.raw.execute("INSERT INTO execution_budgets VALUES(?,'0',NULL)", (ID,))
        self.journal.make_ready(ID, SHA)
        self.proxy.reset()
        self.source.samples = 0

    def fresh_rows(self, sql):
        db = open_db(self.path)
        try:
            return db.execute(sql).fetchall()
        finally:
            db.close()

    def assert_poisoned(self):
        self.assertTrue(self.store._transaction_unknown)
        self.assertTrue(self.journal._connection_broken)
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.store._require_transaction_connection()
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.journal.remaining_ms(ID, SHA)

    def test_original_three_phase_admission_and_remaining_use_store_transactions(self):
        self.journal.reserve_pending(self.anchor, "{}")
        self.assertEqual(self.proxy.counts["COMMIT"], 1)
        self.assertFalse(self.raw.in_transaction)
        self.raw.execute("INSERT INTO execution_budgets VALUES(?,'0',NULL)", (ID,))
        self.source.ticks += 10 * MS
        self.journal.make_ready(ID, SHA)
        self.assertEqual(self.proxy.counts["COMMIT"], 3)
        self.source.ticks += 20 * MS
        self.assertEqual(self.journal.remaining_ms(ID, SHA), 70)
        self.assertEqual((self.proxy.counts["BEGIN IMMEDIATE"], self.proxy.counts["COMMIT"]), (5, 5))
        self.assertEqual(self.journal._bound(ID, SHA)[0], self.anchor)
        with self.store.transaction():
            with self.assertRaises(clock.ContextClockRejected) as caught:
                self.journal.remaining_ms(ID, SHA)
            self.assertEqual(caught.exception.code, "E_HIA_CLOCK_TRANSACTION")

    def test_ordinary_claim_commit_before_persistence_poisoned_without_sampling(self):
        self.prepare_ready()
        self.proxy.hooks[("COMMIT", 1, "before")] = inject(sqlite3.OperationalError("claim before"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.journal.remaining_ms(ID, SHA)
        self.assert_poisoned()
        self.assertEqual(self.source.samples, 0)
        self.assertEqual(self.fresh_rows("SELECT COUNT(*) FROM context_clock_observations"), [(0,)])

    def test_ordinary_claim_commit_after_persistence_retains_intent_and_guard(self):
        self.prepare_ready()
        self.proxy.hooks[("COMMIT", 1, "after")] = inject(sqlite3.OperationalError("claim after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.journal.remaining_ms(ID, SHA)
        self.assert_poisoned()
        self.assertEqual(self.source.samples, 0)
        self.assertEqual(self.fresh_rows("SELECT COUNT(*) FROM context_clock_observations"), [(1,)])

    def test_ordinary_observation_commit_after_persistence_is_not_domain_error(self):
        self.prepare_ready()
        self.source.ticks += 20 * MS
        self.proxy.hooks[("COMMIT", 2, "after")] = inject(sqlite3.OperationalError("observation after"))
        with self.assertRaises(AgentStoreTransactionUnknown) as caught:
            self.journal.remaining_ms(ID, SHA)
        self.assertNotIsInstance(caught.exception, ValueError)
        self.assert_poisoned()
        self.assertEqual(self.fresh_rows("SELECT last_sample_ns FROM context_clock_anchors"), [(str(self.source.ticks),)])
        self.assertEqual(self.fresh_rows("SELECT COUNT(*) FROM context_clock_observations"), [(0,)])

    def test_ordinary_fence_commit_before_persistence_cannot_escape_store_guard(self):
        self.prepare_ready()
        self.source.domain = "wrong-domain"
        self.proxy.hooks[("COMMIT", 2, "before")] = inject(sqlite3.OperationalError("fence before"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.journal.remaining_ms(ID, SHA)
        self.assert_poisoned()
        self.assertEqual(self.fresh_rows("SELECT COUNT(*) FROM context_clock_observations"), [(1,)])
        self.assertEqual(self.fresh_rows("SELECT state FROM context_clock_anchors"), [("ready",)])

    def test_ordinary_reservation_commit_after_persistence_leaves_pending_and_guard(self):
        self.proxy.hooks[("COMMIT", 1, "after")] = inject(sqlite3.OperationalError("reserve after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.journal.reserve_pending(self.anchor, "{}")
        self.assert_poisoned()
        self.assertEqual(self.fresh_rows("SELECT state FROM context_clock_anchors"), [("pending",)])
        self.assertEqual(self.fresh_rows("SELECT COUNT(*) FROM execution_budgets"), [(0,)])

    def test_schema_commit_unknown_poisoned_even_if_all_ddl_persisted(self):
        self.proxy.hooks[("COMMIT", 1, "after")] = inject(sqlite3.OperationalError("schema after"))
        with self.assertRaises(AgentStoreTransactionUnknown):
            atomic.StoreBoundClockJournal(self.store, self.source)
        self.assertTrue(self.store._transaction_unknown)
        with self.assertRaises(AgentStoreTransactionUnknown):
            self.store._require_transaction_connection()
        self.assertEqual(self.source.samples, 0)


if __name__ == "__main__":
    unittest.main()
