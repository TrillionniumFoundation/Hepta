"""Real Agent proof production/replay plus retained-scope negative controls.

One tiny copy artifact is built; two real proofs cover production and a late
publication. Its generated function is never
executed. Corruption controls edit isolated private test records only; they
are not a public API to issue verification/build receipts.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

import z3
from jsonschema.exceptions import ValidationError

import hepta.hia_agent_service as service_module
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_dual_q32_proof import METHOD
from hepta.hia_proof_contract import _safe_core_method
from tests.test_hia_safe_core_dual_source import copy_document
from tools.hia_agent_native_qualification import Session, ToolClient


class DualAgentProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                and shutil.which("ld") and z3.get_version_string() == "4.15.4"):
            raise AssertionError("exact Linux/x86-64/GNU-ld/Z3 prerequisites are required, without skips")
        retained = os.environ.get("HIA_DUAL_Q32_AGENT_EVIDENCE")
        if retained:
            cls.root = Path(retained)
            cls.root.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-dual-agent-proof-")
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)
        cls.state_root, cls.files_root = cls.root / "state", cls.root / "files"
        cls.files_root.mkdir()
        cls.native_guard = patch("hepta.hia_agent_runner.run_native_batch",
                                 side_effect=AssertionError("generated artifact execution is forbidden in these tests"))
        cls.native_blocker = cls.native_guard.start()
        cls.addClassCleanup(cls.native_guard.stop)
        cls.service = HIAAgentService(cls.state_root, artifact_roots=(cls.files_root,), dual_q32_proof=True)
        cls.addClassCleanup(lambda: cls.service.close())
        cls.client = ToolClient(cls.service.call)
        cls.session = Session(cls.client, prefix="dual-q32-proof")
        cls.session.freeze({
            "schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": "copy_word", "max_buffer_bytes": 88}],
            "cases": [{"function": "copy_word",
                       "arguments": [{"bytes_hex": "0100000000000000"},
                                     {"byte_length": 8, "fill_byte": 0}],
                       "expected": {"status": "returned", "values": [7]}}],
            "warmup_iterations": 0, "repetitions": 1,
        }, objective={
            "schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0.0,
        }, budget={"max_candidates": 8})
        cls.candidate = cls.session.import_program(copy_document())
        cls.admitted = cls.session.verify(cls.candidate)
        cls.built = cls.session.emit(cls.candidate, receipts=[cls.admitted["verification_receipt"]])
        cls.arguments = cls.session.arguments(
            candidate=cls.candidate, base_program=None,
            validation_profile=cls.session.profiles["validation_dual_q32"],
            claims=["lowering_refinement"], subject={
                "kind": "native_artifact", "backend_profile": cls.session.backend,
                "native_artifact": cls.built["native_artifact"], "build_receipt": cls.built["build_receipt"],
            })
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("proof reemitted")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("proof relinked")):
            cls.response = cls.client.call("hia_verify", cls.arguments)
        cls.result = cls.response["result"]
        if cls.result["checks"][0]["status"] != "proved":
            raise AssertionError("actual dual Agent proof did not complete")
        cls.record = cls.session.read_json(cls.result["verification_receipt"])
        cls.evidence = cls.session.read_json(cls.record["checks"][0]["evidence_artifact"])
        cls.before_restart = []
        cls.rejections = []
        cls.client_schema_rejections = []

    @classmethod
    def tearDownClass(cls):
        (cls.root / "observations.json").write_text(json.dumps({
            "schema": "hepta.hia.dual-q32-agent-proof-test.v1",
            "test_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "installation": cls.service.identities,
            "tool_records": cls.before_restart + cls.client.records,
            "protocol_rejections": cls.rejections,
            "client_schema_rejections": cls.client_schema_rejections,
            "generated_artifact_execution_requested": False,
            "native_owner_or_lease_qualified": False,
            "test_outcome": "reported separately by unittest",
        }, indent=2) + "\n")

    def rewrite(self, record, evidence):
        record, evidence = deepcopy(record), deepcopy(evidence)
        check = record["checks"][0]
        evidence["proof_binding"] = {key: value for key, value in check.items()
                                     if key not in {"assumptions_artifact", "evidence_artifact"}}
        check["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        return self.service.store.json(record, "verification-receipt")

    def reject_arguments(self, args):
        response = self.client.call("hia_verify", args, expected_status="rejected")
        self.rejections.append(deepcopy(response))
        return response

    def test_actual_selected_proof_and_replay_bind_five_queries(self):
        self.native_blocker.assert_not_called()
        check = self.record["checks"][0]
        self.assertEqual(check["checker"]["method"], METHOD)
        self.assertEqual(len(self.evidence["queries"]), 5)
        for query, row in zip(self.evidence["queries"], self.evidence["validation"]["obligations"]):
            data, _ = self.service.store.get(
                query["result_artifact"], kind="dual-machine-validation-query-result")
            self.assertEqual(sha256(data).hexdigest(), query["result_sha256"])
            self.assertEqual(json.loads(data), row)
            self.assertEqual(query["result_name"], query["name"] + ".result.json")
        self.assertEqual(self.evidence["artifact_binding"]["foreign_buffer_exports"], [["copy_word", 88]])
        self.assertFalse(check["execution_authority_granted"])
        self.assertFalse(self.evidence["validation"]["claims"]["whole_recursive_ndu_objective_proved"])
        self.service._verification(self.result["verification_receipt"], self.session.context, self.candidate)
        with self.assertRaises(AgentRejected):
            _safe_core_method("proved", check["subject"], self.evidence)

    def test_default_service_and_default_profile_remain_closed(self):
        default = HIAAgentService(self.root / "default-state", artifact_roots=(self.files_root,))
        try:
            self.assertNotIn("validation_dual_q32", default.profiles)
            self.assertEqual(default.profiles["validation"], self.service.profiles["validation"])
            with self.assertRaises(AgentRejected):
                default._validation_profile(self.service.profiles["validation_dual_q32"])
        finally:
            default.close()
        args = deepcopy(self.arguments)
        args["request_key"] = self.session.key("old-profile")
        args["validation_profile"] = self.session.profiles["validation"]
        result = self.client.result("hia_verify", args)
        self.assertEqual(result["checks"][0]["status"], "unsupported")
        for value in (1, None, "true"):
            with self.subTest(value=value), self.assertRaises(AgentRejected):
                HIAAgentService(self.root / "invalid-selection", dual_q32_proof=value)

    def test_client_schema_rejects_core_lowering_before_dispatch(self):
        args = deepcopy(self.arguments)
        args["request_key"] = self.session.key("client-schema-core-lowering")
        args["subject"] = {"kind": "core"}
        before_records = len(self.client.records)
        with patch.object(self.client, "_call",
                          side_effect=AssertionError("invalid request reached service")) as dispatch:
            with self.assertRaises(ValidationError) as caught:
                self.client.call("hia_verify", args)
            dispatch.assert_not_called()
        self.assertEqual(len(self.client.records), before_records)
        self.assertEqual(caught.exception.validator, "oneOf")
        self.assertEqual(list(caught.exception.absolute_path), ["subject"])
        self.assertEqual(list(caught.exception.absolute_schema_path),
                         ["allOf", 1, "then", "properties", "subject", "oneOf"])
        self.client_schema_rejections.append({
            "tool": "hia_verify", "arguments": deepcopy(args),
            "status": "client_schema_rejected", "error_type": "ValidationError",
            "validator": caught.exception.validator,
            "instance_path": list(caught.exception.absolute_path),
            "schema_path": list(caught.exception.absolute_schema_path),
            "service_dispatch_count": dispatch.call_count,
            "tool_records_unchanged": len(self.client.records) == before_records,
        })

    def test_explicit_profile_rejects_other_claims_subjects_and_baselines(self):
        for field, value in (
            ("subject", {"kind": "canonical_lowering",
                         "backend_profile": self.session.backend,
                         "lowering_profile": self.session.profiles["lowering"]}),
            ("claims", ["core_admission"]),
            ("claims", ["lowering_refinement", "encoding_check"]), ("base_program", self.candidate),
        ):
            args = deepcopy(self.arguments)
            args["request_key"] = self.session.key("bad-scope")
            args[field] = value
            with self.subTest(field=field, value=value):
                response = self.reject_arguments(args)
                self.assertEqual(response["error"]["code"], "E_HIA_PROOF_SCOPE")

    def test_method_cannot_satisfy_another_issued_profile(self):
        record = deepcopy(self.record)
        record["validation_profile"] = self.session.profiles["validation"]
        with self.assertRaises(AgentRejected):
            self.service._verification(self.rewrite(record, self.evidence), self.session.context, self.candidate)

    def test_missing_reordered_unknown_late_and_mislabeled_evidence_rejects(self):
        mutations = [
            lambda e: e["validation"]["obligations"].pop(3),
            lambda e: e["validation"]["obligations"].pop(),
            lambda e: e["validation"]["obligations"].reverse(),
            lambda e: e["validation"]["obligations"][2].update(result="unknown"),
            lambda e: e["validation"]["obligations"][2].update(result="not_run", solver_timeout_ms=0),
            lambda e: e["validation"]["claims"].update(whole_recursive_ndu_objective_proved=True),
            lambda e: e["source_identity"].update({"hia_safe_core_dual_source.py": "0" * 64}),
            lambda e: e["solver"].update(library_sha256="0" * 64),
            lambda e: e.update(deadline_met=False),
            lambda e: e["artifact_binding"].update(foreign_buffer_exports=[]),
            lambda e: e["artifact_binding"].update(foreign_buffer_exports=[["copy_word", 87]]),
            lambda e: e["validation"].update(schema="hepta.hia.safe-core-machine-validation.v1"),
            lambda e: e["validation"].update(profile="hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v1"),
            lambda e: e["validation"].update(core_schema="hepta.hia.program.v8"),
        ]
        for index, mutate in enumerate(mutations):
            evidence = deepcopy(self.evidence)
            mutate(evidence)
            with self.subTest(index=index), self.assertRaises(AgentRejected):
                self.service._verification(self.rewrite(self.record, evidence), self.session.context, self.candidate)

    def test_actual_retained_query_and_final_bytes_are_rechecked(self):
        for reference in (self.evidence["queries"][0]["artifact"],
                          self.evidence["queries"][0]["result_artifact"], self.built["native_artifact"]):
            path = self.state_root / "artifacts" / reference["sha256"]
            original, mode = path.read_bytes(), path.stat().st_mode & 0o777
            try:
                path.chmod(0o600)
                path.write_bytes(original + b"\n")
                with self.subTest(artifact=reference["sha256"]), self.assertRaises(AgentRejected):
                    self.service._verification(self.result["verification_receipt"],
                                               self.session.context, self.candidate)
            finally:
                path.write_bytes(original)
                path.chmod(mode)
        self.service._verification(self.result["verification_receipt"], self.session.context, self.candidate)


    def test_result_companions_are_required_and_bound_to_full_rows(self):
        for mutation in ("missing", "wrong_name", "new_valid_artifact", "changed_validation_row"):
            evidence = deepcopy(self.evidence)
            query, row = evidence["queries"][0], evidence["validation"]["obligations"][0]
            if mutation == "missing":
                query.pop("result_artifact")
            elif mutation == "wrong_name":
                query["result_name"] = "other.smt2.result.json"
            elif mutation == "new_valid_artifact":
                changed = deepcopy(row)
                changed["elapsed_seconds"] += 1.0
                data = (json.dumps(changed, indent=2) + "\n").encode()
                query["result_artifact"] = self.service.store.put(data, "dual-machine-validation-query-result")
                query["result_sha256"] = sha256(data).hexdigest()
            else:
                row["elapsed_seconds"] += 1.0
            with self.subTest(mutation=mutation), self.assertRaises(AgentRejected):
                self.service._verification(self.rewrite(self.record, evidence), self.session.context, self.candidate)

    def test_publication_rejects_expiry_after_the_real_proof_consumer(self):
        remaining, real_proof = self.service._remaining_ms, service_module.proof_result
        expired, completed = [False], []

        def consume_then_expire(*args, **kwargs):
            result = real_proof(*args, **kwargs)
            if kwargs["evidence"].get("method") == METHOD and kwargs["status"] == "proved":
                completed.append(deepcopy(result))
                expired[0] = True
            return result

        args = deepcopy(self.arguments)
        args["request_key"] = self.session.key("late-publication")
        with patch.object(self.service, "_remaining_ms",
                          side_effect=lambda context: 0 if expired[0] else remaining(context)), \
                patch("hepta.hia_agent_service.proof_result", side_effect=consume_then_expire):
            response = self.reject_arguments(args)
        self.assertEqual(len(completed), 1)
        self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
        diagnostic = self.session.read_json(response["error"]["details_artifact"])
        self.assertEqual(diagnostic["checks"][0]["status"], "unknown")
        evidence = self.session.read_json(diagnostic["checks"][0]["evidence_artifact"])
        self.assertFalse(evidence["deadline_met"])
        self.assertEqual(len(evidence["queries"]), 5)
        self.assertTrue(evidence["validation"]["complete"])
        self.assertEqual(evidence["validation"]["status"], "smt_validated")

    def test_retained_consumption_rejects_expiry_after_the_real_consumer(self):
        remaining, real_proof = self.service._remaining_ms, service_module.proof_result
        expired, completed = [False], []

        def consume_then_expire(*args, **kwargs):
            result = real_proof(*args, **kwargs)
            if kwargs["evidence"].get("method") == METHOD:
                completed.append(deepcopy(result))
                expired[0] = True
            return result

        with patch.object(self.service, "_remaining_ms",
                          side_effect=lambda context: 0 if expired[0] else remaining(context)), \
                patch("hepta.hia_agent_service.proof_result", side_effect=consume_then_expire), \
                self.assertRaises(AgentRejected) as caught:
            self.service._verification(self.result["verification_receipt"], self.session.context, self.candidate)
        self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
        self.assertEqual(len(completed), 1)

    def test_replay_rejects_expiry_after_actual_retained_verification(self):
        remaining, real_verification = self.service._remaining_ms, self.service._verification
        expired, completed = [False], []

        def verify_then_expire(*args, **kwargs):
            result = real_verification(*args, **kwargs)
            completed.append(result["candidate_core_sha256"])
            expired[0] = True
            return result

        with patch.object(self.service, "_remaining_ms",
                          side_effect=lambda context: 0 if expired[0] else remaining(context)), \
                patch.object(self.service, "_verification", side_effect=verify_then_expire), \
                patch("hepta.hia_safe_core_dual_validation.validate_dual_q32_artifact",
                      side_effect=AssertionError("deadline replay reran SMT")), \
                self.assertRaises(AgentRejected) as caught:
            self.service._replay_verification(deepcopy(self.response), deepcopy(self.arguments))
        self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
        self.assertEqual(len(completed), 1)

    def test_z_exact_journal_replay_after_selected_service_restart(self):
        cls = type(self)
        cls.before_restart.extend(deepcopy(cls.client.records))
        cls.service.close()
        cls.service = HIAAgentService(cls.state_root, artifact_roots=(cls.files_root,), dual_q32_proof=True)
        cls.client = ToolClient(cls.service.call)
        cls.session.client = cls.client
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("replay reemitted")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("replay relinked")), \
                patch("hepta.hia_safe_core_dual_validation.validate_dual_q32_artifact",
                      side_effect=AssertionError("journal replay reran SMT")):
            self.assertEqual(cls.client.call("hia_verify", cls.arguments), cls.response)
        cls.service._verification(cls.result["verification_receipt"], cls.session.context, cls.candidate)
        cls.native_blocker.assert_not_called()


if __name__ == "__main__":
    unittest.main()
