"""Ordinary lease diagnostics at the real service/owned-journal boundary.

Fault injection replaces only the disposable runner in the fixture cases. The
integration case uses a fresh actual service, admitted HIA division, evaluation,
adoption, and real native return/SIGABRT through the owned API. No live service,
external state, model, broker or selected execution helper is used.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import platform
import shutil
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_buffers import PROFILE as BUFFER_PROFILE, buffer_observation
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, AgentStore, decode_data, wire


SCHEMA = "hepta.hia.agent.native-execution-diagnostics.v1"
FIELDS = {"status", "started", "returncode", "wall_ns", "termination_confirmed",
          "stdout_sha256", "stderr_sha256"}
ARTIFACT = {"id": "diagnostic-fixture", "sha256": "a" * 64,
            "uri": "fixture://not-an-executable-image"}
BINDING = {"purpose": "ordinary-lease-diagnostics-fixture"}


def outcome(status="faulted", *, code=37, confirmed=True, started=True):
    result = {"status": status, "started": started, "returncode": code,
              "termination_confirmed": confirmed, "wall_ns": "1234567",
              "report": None}
    if started:
        result.update(stdout_sha256=sha256(b"fixture stdout").hexdigest(),
                      stderr_sha256=sha256(b"fixture stderr").hexdigest())
    if status == "returned":
        result["report"] = {"observations": [{"status": "returned", "values": [17]}]}
    return result


class FixtureService(HIAAgentService):
    """Real service invoke/lease/store owners; no executable fixture image."""

    def __init__(self, root):
        self._macos = None
        self.store = AgentStore(root)
        self.producer = self.hosted_scalar = self.typed_workspace = None
        self.complete_pipeline_source = self.scalar_call_execution = None
        self._slot_ledger = self._candidate_budget = None
        self.identities = {"fixture": "ordinary-diagnostics-v1"}
        self.signature = {"params": ["u64"], "returns": ["u64"]}
        with self.store.transaction():
            self.store.db.execute("INSERT OR IGNORE INTO slots VALUES "
                                  "('diagnostic-slot','fixture-context','1','1','fixture-abi')")
            self.store.db.execute("INSERT OR IGNORE INTO versions VALUES (?,?,?)",
                                  ("diagnostic-slot", "1", wire(ARTIFACT).decode()))

    def _native(self, artifact):
        if artifact != ARTIFACT:
            raise AssertionError("unexpected fixture image")
        return b"nonexecutable fixture", {"output_kind": "shared",
            "signatures": {"entry": self.signature}, "context": "fixture-context"}, None

    def _context(self, context):
        if context != "fixture-context":
            raise AssertionError("unexpected fixture context")
        return {"budget": {"max_native_wall_ms": 1000,
                           "max_memory_bytes": str(128 * 1024 * 1024)}}


class IsolatedTestCase(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        for name in tuple(os.environ):
            if name.startswith("HEPTA_"):
                del os.environ[name]
        temporary = tempfile.TemporaryDirectory(prefix="hia-lease-diagnostic-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def assert_rejected(self, code, action):
        with self.assertRaises(AgentRejected) as raised:
            action()
        self.assertEqual(raised.exception.code, code)


class LeaseDiagnosticTests(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.service = FixtureService(self.root / "state")
        self.addCleanup(self.service.close)

    def acquire(self, owner):
        return owner.acquire("acquire", "diagnostic-slot",
            expected_generation="1", expected_artifact=ARTIFACT)

    def test_fault_summary_retains_original_fields_without_payloads(self):
        original = outcome()
        secret = "not-for-diagnostics-" * 10000
        original.update(stdout=secret, stderr=secret,
                        report={"arbitrary_child_text": secret},
                        _execution_process_output={"stdout": secret.encode()},
                        _execution_queries=[{"data": secret.encode()}])
        lease = self.service.acquire_slot("diagnostic-slot")
        with patch("hepta.hia_agent_runner.run_native_batch", return_value=original) as runner:
            result = self.service.invoke_lease(lease, "entry", [9])
        runner.assert_called_once()
        diagnostics = result["execution_diagnostics"]
        self.assertEqual(diagnostics, {"schema": SCHEMA,
                                      **{name: original[name] for name in FIELDS}})
        self.assertLess(len(wire(diagnostics)), 512)
        self.assertNotIn(b"not-for-diagnostics", wire(result))
        self.assertEqual(result["status"], "faulted")
        self.assertEqual(result["generation"], lease["generation"])
        self.assertEqual(result["artifact"], ARTIFACT)
        self.assertTrue(result["termination_confirmed"])

    def test_all_terminal_process_statuses_preserve_returncode_and_digests(self):
        lease = self.service.acquire_slot("diagnostic-slot")
        for status, code in (("returned", 0), ("faulted", 37), ("faulted", -9),
                             ("trapped", -6), ("budget_exceeded", -9),
                             ("invalid_report", 0), ("abi_rejected", 0)):
            with self.subTest(status=status, returncode=code):
                original = outcome(status, code=code)
                with patch("hepta.hia_agent_runner.run_native_batch", return_value=original):
                    result = self.service.invoke_lease(lease, "entry", [9])
                self.assertEqual(result["status"], status)
                self.assertEqual(result["execution_diagnostics"]["returncode"], code)
                self.assertEqual(result["execution_diagnostics"]["stderr_sha256"],
                                 original["stderr_sha256"])
                if status == "returned":
                    self.assertEqual(result["values"], [17])

    def test_prestart_refusal_does_not_fabricate_stream_digests(self):
        lease = self.service.acquire_slot("diagnostic-slot")
        original = outcome("budget_exceeded", code=None, started=False)
        original["wall_ns"] = "0"
        with patch("hepta.hia_agent_runner.run_native_batch", return_value=original):
            result = self.service.invoke_lease(lease, "entry", [9])
        diagnostics = result["execution_diagnostics"]
        self.assertFalse(diagnostics["started"])
        self.assertIsNone(diagnostics["returncode"])
        self.assertNotIn("stdout_sha256", diagnostics)
        self.assertNotIn("stderr_sha256", diagnostics)
        self.assertTrue(result["termination_confirmed"])

    def test_abi_observation_and_process_status_remain_distinct(self):
        lease = self.service.acquire_slot("diagnostic-slot")
        original = outcome("returned", code=0)
        original["report"]["observations"] = [{"status": "abi_rejected", "abi_status": 7}]
        with patch("hepta.hia_agent_runner.run_native_batch", return_value=original):
            result = self.service.invoke_lease(lease, "entry", [9])
        self.assertEqual(result["status"], "abi_rejected")
        self.assertEqual(result["execution_diagnostics"]["status"], "returned")
        self.assertNotIn("values", result)

    def test_captured_buffers_keep_original_metadata_outside_diagnostics(self):
        self.service.signature = {"params": ["mutbuf"], "returns": ["u32"],
                                  "abi": BUFFER_PROFILE, "max_buffer_bytes": 8}
        lease = self.service.acquire_slot("diagnostic-slot")
        saved_lease = deepcopy(lease)
        original = outcome("trapped", code=-6)
        captured = b"\x01\x02"
        original["captured_buffers"] = [
            {**buffer_observation(0, "mutbuf", captured), "data": captured}]

        def runner(*args, **kwargs):
            lease["generation"] = "999"
            lease["artifact"]["sha256"] = "b" * 64
            return original

        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=runner):
            result = self.service.invoke_lease(lease, "entry", [{"bytes_hex": "0000"}])
        self.assertEqual(result["generation"], saved_lease["generation"])
        self.assertEqual(result["artifact"], saved_lease["artifact"])
        data, metadata = self.service.store.get(result["buffers"][0]["artifact"],
                                                kind="invocation-buffer")
        self.assertEqual(data, captured)
        self.assertEqual(metadata["lease"], saved_lease["id"])
        self.assertEqual(metadata["generation"], saved_lease["generation"])
        self.assertEqual(metadata["artifact"], saved_lease["artifact"])
        self.assertEqual(set(result["execution_diagnostics"]), FIELDS | {"schema"})
        self.assertNotIn("buffers", result["execution_diagnostics"])

    def test_checked_profile_receipt_is_unchanged(self):
        lease = self.service.acquire_slot("diagnostic-slot")
        self.service.scalar_call_execution = "fixture-selected-profile"
        original = outcome("returned", code=0)
        expected = deepcopy(original)
        with patch.object(self.service, "_execution_inputs", return_value={"fixture": True}), \
             patch.object(self.service, "_run_selfhost_execution", return_value=original) as selected, \
             patch("hepta.hia_agent_runner.run_native_batch") as ordinary:
            result = self.service.invoke_lease(lease, "entry", [9])
        ordinary.assert_not_called()
        selected.assert_called_once()
        self.assertNotIn("execution_diagnostics", result)
        receipt, _ = self.service.store.get_json(result["execution_receipt"],
                                                 kind="lease-execution-receipt")
        self.assertEqual(receipt["schema"], "hepta.hia.agent.lease-execution.v1")
        self.assertEqual(receipt["outcome"], expected)
        self.assertEqual(receipt["lease"], lease)
        self.assertEqual(receipt["arguments"], [9])

    def test_owned_replay_remains_exact_after_close_and_reopen(self):
        owner = self.service.owned_slot_leases("session", BINDING)
        lease = self.acquire(owner)
        with patch("hepta.hia_agent_runner.run_native_batch", return_value=outcome()) as runner:
            first = owner.invoke("acquire", "call", "entry", [9])
            expected = deepcopy(first)
            first["execution_diagnostics"]["returncode"] = 999
            replay = owner.invoke("acquire", "call", "entry", [9])
        self.assertEqual(replay, expected)
        runner.assert_called_once()
        self.assert_rejected("E_HIA_OWNED_LEASE_REQUIRED",
                             lambda: self.service.invoke_lease(lease, "entry", [9]))
        self.assert_rejected("E_HIA_OWNED_LEASE_REQUIRED",
                             lambda: self.service.release_slot(lease))
        self.assert_rejected("E_HIA_OWNED_LEASE_CONFLICT",
                             lambda: owner.invoke("acquire", "call", "entry", [10]))
        self.assertTrue(owner.close()["closed"])
        reopened = FixtureService(self.root / "state")
        self.addCleanup(reopened.close)
        restored = reopened.owned_slot_leases("session", BINDING)
        with patch("hepta.hia_agent_runner.run_native_batch") as runner:
            self.assertEqual(restored.invoke("acquire", "call", "entry", [9]), expected)
        runner.assert_not_called()
        self.assertTrue(restored.close()["closed"])
        self.assertEqual(reopened.store.db.execute(
            "SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0], 0)
        changed = dict(BINDING, purpose="different-source-binding")
        self.assert_rejected("E_HIA_OWNED_LEASE_BINDING",
                             lambda: reopened.owned_slot_leases("session", changed))

    def test_exception_keeps_unknown_fence_and_does_not_emit_diagnostics(self):
        owner = self.service.owned_slot_leases("session", BINDING)
        self.acquire(owner)
        failure = AgentRejected("E_HIA_TERMINATION_UNKNOWN", "fixture unknown termination",
                                "execution", retry_action="observe_original")
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=failure) as runner:
            self.assert_rejected("E_HIA_TERMINATION_UNKNOWN",
                                 lambda: owner.invoke("acquire", "call", "entry", [9]))
            self.assert_rejected("E_HIA_OWNED_INVOCATION_UNKNOWN",
                                 lambda: owner.invoke("acquire", "call", "entry", [9]))
            self.assert_rejected("E_HIA_OWNED_INVOCATION_UNKNOWN",
                                 lambda: owner.invoke("acquire", "new-call", "entry", [9]))
        runner.assert_called_once()
        self.assert_rejected("E_HIA_OWNED_INVOCATION_UNKNOWN", lambda: owner.release("acquire"))
        self.assertFalse(owner.close()["closed"])
        row = self.service.store.db.execute("SELECT state,result FROM hia_owned_lease_calls_v1").fetchone()
        self.assertEqual(row["state"], "pending")
        self.assertIsNone(row["result"])
        self.assertEqual(self.service.store.db.execute(
            "SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0], 1)

    def test_unconfirmed_process_summary_does_not_become_a_terminal_receipt(self):
        owner = self.service.owned_slot_leases("session", BINDING)
        self.acquire(owner)
        with patch("hepta.hia_agent_runner.run_native_batch",
                   return_value=outcome(confirmed=False)) as runner:
            self.assert_rejected("E_HIA_OWNED_INVOCATION_UNKNOWN",
                                 lambda: owner.invoke("acquire", "call", "entry", [9]))
            self.assert_rejected("E_HIA_OWNED_INVOCATION_UNKNOWN",
                                 lambda: owner.invoke("acquire", "call", "entry", [9]))
        runner.assert_called_once()
        self.assertFalse(owner.close()["closed"])
        self.assertEqual(owner.lookup("acquire")["pending_invocations"], ["call"])

    def test_lease_and_abi_admission_still_precede_runner(self):
        lease = self.service.acquire_slot("diagnostic-slot")
        changed = deepcopy(lease)
        changed["generation"] = "2"
        with patch("hepta.hia_agent_runner.run_native_batch") as runner:
            self.assert_rejected("E_HIA_LEASE", lambda: self.service.invoke_lease(changed, "entry", [9]))
            self.assert_rejected("E_HIA_ARGUMENTS", lambda: self.service.invoke_lease(lease, "entry", [True]))
            self.assert_rejected("E_HIA_ARGUMENTS", lambda: self.service.invoke_lease(lease, "absent", [9]))
            self.service.release_slot(lease)
            self.assert_rejected("E_HIA_LEASE", lambda: self.service.invoke_lease(lease, "entry", [9]))
        runner.assert_not_called()


NATIVE = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and shutil.which("cc") is not None and hasattr(os, "memfd_create"))


@unittest.skipUnless(NATIVE, "requires Linux x86-64, memfd and cc")
class ActualNativeLeaseDiagnosticTests(IsolatedTestCase):
    def test_admitted_native_return_trap_and_durable_replay(self):
        from hepta.hia_agent_runner import run_native_batch
        from tools.hia_agent_native_qualification import ToolClient, Session, add_program
        service = HIAAgentService(self.root / "actual", artifact_roots=(str(self.root),))
        self.addCleanup(service.close)
        program = add_program(optimized=True)
        function = program["functions"][0]
        function["effects"] = ["trap"]
        function["blocks"][0]["ops"] = [
            {"op": "const", "args": [], "out": [{"name": "numerator", "type": "u8"}],
             "attrs": {"value": 9}},
            {"op": "int.div.checked", "args": ["numerator", "x"],
             "out": [{"name": "answer", "type": "u8"}], "attrs": {}}]
        workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "transform", "arguments": [1],
             "expected": {"status": "returned", "values": [9]}}],
            "warmup_iterations": 0, "repetitions": 1}
        session = Session(ToolClient(service.call, validate=False), prefix="diagnostic-native")
        session.freeze(workload, budget={"max_candidates": 4, "max_total_wall_ms": 60000})
        candidate = session.import_program(program)
        checked = session.verify(candidate)
        build = session.emit(candidate, receipts=[checked["verification_receipt"]])
        encoded = session.encoding(candidate, build)
        receipts = [checked["verification_receipt"], encoded["verification_receipt"]]
        evaluated = session.evaluate(build, build, receipts=receipts)
        measurement, _ = service.store.get_json(evaluated["measurements"], kind="measurements")
        self.assertTrue(evaluated["planned_workload_complete"], measurement)
        self.assertTrue(evaluated["termination_confirmed"])
        adopted = session.client.result("hia_adopt", session.arguments(
            target_slot="diagnostic-native/slot", expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
            verification_receipts=receipts))
        binding = {"purpose": "actual-native-diagnostics", "artifact": build["native_artifact"]}
        owner = service.owned_slot_leases("diagnostic-native-owner", binding)
        owner.acquire("lease", adopted["target_slot"],
            expected_generation=adopted["current"]["generation"], expected_artifact=adopted["active_artifact"])
        raw_results = []

        def observed(*args, **kwargs):
            result = run_native_batch(*args, **kwargs)
            raw_results.append(deepcopy(result))
            return result

        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=observed) as runner:
            returned = owner.invoke("lease", "return", "transform", [1])
            trapped = owner.invoke("lease", "trap", "transform", [0])
            self.assertEqual(owner.invoke("lease", "return", "transform", [1]), returned)
            self.assertEqual(owner.invoke("lease", "trap", "transform", [0]), trapped)
        self.assertEqual(runner.call_count, 2)
        self.assertEqual(returned["status"], "returned")
        self.assertEqual(returned["values"], [9])
        self.assertEqual(trapped["status"], "trapped")
        self.assertEqual(trapped["execution_diagnostics"]["returncode"], -signal.SIGABRT)
        for result, raw in zip((returned, trapped), raw_results):
            self.assertEqual(result["execution_diagnostics"],
                             {"schema": SCHEMA, **{name: raw[name] for name in FIELDS}})
            self.assertTrue(result["termination_confirmed"])
            self.assertLess(len(wire(result["execution_diagnostics"])), 512)
        self.assertTrue(owner.close()["closed"])
        self.assertEqual(service.store.db.execute(
            "SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE state='complete'").fetchone()[0], 2)
        self.assertEqual(service.store.db.execute(
            "SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE state='pending'").fetchone()[0], 0)
        self.assertEqual(service.store.db.execute(
            "SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0], 0)
        restored_service = HIAAgentService(self.root / "actual", artifact_roots=(str(self.root),))
        self.addCleanup(restored_service.close)
        restored = restored_service.owned_slot_leases("diagnostic-native-owner", binding)
        with patch("hepta.hia_agent_runner.run_native_batch") as runner:
            self.assertEqual(restored.invoke("lease", "trap", "transform", [0]), trapped)
            self.assertEqual(restored.invoke("lease", "return", "transform", [1]), returned)
        runner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
