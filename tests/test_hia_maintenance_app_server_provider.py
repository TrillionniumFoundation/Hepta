"""Full provider controls with real owned synthetic children, never a model."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

from tools import hia_maintenance_app_server_driver as driver
from tools import hia_maintenance_app_server_provider as provider
from tools import hia_maintenance_client_configuration as profile
from tools.hia_maintenance_provider import INSTRUCTION, RESPONSE_SCHEMA, SCHEMA
from test_hia_maintenance_app_server_driver import FIXTURE
from test_hia_maintenance_app_server_protocol import configuration, counters


class MemoryEvidence:
    def __init__(self):
        self.objects = {}

    def put(self, value, *, binary=False):
        raw = value if binary else profile.encoded(value)
        key = sha256(raw).hexdigest()
        self.objects[key] = raw
        return key


class ProviderControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        requested = os.environ.get("HIA_APP_PROVIDER_CONTROL_OUTPUT")
        cls.temporary = None if requested else tempfile.TemporaryDirectory(prefix="hia-app-provider-controls-")
        cls.root = Path(requested) if requested else Path(cls.temporary.name) / "observations"
        cls.root.mkdir(mode=0o700, parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def fixture(self, name, *, case="success", allowance_ns=30_000_000_000):
        root = self.root / name
        root.mkdir(mode=0o700)
        seed = root / "seed"
        seed.mkdir(mode=0o700)
        for filename in provider.SEED_FILES:
            if filename != "state_5.sqlite":
                (seed / filename).write_bytes(b"")
        connection = sqlite3.connect(seed / "state_5.sqlite")
        connection.execute("CREATE TABLE backfill_state(id INTEGER PRIMARY KEY,status TEXT,last_success_at INTEGER,updated_at INTEGER)")
        connection.execute("INSERT INTO backfill_state VALUES(1,'complete',1,1)")
        connection.execute("CREATE TABLE threads(id TEXT)")
        connection.commit()
        connection.close()
        manifest = {"root": str(seed), "files": {filename: driver.pin((seed / filename).read_bytes())
                    for filename in provider.SEED_FILES}, "source_job": "synthetic-state-only",
                    "preparation_receipt_sha256": "a" * 64}
        data = {"provider": profile.PROVIDER_ID, "configuration": configuration(),
                "usage": counters(), "case": case}
        native = root / "synthetic-endpoint"
        native.write_text("#!" + sys.executable + "\n" + FIXTURE.replace("__DATA__", repr(data)))
        native.chmod(0o500)
        identity = {"path": str(native), **driver.pin(native.read_bytes())}
        observation = {"returncode": 0, "stdout": "codex-cli 0.159.2\n", "stderr": "",
                       "cli_identity": identity}
        absolute = time.monotonic_ns() + allowance_ns
        instance = provider.MaintenanceProvider(native, "gpt-6.1-sol", cli_identity=identity,
            version_observation=observation, state_seed=manifest, original_deadline_ns=absolute)
        request = {"schema": SCHEMA, "instruction": INSTRUCTION, "response_schema": RESPONSE_SCHEMA,
                   "fixture": "Public synthetic provider transport control, not a study task"}
        return root, instance, request, absolute

    def invoke(self, root, instance, request, *, remaining=30_000_000_000):
        evidence = MemoryEvidence()
        result = instance.invoke(request, evidence, root / "attempt", remaining_wall_ns=remaining,
                                 remaining_tokens=32768)
        (root / "CONTROL.json").write_text(json.dumps({"receipt": result, "official_client_launches": 0,
            "model_requests": 0, "synthetic_endpoint": True}, sort_keys=True, indent=2) + "\n")
        return result

    def test_complete_provider_uses_original_owner_and_six_counter_projection(self):
        root, instance, request, absolute = self.fixture("complete")
        result = self.invoke(root, instance, request)
        self.assertEqual(result["status"], "completed", result.get("error"))
        self.assertTrue(result["provider_process_and_usage_settled"])
        self.assertTrue(result["within_original_remaining_allowance"])
        self.assertEqual(result["charged_model_tokens"], 14)
        self.assertEqual(len(result["six_cumulative_counters"]), 6)
        self.assertEqual(len(result["usage"]), 5)
        self.assertTrue(result["original_owner"]["cleanup"]["observed_echild"])
        cfg = json.loads((root / "attempt/driver-request.json").read_bytes())
        self.assertLessEqual(cfg["invocation_deadline_ns"], absolute)
        self.assertEqual(result["driver"]["request_pin"], driver.pin((root / "attempt/driver-request.json").read_bytes()))
        self.assertIn("private_post_configuration_wire", result)

    def test_stale_remaining_snapshot_cannot_extend_original_absolute_deadline(self):
        root, instance, request, absolute = self.fixture("absolute", allowance_ns=20_000_000_000)
        result = self.invoke(root, instance, request, remaining=180_000_000_000)
        self.assertEqual(result["status"], "completed", result.get("error"))
        self.assertEqual(result["original_remaining_deadline_ns"], absolute)
        owner = json.loads((root / "attempt/native/owner.json.request.json").read_bytes())
        self.assertLessEqual(owner["deadline_ns"] + 3_000_000_000, absolute)

    def test_final_wrapper_accounting_overrun_preserves_settled_usage_as_failure(self):
        root, instance, request, absolute = self.fixture("final_accounting_overrun")
        real_clock = time.monotonic_ns
        advanced = []
        def final_accounting_clock():
            # Advance only the wrapper clock once its observed child receipt
            # exists. The real original owner and native fixture keep their
            # actual clocks; no elapsed value or status is forged in a receipt.
            caller_receipt = sys._getframe(1).f_locals.get("receipt", {})
            if caller_receipt.get("process") is not None:
                advanced.append(True)
                return absolute + 1
            return real_clock()
        with patch.object(provider, "time", types.SimpleNamespace(monotonic_ns=final_accounting_clock)):
            result = self.invoke(root, instance, request)
        self.assertTrue(advanced)
        self.assertTrue(result["provider_process_and_usage_settled"])
        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["within_original_remaining_allowance"])
        self.assertEqual(result["charged_model_tokens"], 14)
        self.assertEqual(result["process"]["wall_ns"], result["total_observed_wall_ns"])
        self.assertIsNotNone(instance.blocked_reason)

    def test_insufficient_absolute_remainder_starts_no_new_process(self):
        root, instance, request, absolute = self.fixture("no_remainder", allowance_ns=6_000_000_000)
        result = self.invoke(root, instance, request, remaining=180_000_000_000)
        self.assertEqual(result["status"], "not_attempted")
        self.assertFalse((root / "attempt").exists())

    def test_changed_seed_is_refused_before_native_start(self):
        root, instance, request, absolute = self.fixture("changed_seed")
        (root / "seed/goals_1.sqlite").write_bytes(b"changed fixed seed")
        result = self.invoke(root, instance, request)
        self.assertFalse(result["provider_process_and_usage_settled"])
        self.assertIn("frozen seed differs", result["error"]["message"])
        self.assertFalse((root / "attempt/native/owner.json.request.json").exists())

    def tampered_driver_report(self, field):
        root, instance, request, absolute = self.fixture("tampered_" + field)
        original = driver.read_fixed
        changed = False
        def read(path, maximum):
            nonlocal changed
            path = Path(path)
            if path == root / "attempt/native/stdout" and not changed:
                raw, _physical = original(path, maximum)
                value = json.loads(raw)
                value[field]["sha256"] = "0" * 64
                path.write_bytes(profile.encoded(value) + b"\n")
                changed = True
            return original(path, maximum)
        with patch.object(driver, "read_fixed", side_effect=read):
            result = self.invoke(root, instance, request)
        self.assertTrue(changed)
        self.assertEqual(result["original_owner"]["status"], "OWNED_PROCESS_COMPLETED")
        self.assertFalse(result["provider_process_and_usage_settled"])
        self.assertEqual(result["status"], "failed")
        return result

    def test_changed_observed_invocation_pin_cannot_be_qualified(self):
        result = self.tampered_driver_report("request_pin")
        self.assertIn("this exact original invocation request", result["error"]["message"])

    def test_changed_observed_owner_pin_cannot_be_qualified(self):
        result = self.tampered_driver_report("owner_request_pin")
        self.assertIn("same complete request", result["error"]["message"])

    def test_original_request_terminal_physical_change_is_refused(self):
        root, instance, request, absolute = self.fixture("terminal_request")
        original = driver.read_fixed
        changed = False
        def read(path, maximum):
            nonlocal changed
            path = Path(path)
            if path == root / "attempt/driver-request.json" and not changed and (root / "attempt/native/owner.json").exists():
                raw, _physical = original(path, maximum)
                path.chmod(0o600)
                path.write_bytes(raw + b" ")
                changed = True
            return original(path, maximum)
        with patch.object(driver, "read_fixed", side_effect=read):
            result = self.invoke(root, instance, request)
        self.assertTrue(changed)
        self.assertFalse(result["provider_process_and_usage_settled"])
        self.assertIn("invocation request changed", result["error"]["message"])

    def test_unknown_original_attempt_cannot_silently_fund_another_proposal(self):
        root, instance, request, absolute = self.fixture("blocked_attempt", case="tool_then_usage")
        first = self.invoke(root, instance, request)
        self.assertFalse(first["provider_process_and_usage_settled"])
        self.assertIsNone(first["charged_model_tokens"])
        second = instance.invoke(request, MemoryEvidence(), root / "attempt-two",
                                 remaining_wall_ns=30_000_000_000, remaining_tokens=32768)
        self.assertEqual(second["status"], "not_attempted")
        self.assertFalse((root / "attempt-two").exists())


if __name__ == "__main__":
    unittest.main()
