"""Explicit scalar-call proof selection and actual retained-receipt consumers.

Positive evaluation runs the proved real shared image. Negative-control images
are never loaded; corruption fixtures model internal-store mistakes, not a
public API for manufacturing verification or build receipts.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from unittest.mock import patch
import unittest

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_machine_x64 import Code
from hepta.hia_proof_contract import _safe_core_method
from hepta.hia_scalar_call_proof import METHOD
from tests.test_hia_agent_native_machine_validation import AVAILABLE
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_safe_core_calls import repeated_document, depth_document
from tests.test_hia_program import b, branch, c, f, i, jump, ret
from tools.hia_agent_native_qualification import ToolClient


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class AgentScalarCallProofTests(AgentToolCase):
    def setUp(self):
        super().setUp()
        self.before_restart_records = []
        self.rejection_records = []
        self.lease_observations = []

    def reject(self, tool, arguments):
        response = super().reject(tool, arguments)
        self.rejection_records.append({"tool": tool, "arguments": deepcopy(arguments),
                                       "response": deepcopy(response)})
        return response

    def tearDown(self):
        try:
            self.service.close()
        finally:
            try:
                output = os.environ.get("HIA_AGENT_SCALAR_CALL_EVIDENCE")
                if output:
                    destination = Path(output) / self._testMethodName
                    destination.mkdir(parents=True)  # Never overwrite an earlier observation.
                    shutil.copytree(self.state_root, destination / "closed-state-snapshot")
                    source = Path(__file__).read_bytes()
                    (destination / "test-source.py").write_bytes(source)
                    (destination / "observations.json").write_text(json.dumps({
                        "schema": "hepta.hia.agent.scalar-call-test-observations.v1",
                        "test": self._testMethodName, "test_source_sha256": sha256(source).hexdigest(),
                        "installation": self.service.identities,
                        "tool_records": self.before_restart_records + self.client.records,
                        "rejection_records": self.rejection_records,
                        "lease_observations": self.lease_observations,
                        "qualification_result": "reported separately by the strict unittest gate",
                        "copied_state_grants_replay_or_execution_authority": False,
                        "scope": "Actual issued artifacts and observed test calls, including internal-store adversarial controls; copied files do not preserve original physical custody.",
                    }, indent=2, sort_keys=True) + "\n")
            finally:
                self.temporary.cleanup()

    def prepare(self, document=None, *, kind="shared"):
        if document is None:
            document = repeated_document()
            document["functions"].reverse()  # Public entry is deliberately last.
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": "entry", "arguments": [0],
                       "expected": {"status": "returned", "values": [2]}}],
            "warmup_iterations": 0, "repetitions": 1}, objective={
                "schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                "required_claims": ["core_admission", "lowering_refinement"],
                "allow_unchanged": True, "min_improvement_ratio": 0.0})
        candidate = self.session.import_program(document)
        admitted = self.session.verify(candidate)
        built = self.session.emit(candidate, kind=kind, receipts=[admitted["verification_receipt"]])
        return candidate, admitted, built

    def arguments(self, candidate, built, *, original=False):
        return self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation" if original else "validation_scalar_calls"],
            claims=["lowering_refinement"], subject={"kind": "native_artifact",
                "backend_profile": self.session.backend, "native_artifact": built["native_artifact"],
                "build_receipt": built["build_receipt"]})

    def proof(self, candidate, built, *, original=False):
        return self.client.result("hia_verify", self.arguments(candidate, built, original=original))

    def retained(self, result):
        record = self.session.read_json(result["verification_receipt"])
        return record, self.session.read_json(record["checks"][0]["evidence_artifact"])

    def rewrite(self, record, evidence):
        record, evidence = deepcopy(record), deepcopy(evidence)
        check = record["checks"][0]
        evidence["proof_binding"] = {key: value for key, value in check.items()
                                     if key not in {"assumptions_artifact", "evidence_artifact"}}
        check["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        return self.service.store.json(record, "verification-receipt")

    def test_explicit_proof_fresh_replay_evaluation_adoption_and_true_export(self):
        candidate, admitted, built = self.prepare()
        arguments = self.arguments(candidate, built)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("proof reemitted")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("proof relinked")):
            original_response = self.client.call("hia_verify", arguments)
            result = original_response["result"]
            record, evidence = self.retained(result)
            self.assertEqual(record["checks"][0]["status"], "proved")
            self.assertEqual(record["checks"][0]["checker"]["method"], METHOD)
            self.assertEqual(evidence["artifact_binding"]["entry_symbols"], ["entry"])
            self.assertEqual(evidence["artifact_binding"]["function_symbols"], ["helper", "entry"])
            self.assertEqual(evidence["validation"]["function"], "entry")
            self.assertEqual(len(evidence["queries"]), 5)
            self.assertFalse(record["checks"][0]["execution_authority_granted"])
            with self.assertRaises(AgentRejected):
                _safe_core_method("proved", record["checks"][0]["subject"], evidence)
            self.before_restart_records.extend(deepcopy(self.client.records))
            self.service.close()
            self.service = HIAAgentService(self.state_root, artifact_roots=(self.files_root,))
            self.client = ToolClient(self.service.call)
            self.session.client = self.client
            self.assertEqual(self.client.call("hia_verify", arguments), original_response)
        receipts = [admitted["verification_receipt"], result["verification_receipt"]]
        evaluated = self.session.evaluate(built, built, receipts=receipts)
        self.assertEqual(evaluated["outcome"], "unchanged")
        self.assertTrue(evaluated["planned_workload_complete"])
        adopted = self.client.result("hia_adopt", self.session.arguments(
            target_slot="explicit-scalar-calls", expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=built["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
            verification_receipts=receipts))
        lease = self.service.acquire_slot("explicit-scalar-calls")
        try:
            actual = self.service.invoke_lease(lease, "entry", [35])
            self.lease_observations.append(deepcopy(actual))
            self.assertEqual(actual["status"], "returned")
            self.assertEqual(actual.get("values", actual.get("result")), [37])
            self.assertEqual(actual["generation"], adopted["current"]["generation"])
        finally:
            self.service.release_slot(lease)

    def test_default_profile_still_refuses_calls_and_new_profile_is_not_implicit(self):
        candidate, admitted, built = self.prepare()
        old = self.proof(candidate, built, original=True)
        self.assertEqual(old["checks"][0]["status"], "unsupported")
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("unproved image executed")):
            self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"],
                verification_receipts=[admitted["verification_receipt"], old["verification_receipt"]]))

    def test_discovered_layout_refuses_a_valid_but_padded_plan_before_execution(self):
        description = self.session.read_json(self.service.resources["scalar_call_validation"])
        self.assertTrue(description["available_via_hia_verify"])
        layout = description["scope"]["machine_layout"]
        self.assertTrue(layout["function_extents_exactly_partition_text"])
        self.assertFalse(layout["unowned_inter_function_or_trailing_padding_supported"])
        self.assertFalse(layout["machine_plan_admission_implies_artifact_admission"])

        candidate, admitted, baseline = self.prepare(document=repeated_document("u8"))
        plan = {"schema": "hepta.hia.agent.machine-plan.v2", "core_sha256": candidate["sha256"],
            "block_order": {}, "function_order": ["entry", "helper"],
            "scratch_registers": {"r10": "r10", "r11": "r11"},
            "instruction_selection": {"move_immediate": "movabs", "alu_immediate": "imm32"},
            "function_alignment": 16}
        plan_ref = self.session.artifact(plan)
        planned = self.session.verify(candidate, claims=["lowering_refinement"], subject={
            "kind": "agent_machine_plan", "backend_profile": self.session.backend,
            "plan_profile": self.session.profiles["plan"], "plan": plan_ref})
        self.assertEqual(planned["checks"][0]["status"], "proved")
        built = self.session.emit(candidate, receipts=[admitted["verification_receipt"]], codegen={
            "kind": "agent_plan", "plan_profile": self.session.profiles["plan"], "plan": plan_ref,
            "verification_receipt": planned["verification_receipt"]})
        with patch("hepta.hia_safe_core._solver_identity",
                   side_effect=AssertionError("layout refusal must precede solver work")):
            rejected = self.proof(candidate, built)
        self.assertEqual(rejected["checks"][0]["status"], "unsupported")
        _, evidence = self.retained(rejected)
        self.assertIn("exactly partition text", evidence["reason"])
        self.assertIsNone(evidence["validation"])
        self.assertEqual(evidence["queries"], [])
        # Ordinary service may separately consume its conditional plan proof.
        # An unsupported native-artifact result cannot stand in for that proof.
        with patch("hepta.hia_agent_runner.run_native_batch",
                   side_effect=AssertionError("unsupported padded artifact executed")):
            self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=baseline["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"], verification_receipts=[
                    admitted["verification_receipt"], rejected["verification_receipt"]]))

    def test_new_profile_refuses_other_subjects_claims_and_base_programs(self):
        candidate, _admitted, built = self.prepare()
        for field, value in (("subject", {"kind": "core"}), ("claims", ["core_admission"]),
                             ("claims", ["lowering_refinement", "encoding_check"]),
                             ("base_program", candidate)):
            args = self.arguments(candidate, built)
            args[field] = value
            with self.subTest(field=field, value=value):
                self.reject("hia_verify", args)

    def test_profile_ref_and_proof_method_cannot_be_rebound(self):
        candidate, _admitted, built = self.prepare()
        record, evidence = self.retained(self.proof(candidate, built))
        record["validation_profile"] = self.session.profiles["validation"]
        with self.assertRaises(AgentRejected):
            self.service._verification(self.rewrite(record, evidence), self.session.context, candidate)

    def test_adoption_requires_the_independent_proof_again_and_keeps_slot_unchanged(self):
        candidate, admitted, built = self.prepare()
        result = self.proof(candidate, built)
        record, evidence = self.retained(result)
        receipts = [admitted["verification_receipt"], result["verification_receipt"]]
        evaluation = self.session.evaluate(built, built, receipts=receipts)
        evidence["artifact_binding"]["entry_symbols"] = ["helper"]
        forged = self.rewrite(record, evidence)
        for supplied in ([admitted["verification_receipt"]], [admitted["verification_receipt"], forged]):
            self.reject("hia_adopt", self.session.arguments(target_slot="unproved-call-slot",
                expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=built["native_artifact"], evaluation_receipt=evaluation["evaluation_receipt"],
                verification_receipts=supplied))
            self.assertEqual(self.service._slot_snapshot("unproved-call-slot")["current"],
                             {"generation": "0", "epoch": "0"})

    def test_retained_scope_metadata_and_actual_entry_cannot_be_rewritten(self):
        candidate, _admitted, built = self.prepare()
        record, original = self.retained(self.proof(candidate, built))
        mutations = [
            lambda e: e["artifact_binding"].update(entry_symbols=["helper"]),
            lambda e: e["artifact_binding"].update(function_symbols=["entry", "helper"]),
            lambda e: e["artifact_binding"].update(artifact_layout="hia.scalar-leaf.elf.v1"),
            lambda e: e["validation"]["scalar_call_profile"].update(entry="helper"),
            lambda e: e["validation"]["scalar_call_profile"]["call_graph"].update(helper=["entry"]),
            lambda e: e["validation"].update(core_schema="hepta.hia.program.v7"),
            lambda e: e["validation"]["limits"].update(functions=1),
            lambda e: e["validation"]["claims"].update(recursive_calls_proved=True),
            lambda e: e["validation"]["obligations"][1].update(result="sat"),
            lambda e: e["source_identity"].update({"hia_safe_core.py": "0" * 64}),
            lambda e: e["solver"].update(library_sha256="0" * 64),
            lambda e: e.update(deadline_met=False),
        ]
        for index, mutate in enumerate(mutations):
            evidence = deepcopy(original)
            mutate(evidence)
            with self.subTest(index=index), self.assertRaises(AgentRejected):
                self.service._verification(self.rewrite(record, evidence), self.session.context, candidate)

    def test_retained_query_bytes_are_checked_on_consumption(self):
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        path = self.state_root / "artifacts" / evidence["queries"][0]["artifact"]["sha256"]
        path.chmod(0o600)
        path.write_bytes(path.read_bytes() + b"\n; changed retained query\n")
        with self.assertRaises(AgentRejected):
            self.service._verification(result["verification_receipt"], self.session.context, candidate)

    def test_retained_final_bytes_are_checked_on_consumption(self):
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        path = self.state_root / "artifacts" / built["native_artifact"]["sha256"]
        path.chmod(0o600)
        raw = path.read_bytes()
        path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(AgentRejected):
            self.service._verification(result["verification_receipt"], self.session.context, candidate)

    def test_self_consistent_wrong_machine_semantics_is_refuted_without_execution(self):
        with patch.object(Code, "add", Code.sub):
            candidate, admitted, built = self.prepare()
            self.assertEqual(self.session.encoding(candidate, built)["checks"][0]["status"], "proved")
        result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("refuted image executed")):
            self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"],
                verification_receipts=[admitted["verification_receipt"], result["verification_receipt"]]))

    def test_short_and_expired_budgets_cannot_publish_a_proof(self):
        candidate, _admitted, built = self.prepare()
        with patch.object(self.service, "_remaining_ms", return_value=99), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
            result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "unknown")
        with patch.object(self.service, "_remaining_ms", side_effect=[60000, 0]):
            result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "unknown")

    def test_publication_deadline_is_rechecked_after_retained_proof_consumption(self):
        candidate, admitted, built = self.prepare()
        for remaining, status in ((1, "proved"), (0, "unknown")):
            with self.subTest(remaining=remaining):
                with patch.object(self.service, "_remaining_ms", side_effect=[60000, 1, remaining, remaining]) as clock:
                    result = self.proof(candidate, built)
                self.assertEqual(clock.call_count, 4 if remaining > 0 else 3)
                record, evidence = self.retained(result)
                self.assertEqual(result["checks"][0]["status"], status)
                self.assertEqual(record["checks"][0]["status"], status)
                self.assertEqual(record["checks"][0]["checker"]["method"], METHOD)
                self.assertIs(evidence["deadline_met"], remaining > 0)
                self.assertEqual(len(evidence["queries"]), 5)
                self.assertEqual([row["result"] for row in evidence["validation"]["obligations"]],
                                 ["sat", "unsat", "unsat", "unsat", "unsat"])
                if remaining == 0:
                    self.assertEqual(evidence["reason"],
                                     "the frozen context deadline expired before proof publication")
                    with patch("hepta.hia_agent_runner.run_native_batch",
                               side_effect=AssertionError("expired proof image executed")):
                        self.reject("hia_evaluate", self.session.arguments(
                            baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                            build_receipt=built["build_receipt"],
                            verification_receipts=[admitted["verification_receipt"], result["verification_receipt"]]))

    def test_artifact_and_receipt_serialization_cannot_publish_a_late_native_conclusion(self):
        stages = ("verification-assumptions", "verification-evidence", "verification-receipt")
        for outcome in ("proved", "refuted"):
            if outcome == "refuted":
                with patch.object(Code, "add", Code.sub):
                    candidate, _admitted, built = self.prepare()
            else:
                candidate, _admitted, built = self.prepare()
            for stage in stages:
                for remaining in (1, 0):
                    with self.subTest(outcome=outcome, stage=stage, remaining=remaining):
                        clock, retained = {"remaining": 60000}, []
                        original_json = self.service.store.json

                        def publish(value, kind, metadata=None):
                            reference = original_json(value, kind, metadata)
                            if kind in stages:
                                retained.append((kind, reference, deepcopy(value)))
                            if kind == stage:
                                clock["remaining"] = remaining
                            return reference

                        arguments = self.arguments(candidate, built)
                        with patch.object(self.service, "_remaining_ms",
                                          side_effect=lambda _context: clock["remaining"]), \
                             patch.object(self.service.store, "json", side_effect=publish):
                            if remaining:
                                response = self.client.call("hia_verify", arguments)
                                self.assertEqual(response["status"], "completed", response)
                                self.assertEqual(response["result"]["checks"][0]["status"], outcome)
                            else:
                                response = self.reject("hia_verify", arguments)
                                self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                                self.assertIn("receipt serialization", response["error"]["message"])
                        self.assertEqual([kind for kind, _ref, _value in retained], list(stages))
                        reference, record = retained[-1][1:]
                        self.assertEqual(record["checks"][0]["status"], outcome)
                        self.assertEqual(self.service.store.get_json(
                            reference, kind="verification-receipt")[0], record)
                        evidence = retained[1][2]
                        obligations = evidence["validation"]["obligations"]
                        if outcome == "proved":
                            self.assertEqual([row["result"] for row in obligations],
                                             ["sat", "unsat", "unsat", "unsat", "unsat"])
                        else:
                            self.assertTrue(all(row["result"] == row["expected"]
                                                for row in obligations[:-1]))
                            self.assertEqual((obligations[-1]["result"], obligations[-1]["expected"]),
                                             ("sat", "unsat"))
                            self.assertIsInstance(evidence["counterexample"], dict)
                        self.assertEqual(clock["remaining"], remaining)
                        if not remaining:
                            self.assertEqual(response["error"]["details_artifact"], reference)
                            # Retained diagnostics preserve the original bytes;
                            # an expired context cannot consume them as approval.
                            with patch.object(self.service, "_remaining_ms", return_value=0), \
                                 patch("hepta.hia_agent_runner.run_native_batch",
                                       side_effect=AssertionError("late image executed")):
                                with self.assertRaises(AgentRejected) as caught:
                                    self.service._verification(reference, self.session.context, candidate)
                            self.assertEqual(caught.exception.code, "E_HIA_BUDGET")

    def test_retained_native_scope_sealing_obeys_its_original_context_deadline(self):
        import hepta.hia_agent_service as service_module
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        original_result = service_module.proof_result
        for remaining in (1, 0):
            with self.subTest(remaining=remaining):
                clock, scopes = {"remaining": 60000}, []

                def seal(**arguments):
                    scoped = original_result(**arguments)
                    if scoped["checker"]["method"] == METHOD:
                        scopes.append(deepcopy(scoped))
                        clock["remaining"] = remaining
                    return scoped

                with patch.object(self.service, "_remaining_ms",
                                  side_effect=lambda _context: clock["remaining"]), \
                     patch.object(service_module, "proof_result", side_effect=seal), \
                     patch("hepta.hia_agent_runner.run_native_batch",
                           side_effect=AssertionError("receipt consumption executed native code")):
                    if remaining:
                        record = self.service._verification(
                            result["verification_receipt"], self.session.context, candidate)
                        self.assertEqual(record["checks"][0]["status"], "proved")
                    else:
                        with self.assertRaises(AgentRejected) as caught:
                            self.service._verification(
                                result["verification_receipt"], self.session.context, candidate)
                        self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
                        self.assertIn("retained native proof", str(caught.exception))
                self.assertEqual(len(scopes), 1)
                self.assertEqual(clock["remaining"], remaining)

    def test_cached_native_result_rechecks_the_deadline_after_full_replay_binding(self):
        candidate, _admitted, built = self.prepare()
        arguments = self.arguments(candidate, built)
        original_response = self.client.call("hia_verify", arguments)
        self.assertEqual(original_response["result"]["checks"][0]["status"], "proved")
        original_verification = self.service._verification
        original_fields = self.service._selected_proof_fields
        for remaining in (1, 0):
            with self.subTest(remaining=remaining):
                clock, consumed, fields = {"remaining": 60000}, [], []

                def consume(*args, **kwargs):
                    record = original_verification(*args, **kwargs)
                    consumed.append(record)
                    return record

                def select_fields():
                    selected = original_fields()
                    if consumed:
                        fields.append(deepcopy(selected))
                        clock["remaining"] = remaining
                    return selected

                with patch.object(self.service, "_remaining_ms",
                                  side_effect=lambda _context: clock["remaining"]), \
                     patch.object(self.service, "_verification", side_effect=consume), \
                     patch.object(self.service, "_selected_proof_fields", side_effect=select_fields), \
                     patch("hepta.hia_agent_runner.run_native_batch",
                           side_effect=AssertionError("cached proof executed native code")):
                    if remaining:
                        response = self.client.call("hia_verify", arguments)
                        self.assertEqual(response, original_response)
                    else:
                        response = self.reject("hia_verify", arguments)
                        self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                        self.assertIn("native proof replay", response["error"]["message"])
                self.assertEqual(len(consumed), 1)
                self.assertEqual(len(fields), 1)
                self.assertEqual(clock["remaining"], remaining)

    def test_object_output_does_not_gain_shared_image_refinement(self):
        candidate, _admitted, built = self.prepare(kind="object")
        self.assertEqual(self.proof(candidate, built)["checks"][0]["status"], "unsupported")

    def test_v9_u16_call_profile_is_explicit_and_proved(self):
        candidate, _admitted, built = self.prepare(repeated_document("u16", schema="hepta.hia.program.v9"))
        self.assertEqual(self.proof(candidate, built)["checks"][0]["status"], "proved")

    def test_call_profile_rejects_signed_branching_recursive_and_oversize_sources(self):
        signed = repeated_document("i32")
        recursive = repeated_document()
        recursive["functions"][1]["blocks"][0]["ops"] = [i("call", ["x"], [("v", "u32")], function="entry")]
        branching = repeated_document()
        branching["functions"][1] = f("helper", [("x", "u32")], ["u32"], [], [
            b("entry", [("x", "u32")], [c("yes", "bool", True)], branch("yes", ("left", "x"), ("right", "x"))),
            b("left", [("a", "u32")], [], ret("a")), b("right", [("z", "u32")], [], ret("z"))])
        looping = repeated_document()
        looping["functions"][1] = f("helper", [("x", "u32")], ["u32"], [], [
            b("entry", [("x", "u32")], [], jump("loop", "x")),
            b("loop", [("again", "u32")], [], jump("loop", "again"))])
        multiple_exports = repeated_document()
        multiple_exports["exports"] = ["entry", "helper"]
        resource = {"schema": "hepta.hia.program.v8", "module": "resource_calls", "exports": ["entry"],
            "functions": [
                f("entry", [("x", "u32")], ["u32"], ["alloc", "read", "write", "trap"], [
                    b("entry", [("x", "u32")], [c("size", "usize", 0),
                        i("buffer.new", ["size"], [("owned", "buffer")]),
                        i("borrow.read", ["owned"], [("loan", "readbuf")]),
                        i("call", ["loan", "x"], [("v", "u32")], function="helper"),
                        i("loan.end", ["loan"]), i("owner.drop", ["owned"])], ret("v"))]),
                f("helper", [("loan", "readbuf"), ("x", "u32")], ["u32"], [], [
                    b("entry", [("loan", "readbuf"), ("x", "u32")], [], ret("x"))])
            ]}
        for name, document in (("signed", signed), ("recursive", recursive),
                               ("branching", branching), ("looping", looping),
                               ("resources", resource), ("multiple_exports", multiple_exports),
                               ("oversize", depth_document(5))):
            with self.subTest(name=name):
                candidate, _admitted, built = self.prepare(document)
                self.assertEqual(self.proof(candidate, built)["checks"][0]["status"], "unsupported")


if __name__ == "__main__":
    unittest.main()
