"""Real compiler/object/final proofs for an explicitly selected Agent profile.

Generated programs are never loaded, evaluated or adopted by these controls.
The compiler fixture is cold-qualified only when the original matching cold
report is explicitly supplied; a development compiler stays labelled as such.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_compiler_producer import (SELFHOST_SCALAR_SHARED_DELIVERY,
    SelfhostProducer, compiler_producer_scope)
from hepta.hia_selfhost_shared_proof import METHOD, consume
from tools.hia_agent_native_qualification import (Session, ToolClient, add_program,
                                                  exhaustive_u8_workload)

ROOT = Path(__file__).resolve().parents[1]


class SharedProducerConfigurationTests(unittest.TestCase):
    def test_delivery_selection_requires_paired_operator_pins_before_state(self):
        with tempfile.TemporaryDirectory(prefix="hia-shared-config-") as temporary:
            state = Path(temporary) / "state"
            environment = {key: value for key, value in os.environ.items()
                           if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
            result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m",
                "hepta.hia_agent_worker", "--installation-manifest", "--state-root", str(state),
                "--selfhost-delivery-profile", SELFHOST_SCALAR_SHARED_DELIVERY],
                cwd=ROOT, env=environment, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"requires both compiler manifest and SHA256", result.stderr)
            self.assertFalse(state.exists())

    def test_unknown_delivery_profiles_refuse_before_manifest_or_execution(self):
        with patch("hepta.hia_compiler_producer._Selection",
                   side_effect=AssertionError("manifest inspected")):
            for value in ("shared", "", True, 1, {}):
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "unknown"):
                    SelfhostProducer("/missing/manifest", "0" * 64, delivery_profile=value)


class AgentSelfhostSharedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_program_selfhost import SelfhostBuildNativeTests
        class CompilerFixture(SelfhostBuildNativeTests):
            pass
        CompilerFixture.setUpClass()
        cls.addClassCleanup(CompilerFixture.doClassCleanups)
        cls.fixture = CompilerFixture

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-agent-selfhost-shared-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = self.root / "compiler-manifest.json"
        shutil.copyfile(self.fixture.executable, self.root / self.fixture.executable.name)
        self.manifest.write_bytes(wire(self.fixture.manifest_value) + b"\n")
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        self.direct_identity = installation_manifest()
        self.object_producer = SelfhostProducer(self.manifest, self.pin)
        scope = compiler_producer_scope(self.manifest, self.pin,
                                       delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY)
        self.producer = scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        self.state = self.root / "state"
        self.service = HIAAgentService(self.state)
        self.addCleanup(lambda: self.service.close())
        self.client = ToolClient(self.service.call)
        self.session = Session(self.client, prefix=self._testMethodName)

    def prepare(self, document=None, workload=None):
        if document is None:
            document = add_program()
            document["schema"] = "hepta.hia.program.v8"
        self.session.freeze(workload or exhaustive_u8_workload(), budget={"max_total_wall_ms": 60000})
        candidate = self.session.import_program(document)
        check = self.session.verify(candidate)
        self.assertEqual(check["checks"][0]["status"], "proved")
        return candidate, check["verification_receipt"]

    def subject(self, emitted):
        return {"kind": "native_artifact", "backend_profile": self.session.backend,
                "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]}

    def proof_arguments(self, candidate, emitted):
        return self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation"], subject=self.subject(emitted),
            claims=["lowering_refinement"])

    def test_discovery_and_actual_emit_separate_raw_object_from_proved_shared(self):
        backend = self.session.read_json(self.session.manifest["profile_manifests"]["backend"])
        validation = self.session.read_json(self.session.manifest["profile_manifests"]["validation"])
        original = self.object_producer.description()
        self.assertNotIn("delivery_profile", original)
        self.assertEqual(self.producer.description(),
                         {**original, "delivery_profile": SELFHOST_SCALAR_SHARED_DELIVERY})
        self.assertEqual(self.service.identities["worker_sha256"], self.direct_identity["worker_sha256"])
        self.assertNotEqual(self.service.identities["backend_sha256"],
            self.object_producer.backend_identity(self.direct_identity["worker_sha256"]))
        self.assertEqual(backend["output_kinds"], ["shared"])
        self.assertEqual(backend["runtime_imports"], [])
        self.assertEqual(backend["max_exports"], 1)
        self.assertFalse(backend["evaluate_supported"])
        self.assertFalse(backend["adopt_supported"])
        self.assertIn("no slot or execution consumer", self.session.manifest["consumer_api"])
        self.assertIn("unavailable", self.session.manifest["initial_slot"])
        self.assertTrue(backend["fresh_independent_proof_before_publication"])
        self.assertEqual(validation["independent_native_refinement"]["method"], METHOD)
        example = self.session.read_json(self.session.manifest["resources"]["examples"])
        candidate, admitted = self.prepare(example["core"], example["workload"])
        with patch("hepta.hia_program_native._Emitter.render", side_effect=AssertionError("hosted emitter")):
            emitted = self.session.emit(candidate, receipts=[admitted])
        self.assertEqual(emitted["selfhost_delivery_profile"], SELFHOST_SCALAR_SHARED_DELIVERY)
        self.assertEqual(emitted["codegen_backend"], "hia-selfhost")
        self.assertTrue(emitted["linker_used"])
        self.assertFalse(emitted["native_execution_observed"])
        self.assertFalse(emitted["adopted"])
        build = self.session.read_json(emitted["build_receipt"])
        self.assertEqual(build["schema"], "hepta.hia.agent.build.v3")
        native = build["native_build"]
        linked = self.session.read_json(native["linked_receipt"])
        obj = self.session.read(native["object_artifact"])
        final = self.session.read(emitted["native_artifact"])
        self.assertNotEqual(obj, final)
        self.assertEqual(native["producer_receipt"]["artifact_sha256"], sha256(obj).hexdigest())
        self.assertEqual(linked["producer_receipt"], native["producer_receipt"])
        self.assertEqual(linked["object_bytes_hex"], obj.hex())
        self.assertEqual(linked["artifact_sha256"], sha256(final).hexdigest())
        self.assertEqual(linked["validation"]["status"], "smt_validated")
        self.assertTrue(linked["claims"]["mcp_profile_enabled"])
        self.assertFalse(linked["claims"]["generated_program_executed"])
        self.assertEqual(len(native["linked_validation_queries"]), 5)
        for query in native["linked_validation_queries"]:
            self.assertEqual(sha256(self.session.read(query["artifact"])).hexdigest(), query["sha256"])
        self.service._build_inputs(emitted["build_receipt"], self.session.context, emitted["native_artifact"])

    def test_requested_refinement_is_fresh_and_replay_keeps_original_query_identity(self):
        from hepta.hia_safe_core import validate_safe_core_artifact
        candidate, admitted = self.prepare()
        emitted = self.session.emit(candidate, receipts=[admitted])
        arguments = self.proof_arguments(candidate, emitted)
        with (patch.object(self.producer, "build", side_effect=AssertionError("reemission")),
              patch("hepta.hia_program_native._Emitter.render", side_effect=AssertionError("hosted emitter")),
              patch("hepta.hia_safe_core.validate_safe_core_artifact", wraps=validate_safe_core_artifact) as proofs):
            response = self.client.call("hia_verify", arguments)
            self.assertEqual(proofs.call_count, 1)
            self.assertEqual(self.client.call("hia_verify", arguments), response)
            self.assertEqual(proofs.call_count, 1)
            second = self.client.call("hia_verify", self.proof_arguments(candidate, emitted))
            self.assertEqual(proofs.call_count, 2)
        check = response["result"]["checks"][0]
        self.assertEqual((check["status"], check["checker"]["method"]), ("proved", METHOD))
        self.assertFalse(check["global_safety_proved"])
        self.assertFalse(check["execution_authority_granted"])
        self.assertTrue({"checker_soundness", "whole_language_soundness", "caller_ffi_loader_validity"}
                        <= {item["id"] for item in check["unproved_obligations"]})
        evidence = self.session.read_json(check["evidence_artifact"])
        other = self.session.read_json(second["result"]["checks"][0]["evidence_artifact"])
        self.assertEqual(len(evidence["queries"]), 5)
        # The store may deduplicate equal query bytes. Freshness is established
        # by two actual checker calls, not by assuming different artifact IDs.
        self.assertEqual(len(other["queries"]), 5)
        self.assertEqual(evidence["validation"]["subject"], other["validation"]["subject"])
        self.assertEqual(evidence["artifact_binding"]["native_artifact"], emitted["native_artifact"])
        self.assertEqual(evidence["artifact_binding"]["build_receipt"], emitted["build_receipt"])
        self.service._verification(response["result"]["verification_receipt"], self.session.context, candidate)

    def test_encoding_remains_same_producer_comparison_and_not_the_refinement_claim(self):
        candidate, admitted = self.prepare()
        emitted = self.session.emit(candidate, receipts=[admitted])
        original = self.producer.build
        with patch.object(self.producer, "build", wraps=original) as builds:
            encoded = self.session.encoding(candidate, emitted)
        self.assertEqual(builds.call_count, 1)
        check = encoded["checks"][0]
        self.assertEqual(check["status"], "proved")
        self.assertEqual(check["checker"]["method"], "complete_native_rederivation")
        self.assertIn("independent_encoding_semantics", {item["id"] for item in check["unproved_obligations"]})

    def test_wrong_delivery_and_out_of_scope_core_refuse_before_compiler(self):
        candidate, admitted = self.prepare()
        with patch.object(self.producer, "build", side_effect=AssertionError("unexpected compiler")):
            wrong_kind = self.client.call("hia_emit", self.session.arguments(candidate=candidate,
                backend_profile=self.session.backend, output_kind="object",
                codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
                verification_receipts=[admitted]), expected_status="rejected")
            self.assertEqual(wrong_kind["error"]["code"], "E_HIA_SELFHOST_PROFILE")
            document = add_program(typ="u32")
            document["schema"] = "hepta.hia.program.v8"
            outside = self.session.import_program(document)
            refused = self.client.call("hia_emit", self.session.arguments(candidate=outside,
                backend_profile=self.session.backend, output_kind="shared",
                codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
                verification_receipts=[]), expected_status="rejected")
            self.assertIn("u8", refused["error"]["message"])

    def test_evaluation_and_adoption_refuse_without_loading_or_slot_mutation(self):
        candidate, admitted = self.prepare()
        emitted = self.session.emit(candidate, receipts=[admitted])
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("native execution")):
            evaluated = self.client.call("hia_evaluate", self.session.arguments(
                baseline_artifact=emitted["native_artifact"], candidate_artifact=emitted["native_artifact"],
                build_receipt=emitted["build_receipt"], verification_receipts=[admitted]),
                expected_status="rejected")
            adopted = self.client.call("hia_adopt", self.session.arguments(target_slot="shared-disabled",
                expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=emitted["native_artifact"], evaluation_receipt=admitted,
                verification_receipts=[admitted]), expected_status="rejected")
        self.assertEqual(evaluated["error"]["code"], "E_HIA_EXECUTION_PROFILE")
        self.assertEqual(adopted["error"]["code"], "E_HIA_EXECUTION_PROFILE")
        self.assertEqual(self.service.store.db.execute("SELECT count(*) FROM slots").fetchone()[0], 0)

    def test_absent_budget_and_incomplete_proof_remain_non_proofs(self):
        candidate, admitted = self.prepare()
        emitted = self.session.emit(candidate, receipts=[admitted])
        with (patch.object(self.service, "_remaining_ms", return_value=0),
              patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("no proof budget"))):
            unknown = self.client.call("hia_verify", self.proof_arguments(candidate, emitted))["result"]
        self.assertEqual(unknown["checks"][0]["status"], "unknown")
        self.assertFalse(unknown["checks"][0]["execution_authority_granted"])
        proved = self.client.call("hia_verify", self.proof_arguments(candidate, emitted))["result"]
        check = proved["checks"][0]
        evidence = self.session.read_json(check["evidence_artifact"])
        for mutation in (lambda value: value.update(deadline_met=False),
                         lambda value: value["validation"].update(complete=False),
                         lambda value: value["validation"]["obligations"].pop(),
                         lambda value: value["validation"]["subject"].pop("artifact_layout")):
            changed = deepcopy(evidence)
            mutation(changed)
            with self.assertRaises(AgentRejected):
                consume("proved", check["subject"], changed)

    def test_selected_api_rejects_a_distinct_producer_without_clearing_active_scope(self):
        from hepta.hia_selfhost_scalar_shared import _explicit_selection, SelfhostScalarSharedRejected
        from hepta.hia_compiler_producer import selected_compiler_producer
        other = SelfhostProducer(self.manifest, self.pin,
                                 delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY)
        with self.assertRaises(SelfhostScalarSharedRejected):
            _explicit_selection(other)
        with self.assertRaises(SelfhostScalarSharedRejected):
            _explicit_selection()
        self.assertIs(selected_compiler_producer(), self.producer)
        _explicit_selection(self.producer)

    def test_actual_worker_argv_and_request_share_the_selected_backend_identity(self):
        candidate, admitted = self.prepare()
        identities = installation_manifest()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        argv = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
            "--selfhost-compiler-manifest", str(self.manifest), "--selfhost-compiler-sha256", self.pin,
            "--selfhost-delivery-profile", SELFHOST_SCALAR_SHARED_DELIVERY]
        probe = subprocess.run([*argv, "--installation-manifest"], cwd=ROOT,
            env=environment, capture_output=True, timeout=20)
        self.assertEqual(probe.returncode, 0, probe.stderr.decode(errors="replace"))
        self.assertEqual(json.loads(probe.stdout), identities)
        arguments = self.session.arguments(candidate=candidate, backend_profile=self.session.backend,
            output_kind="shared", codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
            verification_receipts=[admitted])
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit", "arguments": arguments,
            "profile_sha256": "1" * 64, "catalog_sha256": identities["catalog_sha256"]}
        request["request_sha256"] = sha256(wire(request)).hexdigest()
        worker = [*argv, "--state-root", str(self.state), "--request-json-stdin"]
        for field in ("worker", "backend", "catalog"):
            worker += ["--expected-" + field + "-sha256", identities[field + "_sha256"]]
        self.service.close()
        result = subprocess.run(worker, cwd=ROOT, env=environment, input=wire(request),
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        report = json.loads(result.stdout)
        self.assertTrue(report["complete"])
        self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
        self.assertEqual(report["request_sha256"], request["request_sha256"])
        self.assertEqual(report["response"]["status"], "completed", report)
        emitted = report["response"]["result"]
        self.assertEqual(emitted["selfhost_delivery_profile"], SELFHOST_SCALAR_SHARED_DELIVERY)
        self.assertFalse(emitted["native_execution_observed"])
        self.service = HIAAgentService(self.state)
        self.service._build_inputs(emitted["build_receipt"], self.session.context, emitted["native_artifact"])


if __name__ == "__main__":
    unittest.main()
