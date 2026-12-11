"""Actual hosted ARM object production through the eleven-tool Agent boundary.

These source controls emit and inspect real objects. They do not execute ARM
instructions, run an SMT solver, qualify a device, or invent a native receipt.
"""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from hepta.hia_agent_contract import installation_manifest, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_hosted_scalar_producer import (
    ANDROID_PROFILE, MACOS_PROFILE, PROFILES, HostedScalarObjectProducer,
    hosted_scalar_producer_scope,
)
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]


class HostedScalarProducerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-agent-arm64-object-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.counter = 0

    @contextmanager
    def selected(self, profile, *, state=None):
        self.counter += 1
        with hosted_scalar_producer_scope(profile):
            service = HIAAgentService(state or self.root / str(self.counter))
            try:
                session = Session(ToolClient(service.call), prefix="arm-object-" + str(self.counter))
                yield service, session
            finally:
                service.close()

    def prepare(self, session, document=None):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze(example["workload"], objective=example["objective"])
        candidate = session.import_program(document or example["core"])
        check = session.verify(candidate)
        self.assertEqual([row["status"] for row in check["checks"]], ["proved"])
        self.assertFalse(check["checks"][0]["global_safety_proved"])
        self.assertFalse(check["checks"][0]["execution_authority_granted"])
        return candidate, check["verification_receipt"]

    def emit_arguments(self, session, candidate, receipt):
        return session.arguments(candidate=candidate, backend_profile=session.backend,
            output_kind="object", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
            verification_receipts=[receipt])

    def refuse(self, service, tool, arguments):
        response = service.call(tool, deepcopy(arguments))
        Draft202012Validator(service.tools[tool]["outputSchema"]).validate(response)
        self.assertEqual(response["status"], "rejected", response)
        self.assertNotIn("result", response)
        return response

    def test_selected_manifest_binds_target_without_changing_worker_source(self):
        direct = installation_manifest()
        identities = [direct]
        for profile in PROFILES:
            with self.subTest(profile=profile), hosted_scalar_producer_scope(profile):
                selected = installation_manifest()
                self.assertEqual(selected["worker_sha256"], direct["worker_sha256"])
                self.assertEqual(selected["catalog_sha256"], direct["catalog_sha256"])
                self.assertEqual(set(selected), set(direct))
                identities.append(selected)
        self.assertEqual(len({row["backend_sha256"] for row in identities}), 3)
        self.assertEqual(installation_manifest(), direct)

    def test_discovery_core_admission_and_actual_objects_for_both_targets(self):
        for profile, target, fmt in ((MACOS_PROFILE, "arm64-apple-macos13", "MACHO64"),
                                     (ANDROID_PROFILE, "aarch64-linux-android", "ELF64")):
            with self.subTest(profile=profile), self.selected(profile) as (service, session):
                self.assertEqual(len(service.tools), 11)
                backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                target_body = session.read_json(session.manifest["profile_manifests"]["target"])
                validation = session.read_json(session.manifest["profile_manifests"]["validation"])
                plans = session.read_json(session.manifest["profile_manifests"]["plan"])
                self.assertEqual((backend["target"], backend["object_format"]), (target, fmt))
                self.assertEqual(target_body["triple"], target)
                self.assertFalse(target_body["target_hardware_observed"])
                self.assertEqual(validation["supported_claims"], ["core_admission"])
                self.assertFalse(validation["independent_native_refinement"]["available"])
                self.assertEqual(plans["supported_schemas"], [])
                self.assertEqual(backend["output_kinds"], ["object"])
                self.assertFalse(backend["self_hosted"])
                guide = session.read(session.manifest["resources"]["hosted_arm64_object_guide"])
                self.assertIn(profile.encode(), guide)
                example = session.read_json(session.manifest["resources"]["examples"])
                self.assertEqual(example["core"]["schema"], "hepta.hia.program.v8")
                candidate, receipt = self.prepare(session)
                with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("x86 fallback")), \
                     patch("subprocess.run", side_effect=AssertionError("external tool invocation")):
                    result = session.client.result("hia_emit", self.emit_arguments(session, candidate, receipt))
                self.assertEqual((result["hosted_scalar_object_profile"], result["target_triple"], result["object_format"]),
                                 (profile, target, fmt))
                self.assertEqual(result["codegen_backend"], "hia-direct")
                self.assertFalse(result["linker_used"])
                self.assertFalse(result["native_execution_observed"])
                retained = session.read_json(result["build_receipt"])
                data = session.read(result["native_artifact"])
                self.assertEqual(data, session.read(retained["object_artifact"]))
                self.assertEqual(retained["native_build"]["artifact_sha256"], sha256(data).hexdigest())
                self.assertFalse(retained["native_build"]["producer_receipt"]["loaded_python_correspondence_proved"])
                self.assertEqual(retained["native_build"]["commands"], [])
                service._build_inputs(result["build_receipt"], session.context, result["native_artifact"])

    def test_unsigned_widths_and_parameter_boundary_match_public_emitters(self):
        from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
        from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
        for profile, emitter in ((MACOS_PROFILE, emit_macos_arm64_scalar_object),
                                  (ANDROID_PROFILE, emit_android_arm64_scalar_object)):
            with self.selected(profile) as (service, session):
                for width, count in (("u8", 0), ("u32", 6), ("u64", 1)):
                    with self.subTest(profile=profile, width=width, parameters=count):
                        document = scalar_document(width, count=count)
                        candidate, receipt = self.prepare(session, document)
                        result = session.client.result("hia_emit", self.emit_arguments(session, candidate, receipt))
                        actual = session.read(result["native_artifact"])
                        checked = verify_program(session.read(candidate))
                        self.assertEqual(actual, emitter(checked).object_bytes)

    def test_durable_replay_checks_same_retained_object_without_reemission(self):
        state = self.root / "durable"
        with self.selected(MACOS_PROFILE, state=state) as (service, session):
            candidate, receipt = self.prepare(session)
            arguments = self.emit_arguments(session, candidate, receipt)
            result = session.client.call("hia_emit", arguments)
        with self.selected(MACOS_PROFILE, state=state) as (service, _):
            with patch.object(HostedScalarObjectProducer, "build", side_effect=AssertionError("recompiled replay")):
                self.assertEqual(service.call("hia_emit", arguments), result)
        for profile in (ANDROID_PROFILE, None):
            with self.subTest(profile=profile), self.selected(profile, state=state) as (service, _):
                refused = self.refuse(service, "hia_emit", arguments)
                self.assertEqual(refused["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_outside_finite_core_is_refused_before_candidate_publication(self):
        candidates = [scalar_document(count=7), scalar_document(operations=65)]
        old = scalar_document()
        old["schema"] = "hepta.hia.program.v6"
        candidates.append(old)
        with self.selected(ANDROID_PROFILE) as (service, session):
            example = session.read_json(session.manifest["resources"]["examples"])
            session.freeze(example["workload"], objective=example["objective"])
            for document in candidates:
                source = session.artifact(document)
                self.refuse(service, "hia_candidate", session.arguments(change={
                    "kind": "import", "format": "core-json", "source": source}))

    def test_native_proofs_shared_output_and_machine_plans_are_explicitly_refused(self):
        with self.selected(ANDROID_PROFILE) as (service, session):
            candidate, receipt = self.prepare(session)
            emitted = session.emit(candidate, receipts=[receipt], kind="object")
            native = {"kind": "native_artifact", "backend_profile": session.backend,
                "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]}
            for claim, subject in (("behavior_equivalence", {"kind": "core"}),
                                    ("lowering_refinement", native), ("encoding_check", native)):
                args = session.arguments(candidate=candidate, base_program=candidate,
                    validation_profile=session.profiles["validation"], subject=subject, claims=[claim])
                self.assertEqual(self.refuse(service, "hia_verify", args)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            arguments = self.emit_arguments(session, candidate, receipt)
            arguments["output_kind"] = "shared"
            self.assertEqual(self.refuse(service, "hia_emit", arguments)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            arguments = self.emit_arguments(session, candidate, receipt)
            arguments["codegen"] = {"kind": "agent_plan", "plan_profile": session.profiles["plan"],
                "plan": candidate, "verification_receipt": receipt}
            self.assertEqual(self.refuse(service, "hia_emit", arguments)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            self.refuse(service, "hia_inspect", session.arguments(mutable=False, program=candidate, view="lowering"))

    def test_execution_and_slot_effects_are_unavailable(self):
        with self.selected(MACOS_PROFILE) as (service, session):
            candidate, receipt = self.prepare(session)
            emitted = session.emit(candidate, receipts=[receipt], kind="object")
            args = session.arguments(baseline_artifact=emitted["native_artifact"],
                candidate_artifact=emitted["native_artifact"], build_receipt=emitted["build_receipt"],
                verification_receipts=[receipt])
            self.assertEqual(self.refuse(service, "hia_evaluate", args)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            args = session.arguments(target_slot="unavailable", expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=emitted["native_artifact"], evaluation_receipt=receipt,
                verification_receipts=[receipt])
            self.assertEqual(self.refuse(service, "hia_adopt", args)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            args = session.arguments(target_slot="unavailable", expected_current={"generation": "0", "epoch": "0"},
                retained_generation="0", reason="finite profile refusal control")
            self.assertEqual(self.refuse(service, "hia_rollback", args)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
            for operation in (service._hia_adopt, service._hia_rollback, service.acquire_slot,
                              service.release_slot):
                with self.assertRaises(AgentRejected):
                    operation({})
            with self.assertRaises(AgentRejected):
                service.invoke_lease({}, "identity", [1])
            self.assertEqual(service.store.db.execute("SELECT count(*) FROM slots").fetchone()[0], 0)

    def test_operator_selection_conflicts_refuse_without_clearing_environment(self):
        for profile in ("unknown", "", False):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                with hosted_scalar_producer_scope(profile):
                    self.fail("unrecognized selection entered")
        key = "HEPTA_HIA_WORKER_REPORT_MANIFEST"
        with patch.dict(os.environ, {key: "operator-owned-selection"}):
            with self.assertRaises(ValueError):
                with hosted_scalar_producer_scope(MACOS_PROFILE):
                    self.fail("selected native owner was bypassed")
            self.assertEqual(os.environ[key], "operator-owned-selection")
        with self.selected(MACOS_PROFILE) as (service, _):
            with patch.dict(os.environ, {key: "later-owner-selection"}):
                self.refuse(service, "hia_describe", {"section": "manifest"})
                self.assertEqual(os.environ[key], "later-owner-selection")

    def test_worker_manifest_and_request_use_the_same_selected_backend(self):
        for profile in PROFILES:
            argv = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                    "--hosted-scalar-object-profile", profile]
            query = subprocess.run([*argv, "--installation-manifest"], cwd=ROOT,
                capture_output=True, check=True, timeout=20)
            identities = json.loads(query.stdout)
            request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_describe",
                "arguments": {"section": "manifest"}, "profile_sha256": sha256(wire(profile)).hexdigest(),
                "catalog_sha256": identities["catalog_sha256"]}
            request["request_sha256"] = sha256(wire(request)).hexdigest()
            state = self.root / ("worker-" + str(PROFILES.index(profile)))
            command = [*argv, "--request-json-stdin", "--state-root", str(state)]
            for field in ("worker", "backend", "catalog"):
                command += ["--expected-" + field + "-sha256", identities[field + "_sha256"]]
            response = subprocess.run(command, input=wire(request), cwd=ROOT, capture_output=True, timeout=20)
            self.assertEqual(response.returncode, 0, response.stderr)
            report = json.loads(response.stdout)
            self.assertTrue(report["complete"])
            self.assertEqual(report["response"]["status"], "completed")
            self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
            self.assertEqual(report["request_sha256"], request["request_sha256"])
        state = self.root / "forbidden-worker"
        for flag in ("--native-helpers-manifest", "--expected-native-helpers-sha256",
                     "--selfhost-compiler-manifest", "--selfhost-compiler-sha256", "--selfhost-delivery-profile"):
            response = subprocess.run([sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                "--installation-manifest", "--state-root", str(state),
                "--hosted-scalar-object-profile", MACOS_PROFILE, flag, "unopened"],
                cwd=ROOT, capture_output=True, timeout=20)
            self.assertEqual(response.returncode, 2)
            self.assertIn(b"exclusive", response.stderr)
            self.assertEqual(response.stdout, b"")
            self.assertFalse(state.exists())

    def test_default_direct_result_omits_all_arm_selection_fields(self):
        with self.selected(None) as (service, session):
            example = session.read_json(session.manifest["resources"]["examples"])
            session.freeze(example["workload"], objective=example["objective"])
            candidate = session.import_program(example["core"])
            check = session.verify(candidate)
            result = session.emit(candidate, receipts=[check["verification_receipt"]], kind="object")
            for name in ("hosted_scalar_object_profile", "target_triple", "object_format"):
                self.assertNotIn(name, result)
            self.assertEqual(result["codegen_backend"], "hia-direct")
            self.assertFalse(result["linker_used"])

    def test_target_format_result_schema_is_strict_in_both_validators(self):
        with self.selected(MACOS_PROFILE) as (service, session):
            candidate, receipt = self.prepare(session)
            response = session.client.call("hia_emit", self.emit_arguments(session, candidate, receipt))
            schema = service.tools["hia_emit"]["outputSchema"]
            for key, value in (("target_triple", "aarch64-linux-android"), ("object_format", "ELF64"),
                               ("linker_used", True), ("codegen_backend", "hia-selfhost")):
                bad = deepcopy(response)
                bad["result"][key] = value
                with self.subTest(key=key):
                    self.assertFalse(Draft202012Validator(schema).is_valid(bad))
                    with self.assertRaises(ValueError):
                        validate(bad, schema)

    def test_retained_producer_receipt_requires_current_exact_source_and_target(self):
        with self.selected(ANDROID_PROFILE) as (service, session):
            candidate, receipt = self.prepare(session)
            result = session.emit(candidate, receipts=[receipt], kind="object")
            record = session.read_json(result["build_receipt"])
            data = session.read(result["native_artifact"])
            program = verify_program(session.read(candidate))
            original = record["native_build"]["producer_receipt"]
            for key, value in (("source_snapshot_sha256", "0" * 64), ("core_sha256", "0" * 64),
                               ("target", "arm64-apple-macos13"), ("native_execution_established", True)):
                changed = deepcopy(original)
                changed[key] = value
                with self.subTest(key=key), self.assertRaises(AgentRejected):
                    service.hosted_scalar.check_receipt(changed, program, data)

    def test_bootstrap_from_public_discovery_without_a_client_catalog_checkout(self):
        from tests.test_hia_agent_tool_discovery import DiscoveredClient
        for profile in PROFILES:
            with self.subTest(profile=profile), self.selected(profile) as (service, _):
                client = DiscoveredClient(service.call)
                self.assertEqual(len(client.tools), 11)
                example = json.loads(client.read(client.manifest["resources"]["examples"]))
                frozen = client.call("hia_context", client.arguments(
                    compiler_profile=client.profiles["compiler"], target_profile=client.profiles["target"],
                    baseline_program=None, workload=client.artifact(example["workload"]),
                    objective=client.artifact(example["objective"]), budget={
                        "max_candidates": 2, "max_model_tokens": 0, "max_total_wall_ms": 30000,
                        "max_native_wall_ms": 1000, "max_memory_bytes": "67108864",
                        "cost_policy": client.artifact(example["cost_policy"])}))["result"]["context"]
                candidate = client.call("hia_candidate", client.arguments(context=frozen, change={
                    "kind": "import", "format": "core-json", "source": client.artifact(example["core"])}))["result"]["candidate"]
                verify_args = client.bind_verification("core_admission", {
                    "/request_key": "discovered-core-admission", "/context": frozen, "/candidate": candidate})
                proof = client.call("hia_verify", verify_args)["result"]
                emitted = client.call("hia_emit", client.arguments(context=frozen, candidate=candidate,
                    backend_profile=client.profiles["backend"], output_kind="object",
                    codegen={"kind": "canonical", "lowering_profile": client.profiles["lowering"]},
                    verification_receipts=[proof["verification_receipt"]]))["result"]
                self.assertEqual(emitted["hosted_scalar_object_profile"], profile)
                self.assertEqual(sha256(client.read(emitted["native_artifact"])).hexdigest(), emitted["native_artifact"]["sha256"])
                self.assertFalse(emitted["native_execution_observed"])


if __name__ == "__main__":
    unittest.main()
