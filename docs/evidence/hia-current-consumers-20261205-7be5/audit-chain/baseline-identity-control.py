"""Synthetic provider records on real files; no provider/model or parent claim."""
from copy import deepcopy
from pathlib import Path
import tempfile
import time
import unittest

from tools import hia_maintenance_current_submissions as current
from tests.test_hia_maintenance_app_server_readback import NeutralOriginal


class ProviderObservationIdentityControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-current-provider-identity-")
        self.addCleanup(self.temp.cleanup)
        self.fixture = NeutralOriginal(Path(self.temp.name))
        self.deadline = time.monotonic_ns() + 60_000_000_000

    def capture(self):
        cap = self.fixture.read(read_deadline_ns=self.deadline)
        observed = current.Readback(self.deadline)
        observed.retain_provider(cap)
        observed.terminal()
        return cap, observed

    def test_two_actual_file_reads_have_same_original_identity(self):
        first, a = self.capture()
        second, b = self.capture()
        self.assertNotEqual(first.binding["observed_readback_interval"],
                            second.binding["observed_readback_interval"])
        self.assertEqual(a.binding(), b.binding())
        self.assertEqual(a.provider_observations(), [first.binding])
        self.assertEqual(b.provider_observations(), [second.binding])
        original = a.binding()["app_server_capabilities"][0]
        self.assertEqual(original["physical_files"], first.binding["physical_files"])
        self.assertEqual(original["original_invocation_interval"], first.binding["original_invocation_interval"])
        self.assertEqual(original["usage"], first.binding["usage"])
        self.assertNotIn("observed_readback_interval", original)
        self.assertNotIn("complete_bytes_read", original)

    def test_unknown_provider_binding_field_is_not_ignored(self):
        cap = self.fixture.read(read_deadline_ns=self.deadline)
        cap._result["future_unreviewed_evidence"] = {"authority": True}
        observed = current.Readback(self.deadline)
        with self.assertRaises(ValueError):
            observed.retain_provider(cap)

    def test_changed_original_file_invalidates_retained_capability(self):
        cap, observed = self.capture()
        path = self.fixture.output / "native" / "stderr"
        path.chmod(0o600)
        path.write_bytes(b"changed original bytes")
        with self.assertRaises(ValueError):
            observed.terminal()
        with self.assertRaises(ValueError):
            cap.check_files()

    def test_observation_costs_are_complete_copies(self):
        cap, observed = self.capture()
        costs = observed.provider_observations()
        self.assertGreater(costs[0]["complete_bytes_read"], 0)
        costs[0]["observed_readback_interval"]["ended_ns"] = -1
        self.assertEqual(observed.provider_observations(), [cap.binding])
        original = current.provider_original_binding(cap.binding)
        changed = deepcopy(cap.binding)
        changed["usage"]["charged_model_tokens"] += 1
        self.assertNotEqual(current.provider_original_binding(changed), original)

    def test_only_observation_fields_may_differ(self):
        cap, observed = self.capture()
        first = cap.binding
        later = deepcopy(first)
        later["observed_readback_interval"] = {"started_ns": 1, "ended_ns": 2}
        later["complete_bytes_read"] += 7
        self.assertEqual(current.provider_original_binding(first),
                         current.provider_original_binding(later))
        for field in ("schema", "request", "receipt", "sources", "wire", "physical_files"):
            invalid = deepcopy(first)
            del invalid[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                current.provider_original_binding(invalid)
