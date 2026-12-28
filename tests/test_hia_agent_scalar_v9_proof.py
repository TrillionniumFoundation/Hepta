"""Static direct-emitter supplied ELF replay. Never load a generated image."""
from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_proof_contract import SCALAR_V9_SERVICE, SCALAR_V9_PROFILE
from hepta.hia_safe_core import ARTIFACT_PROFILE_V3, validate_safe_core_artifact
from tests.test_hia_agent_native_machine_validation import AVAILABLE, OBLIGATIONS
from tests.test_hia_agent_native_tools import AgentToolCase, ToolClient


def candidate_program(compare="compare.lt"):
    params = [{"name": arg, "type": "u32"} for arg in ("x", "y")]
    return {"exports": ["calculate"], "functions": [{"blocks": [{"id": "start", "ops": [
        {"args": ["x", "y"], "attrs": {}, "op": compare, "out": [{"name": "lt", "type": "bool"}]},
        {"args": ["lt", "x", "y"], "attrs": {}, "op": "select", "out": [{"name": "result", "type": "u32"}]}],
        "params": params, "term": {"op": "ret", "values": ["result"]}}], "effects": [], "entry": "start",
        "name": "calculate", "params": params, "returns": ["u32"]}], "module": "selectcost",
        "schema": "hepta.hia.program.v9"}


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 required")
class ScalarV9ProofTests(AgentToolCase):
    def prepare(self, *, document=None, kind="shared"):
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": "calculate", "arguments": [3, 5]}], "warmup_iterations": 0,
            "repetitions": 1}, objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "lowering_refinement"], "allow_unchanged": True,
            "min_improvement_ratio": 0.0})
        candidate = self.session.import_program(document or candidate_program())
        admitted = self.session.verify(candidate)
        built = self.session.emit(candidate, kind=kind, receipts=[admitted["verification_receipt"]])
        args = self.session.arguments(candidate=candidate, claims=["lowering_refinement"], base_program=None,
            validation_profile=self.session.profiles[SCALAR_V9_PROFILE], subject={"kind": "native_artifact",
                "backend_profile": self.session.backend, "native_artifact": built["native_artifact"],
                "build_receipt": built["build_receipt"]})
        return args, built, admitted["verification_receipt"]

    def test_explicit_proof_and_fresh_replay(self):
        args, built, _ = self.prepare()
        original = self.session.verify(args["candidate"], subject=args["subject"],
                                       claims=["encoding_check", "lowering_refinement"])
        self.assertEqual([r["status"] for r in original["checks"]], ["proved", "unsupported"])
        backend = self.client.result("hia_describe", {"section": "backend"})
        resource = self.service.profile_artifacts[SCALAR_V9_PROFILE]
        self.assertIn(resource, backend["resources"])
        self.assertEqual(resource["sha256"], args["validation_profile"]["sha256"])
        self.assertIs(self.session.read_json(resource)["evaluation_or_adoption_accepted"], False)
        with patch.object(self.service, "_compile", side_effect=AssertionError("producer re-emitted")):
            reply = self.client.result("hia_verify", args)
        check, = reply["checks"]
        self.assertEqual(check["status"], "proved")
        self.assertEqual(check["profile"], args["validation_profile"])
        self.assertIs(check["global_safety_proved"], False)
        self.assertIs(check["execution_authority_granted"], False)
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], ARTIFACT_PROFILE_V3)
        self.assertEqual(evidence["service_profile"], SCALAR_V9_SERVICE)
        self.assertEqual(evidence["validation"]["core_schema"], "hepta.hia.program.v9")
        self.assertEqual(evidence["validation"]["subject"]["final_image_sha256"], built["native_artifact"]["sha256"])
        self.assertEqual(evidence["validation"]["subject"]["object_sha256"],
            self.session.read_json(built["build_receipt"])["object_sha256"])
        self.assertEqual([(r["name"], r["result"]) for r in evidence["validation"]["obligations"]], OBLIGATIONS)
        for row in evidence["queries"]:
            self.assertEqual(sha256(self.session.read(row["artifact"])).hexdigest(), row["sha256"])
        self.service.close()
        self.service = HIAAgentService(self.state_root, artifact_roots=(self.files_root,))
        self.client = ToolClient(self.service.call)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact", wraps=validate_safe_core_artifact) as proof:
            self.assertEqual(self.client.result("hia_verify", args), reply)
            proof.assert_called_once()

    def test_second_core_is_checked_and_cannot_borrow_a_build(self):
        args, _, _ = self.prepare()
        other = self.session.import_program(candidate_program("compare.gt"))
        admitted = self.session.verify(other)
        different = self.session.emit(other, receipts=[admitted["verification_receipt"]])
        subject = dict(args["subject"], native_artifact=different["native_artifact"],
                       build_receipt=different["build_receipt"])
        self.reject("hia_verify", dict(args, subject=subject))
        correct = dict(args, candidate=other, subject=subject, request_key=self.session.key("other"))
        check, = self.client.result("hia_verify", correct)["checks"]
        self.assertEqual(check["status"], "proved")
        self.assertNotEqual(args["candidate"]["sha256"], other["sha256"])

    def test_static_review_does_not_admit_evaluation_or_reemission(self):
        args, built, core = self.prepare()
        proof = self.client.result("hia_verify", args)["verification_receipt"]
        receipts = [core, proof]
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("runner called")), \
                patch.object(self.service, "_compile", side_effect=AssertionError("new build")):
            result = self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"], verification_receipts=receipts))
            self.assertEqual(result["error"]["code"], "E_HIA_PROOF_SCOPE")
            self.reject("hia_emit", self.session.arguments(candidate=args["candidate"],
                backend_profile=self.session.backend, output_kind="shared", verification_receipts=receipts,
                codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]}))
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 0)
        self.assertEqual(self.service.store.db.execute("SELECT used_native_ns FROM execution_budgets").fetchone()[0], "0")

    def test_subject_profile_and_claim_scope(self):
        args, _, _ = self.prepare()
        for name, value in (("subject", {"kind": "core"}), ("claims", ["core_admission"]),
                           ("claims", ["encoding_check", "lowering_refinement"]),
                           ("base_program", args["candidate"]),
                           ("validation_profile", dict(args["validation_profile"], sha256="a" * 64))):
            with self.subTest(name=name):
                self.reject("hia_verify", dict(args, request_key=self.session.key("changed"), **{name:value}))

    def test_unlinked_and_other_schema_refused(self):
        for changes in (dict(kind="object"), dict(document=dict(candidate_program(), schema="hepta.hia.program.v8"))):
            with self.subTest(case=tuple(changes)):
                args, _, _ = self.prepare(**changes)
                self.reject("hia_verify", args)

    def test_forged_query_with_matching_digest_is_rechecked(self):
        args, _, _ = self.prepare()
        result = self.client.result("hia_verify", args)
        original = self.session.read_json(result["verification_receipt"])
        evidence = self.session.read_json(result["checks"][0]["evidence_artifact"])
        query = self.service.store.put(b"(check-sat)\n", "machine-validation-query")
        evidence["queries"][0].update(artifact=query, sha256=query["sha256"])
        evidence["validation"]["obligations"][0]["query_sha256"] = query["sha256"]
        original["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        forged = self.service.store.json(original, "verification-receipt")
        with self.assertRaisesRegex(AgentRejected, "differs from fresh validation"):
            self.service._verification(forged, args["context"], args["candidate"], static_replay=True)

    def test_retained_scope_and_solver_cannot_be_replaced(self):
        args, _, _ = self.prepare()
        result = self.client.result("hia_verify", args)
        record = self.session.read_json(result["verification_receipt"])
        original = self.session.read_json(result["checks"][0]["evidence_artifact"])
        for profile in ("validation", "validation_scalar_calls"):
            forged = self.service.store.json(dict(record, validation_profile=self.session.profiles[profile]),
                                              "verification-receipt")
            with self.assertRaises(AgentRejected):
                self.service._verification(forged, args["context"], args["candidate"], static_replay=True)
        for change in (lambda e:e.update(service_profile="other-profile"), lambda e:e.update(deadline_met=False),
                       lambda e:e["validation"].update(core_schema="hepta.hia.program.v8"),
                       lambda e:e["solver"].update(library_sha256="0"*64),
                       lambda e:e["validation"]["claims"].update(serialized_receipt_authorizes_execution=True)):
            evidence = deepcopy(original)
            change(evidence)
            record["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
            forged = self.service.store.json(record, "verification-receipt")
            with self.assertRaises(AgentRejected):
                self.service._verification(forged, args["context"], args["candidate"], static_replay=True)

    def test_expired_or_failed_replay_cannot_repeat_proved_status(self):
        args, _, _ = self.prepare()
        self.assertEqual(self.client.result("hia_verify", args)["checks"][0]["status"], "proved")
        with patch.object(self.service, "_remaining_ms", return_value=0):
            self.reject("hia_verify", args)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=ValueError("validation failed")):
            self.reject("hia_verify", args)

    def test_late_verification_is_unknown_and_late_replay_rejects(self):
        args, _, _ = self.prepare()
        with patch.object(self.service, "_remaining_ms", side_effect=[60000, 1, 0]):
            check, = self.client.result("hia_verify", args)["checks"]
        self.assertEqual(check["status"], "unknown")
        fresh = dict(args, request_key=self.session.key("repeat"))
        self.assertEqual(self.client.result("hia_verify", fresh)["checks"][0]["status"], "proved")
        with patch.object(self.service, "_remaining_ms", side_effect=[60000, 0]):
            result = self.reject("hia_verify", fresh)
        self.assertEqual(result["error"]["code"], "E_HIA_BUDGET")
