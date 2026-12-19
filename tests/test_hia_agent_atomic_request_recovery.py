"""Original SQLite owner recovery at real commit and response-loss boundaries.

The injected business operation is a SQL probe, not native admission. These
tests qualify the request/transaction owner only; they do not certify an ELF,
a proof profile, a slot adoption or a checkpoint transformation.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_service as service_module
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, digest, wire


class ResponseLost(BaseException):
    pass


class FaultConnection:
    """Forward every SQL operation to the actual SQLite connection."""
    def __init__(self, actual, *, update_failure=None, commit_failure=None,
                 commit_before_failure=False):
        self.actual = actual
        self.update_failure = update_failure
        self.commit_failure = commit_failure
        self.commit_before_failure = commit_before_failure
        self.commits = 0

    def __getattr__(self, name):
        return getattr(self.actual, name)

    def execute(self, sql, *arguments):
        if sql == "COMMIT":
            self.commits += 1
            if self.commits == 2 and self.commit_failure is not None:
                error, self.commit_failure = self.commit_failure, None
                if self.commit_before_failure:
                    self.actual.execute(sql, *arguments)
                raise error("injected second COMMIT acknowledgement loss")
        result = self.actual.execute(sql, *arguments)
        if (sql.startswith("UPDATE requests SET state='completed'")
                and self.update_failure is not None):
            error, self.update_failure = self.update_failure, None
            raise error("injected interruption after terminal UPDATE")
        return result


class AtomicRequestRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        hosted = {key: value for key, value in os.environ.items()
                  if not key.startswith("HEPTA_HIA_")}
        self.stack.enter_context(patch.dict(os.environ, hosted, clear=True))
        self.root = Path(self.stack.enter_context(
            tempfile.TemporaryDirectory(prefix="hia-atomic-recovery-")))
        self.artifact = {"id": "probe-artifact", "sha256": "0" * 64,
                         "uri": "hia://artifacts/probe-artifact"}

    def new_service(self, label):
        service = HIAAgentService(self.root / label)
        self.addCleanup(service.close)
        service.store.db.execute("CREATE TABLE IF NOT EXISTS effect_probe (value TEXT)")
        return service

    def arguments(self, service, key="original"):
        return {"catalog_sha256": service.catalog_sha256, "request_key": key,
                "context": {"id": "context-probe", "sha256": "1" * 64},
                "target_slot": "slot-probe",
                "expected_current": {"generation": "0", "epoch": "0"},
                "retained_generation": "0", "reason": "test original request recovery"}

    def effect(self, service, args):
        service.store.db.execute("INSERT INTO effect_probe VALUES ('effect')")
        return {"target_slot": args["target_slot"],
                "previous": args["expected_current"],
                "current": {"generation": "0", "epoch": "1"},
                "active_artifact": self.artifact,
                "rollback_receipt": self.artifact,
                "future_calls_only": True, "past_effects_reversed": False}

    def call(self, service, args, *, effect=None):
        with patch.object(service, "_context", return_value={}), patch.object(
                service, "_hia_rollback",
                side_effect=(lambda value: self.effect(service, value)) if effect is None else effect):
            return service.call("hia_rollback", args)

    def row(self, service, args):
        key = digest({"tool": "hia_rollback", "key": args["request_key"]})
        row = service.store.db.execute(
            "SELECT * FROM requests WHERE key=?", (key,)).fetchone()
        return None if row is None else dict(row)

    def effects(self, service):
        return [tuple(row) for row in service.store.db.execute("SELECT * FROM effect_probe")]

    def cold_replay(self, service, args):
        restarted = HIAAgentService(service.store.root)
        self.addCleanup(restarted.close)
        with patch.object(restarted, "_context",
                          side_effect=AssertionError("replay re-admitted a context")), patch.object(
                restarted, "_hia_rollback", side_effect=AssertionError("replay repeated an effect")):
            return restarted.call("hia_rollback", deepcopy(args))

    def assert_unknown_original(self, service, args):
        row = self.row(service, args)
        self.assertIsNotNone(row)
        self.assertEqual(row["state"], "running")
        self.assertIsNone(row["response"])
        self.assertFalse(service.store.db.in_transaction)
        self.assertEqual(self.effects(service), [])
        replay = self.cold_replay(service, args)
        self.assertEqual(replay["status"], "rejected", replay)
        self.assertEqual(replay["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(replay["error"]["retry_action"], "observe_original")
        self.assertEqual(self.row(service, args), row)

    def test_response_validation_interruption_cannot_finalize_rolled_back_success(self):
        actual_validate = service_module.validate
        for error in (ResponseLost, KeyboardInterrupt, SystemExit, MemoryError):
            with self.subTest(error=error.__name__):
                service = self.new_service("validation-" + error.__name__)
                args = self.arguments(service)

                def interrupted(value, schema, label="request"):
                    actual_validate(value, schema, label)
                    if label == "result":
                        raise error("injected interruption after successful response validation")

                with patch.object(service_module, "validate", side_effect=interrupted):
                    with self.assertRaises(error):
                        self.call(service, args)
                self.assertEqual(service.store.db.execute(
                    "SELECT COUNT(*) FROM costs").fetchone()[0], 0)
                self.assert_unknown_original(service, args)

    def test_terminal_update_interruption_rolls_back_effect_and_keeps_original_intent(self):
        for error in (ResponseLost, KeyboardInterrupt, SystemExit, MemoryError):
            with self.subTest(error=error.__name__):
                service = self.new_service("update-" + error.__name__)
                args = self.arguments(service)
                service.store.db = FaultConnection(service.store.db, update_failure=error)
                with self.assertRaises(error):
                    self.call(service, args)
                self.assert_unknown_original(service, args)

    def test_domain_commit_failure_rolls_back_open_transaction_without_reissuing(self):
        service = self.new_service("commit-before-domain")
        args = self.arguments(service)
        service.store.db = FaultConnection(
            service.store.db, commit_failure=sqlite3.OperationalError)
        response = self.call(service, args)
        self.assertEqual(response["status"], "rejected", response)
        self.assert_unknown_original(service, args)

    def test_domain_commit_ack_loss_replays_actual_committed_response(self):
        service = self.new_service("commit-after-domain")
        args = self.arguments(service)
        service.store.db = FaultConnection(service.store.db,
            commit_failure=sqlite3.OperationalError, commit_before_failure=True)
        response = self.call(service, args)
        self.assertEqual(response["status"], "rejected", response)
        row = self.row(service, args)
        self.assertEqual(row["state"], "completed")
        self.assertFalse(service.store.db.in_transaction)
        self.assertEqual(self.effects(service), [("effect",)])
        replay = self.cold_replay(service, args)
        self.assertEqual(replay["status"], "completed", replay)
        self.assertEqual(wire(replay).decode(), row["response"])
        self.assertEqual(self.effects(service), [("effect",)])
        self.assertEqual(self.row(service, args), row)

    def test_async_commit_failure_preserves_both_real_commit_outcomes(self):
        for committed in (False, True):
            with self.subTest(committed=committed):
                service = self.new_service("commit-async-" + str(committed))
                args = self.arguments(service)
                service.store.db = FaultConnection(service.store.db,
                    commit_failure=ResponseLost, commit_before_failure=committed)
                with self.assertRaises(ResponseLost):
                    self.call(service, args)
                self.assertFalse(service.store.db.in_transaction)
                if not committed:
                    self.assert_unknown_original(service, args)
                else:
                    row = self.row(service, args)
                    self.assertEqual(row["state"], "completed")
                    self.assertEqual(self.effects(service), [("effect",)])
                    replay = self.cold_replay(service, args)
                    self.assertEqual(wire(replay).decode(), row["response"])
                    self.assertEqual(self.effects(service), [("effect",)])

    def test_domain_body_refusal_rolls_back_and_replays_rejection(self):
        service = self.new_service("domain-body")
        args = self.arguments(service)

        def refuse(value):
            self.effect(service, value)
            raise AgentRejected("E_HIA_PROBE", "injected ordinary business refusal")

        response = self.call(service, args, effect=refuse)
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], "E_HIA_PROBE")
        self.assertEqual(self.effects(service), [])
        row = self.row(service, args)
        self.assertEqual(row["state"], "completed")
        self.assertEqual(self.cold_replay(service, args), response)
        self.assertEqual(self.row(service, args), row)

    def test_error_materialization_interruption_does_not_finalize_old_success(self):
        service = self.new_service("error-materialization")
        args = self.arguments(service)
        actual_validate = service_module.validate

        def reject_output(value, schema, label="request"):
            actual_validate(value, schema, label)
            if label == "result":
                raise ValueError("injected result refusal")

        with patch.object(service_module, "validate", side_effect=reject_output), patch.object(
                service, "_error", side_effect=ResponseLost("interrupted error materialization")):
            with self.assertRaises(ResponseLost):
                self.call(service, args)
        self.assert_unknown_original(service, args)

    def test_same_key_success_and_conflict_never_repeat_business_effect(self):
        service = self.new_service("success")
        args = self.arguments(service)
        response = self.call(service, args)
        self.assertEqual(response["status"], "completed", response)
        self.assertEqual(self.cold_replay(service, args), response)
        original = self.row(service, args)
        changed = {**args, "reason": "different original arguments"}
        conflict = self.cold_replay(service, changed)
        self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(self.row(service, args), original)
        self.assertEqual(self.effects(service), [("effect",)])


if __name__ == "__main__":
    unittest.main()
