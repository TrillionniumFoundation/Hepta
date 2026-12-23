"""Explicit discovery observations retain their own replay and conflict boundary."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService


class DiscoveryObservationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-observation-")
        self.root = Path(self.temporary.name)
        self.service = HIAAgentService(self.root)

    def tearDown(self):
        self.service.close()
        self.temporary.cleanup()

    def describe(self, **arguments):
        return self.service.call("hia_describe", {"section": "manifest", **arguments})

    def test_legacy_shape_and_request_digest_are_unchanged(self):
        args = {"section": "manifest"}
        response = self.describe()
        raw = json.dumps({"tool": "hia_describe", "arguments": args},
                         separators=(",", ":"), sort_keys=True).encode()
        self.assertEqual(response["status"], "completed", response)
        self.assertEqual(response["request_id"], "r-" + sha256(raw).hexdigest())
        self.assertNotIn("observation_key", response["result"])
        self.assertEqual(self.service.store.db.execute("SELECT count(*) FROM requests").fetchone()[0], 0)

    def test_identical_retry_replays_and_a_new_key_observes_again(self):
        with patch.object(self.service, "_hia_describe", wraps=self.service._hia_describe) as domain:
            first = self.describe(observation_key="discovery:one")
            again = self.describe(observation_key="discovery:one")
            fresh = self.describe(observation_key="discovery:two")
            self.assertEqual(first["status"], "completed", first)
            self.assertEqual(first, again)
            self.assertEqual(first["result"]["observation_key"], "discovery:one")
            self.assertEqual(fresh["result"]["observation_key"], "discovery:two")
            self.assertNotEqual(first["request_id"], fresh["request_id"])
            self.assertEqual(domain.call_count, 2)
        rows = self.service.store.db.execute("SELECT key,state FROM requests").fetchall()
        expected = {sha256(json.dumps({"tool": "hia_describe", "observation_key": key},
                    separators=(",", ":"), sort_keys=True).encode()).hexdigest()
                    for key in ("discovery:one", "discovery:two")}
        self.assertEqual({row["key"] for row in rows}, expected)
        self.assertTrue(all(row["state"] == "completed" for row in rows))

    def test_changed_request_conflicts_without_destroying_original(self):
        first = self.describe(observation_key="retained")
        for changes in ({"section": "backend"}, {"max_bytes": 4096},
                        {"language_schema": "hepta.hia.program.v9"}):
            with self.subTest(changes=changes):
                response = self.describe(observation_key="retained", **changes)
                self.assertEqual(response["status"], "rejected", response)
                self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_CONFLICT")
                self.assertEqual(self.describe(observation_key="retained"), first)

    def test_restart_replays_the_original_observation(self):
        first = self.describe(observation_key="restart")
        self.service.close()
        self.service = HIAAgentService(self.root)
        with patch.object(self.service, "_hia_describe", side_effect=AssertionError("re-executed")):
            self.assertEqual(self.describe(observation_key="restart"), first)

    def test_invalid_keys_never_reserve_an_observation(self):
        for key in (None, False, 0, "", "a" * 193, "-prefix", "a b", "a\n", "a\r", "雪"):
            with self.subTest(key=key):
                response = self.describe(observation_key=key)
                self.assertEqual(response["status"], "rejected", response)
                self.assertEqual(response["error"]["code"], "E_HIA_OBSERVATION_KEY")
        self.assertEqual(self.service.store.db.execute("SELECT count(*) FROM requests").fetchone()[0], 0)

    def test_valid_boundaries_and_caller_snapshot(self):
        for key in ("a", "a" * 192, "new:manifest/2026-12-23_1.0"):
            args = {"section": "manifest", "observation_key": key}
            original = deepcopy(args)
            response = self.service.call("hia_describe", args)
            self.assertEqual(response["status"], "completed", response)
            self.assertEqual(response["result"]["observation_key"], key)
            self.assertEqual(args, original)

    def test_observation_key_cannot_refresh_another_tool(self):
        discovery = self.describe()["result"]
        response = self.service.call("hia_read", {
            "catalog_sha256": discovery["catalog_sha256"], "artifact": discovery["manifest"],
            "observation_key": "not-a-mutation-key"})
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(self.service.store.db.execute("SELECT count(*) FROM requests").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
