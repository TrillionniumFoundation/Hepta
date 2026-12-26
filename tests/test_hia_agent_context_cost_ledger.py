"""Bounded accounting keeps a context's own costs visible after long discovery history."""
from copy import deepcopy
import json
import sqlite3
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_contract import COST_POLICY_SCHEMA, validate


class ContextCostLedgerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE costs (
            sequence INTEGER PRIMARY KEY AUTOINCREMENT, context_id TEXT,
            tool TEXT NOT NULL, request_id TEXT NOT NULL, wall_ns TEXT NOT NULL,
            status TEXT NOT NULL, details TEXT NOT NULL
        )""")
        self.addCleanup(self.db.close)
        self.policy_ref = {"id": "policy", "sha256": "0" * 64, "uri": "hia://test/policy"}
        self.policy = {
            "schema": "hepta.hia.agent.cost-policy.v1",
            "external_costs": {"model_wall_ns": "0", "model_tokens": 0, "discovery_wall_ns": "0"},
            "external_costs_complete": False,
            "expected_invocations": "100",
        }
        validate(self.policy, COST_POLICY_SCHEMA, "cost_policy fixture")
        self.context = {
            "ref": {"id": "ctx-current", "sha256": "1" * 64},
            "budget": {"cost_policy": self.policy_ref},
        }
        def get_json(ref):
            self.assertEqual(ref, self.policy_ref)
            return deepcopy(self.policy), {}
        self.service = SimpleNamespace(store=SimpleNamespace(db=self.db, get_json=get_json))

    def add(self, context_id, count, wall_ns, *, status="completed", tool="hia_read"):
        self.db.executemany(
            "INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)",
            ((context_id, tool, "r-" + str(index), str(wall_ns), status,
              json.dumps({"error": "fixture" if status == "rejected" else None, "replayed": False}))
             for index in range(count)),
        )

    def ledger(self):
        return HIAAgentService._cost_ledger(self.service, self.context, 31, 17)

    def test_earlier_unscoped_history_cannot_hide_current_failed_or_successful_attempts(self):
        self.add(None, 10001, 2)
        self.add("ctx-current", 1, 7, status="rejected", tool="hia_verify")
        self.add("ctx-current", 1, 11, tool="hia_emit")
        report = self.ledger()
        current = [entry for entry in report["entries"] if entry["context_id"] == "ctx-current"]
        self.assertEqual([(entry["status"], entry["wall_ns"]) for entry in current],
                         [("rejected", "7"), ("completed", "11")])
        self.assertEqual(report["context_tool_wall_ns_before_evaluation"], "18")
        self.assertTrue(report["context_tool_wall_ns_complete"])
        self.assertFalse(report["context_entries_truncated"])
        self.assertTrue(report["entries_truncated"])
        self.assertTrue(report["unattributed_entries_truncated"])
        self.assertFalse(report["unattributed_discovery_artifact_read_wall_ns_complete"])
        self.assertEqual(len(report["entries"]), 10000)
        self.assertEqual(report["unattributed_discovery_artifact_read_wall_ns"], str(9998 * 2))
        self.assertEqual([entry["sequence"] for entry in report["entries"]],
                         sorted(entry["sequence"] for entry in report["entries"]))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM costs").fetchone()[0], 10003)

    def test_context_overflow_is_explicit_and_report_remains_bounded(self):
        self.add(None, 1, 97)
        self.add("ctx-current", 10001, 3, tool="hia_verify")
        report = self.ledger()
        self.assertEqual(len(report["entries"]), 10000)
        self.assertTrue(all(entry["context_id"] == "ctx-current" for entry in report["entries"]))
        self.assertEqual(report["context_tool_wall_ns_before_evaluation"], "30000")
        self.assertTrue(report["context_entries_truncated"])
        self.assertFalse(report["context_tool_wall_ns_complete"])
        self.assertTrue(report["unattributed_entries_truncated"])
        self.assertEqual(report["unattributed_discovery_artifact_read_wall_ns"], "0")
        self.assertFalse(report["unattributed_discovery_artifact_read_wall_ns_complete"])
        self.assertFalse(report["full_search_cost_complete"])
        self.assertFalse(report["net_optimization_benefit_proved"])

    def test_complete_categories_preserve_exact_large_integer_totals(self):
        self.add(None, 1, 5)
        self.add("ctx-current", 2, 2 ** 63 + 1)
        self.add("ctx-other", 1, 999999999999999999999)
        report = self.ledger()
        self.assertEqual(report["context_tool_wall_ns_before_evaluation"], str(2 ** 64 + 2))
        self.assertEqual(report["unattributed_discovery_artifact_read_wall_ns"], "5")
        self.assertEqual(len(report["entries"]), 3)
        self.assertFalse(report["entries_truncated"])
        self.assertTrue(report["context_tool_wall_ns_complete"])
        self.assertTrue(report["unattributed_discovery_artifact_read_wall_ns_complete"])
        self.assertNotIn("ctx-other", [entry["context_id"] for entry in report["entries"]])
        self.assertEqual(report["evaluation_wall_ns_through_report"], "31")
        self.assertEqual(report["native_child_wall_ns"], "17")

    def test_exact_capacity_without_other_categories_is_complete(self):
        self.add("ctx-current", 10000, 1)
        report = self.ledger()
        self.assertEqual(len(report["entries"]), 10000)
        self.assertFalse(report["entries_truncated"])
        self.assertFalse(report["context_entries_truncated"])
        self.assertFalse(report["unattributed_entries_truncated"])
        self.assertTrue(report["context_tool_wall_ns_complete"])
        self.assertTrue(report["unattributed_discovery_artifact_read_wall_ns_complete"])

    def test_context_and_unscoped_rows_share_one_snapshot_during_wal_append(self):
        # Commit on a second connection after this reader starts fetching.
        # Two independent SELECTs would mix old context and new unscoped costs.
        with tempfile.TemporaryDirectory(prefix="hia-cost-snapshot-") as folder:
            database = Path(folder) / "costs.sqlite"
            reader = sqlite3.connect(database, isolation_level=None)
            writer = None
            try:
                self.db.backup(reader)
                self.assertEqual(reader.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
                insert = ("INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) "
                          "VALUES (?,?,?,?,?,?)")
                reader.executemany(insert, [
                    ("ctx-current", "hia_verify", "old-context", "5", "completed", "{}"),
                    (None, "hia_read", "old-unscoped", "3", "completed", "{}"),
                ])
                writer = sqlite3.connect(database, isolation_level=None)
                appended = []
                def row_factory(cursor, row):
                    if not appended:
                        writer.execute("BEGIN IMMEDIATE")
                        writer.executemany(insert, [
                            ("ctx-current", "hia_verify", "new-context", "7", "completed", "{}"),
                            (None, "hia_read", "new-unscoped", "11", "completed", "{}"),
                        ])
                        writer.execute("COMMIT")
                        appended.append(True)
                    return sqlite3.Row(cursor, row)
                reader.row_factory = row_factory
                self.service.store.db = reader
                report = self.ledger()
                self.assertEqual(appended, [True])
                self.assertEqual([row["request_id"] for row in report["entries"]],
                                 ["old-context", "old-unscoped"])
                self.assertEqual(report["context_tool_wall_ns_before_evaluation"], "5")
                self.assertEqual(report["unattributed_discovery_artifact_read_wall_ns"], "3")
                self.assertTrue(report["context_tool_wall_ns_complete"])
                self.assertTrue(report["unattributed_discovery_artifact_read_wall_ns_complete"])
                following = self.ledger()
                self.assertEqual(len(following["entries"]), 4)
                self.assertEqual(following["context_tool_wall_ns_before_evaluation"], "12")
                self.assertEqual(following["unattributed_discovery_artifact_read_wall_ns"], "14")
            finally:
                self.service.store.db = self.db
                if writer is not None:
                    writer.close()
                reader.close()

    def test_unknown_external_costs_and_absent_records_do_not_become_net_benefit(self):
        report = self.ledger()
        self.assertEqual(report["entries"], [])
        self.assertEqual(report["context_tool_wall_ns_before_evaluation"], "0")
        self.assertEqual(report["unattributed_discovery_artifact_read_wall_ns"], "0")
        self.assertEqual(report["external_costs"],
                         {"model_wall_ns": None, "model_tokens": None, "discovery_wall_ns": None})
        self.assertFalse(report["external_costs_complete"])
        self.assertIsNone(report["adoption_wall_ns"])
        self.assertFalse(report["full_search_cost_complete"])
        self.assertFalse(report["net_optimization_benefit_proved"])
        self.assertEqual(self.policy["external_costs"]["model_wall_ns"], "0")
        self.assertEqual(report["future_execution_count"], "100")


if __name__ == "__main__":
    unittest.main()
