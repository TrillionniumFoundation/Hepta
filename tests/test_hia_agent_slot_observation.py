"""Slot observations stay on one SQLite view across concurrent publications."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentStore, wire


class SlotObservationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-slot-observation-")
        self.addCleanup(temporary.cleanup)
        self.service = HIAAgentService(Path(temporary.name) / "state")
        self.addCleanup(self.service.close)
        self.peer = AgentStore(self.service.store.root)
        self.addCleanup(self.peer.close)
        self.before = {"id": "before", "sha256": "0" * 64,
                       "uri": "hia://artifacts/before"}
        self.after = {"id": "after", "sha256": "1" * 64,
                      "uri": "hia://artifacts/after"}
        with self.peer.transaction():
            self.peer.db.execute("INSERT INTO slots VALUES (?,?,?,?,?)",
                ("live", "context-before", "0", "0", "fixed-abi"))
            for generation, artifact in (("0", self.before), ("1", self.after)):
                self.peer.db.execute("INSERT INTO versions VALUES (?,?,?)",
                    ("live", generation, wire(artifact).decode()))

    def test_snapshot_keeps_generation_and_leases_from_one_wal_view(self):
        # A real independent connection commits between the first and second
        # production SELECTs. The old autocommit path combines generation 0
        # with generation 1's lease, a state which never existed in the journal.
        committed, errors = [], []

        def publish_between_reads(statement):
            if not statement.startswith("SELECT artifact FROM versions") or committed or errors:
                return
            try:
                with self.peer.transaction():
                    self.peer.db.execute(
                        "UPDATE slots SET generation='1',epoch='1',context_id='context-after' WHERE name='live'")
                    self.peer.db.execute("INSERT INTO leases VALUES (?,?,?,?,?)",
                        ("new-lease", "live", "1", wire(self.after).decode(), 1))
                committed.append(True)
            except BaseException as error:
                errors.append(error)

        self.peer.db.execute("PRAGMA busy_timeout=250")
        self.service.store.db.set_trace_callback(publish_between_reads)
        try:
            observed = self.service.inspect_slot("live")
        finally:
            self.service.store.db.set_trace_callback(None)
        self.assertEqual(errors, [])
        self.assertEqual(committed, [True])
        self.assertEqual(observed["current"], {"generation": "0", "epoch": "0"})
        self.assertEqual(observed["context"], "context-before")
        self.assertEqual(observed["active_artifact"], self.before)
        self.assertEqual(observed["in_flight_leases"], 0)
        current = self.service.inspect_slot("live")
        self.assertEqual(current["current"], {"generation": "1", "epoch": "1"})
        self.assertEqual(current["context"], "context-after")
        self.assertEqual(current["active_artifact"], self.after)
        self.assertEqual(current["in_flight_leases"], 1)

    def test_existing_transaction_is_retained_and_not_committed(self):
        with self.service.store.transaction():
            self.service.store.db.execute("UPDATE slots SET epoch='7' WHERE name='live'")
            observed = self.service.inspect_slot("live")
            self.assertEqual(observed["current"]["epoch"], "7")
            self.assertTrue(self.service.store.db.in_transaction)
            # A local observation must not commit the caller's pending change.
            self.assertEqual(self.peer.db.execute(
                "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "0")
        self.assertEqual(self.peer.db.execute(
            "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "7")

    def test_snapshot_failure_releases_its_transaction(self):
        with patch.object(self.service, "_slot_snapshot", side_effect=RuntimeError("read failed")):
            with self.assertRaisesRegex(RuntimeError, "read failed"):
                self.service.inspect_slot("live")
        self.assertFalse(self.service.store.db.in_transaction)
        with self.service.store.transaction():
            self.service.store.db.execute("UPDATE slots SET epoch='2' WHERE name='live'")
        self.assertEqual(self.service.inspect_slot("live")["current"]["epoch"], "2")

    def test_snapshot_failure_does_not_rollback_callers_transaction(self):
        with self.service.store.transaction():
            self.service.store.db.execute("UPDATE slots SET epoch='3' WHERE name='live'")
            with patch.object(self.service, "_slot_snapshot", side_effect=RuntimeError("read failed")):
                with self.assertRaisesRegex(RuntimeError, "read failed"):
                    self.service.inspect_slot("live")
            self.assertTrue(self.service.store.db.in_transaction)
            self.assertEqual(self.service.store.db.execute(
                "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "3")
        self.assertEqual(self.peer.db.execute(
            "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "3")

    def test_missing_slot_observation_leaves_no_transaction_or_rows(self):
        before = self.service.store.db.total_changes
        observed = self.service.inspect_slot("absent")
        self.assertEqual(observed["current"], {"generation": "0", "epoch": "0"})
        self.assertIsNone(observed["active_artifact"])
        self.assertEqual(observed["in_flight_leases"], 0)
        self.assertFalse(observed["snapshot_is_adoption_authority"])
        self.assertFalse(self.service.store.db.in_transaction)
        self.assertEqual(self.service.store.db.total_changes, before)


if __name__ == "__main__":
    unittest.main()
