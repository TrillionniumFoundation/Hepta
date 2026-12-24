"""Ordinary Worker/Agent tools, exact two-export objects, no target execution."""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_hosted_scalar_module_producer import (
    PROFILES, FIELD, VALIDATION_FIELD, VALIDATION_PROFILE,
    HostedScalarModuleObjectProducer, hosted_scalar_module_producer_scope,
)
from hepta.hia_hosted_scalar_producer import (
    PROFILES as LEGACY_PROFILES, hosted_scalar_producer_scope,
)
from hepta.hia_arm64_scalar_module import _lower
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "tests/fixtures/hia_host_region/scalars.hepta").read_text()
EXPECTED = ("f1caeb3d139ba9bf76a20c27ac0a7212f345ca2978cbe0eb0ef6fee46612e5c3",
            "41f9c2adc13165eba8103bf51681a339284a2b8b41170428abd98113283ac9ce")


class HostedScalarModuleAgentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {k: v for k, v in os.environ.items()
                                     if not k.startswith("HEPTA_HIA_")}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    @contextmanager
    def service(self, profile, path):
        with hosted_scalar_module_producer_scope(profile):
            service = HIAAgentService(path)
            try:
                yield service
            finally:
                service.close()

    def prepare(self, session):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze({**example["workload"], "entry": "hia_region_fold"}, objective=example["objective"],
                       budget={"max_native_wall_ms": 60000})
        candidate = session.import_program(SOURCE, format="hia-asm.v1")
        proof = session.verify(candidate)
        self.assertEqual(proof[FIELD], session.manifest["selected_capabilities"]["compiler"]["producer"]["profile"])
        self.assertEqual([row["status"] for row in proof["checks"]], ["proved"])
        self.assertNotIn(VALIDATION_FIELD, proof)
        self.assertFalse(proof["checks"][0]["execution_authority_granted"])
        args = session.arguments(candidate=candidate, backend_profile=session.backend,
            output_kind="object", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
            verification_receipts=[proof["verification_receipt"]])
        return candidate, args

    def check_build(self, session, result, target_index):
        self.assertEqual(result[FIELD], PROFILES[target_index])
        self.assertEqual(result[VALIDATION_FIELD], VALIDATION_PROFILE)
        self.assertFalse(result["native_execution_observed"])
        self.assertFalse(result["adopted"])
        self.assertFalse(result["linker_used"])
        self.assertNotIn("hosted_scalar_object_profile", result)
        self.assertNotIn("hosted_scalar_object_proof_profile", result)
        data = session.read(result["native_artifact"])
        self.assertEqual(sha256(data).hexdigest(), EXPECTED[target_index])
        receipt = session.read_json(result["build_receipt"])
        self.assertEqual(receipt["native_build"]["artifact_sha256"], EXPECTED[target_index])
        report = receipt["native_build"]["producer_receipt"]["supplied_object_validation"]
        self.assertEqual(report["profile"], VALIDATION_PROFILE)
        self.assertTrue(report["ok"])
        self.assertEqual(report["status"], "smt_validated_not_executed")
        self.assertEqual(report["object_binding"]["object_sha256"], EXPECTED[target_index])
        self.assertEqual(set(report["entries"]), {"hia_region_fold", "hia_region_byte"})
        self.assertFalse(report["scope"]["execution_authorized"])
        for row in report["entries"].values():
            self.assertEqual([obligation["result"] for obligation in row["obligations"]],
                             ["sat", "unsat", "unsat", "unsat", "unsat"])

    def refuse(self, service, tool, args):
        bad = service.call(tool, args)
        Draft202012Validator(service.tools[tool]["outputSchema"]).validate(bad)
        self.assertEqual(bad["status"], "rejected", bad)
        self.assertNotIn("result", bad)
        return bad

    def test_both_complete_objects_and_replay_without_reemission_or_resolve(self):
        for i, profile in enumerate(PROFILES):
            state = self.root / str(i)
            with self.service(profile, state) as service:
                session = Session(ToolClient(service.call), prefix="module")
                manifest = session.manifest["selected_capabilities"]
                self.assertFalse(manifest["execution"]["selected_profile_permits_target_execution"])
                self.assertEqual(manifest["backend"]["output_kinds"], ["object"])
                backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                self.assertEqual(backend["max_exports"], 8)
                self.assertFalse(backend["slot_supported"])
                candidate, args = self.prepare(session)
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("old direct x86 fallback")), \
                     patch("subprocess.run", side_effect=AssertionError("external producer")):
                    response = session.client.call("hia_emit", args)
                self.check_build(session, response["result"], i)
                wrong = session.arguments(candidate=candidate, base_program=None,
                    validation_profile=session.profiles["validation"], claims=["lowering_refinement"],
                    subject={"kind": "native_artifact", "backend_profile": session.backend,
                             "native_artifact": response["result"]["native_artifact"],
                             "build_receipt": response["result"]["build_receipt"]})
                self.assertEqual(self.refuse(service, "hia_verify", wrong)["error"]["code"],
                                 "E_HIA_HOSTED_SCALAR_MODULE_PROFILE")
                for tool in ("hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status"):
                    self.assertEqual(self.refuse(service, tool, {})["error"]["code"],
                                     "E_HIA_HOSTED_SCALAR_MODULE_PROFILE")
                with self.assertRaises(AgentRejected):
                    service.inspect_slot("test")
            with self.service(profile, state) as replay, \
                 patch.object(HostedScalarModuleObjectProducer, "build", side_effect=AssertionError("re-emission")), \
                 patch("hepta.hia_hosted_scalar_module_producer.validate_arm64_scalar_module_object",
                       side_effect=AssertionError("re-solves original report")):
                self.assertEqual(replay.call("hia_emit", args), response)
            with self.service(PROFILES[1-i], state) as foreign:
                self.assertEqual(self.refuse(foreign, "hia_emit", args)["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_refuted_second_body_cannot_publish_any_build_artifact(self):
        def wrong_lower(function):
            data, frame = _lower(function)
            if function["name"] == "hia_region_byte":
                altered = bytearray(data)
                for i in range(0, len(data), 4):
                    word = struct.unpack_from("<I", data, i)[0]
                    if word & 0xffe0fc00 == 0xab000000:
                        struct.pack_into("<I", altered, i, word ^ 0x40000000)
                        return bytes(altered), frame
                raise AssertionError("missing ADDS")
            return data, frame
        with self.service(PROFILES[0], self.root / "refused") as service:
            session = Session(ToolClient(service.call), prefix="refused")
            _, args = self.prepare(session)
            with patch("hepta.hia_arm64_scalar_module._lower", side_effect=wrong_lower):
                bad = self.refuse(service, "hia_emit", args)
            self.assertEqual(bad["error"]["code"], "E_HIA_HOSTED_SCALAR_MODULE_PROFILE")
            count = service.store.db.execute(
                "SELECT COUNT(*) FROM artifacts WHERE kind IN ('build-object','native','build-receipt')").fetchone()[0]
            self.assertEqual(count, 0)

    def test_selected_worker_stdio_and_exact_pins(self):
        for i, profile in enumerate(PROFILES):
            base = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                    "--hosted-scalar-module-object-profile", profile]
            manifest = subprocess.run([*base, "--installation-manifest"], cwd=ROOT,
                                      capture_output=True, timeout=25, check=True)
            identities = json.loads(manifest.stdout)
            with hosted_scalar_module_producer_scope(profile):
                self.assertEqual(installation_manifest(), identities)
            state = self.root / ("worker-" + str(i))
            cmd = [*base, "--state-root", str(state), "--request-json-stdin"]
            for kind in ("worker", "backend", "catalog"):
                cmd += ["--expected-" + kind + "-sha256", identities[kind + "_sha256"]]
            def invoke(tool, arguments):
                request = {"schema": "hia-agent-worker-request-v1", "tool": tool,
                    "arguments": arguments, "profile_sha256": sha256(wire(profile)).hexdigest(),
                    "catalog_sha256": identities["catalog_sha256"]}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                result = subprocess.run(cmd, input=wire(request), cwd=ROOT,
                                        capture_output=True, timeout=60, check=True)
                report = json.loads(result.stdout)
                self.assertTrue(report["complete"])
                self.assertEqual(report["request_sha256"], request["request_sha256"])
                self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
                return report["response"]
            session = Session(ToolClient(invoke), prefix="worker-module")
            _, args = self.prepare(session)
            actual = session.client.call("hia_emit", args)
            self.check_build(session, actual["result"], i)
            self.assertEqual(invoke("hia_emit", args), actual)
        # New profile is not an alias of the closed single-entry v1 selector.
        for flags in (
                ["--hosted-scalar-object-profile", PROFILES[0]],
                ["--hosted-scalar-module-object-profile", PROFILES[0], "--hosted-scalar-object-profile", LEGACY_PROFILES[0]],
                ["--hosted-scalar-module-object-profile", PROFILES[0], "--hosted-scalar-object-proof-profile", "hepta.hia.arm64-scalar-supplied-object-semantics.v1"],
                ["--hosted-scalar-module-object-profile", PROFILES[0], "--native-helpers-manifest", "unopened"],
                ["--hosted-scalar-module-object-profile", PROFILES[0], "--scalar-call-execution-profile", "scalar-call-loaded-execution-v1"]):
            bad = subprocess.run([sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                                 "--installation-manifest", *flags], cwd=ROOT,
                                 capture_output=True, timeout=15)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, b"")

    def test_compile_only_context_binds_issued_candidate_and_entry(self):
        with self.service(PROFILES[0], self.root / "contexts") as service:
            session = Session(ToolClient(service.call), prefix="contexts")
            example = session.read_json(session.manifest["resources"]["examples"])
            session.freeze(example["workload"], objective=example["objective"])
            raw = session.artifact(SOURCE)
            bad = self.refuse(service, "hia_candidate", session.arguments(
                change={"kind": "import", "format": "hia-asm.v1", "source": raw}))
            self.assertEqual(bad["error"]["code"], "E_HIA_HOSTED_SCALAR_MODULE_PROFILE")
            candidate, _ = self.prepare(session)
            previous = session.context
            session.freeze({**example["workload"], "entry": "hia_region_fold"}, objective=example["objective"])
            self.assertNotEqual(previous, session.context)
            for ref in (candidate, session.artifact(json.loads(session.read(candidate)))):
                result = self.refuse(service, "hia_verify", session.arguments(candidate=ref,
                    base_program=None, validation_profile=session.profiles["validation"],
                    subject={"kind": "core"}, claims=["core_admission"]))
                self.assertIn(result["error"]["code"], ("E_HIA_RECEIPT_BINDING", "E_HIA_ARTIFACT_AUTHORITY", "E_HIA_ARTIFACT_IDENTITY"))

    def test_ambient_and_nested_selection_refuses(self):
        with patch.dict(os.environ, {"HEPTA_HIA_WORKER_REPORT_MANIFEST": ""}):
            with self.assertRaises(ValueError):
                with hosted_scalar_module_producer_scope(PROFILES[0]):
                    pass
        with hosted_scalar_producer_scope(LEGACY_PROFILES[0]):
            with self.assertRaises(ValueError):
                with hosted_scalar_module_producer_scope(PROFILES[0]):
                    pass
        with hosted_scalar_module_producer_scope(PROFILES[0]):
            with self.assertRaises(ValueError):
                with hosted_scalar_module_producer_scope(PROFILES[1]):
                    pass

if __name__ == "__main__":
    unittest.main()
