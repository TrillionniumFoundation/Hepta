"""Concurrent first-open regressions for the AgentStore journal."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from hepta import hia_agent_store as store


class JournalStartupTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.database = self.root / "state.sqlite3"

    def test_busy_first_open_retries_only_the_pragma(self):
        with closing(sqlite3.connect(self.database, isolation_level=None)) as blocker:
            blocker.execute("BEGIN IMMEDIATE")
            # The lock is real. Release it on the first backoff without relying on scheduler timing.
            with patch.object(store.time, "sleep", side_effect=lambda _: blocker.rollback()) as wait:
                with closing(store.AgentStore(self.root)) as agent:
                    wait.assert_called_once()
                    self.assertEqual(agent.db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
                    self.assertEqual(agent.db.execute("PRAGMA synchronous").fetchone()[0], 2)
                    self.assertEqual(agent.db.execute("PRAGMA busy_timeout").fetchone()[0], 10000)
                    self.assertEqual(agent.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0], 0)

    def test_persistent_busy_preserves_error_and_closes_connection(self):
        with closing(sqlite3.connect(self.database, isolation_level=None)) as blocker:
            blocker.execute("BEGIN IMMEDIATE")
            attempt = sqlite3.connect(self.database, timeout=0, isolation_level=None)
            with patch.object(store.sqlite3, "connect", return_value=attempt), \
                    patch.object(store.time, "monotonic", side_effect=[0, 0, 10]), \
                    patch.object(store.time, "sleep") as wait:
                with self.assertRaises(sqlite3.OperationalError) as raised:
                    store.AgentStore(self.root)
            wait.assert_called_once()
            self.assertEqual(raised.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
            with self.assertRaises(sqlite3.ProgrammingError):
                attempt.execute("SELECT 1")
            blocker.rollback()
            self.assertEqual(blocker.execute("SELECT count(*) FROM sqlite_master").fetchone()[0], 0)

    def test_racing_wal_recovery_is_bounded(self):
        busy = sqlite3.OperationalError("database is locked")
        busy.sqlite_errorcode = sqlite3.SQLITE_BUSY_RECOVERY
        cursor = Mock()
        cursor.fetchone.return_value = ("wal",)
        db = Mock()
        db.execute.side_effect = [busy, busy, cursor, None]
        with patch.object(store.time, "sleep") as wait:
            store._enable_wal(db)
        self.assertEqual(wait.call_count, 2)
        self.assertEqual([c.args[0] for c in db.execute.call_args_list],
                         ["PRAGMA journal_mode=WAL"] * 3 + ["PRAGMA busy_timeout=10000"])

    def test_other_failures_never_retry(self):
        for code in (sqlite3.SQLITE_BUSY_SNAPSHOT, sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_IOERR,
                     sqlite3.SQLITE_CORRUPT, None):
            with self.subTest(code=code):
                error = sqlite3.OperationalError("database is locked")
                if code is not None:
                    error.sqlite_errorcode = code
                db = Mock()
                db.execute.side_effect = error
                with patch.object(store.time, "sleep") as wait:
                    with self.assertRaises(sqlite3.OperationalError) as raised:
                        store._enable_wal(db)
                self.assertIs(raised.exception, error)
                db.execute.assert_called_once_with("PRAGMA journal_mode=WAL")
                wait.assert_not_called()

    def test_journal_downgrade_fails_closed(self):
        with closing(sqlite3.connect(":memory:")) as db:
            with self.assertRaises(store.AgentRejected) as raised:
                store._enable_wal(db)
        self.assertEqual(raised.exception.code, "E_HIA_STORE")

    def test_complete_schema_reopens_during_write_without_taking_lock(self):
        with closing(store.AgentStore(self.root)) as writer:
            writer.db.execute("INSERT INTO requests VALUES ('key', 'digest', 'tool', 'intent', NULL, '1')")
            with writer.transaction():
                writer.db.execute("UPDATE requests SET state='uncommitted'")
                reader = sqlite3.connect(self.database, isolation_level=None, timeout=0)
                trace = []
                reader.set_trace_callback(trace.append)
                with patch.object(store.sqlite3, "connect", return_value=reader), \
                        closing(store.AgentStore(self.root)) as reopened:
                    self.assertEqual(reopened.db.execute("SELECT state FROM requests").fetchone()[0], "intent")
                    self.assertEqual(reopened.db.execute("PRAGMA busy_timeout").fetchone()[0], 10000)
                    self.assertFalse(reopened.db.in_transaction)
                self.assertFalse(any(s.strip().upper().startswith(("BEGIN", "CREATE")) for s in trace))

    def test_partial_schema_repairs_in_one_writer_transaction(self):
        with closing(store.AgentStore(self.root)) as agent:
            agent.db.execute("INSERT INTO requests VALUES ('key', 'digest', 'tool', 'intent', NULL, '1')")
            # The number of tables is unchanged, only their names differ.
            agent.db.execute("DROP TABLE execution_budgets")
            agent.db.execute("CREATE TABLE other (id INTEGER)")
        attempt = sqlite3.connect(self.database, isolation_level=None, timeout=0)
        trace = []
        attempt.set_trace_callback(trace.append)
        with patch.object(store.sqlite3, "connect", return_value=attempt), \
                closing(store.AgentStore(self.root)) as reopened:
            self.assertFalse(reopened.db.in_transaction)
            self.assertEqual(reopened.db.execute("SELECT state FROM requests").fetchone()[0], "intent")
            self.assertEqual(reopened.db.execute("SELECT COUNT(*) FROM execution_budgets").fetchone()[0], 0)
            tables = {r[0] for r in reopened.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(tables - {"sqlite_sequence", "other"}, store._STORE_TABLES)
        statements = [s.strip().upper().rstrip(";") for s in trace]
        writes = [s for s in statements if s.startswith(("BEGIN", "CREATE", "COMMIT", "ROLLBACK"))]
        self.assertEqual(writes[0], "BEGIN IMMEDIATE")
        self.assertEqual(writes[-1], "COMMIT")
        self.assertEqual(len(writes), len(store._STORE_TABLES) + 2)
        self.assertTrue(all(s.startswith("CREATE TABLE IF NOT EXISTS") for s in writes[1:-1]))

    def test_failed_ddl_rolls_back_all_new_tables_and_closes(self):
        attempt = sqlite3.connect(self.database, isolation_level=None, timeout=0)
        seen = []

        def deny_last_table(op, name, *unused):
            if op == sqlite3.SQLITE_CREATE_TABLE:
                seen.append(name)
                if name == "execution_budgets":
                    return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        attempt.set_authorizer(deny_last_table)
        with patch.object(store.sqlite3, "connect", return_value=attempt):
            with self.assertRaises(sqlite3.DatabaseError) as raised:
                store.AgentStore(self.root)
        self.assertEqual(raised.exception.sqlite_errorcode, sqlite3.SQLITE_AUTH)
        self.assertIn("requests", seen)
        self.assertEqual(seen.count("execution_budgets"), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            attempt.execute("SELECT 1")
        with closing(sqlite3.connect(self.database, timeout=0)) as check:
            self.assertEqual(check.execute("SELECT count(*) FROM sqlite_master").fetchone()[0], 0)
            check.execute("BEGIN IMMEDIATE")
            check.rollback()

    def test_failure_before_wal_closes_and_preserves_original_exception(self):
        attempt = sqlite3.connect(self.database, isolation_level=None, timeout=0)
        failure = PermissionError("mode")
        with patch.object(store.sqlite3, "connect", return_value=attempt), \
                patch.object(store.os, "chmod", side_effect=failure):
            with self.assertRaises(PermissionError) as raised:
                store.AgentStore(self.root)
        self.assertIs(raised.exception, failure)
        with self.assertRaises(sqlite3.ProgrammingError):
            attempt.execute("SELECT 1")

    def test_four_openers_preserve_committed_intent(self):
        gate = threading.Barrier(4, timeout=20)

        def open_and_read(_):
            gate.wait()
            with closing(store.AgentStore(self.root)) as agent:
                return (agent.database_identity, agent.db.execute("PRAGMA journal_mode").fetchone()[0],
                        agent.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0])

        with ThreadPoolExecutor(max_workers=4) as pool:
            first = list(pool.map(open_and_read, range(4)))
            self.assertEqual(first, [(first[0][0], "wal", 0)] * 4)
            with closing(store.AgentStore(self.root)) as agent, agent.transaction():
                agent.db.execute("INSERT INTO requests VALUES ('key', 'digest', 'tool', 'intent', NULL, '1')")
            second = list(pool.map(open_and_read, range(4)))
            self.assertEqual(second, [(first[0][0], "wal", 1)] * 4)
        with closing(store.AgentStore(self.root)) as agent:
            self.assertEqual(tuple(agent.db.execute("SELECT * FROM requests").fetchone()),
                             ("key", "digest", "tool", "intent", None, "1"))
            self.assertEqual(agent.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")


if __name__ == "__main__":
    unittest.main()
