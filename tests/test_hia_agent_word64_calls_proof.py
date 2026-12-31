"""Explicit ordinary Agent bridge for the independently checked word64 call profile.

Only proved positive images enter bounded ordinary evaluation/slot calls.
Malformed objects and self-consistent forged receipts are refusal controls.
The default twelve wire schemas and existing profile selectors remain distinct.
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
import hepta.hia_program_native as native

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_machine_x64 import Code
from tests.test_hia_agent_native_machine_validation import AVAILABLE
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_agent_word64_proof import AgentWord64ProofTests
from tests.test_hia_safe_core_word_calls import document as calls_document, repeated_document
from tests.test_hia_program import b, c, f, i, ret
from tools.hia_agent_native_qualification import ToolClient

METHOD = "independent_borrowed_word64_supplied_elf_validation"
BASELINE_NATIVE_SCHEMA_SHA256 = "794c614d33cdf6ee4b3ef12f9d2fff815ca7e8686080bc1b23a228ac23efa573"


def _resource_migration_variant():
    """The one reviewed schema extension, independent of the live declaration."""
    return {
        "type": "object",
        "properties": {
            "kind": {"const": "migrate"},
            "adapter": {"const": "upgrade_core_v8_to_v9"},
            "source": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$"},
                    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "uri": {"type": "string", "pattern": "^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$"},
                },
                "required": ["id", "sha256", "uri"],
                "additionalProperties": False,
            },
            "target_core_schema": {"const": "hepta.hia.program.v9"},
            "legacy_profile": {"type": "null"},
            "source_map": {"type": "boolean"},
        },
        "required": ["kind", "adapter", "source", "target_core_schema"],
        "additionalProperties": False,
    }


def _reviewed_module_selfhost_result(original, name):
    """Rebuild the one reviewed result extension from its complete preimage."""
    projected = deepcopy(original)
    projected["properties"]["module_selfhost_profile"] = {
        "const": "hepta.hia.agent.module-selfhost-object.v1"}
    properties = {
        "target_triple": {"const": "x86_64-unknown-linux-gnu"},
        "object_format": {"const": "elf"},
    }
    if name == "hia_emit":
        projected["properties"]["codegen_backend"]["enum"].append("hia-selfhost-module")
        properties.update(codegen_backend={"const": "hia-selfhost-module"},
                          linker_used={"const": False})
    elif name == "hia_verify":
        properties.update(
            subject={"type": "object", "properties": {"kind": {"const": "core"}},
                     "required": ["kind"], "additionalProperties": False},
            checks={"maxItems": 1, "items": {"properties": {
                "claim": {"const": "core_admission"},
                "subject": {"properties": {"kind": {"const": "core"},
                            "base_program": {"const": None}, "base_core_sha256": {"const": None}}},
                "checker": {"properties": {"method": {"const": "core_admission"}}},
            }}})
    else:
        raise AssertionError("only the two reviewed result schemas may be projected")
    projected["allOf"] = [{
        "if": {"required": ["module_selfhost_profile"]},
        "then": {
            "required": ["module_selfhost_profile", "target_triple", "object_format"],
            "properties": properties,
            "not": {"anyOf": [{"required": [field]} for field in (
                "hosted_scalar_object_profile", "hosted_scalar_object_owner_profile",
                "hosted_scalar_object_proof_profile", "selfhost_delivery_profile",
                "typed_scalar_workspace_profile", "complete_pipeline_source_profile")]},
        },
        "else": deepcopy(original),
    }]
    return projected


def _schemas_before_resource_migration(schemas):
    """Invert only the exact migration and module-selfhost schema extensions."""
    projected = deepcopy(schemas)
    candidates = [row for row in projected if row["name"] == "hia_candidate"]
    if len(candidates) != 1:
        raise AssertionError("one original hia_candidate schema is required")
    variants = candidates[0]["inputSchema"]["properties"]["change"]["oneOf"]
    if len(variants) != 6 or wire(variants[-1]) != wire(_resource_migration_variant()):
        raise AssertionError("the exact appended v8-to-v9 migration schema is required")
    variants.pop()
    for name in ("hia_emit", "hia_verify"):
        rows = [row for row in projected if row["name"] == name]
        if len(rows) != 1:
            raise AssertionError("one original " + name + " schema is required")
        result = rows[0]["outputSchema"]["properties"]["result"]
        rules = result.get("allOf")
        if (type(rules) is not list or len(rules) != 1 or type(rules[0]) is not dict
                or type(rules[0].get("else")) is not dict):
            raise AssertionError("the exact module-selfhost result wrapper is required")
        original = rules[0]["else"]
        if wire(result) != wire(_reviewed_module_selfhost_result(original, name)):
            raise AssertionError("an unreviewed module-selfhost result schema changed")
        rows[0]["outputSchema"]["properties"]["result"] = deepcopy(original)
    if sha256(wire(projected)).hexdigest() != BASELINE_NATIVE_SCHEMA_SHA256:
        raise AssertionError("an unrelated native wire schema changed")
    return projected


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class AgentWord64CallProofTests(AgentToolCase):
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
                retained = os.environ.get("HIA_AGENT_WORD64_CALL_EVIDENCE")
                if retained:
                    destination = Path(retained) / self._testMethodName
                    destination.mkdir(parents=True, exist_ok=False)
                    shutil.copytree(self.state_root, destination / "closed-state-snapshot")
                    (destination / "observations.json").write_bytes(wire({
                        "schema": "hepta.hia.agent.word64-call-controls.v1",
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


    retained = AgentWord64ProofTests.retained
    rewrite = AgentWord64ProofTests.rewrite

    def prepare(self, kind="store", order="le", *, document=None, output="shared", extent=32):
        args = [{"bytes_hex": "00" * 16}, 1, 0 if kind == "load" else 0x0102030405060708]
        work = {"schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": "entry", "max_buffer_bytes": extent}],
            "cases": [{"function": "entry", "arguments": args,
                       "expected": {"status": "returned", "values": [1 if kind == "load" else 0]}}],
            "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(work, objective={
            "schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0.0})
        candidate = self.session.import_program(document or calls_document(kind, order))
        admitted = self.session.verify(candidate)
        built = self.session.emit(candidate, kind=output, receipts=[admitted["verification_receipt"]])
        return candidate, admitted, built

    def arguments(self, candidate, built, *, profile="validation_word64_calls"):
        self.assertIn(profile, self.session.profiles,
                      "ordinary Agent has no issued explicit word64-call profile")
        return self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles[profile], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": self.session.backend,
                     "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})

    def proof(self, candidate, built, *, profile="validation_word64_calls"):
        return self.client.result("hia_verify", self.arguments(candidate, built, profile=profile))

    def reject_evaluate(self, built, receipts):
        with patch("hepta.hia_agent_runner.run_native_batch",
                   side_effect=AssertionError("refused proof reached native execution")):
            return self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"], verification_receipts=receipts))

    def assert_refused_reuse(self, built, admitted, record, evidence, evaluation, slot):
        changed = self.rewrite(record, evidence)
        receipts = [admitted["verification_receipt"], changed]
        self.reject_evaluate(built, receipts)
        self.reject("hia_adopt", self.session.arguments(target_slot=slot,
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=built["native_artifact"], evaluation_receipt=evaluation["evaluation_receipt"],
            verification_receipts=receipts))
        self.assertEqual(self.service._slot_snapshot(slot)["current"], {"generation": "0", "epoch": "0"})

    def test_explicit_call_profile_is_discovered_from_the_same_model(self):
        self.assertIn("validation_word64_calls", self.session.profiles,
                      "ordinary Agent has no issued explicit word64-call profile")
        from hepta.hia_safe_core import (WORD64_CALL_ARTIFACT_PROFILE, WORD64_CALL_LAYOUT,
            WORD64_CALL_LIMITS, WORD64_CALL_CLAIMS, OPERATIONS_V3)
        from hepta.hia_word64_proof import CALL_SERVICE_PROFILE
        body = self.session.read_json(self.session.manifest["profile_manifests"]["validation_word64_calls"])
        self.assertEqual(body["artifact_profile"], WORD64_CALL_ARTIFACT_PROFILE)
        self.assertEqual(body["artifact_layout"], WORD64_CALL_LAYOUT)
        self.assertEqual(body["service_profile"], CALL_SERVICE_PROFILE)
        self.assertEqual(body["profile_version"], 3)
        self.assertEqual(body["limits"], WORD64_CALL_LIMITS)
        self.assertEqual(body["operations"], sorted(OPERATIONS_V3 | {"call"}))
        self.assertEqual(body["conditional_call_claims"], WORD64_CALL_CLAIMS)
        self.assertFalse(body["execution_authority_granted"])
        self.assertFalse(body["default_validation_profile_changed"])
        selected = self.session.manifest["selected_capabilities"]
        self.assertIn("validation_word64_calls", json.dumps(selected))
        examples = self.session.read_json(self.service.resources["verification_examples"])
        self.assertEqual(examples["examples"]["word64_call_refinement"]["arguments"]["validation_profile"],
                         self.session.profiles["validation_word64_calls"])
        schemas = [{"name": name, "inputSchema": tool["inputSchema"], "outputSchema": tool["outputSchema"]}
                   for name, tool in sorted(self.client.tools.items())]
        self.assertEqual(len(schemas), 12)
        historical = _schemas_before_resource_migration(schemas)
        self.assertEqual(sha256(wire(historical)).hexdigest(), BASELINE_NATIVE_SCHEMA_SHA256)

    def test_native_schema_history_refuses_unreviewed_extensions(self):
        schemas = [{"name": name, "inputSchema": tool["inputSchema"], "outputSchema": tool["outputSchema"]}
                   for name, tool in sorted(self.client.tools.items())]
        original = wire(schemas)
        self.assertEqual(sha256(wire(_schemas_before_resource_migration(schemas))).hexdigest(),
                         BASELINE_NATIVE_SCHEMA_SHA256)
        self.assertEqual(wire(schemas), original)
        for mutation in ("missing", "duplicate", "reordered", "target", "legacy", "source_map",
                         "outer_false_is_zero", "source_false_is_zero", "other_tool"):
            changed = deepcopy(schemas)
            choices = next(row for row in changed if row["name"] == "hia_candidate")[
                "inputSchema"]["properties"]["change"]["oneOf"]
            if mutation == "missing":
                choices.pop()
            elif mutation == "duplicate":
                choices.append(deepcopy(choices[-1]))
            elif mutation == "reordered":
                choices[-1], choices[-2] = choices[-2], choices[-1]
            elif mutation == "other_tool":
                changed[0]["outputSchema"]["unreviewed"] = True
            elif mutation == "outer_false_is_zero":
                choices[-1]["additionalProperties"] = 0
            elif mutation == "source_false_is_zero":
                choices[-1]["properties"]["source"]["additionalProperties"] = 0
            else:
                field, value = {"target": ("target_core_schema", {"const": "hepta.hia.program.v8"}),
                                "legacy": ("legacy_profile", {"type": "string"}),
                                "source_map": ("source_map", {"type": "string"})}[mutation]
                choices[-1]["properties"][field] = value
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                _schemas_before_resource_migration(changed)
        for name in ("hia_emit", "hia_verify"):
            for mutation in ("missing_profile", "profile", "if", "required", "target", "format",
                             "missing_exclusion", "reordered_exclusions", "duplicate_branch",
                             "outer_false_is_zero", "else_unreviewed", "branch_false_is_zero"):
                changed = deepcopy(schemas)
                result = next(row for row in changed if row["name"] == name)[
                    "outputSchema"]["properties"]["result"]
                branch = result["allOf"][0]
                if mutation == "missing_profile":
                    del result["properties"]["module_selfhost_profile"]
                elif mutation == "profile":
                    result["properties"]["module_selfhost_profile"]["const"] += "-unreviewed"
                elif mutation == "if":
                    branch["if"]["required"] = ["complete_pipeline_source_profile"]
                elif mutation == "required":
                    branch["then"]["required"].pop()
                elif mutation in ("target", "format"):
                    field = "target_triple" if mutation == "target" else "object_format"
                    branch["then"]["properties"][field]["const"] = "unreviewed"
                elif mutation == "missing_exclusion":
                    branch["then"]["not"]["anyOf"].pop()
                elif mutation == "reordered_exclusions":
                    branch["then"]["not"]["anyOf"].reverse()
                elif mutation == "duplicate_branch":
                    result["allOf"].append(deepcopy(branch))
                elif mutation == "outer_false_is_zero":
                    result["additionalProperties"] = 0
                elif mutation == "else_unreviewed":
                    branch["else"]["properties"]["unreviewed"] = {"type": "boolean"}
                elif name == "hia_emit":
                    branch["then"]["properties"]["linker_used"]["const"] = 0
                else:
                    branch["then"]["properties"]["subject"]["additionalProperties"] = 0
                with self.subTest(tool=name, mutation=mutation), self.assertRaises(AssertionError):
                    _schemas_before_resource_migration(changed)
        self.assertEqual(wire(schemas), original)

    def test_actual_borrowed_call_build_reaches_the_explicit_checker(self):
        candidate, _admitted, built = self.prepare()
        old = self.proof(candidate, built, profile="validation_word64")
        self.assertEqual(old["checks"][0]["status"], "unsupported")
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("proof reemitted")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("proof relinked")):
            record, evidence = self.retained(self.proof(candidate, built))
        self.assertEqual(record["checks"][0]["status"], "proved")
        self.assertEqual(record["checks"][0]["checker"]["method"], METHOD)
        self.assertEqual(evidence["artifact_binding"]["entry_symbols"], ["entry"])
        self.assertEqual(evidence["artifact_binding"]["function_symbols"], ["entry", "helper1"])
        self.assertEqual(evidence["artifact_binding"]["foreign_buffer_context"], self.session.context)
        self.assertEqual(evidence["artifact_binding"]["foreign_buffer_exports"], [["entry", 32]])
        self.assertEqual(evidence["validation"]["word64_call_profile"]["call_graph"],
                         {"entry": ["helper1"], "helper1": []})
        self.assertEqual(len(evidence["validation"]["image_binding"]["word64_call_contracts"]), 3)
        self.assertEqual(len(evidence["queries"]), 5)
        self.assertFalse(record["checks"][0]["execution_authority_granted"])
        self.assertFalse(record["checks"][0]["global_safety_proved"])

    def test_load_store_and_both_word_orders_use_the_same_explicit_bridge(self):
        for kind in ("load", "store"):
            for order in ("le", "be"):
                with self.subTest(kind=kind, order=order):
                    candidate, _admitted, built = self.prepare(kind, order)
                    record, evidence = self.retained(self.proof(candidate, built))
                    self.assertEqual(record["checks"][0]["status"], "proved")
                    self.assertTrue(evidence["validation"]["claims"]["per_callee_data_permissions_checked"])
                    self.assertTrue(evidence["validation"]["claims"]["eight_byte_access_bounds_and_abort_byte_effects_checked"])
                    self.assertFalse(evidence["validation"]["claims"]["foreign_pointer_provenance_or_liveness_proved"])

    def test_entry_order_complete_function_set_and_repeated_calls_bind_actual_elf(self):
        doc = calls_document("load", "le", depth=4)
        doc["functions"].reverse()
        for label, value in (("entry-last", doc), ("repeated", repeated_document())):
            with self.subTest(layout=label):
                candidate, _admitted, built = self.prepare("load", document=value)
                record, evidence = self.retained(self.proof(candidate, built))
                self.assertEqual(record["checks"][0]["status"], "proved")
                self.assertEqual(evidence["artifact_binding"]["entry_symbols"], ["entry"])
                self.assertEqual(evidence["artifact_binding"]["function_symbols"],
                                 [fn["name"] for fn in value["functions"]])
                binding = evidence["validation"]["image_binding"]["word64_call_contracts"]
                self.assertEqual({row["source_function"] for row in binding},
                                 {fn["name"] for fn in value["functions"]})

    def test_restart_replay_evaluation_adoption_and_original_lease_keep_the_profile(self):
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
                target_slot="word64-calls", expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=built["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
                verification_receipts=receipts))
        lease = self.service.acquire_slot("word64-calls")
        try:
            actual = self.service.invoke_lease(lease, "entry",
                [{"bytes_hex": "aa" * 16}, 1, 0x0102030405060708])
            self.native_observations.append(deepcopy(actual))
            self.assertEqual(actual["status"], "returned")
            self.assertEqual(actual.get("values", actual.get("result")), [0])
            self.assertEqual(actual["generation"], adopted["current"]["generation"])
            self.assertEqual(self.session.read(actual["buffers"][0]["artifact"]),
                             b"\xaa" + bytes.fromhex("0102030405060708") + b"\xaa" * 7)
        finally:
            self.service.release_slot(lease)

    def test_default_single_function_and_scalar_call_profiles_do_not_infer_selection(self):
        candidate, admitted, built = self.prepare()
        for name in ("validation", "validation_word64", "validation_scalar_calls"):
            with self.subTest(profile=name):
                result = self.proof(candidate, built, profile=name)
                self.assertEqual(result["checks"][0]["status"], "unsupported")
                refused = self.reject_evaluate(built, [admitted["verification_receipt"], result["verification_receipt"]])
                self.assertEqual(refused["error"]["code"], "E_HIA_CLAIM_REQUIRED")

    def test_unissued_and_substituted_profile_references_are_refused(self):
        candidate, _admitted, built = self.prepare()
        args = self.arguments(candidate, built)
        args["validation_profile"] = deepcopy(args["validation_profile"])
        args["validation_profile"]["sha256"] = "0" * 64
        self.assertEqual(self.reject("hia_verify", args)["error"]["code"], "E_HIA_PROFILE_STALE")
        record, evidence = self.retained(self.proof(candidate, built))
        for name in ("validation", "validation_word64", "validation_scalar_calls"):
            with self.subTest(profile=name):
                revised = deepcopy(record)
                revised["validation_profile"] = self.session.profiles[name]
                with self.assertRaises(AgentRejected):
                    self.service._verification(self.rewrite(revised, evidence), self.session.context, candidate)

    def test_core_subject_other_claims_base_program_and_context_switch_are_refused(self):
        candidate, _admitted, built = self.prepare()
        for field, value in (("subject", {"kind": "core"}), ("claims", ["core_admission"]),
                             ("claims", ["lowering_refinement", "encoding_check"]), ("base_program", candidate)):
            with self.subTest(field=field):
                args = self.arguments(candidate, built)
                args[field] = value
                self.reject("hia_verify", args)
        context = self.service._context(self.session.context)
        old_context = self.session.context
        self.session.freeze(self.session.read_json(context["workload"]),
                            objective=self.session.read_json(context["objective"]))
        self.assertNotEqual(self.session.context, old_context)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
            result = self.reject("hia_verify", self.arguments(candidate, built))
        self.assertEqual(result["error"]["code"], "E_HIA_RECEIPT_BINDING")

    def test_single_function_unreachable_recursive_and_oversized_calls_stay_unsupported(self):
        one = calls_document(depth=1)
        unreachable = calls_document()
        extra = deepcopy(unreachable["functions"][-1])
        extra["name"] = "unused"
        unreachable["functions"].append(extra)
        recursive = calls_document()
        recursive["functions"][-1]["blocks"][0]["ops"].insert(0,
            i("call", ["buffer", "offset", "expected"], [("again", "u32")], function="entry"))
        for doc in (one, unreachable, recursive, calls_document(depth=5)):
            with self.subTest(functions=len(doc["functions"])):
                candidate, _admitted, built = self.prepare("load", document=doc)
                with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
                    result = self.proof(candidate, built)
                self.assertEqual(result["checks"][0]["status"], "unsupported")

    def test_frozen_foreign_origin_and_extent_are_rechecked_before_solver(self):
        candidate, _admitted, built = self.prepare()
        ref = self.session.context
        old = self.service.store.db.execute("SELECT artifact FROM contexts WHERE id=?", (ref["id"],)).fetchone()
        context = deepcopy(self.service._context(ref))
        context.pop("ref")
        workload = self.session.read_json(context["workload"])
        workload["foreign_buffer_exports"][0]["max_buffer_bytes"] = 16
        context["foreign_buffer_exports"] = [["entry", 16]]
        context["workload"] = self.service.store.json(workload, "artifact")
        replacement = self.service.store.json(context, "context")
        self.service.store.db.execute("UPDATE contexts SET artifact=? WHERE id=?", (wire(replacement).decode(), ref["id"]))
        try:
            with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
                result = self.reject("hia_verify", self.arguments(candidate, built))
            self.assertEqual(result["error"]["code"], "E_HIA_RECEIPT_BINDING")
        finally:
            self.service.store.db.execute("UPDATE contexts SET artifact=? WHERE id=?", (old["artifact"], ref["id"]))

    def test_evaluate_and_adopt_rebind_callees_effects_borrowed_transfers_and_entry(self):
        candidate, admitted, built = self.prepare()
        record, original = self.retained(self.proof(candidate, built))
        receipt = self.rewrite(record, original)
        evaluation = self.session.evaluate(built, built, receipts=[admitted["verification_receipt"], receipt])
        changes = [
            lambda e: e["artifact_binding"].update(entry_symbols=["helper1"]),
            lambda e: e["artifact_binding"].update(function_symbols=["entry"]),
            lambda e: e["artifact_binding"].update(foreign_buffer_exports=[["entry", 16]]),
            lambda e: e["validation"]["word64_call_profile"]["call_graph"].update(entry=[]),
            lambda e: e["validation"]["word64_call_profile"]["signatures"]["helper1"].update(effects=[]),
            lambda e: e["validation"]["word64_call_profile"]["signatures"]["helper1"].update(parameter_types=["u64"]),
            lambda e: e["validation"]["word64_call_profile"].update(borrowed_transfers=[]),
        ]
        for number, change in enumerate(changes):
            with self.subTest(change=number):
                evidence = deepcopy(original)
                change(evidence)
                self.assert_refused_reuse(built, admitted, record, evidence, evaluation, "bad-call-model")

    def test_evaluate_and_adopt_rebind_actual_elf_ranges_layout_and_saved_abi(self):
        candidate, admitted, built = self.prepare()
        record, original = self.retained(self.proof(candidate, built))
        evaluation = self.session.evaluate(built, built,
            receipts=[admitted["verification_receipt"], self.rewrite(record, original)])
        changes = [
            lambda e: e["artifact_binding"].update(artifact_layout="hia.scalar-calls.elf.v1"),
            lambda e: e["validation"]["image_binding"]["word64_call_contracts"][1].update(loan_word=5),
            lambda e: e["validation"]["image_binding"]["word64_call_contracts"][1].update(loan_type="readbuf"),
            lambda e: e["validation"]["image_binding"]["word64_call_contracts"][1].update(parameter_words=1),
            lambda e: e["validation"]["image_binding"]["word64_call_contracts"][1].update(end=0),
            lambda e: e["validation"]["image_binding"].update(final_image_sha256="0" * 64),
        ]
        for number, change in enumerate(changes):
            with self.subTest(change=number):
                evidence = deepcopy(original)
                change(evidence)
                self.assert_refused_reuse(built, admitted, record, evidence, evaluation, "bad-call-elf")

    def test_actual_object_final_bytes_queries_and_solver_cannot_be_restamped(self):
        candidate, _admitted, built = self.prepare()
        result = self.proof(candidate, built)
        record, original = self.retained(result)
        build = self.session.read_json(built["build_receipt"])
        for ref in (build["object_artifact"], built["native_artifact"]):
            with self.subTest(artifact=ref["id"]):
                path = self.state_root / "artifacts" / ref["sha256"]
                raw, mode = path.read_bytes(), path.stat().st_mode & 0o7777
                path.chmod(0o600)
                path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                try:
                    with self.assertRaises(AgentRejected):
                        self.service._verification(result["verification_receipt"], self.session.context, candidate)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)
        for field in ("queries", "solver", "source", "obligations"):
            with self.subTest(field=field):
                evidence = deepcopy(original)
                if field == "queries":
                    row = evidence["queries"][0]
                    data = self.session.read(row["artifact"]) + b"\n; substituted query\n"
                    row.update(artifact=self.service.store.put(data, "machine-validation-query"),
                               sha256=sha256(data).hexdigest())
                elif field == "solver":
                    evidence["solver"]["library_sha256"] = "0" * 64
                elif field == "source":
                    evidence["source_identity"]["hia_safe_core.py"] = "0" * 64
                else:
                    evidence["validation"]["obligations"].reverse()
                with self.assertRaises(AgentRejected):
                    self.service._verification(self.rewrite(record, evidence), self.session.context, candidate)

    def test_self_consistent_wrong_callee_is_refuted_before_evaluation(self):
        operation = native._Function.operation
        changes = []
        def wrong_callee(emitter, ins):
            if (emitter.fn["name"] == "entry" and ins["op"] == "call" and
                    ins["attrs"]["function"] == "big" and
                    not getattr(emitter, "_word64_wrong_callee_changed", False)):
                emitter._word64_wrong_callee_changed = True
                ins = {**ins, "attrs": {**ins["attrs"], "function": "little"}}
                changes.append(ins["attrs"]["function"])
            return operation(emitter, ins)
        with patch.object(native._Function, "operation", wrong_callee):
            candidate, admitted, built = self.prepare("load", document=repeated_document())
            self.assertEqual(self.session.encoding(candidate, built)["checks"][0]["status"], "proved")
        self.assertTrue(changes)
        result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.assertEqual(evidence["validation"]["obligations"][-1]["name"],
                         "core_to_final_image_return_abort_and_caller_bytes")
        self.assertEqual(self.reject_evaluate(built,
            [admitted["verification_receipt"], result["verification_receipt"]])["error"]["code"],
            "E_HIA_CLAIM_REQUIRED")

    def test_readonly_callee_same_value_writeback_is_refuted_in_the_agent(self):
        doc = calls_document("load", "le")
        entry = doc["functions"][0]
        entry["params"][0]["type"] = "mutbuf"
        entry["blocks"][0]["params"][0]["type"] = "mutbuf"
        operation = native._Function.operation
        writes = []
        def writeback(emitter, ins):
            operation(emitter, ins)
            if emitter.fn["name"] == "helper1" and ins["op"] == "buffer.load.u64.le":
                emitter.load(ins["args"][0], "rdi")
                emitter.load(ins["args"][1], "rcx")
                emitter.c.add("rdi", "rcx")
                emitter.load(ins["out"][0]["name"], "rax")
                emitter.c.store("rdi", 0, "rax")
                writes.append(True)
        with patch.object(native._Function, "operation", writeback):
            candidate, admitted, built = self.prepare("load", document=doc)
        self.assertTrue(writes)
        result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.assertEqual(evidence["validation"]["obligations"][-1]["name"], "machine_memory_access_bounds")
        self.reject_evaluate(built, [admitted["verification_receipt"], result["verification_receipt"]])

    def test_unused_callee_loan_still_requires_its_actual_pointer_length(self):
        doc = calls_document("load", "le")
        entry, helper = doc["functions"]
        entry["blocks"][0]["ops"].insert(0,
            i("buffer.load.u64.le", ["buffer", "offset"], [("before_call", "u64")]))
        helper["blocks"][0]["ops"] = [c("answer", "u32", 0)]
        helper["effects"] = []
        operation = native._Function.operation
        changes = []
        def wrong_loan(emitter, ins):
            if emitter.fn["name"] == "entry" and ins["op"] == "call":
                load = emitter.load
                def altered(name, reg="rax", word=0):
                    if name == "buffer" and word == 1:
                        emitter.c.mov_imm(reg, 0)
                        changes.append(True)
                    else:
                        load(name, reg, word)
                with patch.object(emitter, "load", altered):
                    operation(emitter, ins)
            else:
                operation(emitter, ins)
        with patch.object(native._Function, "operation", wrong_loan):
            candidate, admitted, built = self.prepare("load", document=doc)
        self.assertTrue(changes)
        result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.assertEqual(evidence["validation"]["obligations"][-1]["name"], "sysv_stack_alignment_and_preservation")
        self.reject_evaluate(built, [admitted["verification_receipt"], result["verification_receipt"]])

    def test_callee_word_byte_order_requires_independent_semantic_proof(self):
        emit = Code.emit
        changes = []
        def omit_bswap(code, data):
            if len(data) == 3 and data[0] in (0x48, 0x49) and data[1] == 0x0f and 0xc8 <= data[2] <= 0xcf:
                changes.append(bytes(data))
                data = b"\x90" * 3
            return emit(code, data)
        with patch.object(Code, "emit", omit_bswap):
            candidate, admitted, built = self.prepare("store", "be")
        self.assertTrue(changes)
        result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "refuted")
        self.reject_evaluate(built, [admitted["verification_receipt"], result["verification_receipt"]])

    def test_short_budget_and_post_serialization_expiry_cannot_publish_proof(self):
        candidate, _admitted, built = self.prepare()
        with patch.object(self.service, "_remaining_ms", return_value=99), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=AssertionError("solver started")):
            result = self.proof(candidate, built)
        _record, evidence = self.retained(result)
        self.assertEqual(result["checks"][0]["status"], "unknown")
        self.assertIsNone(evidence["validation"])
        self.assertEqual(evidence["queries"], [])
        original_json, remaining = self.service.store.json, self.service._remaining_ms
        expired = False
        def serialize(value, kind="json"):
            nonlocal expired
            ref = original_json(value, kind)
            if kind == "verification-receipt":
                expired = True
            return ref
        with patch.object(self.service.store, "json", side_effect=serialize), \
             patch.object(self.service, "_remaining_ms", side_effect=lambda context: 0 if expired else remaining(context)):
            refused = self.reject("hia_verify", self.arguments(candidate, built))
        self.assertTrue(expired)
        self.assertEqual(refused["error"]["code"], "E_HIA_BUDGET")

    def test_retained_replay_and_reuse_keep_the_original_absolute_deadline(self):
        candidate, _admitted, built = self.prepare()
        args = self.arguments(candidate, built)
        result = self.client.result("hia_verify", args)
        self.assertEqual(result["checks"][0]["status"], "proved")
        with patch.object(self.service, "_remaining_ms", return_value=0):
            with self.assertRaises(AgentRejected) as raised:
                self.service._verification(result["verification_receipt"], self.session.context, candidate)
            self.assertEqual(raised.exception.code, "E_HIA_BUDGET")
            self.assertEqual(self.service.call("hia_verify", args)["error"]["code"], "E_HIA_BUDGET")

    def test_object_only_and_claim_upgrades_cannot_gain_call_execution_authority(self):
        candidate, _admitted, built = self.prepare(output="object")
        result = self.proof(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "unsupported")
        candidate, admitted, built = self.prepare()
        record, original = self.retained(self.proof(candidate, built))
        for name in ("foreign_pointer_provenance_or_liveness_proved", "whole_language_soundness_proved"):
            evidence = deepcopy(original)
            evidence["validation"]["claims"][name] = True
            with self.subTest(claim=name):
                self.reject_evaluate(built, [admitted["verification_receipt"], self.rewrite(record, evidence)])


    def test_registry_cli_and_checker_discovery_share_the_borrowed_call_model(self):
        from hepta.cli import agent_capabilities
        from hepta.hia_agent_contract import catalog
        from hepta.hia_language_registry import language_registry
        from hepta import hia_safe_core_discovery as discovery
        from hepta.hia_word64_proof import call_profile_body
        self.assertTrue(hasattr(discovery, "borrowed_word64_call_validation_description"),
                        "word64-call model is missing from public discovery")
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact",
                   side_effect=AssertionError("discovery ran a proof")):
            description = discovery.borrowed_word64_call_validation_description()
            registry = language_registry()
            declared = call_profile_body({})
            self.assertEqual(agent_capabilities()["language_registry"], registry)
            actual = [row for row in registry["machine_proof_profiles"]
                      if row["artifact_profile"] == declared["artifact_profile"]]
            self.assertEqual(actual, [description])
            for key in ("limits", "obligations", "assumptions", "unproved_obligations",
                        "conditional_word_claims", "conditional_call_claims"):
                self.assertEqual(description[key], declared[key])
            for key in ("core_schemas", "operations", "value_types", "borrowed_types",
                        "word_memory_operations", "foreign_origin"):
                self.assertEqual(description["scope"][key], declared[key])
            self.assertEqual(description["selection"], {
                "profile_version": 3, "artifact_layout": declared["artifact_layout"]})
            self.assertEqual(description["scope"]["functions"], 4)
            self.assertEqual(description["scope"]["minimum_functions"], 2)
            self.assertEqual(description["scope"]["terminators"], ["ret", "trap"])
            self.assertIn("call", description["scope"]["operations"])
            self.assertNotIn("calls", description["excluded"])
            self.assertEqual(description["agent_integration"]["profile_manifest_key"],
                             "validation_word64_calls")
            self.assertEqual(description["python_api"]["required_keyword_arguments"],
                             description["selection"])
            argv = description["source_tree_cli"]["argv_template"]
            self.assertEqual(argv[argv.index("--artifact-layout") + 1],
                             declared["artifact_layout"])
            self.assertIn("--entry-symbol", argv)
            self.assertIn("--foreign-extent", argv)
            self.assertFalse(description["available_via_hia_verify"])
            self.assertNotIn("hia_verify_selection", description)
            self.assertFalse(description["execution_authority_granted"])
            self.assertFalse(description["whole_language_soundness_proved"])
            self.assertEqual(len(catalog()[0]["tools"]), 12)

    def test_actual_describe_resource_binds_the_issued_word64_call_selection(self):
        self.assertIn("borrowed_word64_call_validation", self.service.resources,
                      "word64-call model is missing from issued backend discovery")
        from hepta.hia_safe_core_discovery import borrowed_word64_call_validation_description
        response = self.client.result("hia_describe", {"section": "backend"})
        reference = self.service.resources["borrowed_word64_call_validation"]
        self.assertIn(reference, response["resources"])
        self.assertIn(self.session.manifest["profile_manifests"]["validation_word64_calls"],
                      response["resources"])
        actual = self.session.read_json(reference)
        expected = borrowed_word64_call_validation_description(
            agent_profile=self.session.profiles["validation_word64_calls"])
        expected.update(guide=self.service.resources["machine_validation_guide"],
            agent_validation_profile_artifact=self.session.manifest["profile_manifests"]["validation_word64_calls"])
        self.assertEqual(actual, expected)
        selected = self.session.manifest["selected_capabilities"]["proof"]["validation_word64_calls"]
        self.assertEqual(actual["hia_verify_selection"]["validation_profile"], selected["profile"])
        self.assertEqual(selected["manifest"],
                         self.session.manifest["profile_manifests"]["validation_word64_calls"])
        body = self.session.read_json(selected["manifest"])
        body.pop("implementation")
        body.pop("catalog_sha256")
        self.assertEqual(selected["declaration"], body)
        self.assertTrue(actual["available_via_hia_verify"])
        self.assertFalse(actual["execution_authority_granted"])


    def test_call_discovery_mutations_do_not_rewrite_the_model_or_single_function_profile(self):
        from hepta.hia_language_registry import language_registry
        from hepta.hia_safe_core_discovery import (
            borrowed_word64_call_validation_description,
            borrowed_word64_validation_description)
        from hepta.hia_word64_proof import call_profile_body
        original = deepcopy(self.session.profiles["validation_word64_calls"])
        description = borrowed_word64_call_validation_description(agent_profile=original)
        description["agent_validation_profile"]["sha256"] = "0" * 64
        description["hia_verify_selection"]["validation_profile"]["sha256"] = "1" * 64
        description["scope"]["operations"].append("owner.drop")
        description["limits"]["functions"] = 99
        description["conditional_call_claims"]["recursive_calls_proved"] = True
        fresh = borrowed_word64_call_validation_description(agent_profile=original)
        self.assertEqual(original, self.session.profiles["validation_word64_calls"])
        self.assertEqual(fresh["agent_validation_profile"], original)
        self.assertEqual(fresh["hia_verify_selection"]["validation_profile"], original)
        self.assertNotIn("owner.drop", fresh["scope"]["operations"])
        self.assertEqual(fresh["limits"]["functions"], 4)
        self.assertFalse(fresh["conditional_call_claims"]["recursive_calls_proved"])
        artifact_profile = call_profile_body({})["artifact_profile"]
        registry = language_registry()
        row = next(item for item in registry["machine_proof_profiles"]
                   if item["artifact_profile"] == artifact_profile)
        row["limits"]["functions"] = 99
        renewed = next(item for item in language_registry()["machine_proof_profiles"]
                       if item["artifact_profile"] == artifact_profile)
        self.assertEqual(renewed["limits"]["functions"], 4)
        single = borrowed_word64_validation_description()
        self.assertEqual(single["limits"]["functions"], 1)
        self.assertNotIn("call", single["scope"]["operations"])
        self.assertIsNone(single["selection"]["artifact_layout"])

    def test_arm_selections_advertise_scope_without_issuing_word64_call_authority(self):
        from hepta.hia_hosted_scalar_producer import (
            ANDROID_PROFILE, MACOS_PROFILE, hosted_scalar_producer_scope)
        for index, profile in enumerate((MACOS_PROFILE, ANDROID_PROFILE)):
            with self.subTest(profile=profile), hosted_scalar_producer_scope(profile), \
                 patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
                 patch("hepta.hia_safe_core.validate_safe_core_artifact",
                       side_effect=AssertionError("unselected proof ran")):
                selected = HIAAgentService(self.state_root.parent / ("word64-calls-arm-" + str(index)),
                                           artifact_roots=(self.files_root,))
                try:
                    self.assertNotIn("validation_word64_calls", selected.profiles)
                    response = selected.call("hia_describe", {"section": "backend"})
                    self.assertEqual(response["status"], "completed", response)
                    ref = selected.resources["borrowed_word64_call_validation"]
                    self.assertIn(ref, response["result"]["resources"])
                    description, _ = selected.store.get_json(ref)
                    self.assertFalse(description["available_via_hia_verify"])
                    self.assertIsNone(description["agent_validation_profile_artifact"])
                    self.assertNotIn("hia_verify_selection", description)
                    before = list(selected.store.db.iterdump())
                    with self.assertRaises(AgentRejected) as refusal:
                        selected._validation_profile(self.session.profiles["validation_word64_calls"])
                    self.assertEqual(refusal.exception.code, "E_HIA_PROFILE_STALE")
                    self.assertEqual(list(selected.store.db.iterdump()), before)
                finally:
                    selected.close()


if __name__ == "__main__":
    unittest.main()
