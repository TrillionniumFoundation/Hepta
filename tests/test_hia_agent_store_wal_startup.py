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
