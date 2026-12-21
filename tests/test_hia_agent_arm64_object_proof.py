"""Explicit ARM object proof selection, original owner custody and replay.

Controls never execute target instructions. OwnedProofTests require the pinned
real Z3 installation and invoke the actual public CLI/child, without a skip.
Synthetic capture failures are labeled controls, never native qualifications.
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
from tests.hia_owned_manifest_environment import owned_manifest_environment

from jsonschema import Draft202012Validator

from hepta import hia_arm64_object_proof as proof
from hepta.clang_capture import CaptureFailure, CaptureRejected
from hepta.hia_agent_contract import installation_manifest, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_hosted_scalar_producer import (
    ANDROID_PROFILE, MACOS_PROFILE, PROFILES, PROOF_PROFILE,
    HostedScalarObjectProducer, hosted_scalar_producer_scope,
)
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]


class ProofCase(unittest.TestCase):
    def setUp(self):
        retained = os.environ.get("HEPTA_HIA_ARM64_AGENT_PROOF_EVIDENCE")
        if retained:
            self.root = Path(retained).resolve() / self.id().rsplit(".", 1)[-1]
            self.root.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-agent-arm64-proof-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.counter = 0

    @contextmanager
    def selected(self, profile=MACOS_PROFILE, *, enabled=True, state=None):
        self.counter += 1
        with hosted_scalar_producer_scope(profile, proof_profile=PROOF_PROFILE if enabled else None):
            service = HIAAgentService(state or self.root / str(self.counter))
            client = ToolClient(service.call)
            try:
                session = Session(client, prefix="arm-proof-" + str(self.counter))
                yield service, session
            finally:
                (self.root / ("calls-" + str(self.counter) + ".json")).write_text(
                    json.dumps(client.records, sort_keys=True, indent=2) + "\n")
                service.close()

    def prepare(self, session):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze(example["workload"], objective=example["objective"],
                       budget={"max_total_wall_ms": 60000})
        candidate = session.import_program(example["core"])
        admitted = session.verify(candidate)
        emitted = session.emit(candidate, receipts=[admitted["verification_receipt"]], kind="object")
        return candidate, admitted, emitted

    def arguments(self, session, candidate, emitted):
        return session.arguments(candidate=candidate, base_program=None,
            validation_profile=session.profiles["validation"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": session.backend,
                "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]})

    def refuse(self, service, tool, arguments):
        response = service.call(tool, deepcopy(arguments))
        Draft202012Validator(service.tools[tool]["outputSchema"]).validate(response)
        self.assertEqual(response["status"], "rejected", response)
        self.assertNotIn("result", response)
        return response

    def read_evidence(self, service, response):
        result = response["result"]
        check = result["checks"][0]
        evidence, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
        return check, evidence


class AgentArm64ProofControls(ProofCase):
    def test_explicit_selection_changes_backend_and_default_omits_proof(self):
        identities = []
        for profile in PROFILES:
            with self.selected(profile, enabled=False) as (_, session):
                _, admitted, emitted = self.prepare(session)
                self.assertNotIn("hosted_scalar_object_proof_profile", emitted)
                for key in ("hosted_scalar_object_proof_profile", "target_triple", "object_format"):
                    self.assertNotIn(key, admitted)
                identities.append(installation_manifest())
            with self.selected(profile) as (_, session):
                _, admitted, emitted = self.prepare(session)
                current = installation_manifest()
                self.assertEqual(current["worker_sha256"], identities[-1]["worker_sha256"])
                self.assertNotEqual(current["backend_sha256"], identities[-1]["backend_sha256"])
                self.assertEqual(emitted["hosted_scalar_object_proof_profile"], PROOF_PROFILE)
                for key in ("hosted_scalar_object_proof_profile", "target_triple", "object_format"):
                    self.assertEqual(admitted[key], emitted[key])
                identities.append(current)
        self.assertEqual(len({row["backend_sha256"] for row in identities}), 4)

    def test_public_discovery_binds_example_guide_owner_and_supported_claims(self):
        with self.selected() as (service, session):
            self.assertEqual(len(service.tools), 12)
            validation = session.read_json(session.manifest["profile_manifests"]["validation"])
            self.assertEqual(validation["supported_claims"], ["core_admission", "lowering_refinement"])
            selected = validation["independent_native_refinement"]
            self.assertEqual((selected["method"], selected["artifact_profile"]), (proof.METHOD, PROOF_PROFILE))
            self.assertEqual(selected["maximum_owned_cli_timeout_ms"], 15000)
            self.assertFalse(selected["producer_reemission_used"])
            self.assertFalse(selected["execution_authority_granted"])
            guide = session.read(session.manifest["resources"]["hosted_arm64_object_proof_guide"])
            self.assertIn(PROOF_PROFILE.encode(), guide)
            examples = session.read_json(session.manifest["resources"]["verification_examples"])["examples"]
            self.assertEqual(examples["supplied_arm64_object"]["arguments"]["claims"], ["lowering_refinement"])
            self.assertEqual(examples["supplied_arm64_object"]["arguments"]["base_program"], None)
            owner = proof.source_identity()
            self.assertEqual(owner["owner"]["tool"]["sha256"], sha256(Path(owner["cli_path"]).read_bytes()).hexdigest())

    def test_proof_flag_requires_target_and_preserves_helper_conflicts(self):
        for profile in ("wrong-profile", False):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                HostedScalarObjectProducer(MACOS_PROFILE, profile)
        with self.assertRaises(ValueError):
            with hosted_scalar_producer_scope(proof_profile=PROOF_PROFILE):
                self.fail("proof without target was admitted")
        key = "HEPTA_HIA_WORKER_REPORT_MANIFEST"
        with owned_manifest_environment(os.environ, {key: "operator-owned-selection"}):
            with self.assertRaises(ValueError):
                with hosted_scalar_producer_scope(MACOS_PROFILE, proof_profile=PROOF_PROFILE):
                    self.fail("selected helper was bypassed")
            self.assertEqual(os.environ[key], "operator-owned-selection")
        base = [sys.executable, "-B", "-m", "hepta.hia_agent_worker", "--installation-manifest",
                "--hosted-scalar-object-proof-profile", PROOF_PROFILE]
        for extra in ([], ["--hosted-scalar-object-profile", MACOS_PROFILE,
                           "--selfhost-compiler-manifest", "must-not-open"]):
            completed = subprocess.run([*base, *extra], cwd=ROOT, capture_output=True, timeout=20)
            self.assertEqual(completed.returncode, 2, completed)
            self.assertEqual(completed.stdout, b"")

    def test_new_metadata_pairing_is_strict_in_both_schema_consumers(self):
        with self.selected() as (service, session):
            candidate, admitted, emitted = self.prepare(session)
            for tool, result in (("hia_emit", emitted), ("hia_verify", admitted)):
                original = {"contract_version": "hepta.hia.agent-native.v1", "request_id": "schema-control",
                            "status": "completed", "result": result}
                schema = service.tools[tool]["outputSchema"]
                for key, value in (("hosted_scalar_object_proof_profile", "wrong"),
                                   ("target_triple", "aarch64-linux-android"), ("object_format", "ELF64")):
                    bad = deepcopy(original)
                    bad["result"][key] = value
                    with self.subTest(tool=tool, key=key):
                        self.assertFalse(Draft202012Validator(schema).is_valid(bad))
                        with self.assertRaises(ValueError):
                            validate(bad, schema)

    def test_unsupported_claims_and_execution_do_not_invoke_owner(self):
        with self.selected() as (service, session):
            candidate, admitted, emitted = self.prepare(session)
            with patch.object(proof, "run", side_effect=AssertionError("unsupported request launched proof")):
                for claim in ("encoding_check", "behavior_equivalence"):
                    args = self.arguments(session, candidate, emitted)
                    args["claims"] = [claim]
                    args["base_program"] = candidate if claim == "behavior_equivalence" else None
                    rejected = self.refuse(service, "hia_verify", args)
                    self.assertEqual(rejected["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
                    self.assertEqual(rejected["error"]["phase"], "verification")
                args = session.arguments(baseline_artifact=emitted["native_artifact"],
                    candidate_artifact=emitted["native_artifact"], build_receipt=emitted["build_receipt"],
                    verification_receipts=[admitted["verification_receipt"]])
                self.assertEqual(self.refuse(service, "hia_evaluate", args)["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
                for method in (service._hia_adopt, service._hia_rollback, service.acquire_slot, service.release_slot):
                    with self.assertRaises(AgentRejected):
                        method({})
            self.assertEqual(service.store.db.execute("SELECT count(*) FROM slots").fetchone()[0], 0)

    def test_old_selection_keeps_machine_proof_refusal(self):
        with self.selected(enabled=False) as (service, session):
            candidate, _, emitted = self.prepare(session)
            with patch.object(proof, "run", side_effect=AssertionError("default enabled ARM proof")):
                rejected = self.refuse(service, "hia_verify", self.arguments(session, candidate, emitted))
            self.assertEqual(rejected["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")

    def test_insufficient_remaining_budget_is_unknown_without_launch_or_replay(self):
        with self.selected() as (service, session):
            candidate, _, emitted = self.prepare(session)
            arguments = self.arguments(session, candidate, emitted)
            with patch.object(service, "_remaining_ms", return_value=7000), \
                 patch.object(proof.clang_capture, "run_bounded", side_effect=AssertionError("owner launched without reserve")):
                response = session.client.call("hia_verify", arguments)
            check, evidence = self.read_evidence(service, response)
            self.assertEqual(check["status"], "unknown")
            self.assertEqual(evidence["owner"]["started"], False)
            self.assertEqual(evidence["queries"], [])
            self.assertIsNone(check["checker"]["solver"])
            with patch.object(proof, "run", side_effect=AssertionError("unknown request was relaunched")):
                self.assertEqual(service.call("hia_verify", arguments), response)

    def test_capture_failure_keeps_raw_prefix_and_unknown_cleanup(self):
        with self.selected() as (service, session):
            candidate, _, emitted = self.prepare(session)
            arguments = self.arguments(session, candidate, emitted)
            failure = CaptureRejected("E_CAPTURE_CONTROL", "synthetic bounded-capture failure")
            failure.capture = CaptureFailure(("synthetic-control",), None, b"retained-prefix", b"control-stderr", 99, 14)
            with patch.object(proof.clang_capture, "run_bounded", side_effect=failure) as capture:
                response = session.client.call("hia_verify", arguments)
            self.assertEqual(capture.call_count, 1)
            check, evidence = self.read_evidence(service, response)
            self.assertEqual(check["status"], "unknown")
            self.assertIsNone(evidence["owner"]["started"])
            self.assertFalse(evidence["owner"]["leader_reaped"])
            self.assertFalse(evidence["owner"]["cleanup_confirmed"])
            self.assertFalse(evidence["owner"]["terminal_accepted"])
            self.assertEqual(evidence["owner"]["stdout_total_bytes"], 99)
            raw = {row["name"]: service.store.get(row["artifact"], kind=proof.RAW_KIND)[0]
                   for row in evidence["raw_artifacts"]}
            self.assertEqual(raw["outer.stdout"], b"retained-prefix")
            self.assertEqual(raw["outer.stderr"], b"control-stderr")
            self.assertEqual(evidence["queries"], [])
            with patch.object(proof, "run", side_effect=AssertionError("failed owner was relaunched")):
                self.assertEqual(service.call("hia_verify", arguments), response)

    def test_final_context_deadline_cannot_publish_a_late_result(self):
        with self.selected() as (service, session):
            candidate, _, emitted = self.prepare(session)
            arguments = self.arguments(session, candidate, emitted)
            exhausted = False
            def fail_capture(*args, **kwargs):
                nonlocal exhausted
                exhausted = True
                raise OSError("synthetic launch failure followed by original deadline exhaustion")
            with patch.object(service, "_remaining_ms", side_effect=lambda context: 0 if exhausted else 15000), \
                 patch.object(proof.clang_capture, "run_bounded", side_effect=fail_capture):
                rejected = self.refuse(service, "hia_verify", arguments)
            self.assertEqual(rejected["error"]["code"], "E_HIA_BUDGET")


class AgentArm64OwnedProofTests(ProofCase):
    def prove(self, service, session, candidate, emitted):
        arguments = self.arguments(session, candidate, emitted)
        with patch.object(HostedScalarObjectProducer, "build", side_effect=AssertionError("proof reemitted object")), \
             patch.object(proof, "source_identity", wraps=proof.source_identity) as identity, \
             patch.object(proof.clang_capture, "run_bounded", wraps=proof.clang_capture.run_bounded) as capture:
            response = session.client.call("hia_verify", arguments)
        check, evidence = self.read_evidence(service, response)
        self.assertEqual(check["status"], "proved", evidence)
        self.assertEqual(capture.call_count, 1)
        self.assertNotIn("env", capture.call_args.kwargs)
        self.assertGreaterEqual(identity.call_count, 3)
        self.assertEqual(len({id(call.args[0]) for call in identity.call_args_list}), 1)
        return arguments, response, check, evidence

    def test_both_actual_objects_use_installed_owner_and_all_original_queries(self):
        for profile in PROFILES:
            with self.subTest(profile=profile), self.selected(profile) as (service, session):
                candidate, _, emitted = self.prepare(session)
                _, response, check, evidence = self.prove(service, session, candidate, emitted)
                self.assertEqual(check["checker"]["method"], proof.METHOD)
                self.assertEqual(check["checker"]["name"], proof.CHECKER)
                self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
                self.assertFalse(check["global_safety_proved"])
                self.assertFalse(check["execution_authority_granted"])
                self.assertTrue(evidence["owner"]["terminal_accepted"])
                self.assertTrue(evidence["owner"]["leader_reaped"])
                self.assertTrue(evidence["retention_complete"])
                self.assertFalse(evidence["owner"]["workspace_retained"])
                self.assertLessEqual(evidence["owner"]["internal_timeout_ms"], 15000)
                self.assertEqual([(row["name"], row["result"]) for row in evidence["validation"]["obligations"]],
                                 list(proof.OBLIGATIONS))
                self.assertEqual(len(evidence["queries"]), 5)
                for row, query in zip(evidence["validation"]["obligations"], evidence["queries"]):
                    self.assertNotIn("smt2", row)
                    data = session.read(query["artifact"])
                    self.assertEqual(sha256(data).hexdigest(), row["smt2_sha256"])
                    self.assertEqual(len(data), row["bytes"])
                raw = {row["name"]: service.store.get(row["artifact"], kind=proof.RAW_KIND)[0]
                       for row in evidence["raw_artifacts"]}
                stdout = json.loads(raw["outer.stdout"])
                self.assertEqual(stdout["receipt_sha256"], sha256(raw["owner/attempt.json"]).hexdigest())
                for name in ("owner/attempt.json", "owner/worker.json"):
                    self.assertEqual(json.loads(raw[name])["import_locations"], proof.import_locations())
                attempt = json.loads(raw["owner/attempt.json"])
                owners = evidence["source_identity"]["owner"]
                self.assertEqual(attempt["owner_before"], owners)
                self.assertEqual(attempt["owner_after"], owners)
                expected_roles = {"tool", "process_capture", "validation_owner_helpers"}
                helper = ("windows_capture.py" if os.name == "nt" else
                          "darwin_capture.py" if sys.platform == "darwin" else None)
                if helper is not None:
                    expected_roles.add("platform_process_capture")
                    captured = owners["platform_process_capture"]
                    self.assertEqual(captured["file"], helper)
                    self.assertEqual(captured["sha256"], sha256(
                        Path(proof.clang_capture.__file__).with_name(helper).read_bytes()).hexdigest())
                self.assertEqual(set(owners), expected_roles)
                self.assertTrue(all(value["result"] == value["expected"] for value in evidence["validation"]["obligations"]))
                self.assertFalse(json.loads(raw["owner/queries/validation.json"])["ok"])
                service._verification(response["result"]["verification_receipt"], session.context, candidate)

    def test_durable_completed_replay_reads_original_evidence_without_new_owner(self):
        state = self.root / "durable"
        with self.selected(ANDROID_PROFILE, state=state) as (service, session):
            candidate, _, emitted = self.prepare(session)
            arguments, response, _, _ = self.prove(service, session, candidate, emitted)
        with self.selected(ANDROID_PROFILE, state=state) as (service, _):
            with patch.object(proof, "run", side_effect=AssertionError("completed request reran CLI")):
                self.assertEqual(service.call("hia_verify", arguments), response)
                with patch.object(service, "_remaining_ms", return_value=0):
                    rejected = self.refuse(service, "hia_verify", arguments)
                self.assertEqual(rejected["error"]["code"], "E_HIA_BUDGET")
        with self.selected(ANDROID_PROFILE, enabled=False, state=state) as (service, _):
            rejected = self.refuse(service, "hia_verify", arguments)
            self.assertEqual(rejected["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_original_terminal_query_and_scope_corruption_is_refused(self):
        with self.selected() as (service, session):
            candidate, _, emitted = self.prepare(session)
            _, _, check, evidence = self.prove(service, session, candidate, emitted)
            binding, _, data = service._arm64_object_proof_inputs(check["subject"], session.context, service._program(candidate))
            variants = []
            changed = deepcopy(evidence); changed["artifact_binding"]["object_sha256"] = "0" * 64; variants.append(changed)
            changed = deepcopy(evidence); changed["queries"].reverse(); variants.append(changed)
            changed = deepcopy(evidence); changed["owner"]["returncode"] = 1; variants.append(changed)
            changed = deepcopy(evidence); changed["owner"]["cleanup_confirmed"] = False; variants.append(changed)
            changed = deepcopy(evidence); changed["source_identity"]["owner"]["tool"]["sha256"] = "0" * 64; variants.append(changed)
            changed = deepcopy(evidence); changed["source_identity"]["owner"]["unknown_capture_role"] = {}; variants.append(changed)
            if "platform_process_capture" in evidence["source_identity"]["owner"]:
                changed = deepcopy(evidence); changed["source_identity"]["owner"].pop("platform_process_capture"); variants.append(changed)
                changed = deepcopy(evidence); changed["source_identity"]["owner"]["platform_process_capture"]["file"] = "unselected_capture.py"; variants.append(changed)
                changed = deepcopy(evidence); changed["source_identity"]["owner"]["platform_process_capture"]["sha256"] = "0" * 64; variants.append(changed)
            changed = deepcopy(evidence); changed["validation"]["obligations"][-1]["result"] = "unknown"; variants.append(changed)
            for index, changed in enumerate(variants):
                with self.subTest(control=index), self.assertRaises(AgentRejected):
                    proof.check_retained(service.store, changed, binding, data)
            for field, value in (("deadline_met", False), ("checker_sha256", "0" * 64)):
                changed = deepcopy(evidence); changed[field] = value
                with self.subTest(control=field), self.assertRaises(AgentRejected):
                    proof.consume("proved", check["subject"], changed)


if __name__ == "__main__":
    unittest.main()
