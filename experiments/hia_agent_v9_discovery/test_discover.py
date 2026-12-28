# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Local Agent service exercise. Never run emitted code."""
import base64
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import discover as d
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_agent_scalar_v9_proof import candidate_program, AVAILABLE


class Discovery(AgentToolCase):
    def plan(self, call=None, tools=None, **pins):
        defaults = dict(expected_worker=self.service.identities["worker_sha256"],
                        expected_catalog=self.service.catalog_sha256)
        defaults.update(pins)
        return d.discover(call or self.service.call, self.service.tools if tools is None else tools,
                          **defaults)

    def test_read_only(self):
        called = []

        def call(tool, args):
            called.append(tool)
            return self.service.call(tool, args)

        report, opcodes, fragment = self.plan(call)
        self.assertEqual(set(called), d.READ)
        self.assertEqual(report["default_language"], "hepta.hia.program.v8")
        self.assertEqual(opcodes["core_schema"], d.CORE)
        self.assertEqual(report["outcome"], "explicit_static_review_available")
        self.assertEqual(fragment["validation_profile"], self.session.profiles[d.PROFILE])
        self.assertFalse(report["execution_authority"])
        self.assertFalse(report["proof_performed"])

    @unittest.skipUnless(AVAILABLE, "requires the Linux x86-64 static proof toolchain")
    def test_use_profile_on_real_issued_elf(self):
        _, _, fields = self.plan()
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": "calculate", "arguments": [3, 5]}],
            "warmup_iterations": 0, "repetitions": 1},
            objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                       "required_claims": ["core_admission", "lowering_refinement"],
                       "min_improvement_ratio": 0.0, "allow_unchanged": True})
        candidate = self.session.import_program(candidate_program())
        admitted = self.session.verify(candidate)
        built = self.session.emit(candidate, kind="shared", receipts=[admitted["verification_receipt"]])
        subject = dict(kind="native_artifact", backend_profile=self.session.backend,
                       native_artifact=built["native_artifact"], build_receipt=built["build_receipt"])
        args = self.session.arguments(candidate=candidate, subject=subject, **fields)
        with patch.object(self.service, "_compile", side_effect=AssertionError("re-emission")):
            check, = self.client.result("hia_verify", args)["checks"]
        self.assertEqual(check["status"], "proved")
        self.assertIs(check["execution_authority_granted"], False)
        self.assertIs(check["global_safety_proved"], False)
        observed = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(observed["validation"]["subject"]["final_image_sha256"],
                         built["native_artifact"]["sha256"])
        self.assertEqual(observed["service_profile"], d.SERVICE)

    def test_visible_transport_limits(self):
        tools = set(self.service.tools)
        report, _, fields = self.plan(tools=tools-{"hia_slot_status"})
        self.assertFalse(report["slot_status_visible"])
        self.assertIsNotNone(fields)
        for name in d.BUILD-d.READ:
            report, _, fields = self.plan(tools=tools-{name})
            self.assertEqual(report["missing_build_tools"], [name])
            self.assertIsNone(fields)
        for name in d.READ:
            with self.assertRaises(d.Refused):
                self.plan(tools=tools-{name})

    def test_expectations(self):
        for name in ("expected_worker", "expected_catalog"):
            with self.assertRaises(d.Refused):
                self.plan(**{name: "0"*64})

    def test_response_mismatch(self):
        for mode in ("accepted", "status", "language", "manifest", "artifact", "digest", "cycle"):
            def call(tool, args):
                if mode == "accepted":
                    return {"status": "accepted"}
                reply = deepcopy(self.service.call(tool, args))
                result = reply["result"]
                if mode == "status":
                    reply["status"] = "unknown"
                if tool == "hia_describe" and args["section"] == "language":
                    if mode == "language":
                        result["language_catalogs"][0]["id"] = "hepta.hia.program.v8"
                    if mode == "manifest":
                        result["manifest"]["id"] += "-changed"
                if tool == "hia_read":
                    if mode == "artifact":
                        result["artifact"]["uri"] += "-changed"
                    if mode == "digest":
                        result["content"] = "x"
                    if mode == "cycle":
                        result["next_cursor"] = "same"
                return reply
            with self.subTest(mode=mode), self.assertRaises(d.Refused):
                self.plan(call)

    def test_profile_absent_or_inconsistent(self):
        original = d.read
        for mode in ("none", "missing", "authority", "foreign", "wrong_target"):
            def read(*args, **kwargs):
                data = original(*args, **kwargs)
                if "selected_capabilities" in data:
                    caps = data["selected_capabilities"]
                    if mode == "none":
                        del data["profiles"][d.PROFILE], data["profile_manifests"][d.PROFILE]
                        del caps["proof"][d.PROFILE]
                    if mode == "missing":
                        del caps["proof"][d.PROFILE]
                    if mode == "wrong_target":
                        caps["backend"]["target"] = "unavailable"
                    if mode == "authority":
                        caps["proof"][d.PROFILE]["declaration"]["execution_authority_granted"] = True
                if data.get("service_profile") == d.SERVICE:
                    if mode == "authority":
                        data["execution_authority_granted"] = True
                    if mode == "foreign":
                        data["implementation"]["worker_sha256"] = "f"*64
                return data
            with self.subTest(mode=mode), patch.object(d, "read", read):
                if mode == "none":
                    report, _, fields = self.plan()
                    self.assertEqual(report["outcome"], "missing_v9_validation_profile")
                    self.assertIsNone(fields)
                else:
                    with self.assertRaises(d.Refused):
                        self.plan()

    def test_bytes_and_framing(self):
        for raw in (b'{"n":0}', b'{"n":0,"n":1}', b'{"n":NaN}', b'[]'):
            ref = dict(id="a-test", uri="hia://artifacts/test", sha256=sha256(raw).hexdigest())
            def call(tool, args):
                return {"status": "completed", "result": dict(artifact=ref, encoding="base64",
                    content=base64.b64encode(raw).decode(), next_cursor=None)}
            if raw == b'{"n":0}':
                self.assertEqual(d.read(call, "a"*64, ref), {"n": 0})
            else:
                with self.assertRaises(d.Refused):
                    d.read(call, "a"*64, ref)


if __name__ == "__main__":
    unittest.main()
