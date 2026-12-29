"""Offline target selection and fail-closed controls."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_device_selector import client


class DeviceSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = client.manifest(client.evidence())

    def request(self, key="android-arm64", native=False):
        return client.query(self.doc, dict(self.doc["routes"][key]["device"]), native=native)

    def test_all_observed_objects_match_without_dispatch(self):
        self.assertEqual(len(self.doc["workload"]), 11)
        self.assertEqual(sum(row["logical_calls"] for row in self.doc["workload"]), 868)
        self.assertEqual(len(self.doc["routes"]), 7)
        with (patch("socket.socket", side_effect=AssertionError("network")),
              patch("subprocess.Popen", side_effect=AssertionError("external process")),
              patch("os.system", side_effect=AssertionError("shell")),
              patch.object(Path, "write_bytes", side_effect=AssertionError("publication"))):
            for key in self.doc["routes"]:
                native = key in ("linux-x64", "macos-arm64", "android-arm64")
                with self.subTest(key=key):
                    request = self.request(key, native=native)
                    reply = client.select(request)
                    self.assertEqual(reply["route"], key)
                    self.assertIs(reply["profile"]["native_observation"], native)
                    self.assertEqual(len(reply["objects"]), 11)
                    self.assertEqual(reply["request_sha256"], client.digest(client.wire(request)))
                    self.assertEqual(reply["profile_sha256"], client.digest(client.wire(reply["profile"])))
                    self.assertFalse(any(reply["policy"].values()))
                    if key == "windows-x64":
                        self.assertIsNone(reply["profile"]["cli_arguments"])
                        self.assertIsNone(reply["profile"]["backend"])
                    else:
                        self.assertEqual(reply["profile"]["cli_arguments"][-2:], ["--kind", "object"])

    def test_sdk_emulation_and_cross_abi_are_not_native_observations(self):
        for key in ("ios-arm64", "ios-simulator-arm64", "linux-arm64", "windows-x64"):
            with (self.subTest(key=key), patch.object(client, "replay") as replay,
                  self.assertRaisesRegex(client.Hold, "no native observation")):
                try:
                    client.select(self.request(key, native=True))
                finally:
                    replay.assert_not_called()

    def test_device_simulator_and_signing_are_separate(self):
        ios, sim = (self.doc["routes"][key] for key in ("ios-arm64", "ios-simulator-arm64"))
        self.assertNotEqual(ios["target"], sim["target"])
        self.assertIs(ios["device_app_requires_signing"], True)
        self.assertIs(sim["simulator_runtime_observed"], False)
        self.assertIs(self.doc["routes"]["android-arm64"]["device_app_requires_signing"], True)
        self.assertIs(self.doc["policy"]["app_delivery_qualified"], False)

    def test_unknown_os_arch_abi_environment_version_or_capability_never_falls_back(self):
        request = self.request()
        for bad in ({"os": "unknown"}, {"arch": "x86"}, {"abi": "armeabi-v7a"},
                    {"environment": "simulator"}, {"target_version": "api-35"},
                    {"target_version": 36}, {"ip": "not-a-host"}, {"run": True}):
            with self.subTest(bad=bad), self.assertRaises(client.Hold):
                client.select({**request, "device": {**request["device"], **bad}})
        for bad in ({"manifest_sha256": "a" * 64}, {"workload_sha256": "0" * 64},
                    {"require_native_observation": 1}, {"schema": "v0"}, {"backend": "native"},
                    {"execute": True}, {"device": {}}, {"device": None}):
            with self.subTest(bad=bad), self.assertRaises(client.Hold):
                client.select({**request, **bad})

    def test_duplicate_keys_and_oversized_queries_refuse(self):
        for raw in (b'{"device":{"abi":"a","abi":"b"}}', b" " * (client.LIMIT + 1), b""):
            with self.assertRaises(client.Hold):
                client.decode(raw)

    def test_changed_evidence_core_emitter_or_build_profile_refuses(self):
        request = self.request()
        with (patch.object(Path, "read_bytes", return_value=b'{}'),
              self.assertRaisesRegex(client.Hold, "observation changed")):
            client.select(request)
        samples = client.fixtures()
        samples[0]["cases"][0]["expected"] ^= 1
        with (patch.object(client, "fixtures", return_value=samples),
              self.assertRaisesRegex(client.Hold, "workload changed")):
            client.select(request)
        fields, backend, emit, scope, receipt = client.ROUTES["android-arm64"]

        def changed(*args, **kwargs):
            original = emit(*args, **kwargs)
            return replace(original, object_bytes=original.object_bytes + b"!")

        with (patch.dict(client.ROUTES, {"android-arm64": (fields, backend, changed, scope, receipt)}),
              self.assertRaisesRegex(client.Hold, "object or instructions changed")):
            client.select(request)
        profiles = client.build_profiles()
        profiles[backend]["target"] = "aarch64-unknown-linux-gnu"
        with (patch.object(client, "build_profiles", return_value=profiles),
              self.assertRaisesRegex(client.Hold, "profile changed")):
            client.select(request)

    def test_real_stdin_keeps_unknown_device_and_invalid_json_closed(self):
        for raw in (client.wire({"device": {"os": "unknown"}}), b'{"bad":', b"\xff"):
            process = subprocess.run([sys.executable, "-IB", str(Path(client.__file__)), "select"],
                                     input=raw, capture_output=True, timeout=20)
            self.assertEqual(process.returncode, 2)
            message = client.decode(process.stdout)
            self.assertEqual(message["status"], "refused")
            self.assertNotIn("profile", message)
            self.assertFalse(any(message["policy"].values()))


if __name__ == "__main__":
    unittest.main()
