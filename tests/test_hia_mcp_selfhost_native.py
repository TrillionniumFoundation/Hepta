"""Actual current native MCP config, preparation and terminal-policy execution."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from tests.test_hia_mcp_job_bridge_status import Bridge, FlatImage
from tests.test_hia_mcp_selfhost_profile import (
    ConfigurationCases, TerminalCases, SELECTORS, MANIFEST, PIN, DELIVERY, EXECUTION,
    SHARED, SHARED_EXECUTION, LEAF, LEAF_EXECUTION, canonical, fixture, selected_config, wire,
)
from tools.generate_hia_mcp_job_bridge_common import C, SLOT
from tools import generate_hia_mcp_service_config as config

ROOT = Path(__file__).resolve().parents[1]


class NativeConfiguration:
    def __init__(self, image):
        self.image = image

    def call(self, value):
        return self.image.bytes_call(wire(value), config.OUTPUT_BYTES, config.WORKSPACE_BYTES)


def prepare(images, worker, normalized, tool, arguments):
    """Drive the real native continuation up to its durable registry boundary.

    JSON, hashes and both identity children execute their production native
    images. This observer neither invents child results nor launches a job.
    """
    owner = Bridge(images, worker)
    try:
        owner.put(64, C["CACHE"])
        owner.put(0, 0)
        owner.put(16, 1)
        profile = normalized["profile"]
        for name, raw in (("profile", canonical(profile)), ("host_config", canonical(normalized["host"])),
                          ("original", canonical(arguments)), ("arguments", canonical(arguments)),
                          ("tool", canonical(tool)), ("catalog", profile["catalog_sha256"].encode())):
            owner.bind(name, raw)
        for _ in range(32):
            module = owner.get(16)
            if module == 2:
                names = ("args", "binding", "worker", "expected", "job_key", "job_digest",
                         "profile_digest", "request_digest", "transport_digest")
                result = {name: owner.state[owner.get(SLOT[name]):owner.get(SLOT[name]) + owner.get(SLOT[name] + 8)]
                          for name in names}
                result["children"] = list(owner.children)
                return result
            if module == 4:
                owner.pure_child()
                continue
            if module != 1:
                raise AssertionError(("unexpected owner transition", module))
            action = owner.step("provider")
            if action == 4:
                owner.local_action(action)
            elif action == 3:
                size = struct.unpack_from("<Q", owner.output)[0]
                result = images["sha"].entry(owner.address + C["SHA_INPUT"], size,
                    owner.address + C["SHA_OUTPUT"], 32, owner.address + C["SHA_WORK"], 1184)
                owner.put(8, result)
            elif action != 6:
                raise AssertionError(("provider refused prepared configuration", action, owner.get(0)))
        raise AssertionError("provider did not reach the original durable registry boundary")
    finally:
        owner.close()


@unittest.skipUnless(os.environ.get("HIA_TEST_MCP_SELFHOST_NATIVE"), "requires fresh source-bound native MCP components")
class McpSelfhostNativeTests(ConfigurationCases, TerminalCases, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HIA_TEST_MCP_SELFHOST_NATIVE"]).resolve(strict=True)
        parts = json.loads((cls.directory / "parts.json").read_bytes())
        cls.images = {}
        for name, row in parts.items():
            if sha256((ROOT / row["source"]).read_bytes()).hexdigest() != row["source_sha256"]:
                raise AssertionError("native test source differs: " + name)
            flat = (cls.directory / (name + ".flat")).read_bytes()
            if len(flat) != row["flat_bytes"] or sha256(flat).hexdigest() != row["flat_sha256"]:
                raise AssertionError("native test image differs: " + name)
            cls.images[name] = FlatImage(flat)
            cls.addClassCleanup(cls.images[name].close)
        cls.old_config = NativeConfiguration(cls.images["retained-configuration"])
        cls.worker = cls.directory / "hia-worker-prepare"
        evidence = json.loads((cls.directory / "report.json").read_bytes())
        if sha256(cls.worker.read_bytes()).hexdigest() != evidence["worker_prepare"]["sha256"]:
            raise AssertionError("native Worker preparation image differs")

    def run_config(self, raw):
        return self.images["configuration"].bytes_call(raw, config.OUTPUT_BYTES, config.WORKSPACE_BYTES)

    def run_terminal(self, raw):
        return self.images["report"].bytes_call(raw, 1 << 15, 1 << 16)

    def normalized(self, value):
        count, raw = self.run_config(canonical(value))
        self.assertLessEqual(count, config.OUTPUT_BYTES)
        return json.loads(raw)

    def prepared(self, value, *, tool="hia_emit", arguments=None):
        arguments = {"request_key": "original-build"} if arguments is None else arguments
        value = copy.deepcopy(value)
        # Exercise the admitted optional native_jobs=None host route. No
        # controller image or captured role digest is fabricated by this test.
        value["configuration"]["hosts"]["worker"]["native_jobs"] = None
        return prepare(self.images, self.worker, self.normalized(value), tool, arguments)

    def test_four_options_enter_the_actual_native_process_binding_and_expected_report(self):
        for delivery, execution in ((None, None), (SHARED, None), (LEAF, None),
                                    (SHARED, SHARED_EXECUTION), (LEAF, LEAF_EXECUTION)):
            value = selected_config(delivery, execution)
            chosen = value["configuration"]["hia_worker"]
            prepared = self.prepared(value)
            binding = json.loads(prepared["binding"])
            expected = json.loads(prepared["expected"])
            args = binding["args"]
            for key in SELECTORS:
                flag = "--" + key.replace("_", "-")
                self.assertEqual(args.count(flag), int(key in chosen))
                self.assertEqual(key in expected, key in chosen)
                if key in chosen:
                    self.assertEqual(args[args.index(flag) + 1], chosen[key])
                    self.assertEqual(expected[key], chosen[key])
            worker = json.loads(prepared["worker"])
            self.assertEqual(worker["profile_sha256"], sha256(canonical(self.normalized(value)["profile"])).hexdigest())
            self.assertEqual(expected["profile_sha256"], worker["profile_sha256"])
            self.assertEqual(binding["stdin"].encode(), prepared["worker"])
            self.assertEqual(prepared["job_digest"], sha256(prepared["binding"]).hexdigest().encode())
            self.assertEqual([role for role, _ in prepared["children"]], [1, 1])

    def test_changed_selection_changes_full_request_binding_without_changing_mutation_key(self):
        value = selected_config(SHARED, SHARED_EXECUTION)
        original = self.prepared(value)
        for key, changed in ((MANIFEST, "/srv/hia/install/other.json"), (PIN, "e" * 64),
                             (EXECUTION, None), (DELIVERY, None)):
            variant = copy.deepcopy(value)
            profile = variant["configuration"]["hia_worker"]
            if changed is None:
                del profile[key]
                if key == DELIVERY:
                    del profile[EXECUTION]
            else:
                profile[key] = changed
            prepared = self.prepared(variant)
            self.assertEqual(prepared["job_key"], original["job_key"])
            for field in ("profile_digest", "request_digest", "job_digest", "binding"):
                self.assertNotEqual(prepared[field], original[field], (key, field))
        retry = self.prepared(value)
        self.assertEqual(retry, original)

    def test_absence_preserves_process_request_and_profile_identity(self):
        original = fixture()
        absent = self.prepared(original)
        original["configuration"]["hia_worker"].update(dict.fromkeys(SELECTORS))
        self.assertEqual(self.prepared(original), absent)


if __name__ == "__main__":
    unittest.main()
