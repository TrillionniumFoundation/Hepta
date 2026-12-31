"""Ordinary Agent controls for an explicitly selected v9 word64 machine proof.

Real retained objects/final ELF and the pinned solver produce positive proofs.
Only positive ordinary execution controls load code. Corrupt images and forged
receipts are internal-store negative controls, never public authority inputs.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_machine_x64 import Code
from hepta.hia_safe_core import ARTIFACT_PROFILE_V3, ARTIFACT_OBLIGATIONS
from tests.test_hia_agent_native_machine_validation import AVAILABLE
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_safe_core_word_memory import word_document
from tests.test_hia_program import b, c, f, i, jump, ret
from tools.hia_agent_native_qualification import ToolClient

METHOD = "independent_borrowed_word64_supplied_elf_validation"


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class AgentWord64ProofTests(AgentToolCase):
    def setUp(self):
        super().setUp()
        self.before_restart_records = []
        self.refusals = []
        self.native_observations = []

    def tearDown(self):
        try:
            self.service.close()
        finally:
            try:
                retained = os.environ.get("HIA_AGENT_WORD64_EVIDENCE")
                if retained:
                    destination = Path(retained) / self._testMethodName
                    destination.mkdir(parents=True, exist_ok=False)
                    shutil.copytree(self.state_root, destination / "closed-state-snapshot")
                    (destination / "observations.json").write_bytes(wire({
                        "schema": "hepta.hia.agent.word64-controls.v1",
                        "test": self._testMethodName,
                        "test_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                        "installation": self.service.identities,
                        "tool_records": self.before_restart_records + self.client.records,
                        "refusals": self.refusals, "native_observations": self.native_observations,
                        "actual_test_outcome": "recorded by the independent unittest result",
                        "copied_state_is_execution_authority": False,
                        "scope": "Original issued artifacts and observed calls; a closed copy preserves bytes, not source physical custody."}))
            finally:
                self.temporary.cleanup()

    def reject(self, tool, arguments):
        result = super().reject(tool, arguments)
        self.refusals.append({"tool": tool, "arguments": deepcopy(arguments),
                             "response": deepcopy(result)})
        return result

    def prepare(self, kind="store", order="le", *, document=None, output="shared", extent=32):
        if kind == "load":
            args = [{"bytes_hex": "00" * 16}, 1, 0]
            answer = 1
        elif kind == "store":
            args = [{"bytes_hex": "00" * 16}, 1, 0x0102030405060708]
            answer = 0
        else:
            args = [{"bytes_hex": "00" * 16}, 1, 0x0102030405060708, 0x0102030405060708]
            answer = 1
        work = {"schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": "word_access", "max_buffer_bytes": extent}],
            "cases": [{"function": "word_access", "arguments": args,
                       "expected": {"status": "returned", "values": [answer]}}],
            "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(work, objective={
            "schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0.0})
        candidate = self.session.import_program(document or word_document(kind, order))
        admitted = self.session.verify(candidate)
        built = self.session.emit(candidate, kind=output, receipts=[admitted["verification_receipt"]])
        return candidate, admitted, built

    def arguments(self, candidate, built, *, original=False):
        if not original:
            self.assertIn("validation_word64", self.session.profiles,
                          "ordinary Agent has no issued explicit profile3 selection")
        return self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation" if original else "validation_word64"],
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

    def test_explicit_profile_is_discovered_without_changing_default(self):
        self.assertIn("validation_word64", self.session.profiles,
                      "ordinary Agent does not issue the existing profile3 checker")
        body = self.session.read_json(self.session.manifest["profile_manifests"]["validation_word64"])
        from hepta.hia_safe_core import LIMITS, OPERATIONS_V3, WORD_MEMORY_CLAIMS
        self.assertEqual(body["artifact_profile"], ARTIFACT_PROFILE_V3)
        self.assertEqual(body["profile_version"], 3)
        self.assertEqual(body["operations"], sorted(OPERATIONS_V3))
        self.assertEqual(body["limits"], LIMITS)
        self.assertEqual(body["conditional_word_claims"], WORD_MEMORY_CLAIMS)
        self.assertFalse(body["execution_authority_granted"])
        self.assertFalse(body["default_validation_profile_changed"])
        old = self.session.read_json(self.session.manifest["profile_manifests"]["validation"])
        self.assertEqual(old["independent_native_refinement"]["foreign_buffer_exports"], [])
        examples = self.session.read_json(self.service.resources["verification_examples"])
        self.assertEqual(examples["examples"]["word64_refinement"]["arguments"]["validation_profile"],
                         self.session.profiles["validation_word64"])
        self.assertFalse(examples["example_references_issued"])

    def test_existing_word64_build_reaches_explicit_independent_checker(self):
        candidate, _admitted, built = self.prepare()
        old = self.proof(candidate, built, original=True)
        self.assertEqual(old["checks"][0]["status"], "unsupported")
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("proof reemitted")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("proof relinked")):
            result = self.proof(candidate, built)
            record, evidence = self.retained(result)
            self.assertEqual(record["checks"][0]["status"], "proved")
            self.assertEqual(record["checks"][0]["checker"]["method"], METHOD)
            self.assertEqual(evidence["profile"], ARTIFACT_PROFILE_V3)
            self.assertEqual(evidence["artifact_binding"]["foreign_buffer_context"], self.session.context)
            self.assertEqual(evidence["artifact_binding"]["foreign_buffer_workload"],
                             self.service._context(self.session.context)["workload"])
            self.assertEqual(evidence["artifact_binding"]["foreign_buffer_exports"], [["word_access", 32]])
            self.assertEqual([(row["name"], row["result"]) for row in evidence["validation"]["obligations"]],
                             list(ARTIFACT_OBLIGATIONS))
            self.assertEqual(len(evidence["queries"]), 5)
            self.assertFalse(record["checks"][0]["global_safety_proved"])
            self.assertFalse(record["checks"][0]["execution_authority_granted"])

    def test_all_four_word_operations_use_the_same_independent_profile(self):
        for kind in ("load", "store"):
            for order in ("le", "be"):
                with self.subTest(kind=kind, order=order):
                    candidate, _admitted, built = self.prepare(kind, order)
                    record, evidence = self.retained(self.proof(candidate, built))
                    self.assertEqual(record["checks"][0]["status"], "proved")
                    claims = evidence["validation"]["claims"]
                    self.assertTrue(claims["eight_byte_access_bounds_and_abort_byte_effects_checked"])
                    self.assertFalse(claims["foreign_pointer_provenance_or_liveness_proved"])
                    self.assertFalse(claims["v9_owned_word_memory_proved"])

    def test_fresh_replay_evaluation_adoption_and_original_lease(self):
        candidate, admitted, built = self.prepare("store", "be")
        args = self.arguments(candidate, built)
        original = self.client.call("hia_verify", args)
        result = original["result"]
        self.assertEqual(result["checks"][0]["status"], "proved")
        self.before_restart_records.extend(deepcopy(self.client.records))
        self.service.close()
        self.service = HIAAgentService(self.state_root, artifact_roots=(self.files_root,))
        self.client = ToolClient(self.service.call)
        self.session.client = self.client
        with patch("hepta.hia_safe_core.validate_safe_core_artifact",
                   side_effect=AssertionError("retained proof was recomputed")):
            self.assertEqual(self.client.call("hia_verify", args), original)
        receipts = [admitted["verification_receipt"], result["verification_receipt"]]
        evaluated = self.session.evaluate(built, built, receipts=receipts)
        self.assertEqual(evaluated["outcome"], "unchanged")
        self.assertTrue(evaluated["planned_workload_complete"])
        adopted = self.client.result("hia_adopt", self.session.arguments(
            target_slot="explicit-word64", expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=built["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
            verification_receipts=receipts))
        lease = self.service.acquire_slot("explicit-word64")
        try:
            actual = self.service.invoke_lease(lease, "word_access",
                [{"bytes_hex": "aa" * 16}, 1, 0x0102030405060708])
            self.native_observations.append(deepcopy(actual))
            self.assertEqual(actual["status"], "returned")
            self.assertEqual(actual.get("values", actual.get("result")), [0])
            self.assertEqual(actual["generation"], adopted["current"]["generation"])
            self.assertEqual(self.session.read(actual["buffers"][0]["artifact"]),
                             b"\xaa" + bytes.fromhex("0102030405060708") + b"\xaa" * 7)
        finally:
            self.service.release_slot(lease)

    def test_default_unsupported_receipt_does_not_satisfy_required_refinement(self):
        candidate, admitted, built = self.prepare()
        result = self.proof(candidate, built, original=True)
        self.assertEqual(result["checks"][0]["status"], "unsupported")
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("unproved image executed")):
            refused = self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"],
                verification_receipts=[admitted["verification_receipt"], result["verification_receipt"]]))
            self.assertEqual(refused["error"]["code"], "E_HIA_CLAIM_REQUIRED")

    def test_other_claims_subjects_and_base_programs_are_rejected(self):
        candidate, _admitted, built = self.prepare()
        for field, value in (("subject", {"kind": "core"}), ("claims", ["core_admission"]),
                             ("claims", ["lowering_refinement", "encoding_check"]),
                             ("base_program", candidate)):
            with self.subTest(field=field, value=value):
                args = self.arguments(candidate, built)
                args[field] = value
                expected = "E_HIA_SCHEMA" if field == "subject" else "E_HIA_PROOF_SCOPE"
                self.assertEqual(self.reject("hia_verify", args)["error"]["code"], expected)

    def test_unissued_profile_and_default_profile_substitution_are_rejected(self):
        candidate, _admitted, built = self.prepare()
        args = self.arguments(candidate, built)
        args["validation_profile"] = deepcopy(args["validation_profile"])
        args["validation_profile"]["sha256"] = "0" * 64
        self.assertEqual(self.reject("hia_verify", args)["error"]["code"], "E_HIA_PROFILE_STALE")
        record, evidence = self.retained(self.proof(candidate, built))
        record["validation_profile"] = self.session.profiles["validation"]
        with self.assertRaises(AgentRejected):
            self.service._verification(self.rewrite(record, evidence), self.session.context, candidate)

    def test_retained_origin_schema_claims_and_order_cannot_be_restamped(self):
        candidate, _admitted, built = self.prepare()
        record, original = self.retained(self.proof(candidate, built))
        mutations = [
            lambda e: e["artifact_binding"].update(profile_version=2),
            lambda e: e["artifact_binding"].update(profile_version=True),
            lambda e: e["artifact_binding"].update(core_schema="hepta.hia.program.v8"),
            lambda e: e["artifact_binding"]["foreign_buffer_context"].update(sha256="0" * 64),
            lambda e: e["artifact_binding"]["foreign_buffer_workload"].update(sha256="0" * 64),
            lambda e: e["artifact_binding"].update(foreign_buffer_exports=[["word_access", 16]]),
            lambda e: e["artifact_binding"].update(entry_symbols=["other"]),
            lambda e: e["validation"].update(core_schema="hepta.hia.program.v8"),
            lambda e: e["validation"].update(profile="hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v2"),
            lambda e: e["validation"]["subject"].update(foreign_buffer_exports=[["word_access", 16]]),
            lambda e: e["validation"]["claims"].update(foreign_pointer_provenance_or_liveness_proved=True),
            lambda e: e["validation"]["claims"].update(v9_owned_word_memory_proved=True),
            lambda e: e["validation"]["obligations"][1].update(result="sat"),
            lambda e: e["validation"].update(obligations=list(reversed(e["validation"]["obligations"]))),
            lambda e: e["source_identity"].update({"hia_safe_core.py": "0" * 64}),
            lambda e: e["solver"].update(library_sha256="0" * 64),
            lambda e: e.update(deadline_met=False),
        ]
        for index, mutate in enumerate(mutations):
            evidence = deepcopy(original)
            mutate(evidence)
            with self.subTest(index=index), self.assertRaises(AgentRejected):
                self.service._verification(self.rewrite(record, evidence), self.session.context, candidate)

    def test_changed_retained_workload_origin_is_rejected_before_solver(self):
        candidate, _admitted, built = self.prepare()
        ref = self.session.context
        row = self.service.store.db.execute("SELECT artifact FROM contexts WHERE id=?", (ref["id"],)).fetchone()
        context = deepcopy(self.service._context(ref))
        context.pop("ref")
        workload = self.session.read_json(context["workload"])
        workload["cases"][0]["arguments"][1] = 2
        context["workload"] = self.service.store.json(workload, "artifact")
        replacement = self.service.store.json(context, "context")
        self.service.store.db.execute("UPDATE contexts SET artifact=? WHERE id=?", (wire(replacement).decode(), ref["id"]))
        try:
            with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
                refused = self.reject("hia_verify", self.arguments(candidate, built))
            self.assertEqual(refused["error"]["code"], "E_HIA_PROOF_SCOPE")
        finally:
            self.service.store.db.execute("UPDATE contexts SET artifact=? WHERE id=?", (row["artifact"], ref["id"]))

    def test_different_real_context_cannot_import_original_build(self):
        candidate, _admitted, built = self.prepare()
        original_context = self.session.context
        context = self.service._context(original_context)
        self.session.freeze(self.session.read_json(context["workload"]),
                            objective=self.session.read_json(context["objective"]))
        self.assertNotEqual(self.session.context, original_context)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
            refused = self.reject("hia_verify", self.arguments(candidate, built))
        self.assertEqual(refused["error"]["code"], "E_HIA_RECEIPT_BINDING")

    def test_missing_or_changed_retained_queries_are_rejected(self):
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        record, evidence = self.retained(result)
        for mutation in ("drop", "duplicate", "change"):
            with self.subTest(mutation=mutation):
                revised = deepcopy(evidence)
                if mutation == "drop":
                    revised["queries"].pop()
                elif mutation == "duplicate":
                    revised["queries"][-1] = revised["queries"][0]
                else:
                    original = self.session.read(revised["queries"][0]["artifact"])
                    changed = original + b"\n; changed retained query\n"
                    revised["queries"][0].update(
                        artifact=self.service.store.put(changed, "machine-validation-query"),
                        sha256=sha256(changed).hexdigest())
                with self.assertRaises(AgentRejected):
                    self.service._verification(self.rewrite(record, revised), self.session.context, candidate)

    def test_changed_actual_object_and_final_bytes_are_rejected(self):
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        build = self.session.read_json(built["build_receipt"])
        for ref in (build["object_artifact"], built["native_artifact"]):
            with self.subTest(kind=ref["id"]):
                path = self.state_root / "artifacts" / ref["sha256"]
                raw = path.read_bytes()
                old_mode = path.stat().st_mode & 0o7777
                path.chmod(0o600)
                path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                try:
                    with self.assertRaises(AgentRejected):
                        self.service._verification(result["verification_receipt"], self.session.context, candidate)
                finally:
                    path.write_bytes(raw)
                    path.chmod(old_mode)

    def test_self_consistent_wrong_word_order_is_refuted_without_execution(self):
        original_emit = Code.emit
        changes = []
        def omit_bswap(code, data):
            if (len(data) == 3 and data[0] in (0x48, 0x49)
                    and data[1] == 0x0f and 0xc8 <= data[2] <= 0xcf):
                changes.append(bytes(data))
                data = b"\x90" * 3
            return original_emit(code, data)
        with patch.object(Code, "emit", omit_bswap):
            candidate, admitted, built = self.prepare("store", "be")
            self.assertEqual(self.session.encoding(candidate, built)["checks"][0]["status"], "proved")
        self.assertTrue(changes)
        result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.assertEqual(evidence["validation"]["obligations"][-1]["name"],
                         "core_to_final_image_return_abort_and_caller_bytes")
        self.assertEqual(evidence["validation"]["obligations"][-1]["result"], "sat")
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("refuted image executed")):
            refused = self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"],
                verification_receipts=[admitted["verification_receipt"], result["verification_receipt"]]))
        self.assertEqual(refused["error"]["code"], "E_HIA_CLAIM_REQUIRED")

    def test_short_budget_does_not_start_solver_or_publish_a_proof(self):
        candidate, _admitted, built = self.prepare()
        with patch.object(self.service, "_remaining_ms", return_value=99), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
            result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "unknown")
        _record, evidence = self.retained(result)
        self.assertIsNone(evidence["validation"])
        self.assertIsNone(evidence["solver"])
        self.assertEqual(evidence["queries"], [])

    def test_deadline_after_receipt_serialization_refuses_publication(self):
        candidate, _admitted, built = self.prepare()
        original_json = self.service.store.json
        original_remaining = self.service._remaining_ms
        expired = False
        def write_then_expire(value, kind="json"):
            nonlocal expired
            result = original_json(value, kind)
            if kind == "verification-receipt":
                expired = True
            return result
        def remaining(context):
            return 0 if expired else original_remaining(context)
        with patch.object(self.service.store, "json", side_effect=write_then_expire), \
             patch.object(self.service, "_remaining_ms", side_effect=remaining):
            refused = self.reject("hia_verify", self.arguments(candidate, built))
        self.assertTrue(expired)
        self.assertEqual(refused["error"]["code"], "E_HIA_BUDGET")
        self.assertIsNotNone(refused["error"]["details_artifact"])

    def test_retained_proof_consumption_and_replay_respect_original_deadline(self):
        candidate, _admitted, built = self.prepare()
        args = self.arguments(candidate, built)
        result = self.client.result("hia_verify", args)
        with patch.object(self.service, "_remaining_ms", return_value=0):
            with self.assertRaises(AgentRejected) as refusal:
                self.service._verification(result["verification_receipt"], self.session.context, candidate)
            self.assertEqual(refusal.exception.code, "E_HIA_BUDGET")
            response = self.service.call("hia_verify", args)
            self.assertEqual(response["status"], "rejected")
            self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")

    def test_object_output_does_not_gain_final_shared_refinement(self):
        candidate, _admitted, built = self.prepare(output="object")
        result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "unsupported")
        _record, evidence = self.retained(result)
        self.assertIsNone(evidence["validation"])
        self.assertFalse(result["checks"][0]["execution_authority_granted"])

    def test_v8_remains_outside_v3_and_v9_scalar_manifest_is_empty(self):
        for schema, expected in (("hepta.hia.program.v8", "unsupported"),
                                 ("hepta.hia.program.v9", "proved")):
            with self.subTest(schema=schema):
                document = {"schema": schema, "module": "plain_word",
                    "functions": [f("plain", [("x", "u64")], ["u64"], [],
                        [b("entry", [("x", "u64")], [], ret("x"))])]}
                self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": "plain", "arguments": [0]}],
                    "warmup_iterations": 0, "repetitions": 1})
                candidate = self.session.import_program(document)
                built = self.session.emit(candidate)
                result = self.proof(candidate, built)
                self.assertEqual(result["checks"][0]["status"], expected)
                _record, evidence = self.retained(result)
                self.assertEqual(evidence["artifact_binding"]["foreign_buffer_exports"], [])
                if expected == "proved":
                    self.assertEqual(evidence["validation"]["foreign_buffer_exports"], [])

    def test_loops_owned_memory_and_multiple_functions_do_not_expand_the_profile(self):
        looping = word_document("store")
        looping["functions"][0]["blocks"][0]["term"] = jump("again")
        looping["functions"][0]["blocks"].append(b("again", [], [], jump("again")))
        owned = word_document("store")
        owned["functions"][0]["effects"].append("alloc")
        owned["functions"][0]["blocks"][0]["ops"].extend([
            c("size", "usize", 1), i("buffer.new", ["size"], [("owner", "buffer")]),
            i("owner.drop", ["owner"])])
        multiple = word_document("store")
        multiple["functions"].append(f("extra", [], ["u32"], [],
            [b("entry", [], [c("answer", "u32", 0)], ret("answer"))]))
        for name, document in (("loop", looping), ("owned", owned), ("multiple", multiple)):
            with self.subTest(scope=name):
                candidate, _admitted, built = self.prepare(document=document)
                with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
                    result = self.proof(candidate, built)
                self.assertEqual(result["checks"][0]["status"], "unsupported")

    def test_adoption_rechecks_original_machine_proof_before_slot_change(self):
        candidate, admitted, built = self.prepare()
        result = self.proof(candidate, built)
        receipts = [admitted["verification_receipt"], result["verification_receipt"]]
        evaluation = self.session.evaluate(built, built, receipts=receipts)
        record, evidence = self.retained(result)
        evidence["artifact_binding"]["foreign_buffer_exports"] = [["word_access", 16]]
        changed = self.rewrite(record, evidence)
        for supplied in ([admitted["verification_receipt"]], [admitted["verification_receipt"], changed]):
            with self.subTest(receipts=len(supplied)):
                self.reject("hia_adopt", self.session.arguments(target_slot="word64-refusal",
                    expected_current={"generation": "0", "epoch": "0"},
                    candidate_artifact=built["native_artifact"],
                    evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=supplied))
                self.assertEqual(self.service._slot_snapshot("word64-refusal")["current"],
                                 {"generation": "0", "epoch": "0"})


    def test_registry_cli_and_checker_discovery_share_profile3_declaration(self):
        from hepta.cli import agent_capabilities
        from hepta.hia_agent_contract import catalog
        from hepta.hia_language_registry import language_registry
        from hepta.hia_safe_core_discovery import borrowed_word64_validation_description
        from hepta.hia_word64_proof import profile_body
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact",
                   side_effect=AssertionError("discovery ran a proof")):
            description = borrowed_word64_validation_description()
            registry = language_registry()
            self.assertEqual(agent_capabilities()["language_registry"], registry)
            actual = [item for item in registry["machine_proof_profiles"]
                      if item["artifact_profile"] == ARTIFACT_PROFILE_V3]
            self.assertEqual(actual, [description])
            declared = profile_body({})
            for key in ("limits", "obligations", "assumptions", "unproved_obligations",
                        "conditional_word_claims"):
                self.assertEqual(description[key], declared[key])
            for key in ("core_schemas", "operations", "value_types", "borrowed_types",
                        "word_memory_operations", "foreign_origin"):
                self.assertEqual(description["scope"][key], declared[key])
            self.assertEqual(description["selection"], {"profile_version": 3, "artifact_layout": None})
            self.assertEqual(description["scope"]["functions"], 1)
            self.assertEqual(description["limits"]["borrowed_ranges"], 1)
            self.assertNotIn("call", description["scope"]["operations"])
            self.assertTrue(description["agent_integration"]["implemented"])
            self.assertFalse(description["available_via_hia_verify"])
            self.assertNotIn("hia_verify_selection", description)
            self.assertFalse(description["execution_authority_granted"])
            self.assertFalse(description["whole_language_soundness_proved"])
            self.assertEqual(len(catalog()[0]["tools"]), 12)

    def test_actual_describe_resource_binds_the_issued_word64_selection(self):
        from hepta.hia_safe_core_discovery import borrowed_word64_validation_description
        response = self.client.result("hia_describe", {"section": "backend"})
        reference = self.service.resources["borrowed_word64_validation"]
        self.assertIn(reference, response["resources"])
        self.assertIn(self.session.manifest["profile_manifests"]["validation_word64"],
                      response["resources"])
        actual = self.session.read_json(reference)
        expected = borrowed_word64_validation_description(
            agent_profile=self.session.profiles["validation_word64"])
        expected.update(guide=self.service.resources["machine_validation_guide"],
            agent_validation_profile_artifact=self.session.manifest["profile_manifests"]["validation_word64"])
        self.assertEqual(actual, expected)
        self.assertEqual(actual["hia_verify_selection"]["validation_profile"],
                         self.session.profiles["validation_word64"])
        selected = self.session.manifest["selected_capabilities"]["proof"]["validation_word64"]
        self.assertEqual(selected["profile"], self.session.profiles["validation_word64"])
        self.assertEqual(selected["manifest"],
                         self.session.manifest["profile_manifests"]["validation_word64"])
        body = self.session.read_json(selected["manifest"])
        body.pop("implementation")
        body.pop("catalog_sha256")
        self.assertEqual(selected["declaration"], body)
        self.assertTrue(actual["available_via_hia_verify"])
        self.assertFalse(actual["execution_authority_granted"])

    def test_word64_discovery_copies_cannot_mutate_the_profile_or_registry(self):
        from hepta.hia_language_registry import language_registry
        from hepta.hia_safe_core_discovery import borrowed_word64_validation_description
        original = deepcopy(self.session.profiles["validation_word64"])
        description = borrowed_word64_validation_description(agent_profile=original)
        description["agent_validation_profile"]["sha256"] = "0" * 64
        description["hia_verify_selection"]["validation_profile"]["sha256"] = "1" * 64
        description["scope"]["operations"].append("call")
        description["limits"]["functions"] = 99
        fresh = borrowed_word64_validation_description(agent_profile=original)
        self.assertEqual(original, self.session.profiles["validation_word64"])
        self.assertEqual(fresh["agent_validation_profile"], original)
        self.assertEqual(fresh["hia_verify_selection"]["validation_profile"], original)
        self.assertNotIn("call", fresh["scope"]["operations"])
        self.assertEqual(fresh["limits"]["functions"], 1)
        registry = language_registry()
        row = next(item for item in registry["machine_proof_profiles"]
                   if item["artifact_profile"] == ARTIFACT_PROFILE_V3)
        row["limits"]["functions"] = 99
        renewed = next(item for item in language_registry()["machine_proof_profiles"]
                       if item["artifact_profile"] == ARTIFACT_PROFILE_V3)
        self.assertEqual(renewed["limits"]["functions"], 1)

    def test_arm_object_selections_do_not_issue_or_fallback_to_word64_proof(self):
        from hepta.hia_hosted_scalar_producer import (
            ANDROID_PROFILE, MACOS_PROFILE, hosted_scalar_producer_scope)
        for index, profile in enumerate((MACOS_PROFILE, ANDROID_PROFILE)):
            with self.subTest(profile=profile), hosted_scalar_producer_scope(profile), \
                 patch("subprocess.Popen", side_effect=AssertionError("target discovery launched a process")), \
                 patch("hepta.hia_safe_core.validate_safe_core_artifact",
                       side_effect=AssertionError("unselected proof ran")):
                selected = HIAAgentService(self.state_root.parent / ("word64-arm-" + str(index)),
                                           artifact_roots=(self.files_root,))
                try:
                    self.assertNotIn("validation_word64", selected.profiles)
                    response = selected.call("hia_describe", {"section": "backend"})
                    self.assertEqual(response["status"], "completed", response)
                    ref = selected.resources["borrowed_word64_validation"]
                    self.assertIn(ref, response["result"]["resources"])
                    description, _ = selected.store.get_json(ref)
                    self.assertFalse(description["available_via_hia_verify"])
                    self.assertIsNone(description["agent_validation_profile_artifact"])
                    self.assertNotIn("hia_verify_selection", description)
                    before = list(selected.store.db.iterdump())
                    with self.assertRaises(AgentRejected) as refusal:
                        selected._validation_profile(self.session.profiles["validation_word64"])
                    self.assertEqual(refusal.exception.code, "E_HIA_PROFILE_STALE")
                    self.assertEqual(list(selected.store.db.iterdump()), before)
                finally:
                    selected.close()



if __name__ == "__main__":
    unittest.main()
