"""Implemented HIA tool domain: explicit Agent decisions, direct native bytes.

The caller supplies context and candidate choices. This service does not search,
rank, fold, inline or invoke an optimizer implicitly. Its mutable state belongs
to the administrator-configured runtime authority, not a model-supplied user ID.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import platform
import signal
import sqlite3
import tempfile
import time
import uuid

from .hia_agent_contract import (VERSION, ROOT, COST_POLICY_SCHEMA, OBJECTIVE_SCHEMA,
    PLAN_SCHEMA, WORKLOAD_SCHEMA, catalog, installation_manifest, validate)
from .hia_agent_store import (AgentRejected, AgentStore, capture_path, digest, keys,
    reject, uint64, wire, decode_data, _agent_resource_path)
from .hia_program import verify_program
from .hia_program_tools import decode_json
from .hia_proof_contract import (PROOF_SCHEMA, PROVED_MEANING, proof_subject, proof_result,
    assumptions_document, proof_contract_description, SAFE_CORE_METHOD, SAFE_CORE_DOMAIN,
    SAFE_CORE_SERVICE_PROFILE, SELFHOST_SCALAR_METHOD, SELFHOST_SCALAR_DOMAIN,
    SELFHOST_SCALAR_SERVICE_PROFILE, INDEPENDENT_MACHINE_METHODS,
    SELFHOST_SHARED_METHOD, SELFHOST_SHARED_SERVICE_PROFILE, SELFHOST_SHARED_DOMAIN)
from .hia_compiler_producer import SELFHOST_SCALAR_SHARED_DELIVERY, exact_json

_SELFHOST_PROOF_SCAN_ROWS = 128
_SELFHOST_PROOF_SCAN_BYTES = 8 * 1024**2
_SELFHOST_PROOF_OBSERVATION_BYTES = 8 * 1024**2


def _now():
    return datetime.now(timezone.utc).isoformat()


def _signatures(program, foreign_buffer_exports=()):
    from .hia_program_native import WIDTHS
    from .hia_native_byte_abi import normalize_exports
    from .hia_agent_buffers import PROFILE as BUFFER_PROFILE
    document = program.as_dict()
    signatures = {fn["name"]: {"params": [p["type"] for p in fn["params"]],
                         "returns": fn["returns"]}
            for fn in document["functions"] if fn["name"] in program.scalar_entrypoints
            and all(p["type"] in set(WIDTHS) | {"bool"} for p in fn["params"])
            and len(fn["returns"]) <= 1
            and all(typ in set(WIDTHS) | {"bool", "unit"} for typ in fn["returns"])}
    exports = dict(normalize_exports(foreign_buffer_exports, program))
    for fn in document["functions"]:
        if fn["name"] in exports:
            signatures[fn["name"]] = {"params": [p["type"] for p in fn["params"]],
                "returns": fn["returns"], "abi": BUFFER_PROFILE,
                "max_buffer_bytes": exports[fn["name"]]}
    return signatures


def _vm_observation(program, case, *, steps=1_000_000, heap=16 * 1024 * 1024,
                    foreign_buffer_exports=()):
    from .hia_program_runtime import execute_program, HIAProgramBudgetExceeded, HIAProgramTrap
    if case["function"] in dict(foreign_buffer_exports):
        from .hia_agent_buffers import reference_observation
        return reference_observation(program, case, foreign_buffer_exports,
                                     steps=10_000_000, heap=heap)
    try:
        result = execute_program(program, case["function"], case["arguments"],
                                 max_steps=steps, max_heap_bytes=heap)
    except HIAProgramTrap as exc:
        return {"status": "trapped", "trap_code": exc.code, "ledger": exc.report}
    except HIAProgramBudgetExceeded as exc:
        return {"status": "budget_exceeded", "budget_code": exc.code, "ledger": exc.report}
    return {"status": "returned", "values": result["values"], "ledger": result}


def _value_observation(observation):
    value = ({"status": "returned", "values": observation["values"]}
             if observation["status"] == "returned" else {"status": observation["status"]})
    if "buffers" in observation:
        value["buffers"] = observation["buffers"]
    return value

class HIAAgentService:
    def _selfhost_shared(self):
        return (self.producer is not None
                and self.producer.delivery_profile == SELFHOST_SCALAR_SHARED_DELIVERY)

    def __init__(self, state_root, *, artifact_roots=()):
        from .hia_compiler_producer import selected_compiler_producer
        self.producer = selected_compiler_producer()
        from .hia_agent_object_target import selected_hosted_object_target
        self.object_target = selected_hosted_object_target()
        if self.object_target is not None:
            self.object_target.validate_selection()
        from .hia_candidate_budget_native import selected_candidate_budget, NativeCandidateBudgetStore
        from .hia_slot_ledger_native import selected_slot_ledger, NativeSlotLedgerStore
        candidate_budget_image = selected_candidate_budget()
        slot_ledger_image = selected_slot_ledger()
        self.catalog, self.catalog_sha256 = catalog()
        self.tools = {t["name"]: t for t in self.catalog["tools"]}
        self.identities = installation_manifest()
        self.store = AgentStore(state_root)
        self._candidate_budget = None
        self._slot_ledger = None
        try:
            self._candidate_budget = (NativeCandidateBudgetStore(self.store, candidate_budget_image)
                                      if candidate_budget_image is not None else None)
            self._slot_ledger = (NativeSlotLedgerStore(self.store, slot_ledger_image)
                                 if slot_ledger_image is not None else None)
            self.artifact_roots = tuple(Path(root).absolute().resolve(strict=True) for root in artifact_roots)
            if any(not root.is_dir() for root in self.artifact_roots):
                reject("E_HIA_PROFILE", "configured artifact roots must be directories")
            self._profiles()
        except BaseException as error:
            cleanups = ([self._candidate_budget.close] if self._candidate_budget is not None else [])
            for cleanup in [*cleanups, self.store.close]:
                try:
                    cleanup()
                except BaseException as failure:
                    error.add_note('service construction cleanup failed: ' + type(failure).__name__)
            raise

    def close(self):
        try:
            if self._candidate_budget is not None:
                self._candidate_budget.close()
        finally:
            self.store.close()

    def _profiles(self):
        from .hia_program_native import TARGET, PROFILE, SUPPORTED_OPCODES, CORE_SCHEMAS, IMPORTS
        from .hia_schema import schema_registry
        from .hia_safe_core import ARTIFACT_PROFILE, LIMITS
        common = {"implementation": self.identities, "catalog_sha256": self.catalog_sha256}
        bodies = {
            "compiler": {**common, "schema": "hepta.hia.agent.compiler-profile.v1",
                "backend": "hia-direct", "implicit_profitability_optimizer": False,
                "llvm_codegen": False, "external_assembler": False},
            "target": {"schema": "hepta.hia.agent.target-profile.v1", "triple": TARGET,
                "isa": "x86-64", "abi": "SysV AMD64 LP64 scalar entries; opt-in synchronous borrowed-byte snapshots",
                "operating_system": "Linux", "max_memory_bytes": str(4 * 1024**3),
                "min_memory_bytes": str(64 * 1024**2), "features": ["baseline-x86-64"]},
            "backend": {**common, "schema": "hepta.hia.agent.backend-profile.v1", "profile": PROFILE,
                "target": TARGET, "core_schemas": sorted(CORE_SCHEMAS), "opcodes": sorted(SUPPORTED_OPCODES),
                "runtime_imports": sorted(IMPORTS), "external_abi": "v1 integer/bool scalar inputs and at most one scalar/unit result; v2 explicit readbuf/mutbuf snapshots and one u32 result",
                "borrowed_byte_snapshots": {"workload_schema": "hepta.hia.agent.workload.v2",
                    "profile": "hepta.hia.agent.borrowed-byte-snapshots.v1",
                    "max_buffer_bytes": 1048576, "max_workload_buffer_bytes": 33554432,
                    "pointer_authority": "child-owned distinct synchronous allocations; caller supplies bytes only",
                    "observation": "all external bytes on return and confirmed abort; fresh initial bytes on every repetition",
                    "reference_limits": {"max_steps": 10000000, "max_heap_bytes": 16777216, "max_call_depth": 256},
                    "independent_native_refinement": "unsupported"},
                "max_stack_frame_bytes": 65536, "max_exports": 128,
                "object_emission_external_tool": False, "shared_linker": "GNU ld only",
                "native_resource_limits": "disposable child wall/CPU/address-space limits; no VM tick guarantee",
                "universal_backend_refinement_proved": False, "self_hosted": False},
            "artifact": {"schema": "hepta.hia.agent.artifact-profile.v1", "inline_utf8_characters": 65536,
                "max_path_bytes": 8 * 1024**2, "path_root_count": len(self.artifact_roots),
                "path_roots_sha256": digest([str(root) for root in self.artifact_roots]),
                "symlink_capture": False, "path_authority": "administrator configured roots only"},
            "validation": {**common, "schema": "hepta.hia.agent.validation-profile.v1",
                "core_admission": "existing whole-program verifier",
                "behavior_equivalence": ["exact Core identity", "exhaustive pure acyclic scalar domain with at most 12 input bits",
                    "optional existing pinned-Z3 structural scalar/effect profile"],
                "canonical_core_to_machine_refinement": "unsupported",
                "independent_native_refinement": {"method": SAFE_CORE_METHOD,
                    "profile": SAFE_CORE_SERVICE_PROFILE, "artifact_profile": ARTIFACT_PROFILE,
                    "output_kind": "shared", "entry_abi": "one unsigned scalar acyclic function; no borrowed or foreign entries",
                    "foreign_buffer_exports": [], "limits": dict(LIMITS),
                    "inputs": "the exact retained build object, final ELF and canonical Core; no reemission",
                    "proof_scope": SAFE_CORE_DOMAIN},
                "machine_plan_refinement": "separately checked layout, scratch-register, scalar register-lifetime and exact encoding choices relative to assumed-correct canonical lowering",
                "encoding_check": "rederive entire object and linked image; validate retained identities and ABI",
                "sample_tests_are_proofs": False, "proof_result_schema": PROOF_SCHEMA,
                "proved_meaning": PROVED_MEANING, "unscoped_legacy_receipts_accepted": False},
            "lowering": {**common, "schema": "hepta.hia.agent.lowering-profile.v1",
                "rules": "fixed stack slots; fixed scratch registers; source block order; explicit control transfers",
                "selection_authority": "semantic implementation only", "profitability_passes": []},
            "plan": {**common, "schema": "hepta.hia.agent.plan-profile.v1", "plan_schema": PLAN_SCHEMA,
                "supported_schemas": [item["properties"]["schema"]["const"] for item in PLAN_SCHEMA["oneOf"]],
                "choices": "v1 block permutation; v2 block/function permutation, r10/r11 bijection, exact immediate encodings and bounded function alignment; v3 checked scalar assignments to rbx/r12-r15 and explicit register-only CMOV selection; v4 also admits r8/r9 scalar values only in whole functions within the fixed leaf opcode/type profile, with no returning calls or implicit r8/r9 writes and with checked inclusive lifetimes",
                "preserved": ["original Core", "checked scalar value locations", "logical operation and effect order within each block", "entry and CFG edges", "public ABI"],
                "unchecked_bytes": False, "automatic_layout_search": False},
        }
        if self.producer is not None:
            producer = self.producer.description()
            bodies["compiler"].update(backend="hia-selfhost", producer=producer)
            bodies["backend"] = {**common, "schema": "hepta.hia.agent.backend-profile.v1",
                "profile": producer["profile"], "target": producer["target"], "producer": producer,
                "core_schemas": ["hepta.hia.program.v8"], "structured_inputs": False,
                "output_kinds": ["object"], "codegen_kinds": ["canonical"],
                "external_abi": "0..16 non-unit scalar parameters; zero or one scalar/unit result",
                "max_exports": 128, "runtime_imports": ["calloc", "free"],
                "foreign_buffer_exports": False, "machine_plans": False,
                "object_emission_external_tool": True,
                "object_emission_tool": "operator-pinned HIA selfhost compiler",
                "external_assembler_used": False, "shared_linker": None,
                "hosted_admission_and_publication": True, "self_hosted": True,
                "whole_native_delivery_qualified": False, "whole_worker_self_hosted": False,
                "universal_backend_refinement_proved": False}
            bodies["lowering"].update(
                rules="explicit operator-pinned bounded selfhost compiler; canonical object only",
                producer=producer, inspection="unsupported")
            bodies["plan"].update(supported_schemas=[], choices="unsupported by the selected selfhost producer")
            bodies["validation"]["machine_plan_refinement"] = "unsupported by the selected selfhost producer"
            bodies["validation"]["encoding_check"] = "rerun the same pinned selfhost producer and compare the entire retained object; this is not a compiler-correctness proof"
            bodies["validation"]["independent_native_refinement"].update(
                available=False, reason="the selected producer emits objects; this proof profile requires shared images")
            if self.producer.linker is not None:
                from .hia_selfhost_link import SHARED_SCALAR_LINK_V1, PURE_OPERATIONS, SCALAR_TYPES
                delivery = producer["delivery"]
                bodies["backend"].update(profile=SHARED_SCALAR_LINK_V1,
                    output_kinds=["object", "shared"], delivery=delivery,
                    shared_linker="administrator-pinned GNU ld; no runtime libraries",
                    shared_scope={"core_schema": "hepta.hia.program.v8", "functions": 1,
                        "exports": 1, "max_parameters": 16, "results": 1,
                        "types": sorted(SCALAR_TYPES), "operations": sorted(PURE_OPERATIONS),
                        "effects": [], "acyclic_cfg": True, "casts": "wrap only"},
                    evaluation_enabled=False, adoption_enabled=False, rollback_enabled=False)
                bodies["lowering"]["rules"] = "explicit operator-pinned bounded selfhost compiler; canonical object and separately pinned pure scalar shared delivery"
                bodies["validation"]["encoding_check"] = "rerun the pinned selfhost compiler and fixed GNU ld; compare the complete retained object and final shared ELF; no independent correctness proof"
                from .hia_safe_core import SELFHOST_SCALAR_ARTIFACT_PROFILE, SELFHOST_SCALAR_LIMITS
                bodies["validation"]["independent_native_refinement"] = {
                    "method": SELFHOST_SCALAR_METHOD, "profile": SELFHOST_SCALAR_SERVICE_PROFILE,
                    "artifact_profile": SELFHOST_SCALAR_ARTIFACT_PROFILE, "available": True,
                    "output_kind": "shared", "entry_abi": "one effect-free primitive v8 unsigned/bool acyclic function; at most six SysV integer words",
                    "foreign_buffer_exports": [], "limits": dict(SELFHOST_SCALAR_LIMITS),
                    "inputs": "the exact retained build object, final no-import ELF and canonical Core; no reemission",
                    "proof_scope": SELFHOST_SCALAR_DOMAIN,
                    "unsupported": "signed values, extra ABI words, loops, effects, calls and unsupported instruction forms",
                    "execution_authority_granted": False}
            elif self._selfhost_shared():
                from .hia_selfhost_scalar_shared import PROFILE as DELIVERY_PROFILE
                from .hia_safe_core import SELFHOST_LEAF_ARTIFACT_PROFILE
                bodies["backend"].update(profile=DELIVERY_PROFILE, output_kinds=["shared"],
                    external_abi="exactly one pure u8 argument/result; complete RAX normalized",
                    max_exports=1, runtime_imports=[], shared_linker="GNU ld only",
                    core_scope="primitive v8; one straight-line block; const, wrapping add/sub/mul and bitwise operations",
                    delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY,
                    evaluate_supported=False, adopt_supported=False,
                    fresh_independent_proof_before_publication=True)
                bodies["lowering"].update(rules="operator-pinned native selfhost object; closed zero-import shared linkage; fresh supplied-byte validation before publication")
                bodies["validation"]["encoding_check"] = "rerun the same pinned compiler and linker and compare the complete retained object and final image; this is not independent semantic refinement"
                bodies["validation"]["independent_native_refinement"] = {
                    "available": True, "method": SELFHOST_SHARED_METHOD,
                    "profile": SELFHOST_SHARED_SERVICE_PROFILE, "artifact_profile": SELFHOST_LEAF_ARTIFACT_PROFILE,
                    "output_kind": "shared", "entry_abi": "one pure primitive-v8 u8 argument/result and one Core block",
                    "foreign_buffer_exports": [], "limits": dict(LIMITS),
                    "inputs": "exact retained actual selfhost object, final ELF and Core; fresh proof without reemission",
                    "proof_scope": SELFHOST_SHARED_DOMAIN, "evaluation_or_adoption_enabled": False}
        if self.object_target is not None:
            from .hia_agent_object_target import apply_object_profiles
            apply_object_profiles(self.object_target, bodies, common)
        self.profiles, self.profile_artifacts = {}, {}
        for name, body in bodies.items():
            ref, artifact = self.store.profile("hia-" + name + "-v1", body)
            self.profiles[name], self.profile_artifacts[name] = ref, artifact
        # Publish the exact bytes whose digest binds every request. A client
        # projection of JSON Schema (for example an opaque allOf type) is not
        # a substitute for the complete server-side input/output contract.
        catalog_bytes = _agent_resource_path("docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        if sha256(catalog_bytes).hexdigest() != self.catalog_sha256:
            reject("E_HIA_CATALOG_STALE", "tool catalog changed before discovery publication")
        self.resources = {
            "tool_catalog": self.store.put(catalog_bytes, "discovery"),
            "schema_registry": self.store.json(schema_registry(), "discovery"),
            "workload_schema": self.store.json(WORKLOAD_SCHEMA, "discovery"),
            "objective_schema": self.store.json(OBJECTIVE_SCHEMA, "discovery"),
            "cost_policy_schema": self.store.json(COST_POLICY_SCHEMA, "discovery"),
            "plan_schema": self.store.json(PLAN_SCHEMA, "discovery"),
            "proof_contract": self.store.json(proof_contract_description(), "discovery"),
        }
        for name, filename in (("assembly_grammar", "HIA_AGENT_ASSEMBLY.md"),
                               ("core_language", "HIA_PROGRAM.md"),
                               ("machine_plan_guide", "HIA_AGENT_MACHINE_PLANS.md"),
                               ("proof_contract_guide", "HIA_AGENT_PROOF_RESULTS.md"),
                               ("machine_validation_guide", "HIA_SAFE_CORE_MACHINE_VALIDATION.md"),
                               ("buffer_lifecycle_guide", "HIA_AGENT_BUFFER_LIFECYCLE.md"),
                               ("macro_policy_guide", "HIA_AGENT_MACRO_POLICY.md"),
                               ("byte_bootstrap_guide", "HIA_DIRECT_BYTE_BOOTSTRAP.md"),
                               ("self_hosting_core_guide", "HIA_SELF_HOSTING_CORE.md"),
                               ("self_hosting_core_support", "HIA_SELFHOST_CORE_SUPPORT.json")):
            self.resources[name] = self.store.put(_agent_resource_path("docs/" + filename).read_bytes(), "discovery")
        if self._selfhost_shared():
            self.resources["selfhost_shared_guide"] = self.store.put(
                _agent_resource_path("docs/HIA_AGENT_SELFHOST_SHARED_V1.md").read_bytes(), "discovery")
        from .hia_agent_macro_discovery import macro_policy_guidance
        self.resources["macro_policy"] = self.store.json(macro_policy_guidance(self.identities), "discovery")
        self.resources["examples"] = self.store.json(self._examples(
            "hepta.hia.program.v8" if self.producer is not None or self.object_target is not None
            else "hepta.hia.program.v6"), "discovery")
        self.resources["verification_examples"] = self.store.json(self._verification_examples(), "discovery")
        self.resources["diagnostics"] = self.store.json({"schema": "hepta.hia.agent.diagnostics.v1",
            "phases": ["admission", "context", "verification", "codegen", "execution", "adoption"],
            "codes": {"E_HIA_SCHEMA": "repair the named input field", "E_HIA_CONTEXT_STALE": "rediscover installed source and create a new context",
                "E_HIA_REQUEST_CONFLICT": "same key belongs to different arguments", "E_HIA_REQUEST_UNKNOWN": "observe the original runtime job; never relaunch",
                "E_HIA_ARTIFACT_IDENTITY": "use the complete issued reference", "E_HIA_MACHINE_PLAN": "read plan_schema and supply only checked Core-bound machine choices",
                "E_HIA_CLAIM_REQUIRED": "requested acceptance proof has no exact qualifying retained receipt",
                "E_HIA_PROOF_SCOPE": "rerun verification with a fresh request key; proof scope or retained checker conclusion is missing or differs",
                "E_HIA_GENERATION_STALE": "inspect current slot through the authorized consumer; use a fresh conditional request"}}, "discovery")
        cold_start = ["read tool_catalog for complete inputSchema/outputSchema; its exact bytes hash to catalog_sha256",
            "read verification_examples for request shapes; replace every unissued example reference with the indicated actual result",
            "read assembly_grammar/core_language and an exact opcode catalog",
            "retain workload, objective and cost-policy JSON as artifacts", "freeze context using discovered profiles",
            "import or patch an explicit Core candidate", "verify requested claims for the exact subject"]
        if self.object_target is not None:
            cold_start += ["import one primitive-v8 unsigned scalar straight-line function within the discovered opcode profile",
                "emit a canonical object using the discovered target/backend/lowering profiles",
                "read the exact Mach-O or ELF object and its source-bound build receipt",
                "encoding replay is available; independent machine refinement, target execution and all slot lifecycle operations are unavailable"]
        elif self.producer is None:
            cold_start += ["emit using canonical lowering or a checked explicit machine plan",
                "verify actual encoding and, when admitted, independent native refinement",
                "evaluate baseline and candidate on the entire frozen workload",
                "adopt only with qualifying receipts and expected generation/epoch"]
        elif self._selfhost_shared():
            cold_start += ["import an explicit pure primitive-v8 u8-to-u8 straight-line Core candidate",
                "emit shared through the selected native compiler; publication requires fresh independent supplied-byte validation",
                "verify lowering_refinement on the exact retained object/final subject for a fresh scoped proof",
                "retain separate object and linked receipts; evaluation and adoption are unavailable in this profile"]
        else:
            cold_start += ["import explicit primitive v8 Core with scalar exports; emit a canonical object",
                "verify encoding by rerunning the same operator-pinned producer",
                "retain the object and producer-bound build receipt; this profile does not support shared evaluation or adoption"]
            if self.producer.linker is not None:
                cold_start += ["shared delivery admits one pure scalar acyclic v8 function through the pinned GNU ld",
                    "retain original object and final ELF; encoding replay compares both complete artifacts",
                    "independent service proof, evaluation, adoption and rollback require separate qualification"]
        self.manifest = self.store.json({"schema": "hepta.hia.agent.manifest.v1",
            "status": "implemented_bounded_profiles", "catalog_sha256": self.catalog_sha256,
            "installation": self.identities, "profiles": self.profiles,
            "profile_manifests": self.profile_artifacts, "resources": self.resources,
            "cold_start": cold_start,
            "execution_authority": "administrator-installed runtime provider, never supplied context",
            "cold_start_learning_or_net_benefit_proved": False,
            "consumer_api": ("unavailable for the selected object-only target" if self.object_target is not None
                             else "HIAAgentService.acquire_slot/invoke_lease/release_slot"),
            "initial_slot": ("unavailable for the selected object-only target" if self.object_target is not None
                             else "expected 0/0 retains the evaluation baseline at generation 0; candidate starts generation 1"),
            "unknown_external_costs": "null and incomplete, never inferred as zero"}, "discovery")

    @staticmethod
    def _examples(schema="hepta.hia.program.v6"):
        from .hia_agent_assembly import assemble_program, render_assembly
        params = [{"name": "value", "type": "u8"}]
        document = {"schema": schema, "module": "discovery_identity",
            "functions": [{"name": "identity", "params": params, "returns": ["u8"], "effects": [],
                "entry": "entry", "blocks": [{"id": "entry", "params": params, "ops": [],
                    "term": {"op": "ret", "values": ["value"]}}]}]}
        program = verify_program(document)
        assembly = render_assembly(program)
        if assemble_program(assembly).sha256 != program.sha256:
            raise RuntimeError("discovery example does not round-trip")
        return {"schema": "hepta.hia.agent.examples.v1", "core": program.as_dict(),
                "assembly": assembly, "wrong_reference": "Returning an undefined value fails whole-program admission.",
                "workload": {"schema": "hepta.hia.agent.workload.v1", "cases": [
                    {"function": "identity", "arguments": [23], "expected": {"status": "returned", "values": [23]}}],
                    "warmup_iterations": 0, "repetitions": 1},
                "objective": {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                    "required_claims": ["core_admission", "encoding_check"], "allow_unchanged": True,
                    "min_improvement_ratio": 0.0},
                "cost_policy": {"schema": "hepta.hia.agent.cost-policy.v1", "external_costs": {
                    "model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
                    "external_costs_complete": False, "expected_invocations": "0"}}

    def _verification_examples(self):
        def artifact(name):
            return {"id": "unissued-example-" + name, "sha256": "0" * 64,
                    "uri": "hia://artifacts/unissued-example-" + name}

        common = {"catalog_sha256": self.catalog_sha256,
            "context": {"id": "unissued-example-context", "sha256": "0" * 64},
            "candidate": artifact("candidate"), "base_program": None,
            "validation_profile": self.profiles["validation"]}
        bindings = {"/request_key": "a unique key for this request; retain it for accepted/unknown recovery",
            "/context": "hia_context.result.context",
            "/candidate": "hia_candidate.result.candidate for the candidate being checked"}
        examples = {
            "canonical_lowering": {
                "arguments": {**common, "request_key": "replace-example-canonical-request-key",
                    "subject": {"kind": "canonical_lowering", "backend_profile": self.profiles["backend"],
                                "lowering_profile": self.profiles["lowering"]},
                    "claims": ["core_admission", "lowering_refinement"]},
                "bindings": dict(bindings),
                "scope": "A valid request shape; canonical whole-Core lowering refinement is unsupported in the current validation profile."},
            "core_equivalence": {
                "arguments": {**common, "request_key": "replace-example-equivalence-request-key",
                    "base_program": artifact("baseline"), "subject": {"kind": "core"},
                    "claims": ["core_admission", "behavior_equivalence"]},
                "bindings": {**bindings, "/base_program": "hia_candidate.result.candidate for the baseline"},
                "scope": "Behavior equivalence requires the exact non-null baseline; Core admission alone does not prove equivalence."},
            "emitted_native": {
                "arguments": {**common, "request_key": "replace-example-native-request-key",
                    "subject": {"kind": "native_artifact", "backend_profile": self.profiles["backend"],
                                "native_artifact": artifact("native"), "build_receipt": artifact("build-receipt")},
                    "claims": ["encoding_check", "lowering_refinement"]},
                "bindings": {**bindings, "/subject/native_artifact": "hia_emit.result.native_artifact",
                    "/subject/build_receipt": "hia_emit.result.build_receipt from that same candidate/context build"},
                "scope": "Encoding rederivation and independent native refinement are distinct checks; the latter requires the discovered shared-only Safe Core profile."},
        }
        if self.object_target is not None:
            examples["emitted_native"]["arguments"]["claims"] = ["encoding_check"]
            examples["emitted_native"]["scope"] = "Rerun the same selected hosted ARM producer and compare the complete object. Independent ARM machine refinement and execution admission are unsupported."
        elif self.producer is not None and not self._selfhost_shared():
            examples["emitted_native"]["arguments"]["claims"] = ["encoding_check"]
            examples["emitted_native"]["scope"] = "Rerun the same operator-pinned selfhost producer and compare the complete object. Independent shared-image refinement is unsupported by this object-only profile."
            if self.producer.linker is not None:
                examples["emitted_native"]["arguments"]["claims"] = ["encoding_check", "lowering_refinement"]
                examples["emitted_native"]["scope"] = "Reemission equality and independent supplied-byte proof are separate checks. The latter admits the discovered effect-free unsigned/bool primitive v8 no-import ELF subset with at most six ABI words; execution and slot lifecycle remain disabled."
        elif self._selfhost_shared():
            examples["emitted_native"]["scope"] = "Encoding rederivation and a fresh independent pure-u8 selfhost supplied-byte proof are distinct. Evaluation and adoption remain unavailable."
        for name, example in examples.items():
            validate(example["arguments"], self.tools["hia_verify"]["inputSchema"],
                     "verification_examples." + name)
        return {"schema": "hepta.hia.agent.verification-request-examples.v1", "tool": "hia_verify",
            "input_schema_resource": self.resources["tool_catalog"],
            "example_references_issued": False, "execution_authority_granted": False,
            "instructions": "These are schema-valid request templates, not issued context/artifact references or proof results. Replace every JSON-pointer binding with the complete actual value. Validate with the discovered tool_catalog; never weaken oneOf/allOf or infer an execution permission from schema validity.",
            "examples": examples}

    def _error(self, request_id, exc):
        code = getattr(exc, "code", "E_HIA_REJECTED")
        if type(code) is not str:
            code = "E_HIA_REJECTED"
        details = getattr(exc, "details_artifact", None)
        if getattr(exc, "pending_slot_snapshot", None) is not None:
            # A failed CAS rolls back its effect transaction first. Publish the
            # diagnostic afterwards so its issued reference remains readable.
            details = self.store.json(exc.pending_slot_snapshot, "slot-snapshot")
        return {"contract_version": VERSION, "request_id": request_id, "status": "rejected",
            "error": {"code": code[:128], "phase": getattr(exc, "phase", "admission"),
                "message": str(exc)[:4096] or type(exc).__name__,
                "retry_action": getattr(exc, "retry_action", "correct_input"),
                "details_artifact": details}}

    def call(self, tool, arguments):
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_agent_object_target import selected_hosted_object_target
        if selected_hosted_object_target() is not self.object_target:
            return self._error("unadmitted-" + uuid.uuid4().hex,
                AgentRejected("E_HIA_PROFILE", "hosted object target scope differs from this service"))
        if self.object_target is not None:
            try:
                self.object_target.validate_selection()
            except ValueError as error:
                return self._error("unadmitted-" + uuid.uuid4().hex, error)
        if selected_compiler_producer() is not self.producer:
            return self._error("unadmitted-" + uuid.uuid4().hex,
                AgentRejected("E_HIA_PROFILE", "compiler producer scope differs from this service"))
        selected = os.environ.get('HEPTA_HIA_AGENT_JOURNAL_MANIFEST')
        if selected:
            from .hia_agent_journal_native import call_with_native_journal
            return call_with_native_journal(self, tool, arguments, selected)
        return self._reference_call(tool, arguments)

    def _reference_call(self, tool, arguments):
        started = time.monotonic_ns()
        request_id = "unadmitted-" + uuid.uuid4().hex
        key, reserved, context_id, response = None, False, None, None
        proof_preparing, proof_terminal_started = False, False
        try:
            # Snapshot before inspecting any mutable producer dictionaries.
            arguments = decode_data(wire(arguments))
            request_digest = digest({"tool": tool, "arguments": arguments})
            request_id = "r-" + request_digest
            if tool == "hia_resource_read":
                keys(arguments, ("uri",), ("max_bytes",), "resource read")
                arguments = {"catalog_sha256": self.catalog_sha256,
                    "artifact": self.store.resolve_uri(arguments["uri"]),
                    "max_bytes": arguments.get("max_bytes", 65536)}
                tool = "hia_read"
            if tool not in self.tools:
                reject("E_HIA_TOOL", "unknown HIA tool")
            # A syntactically valid key is claimed even when later validation
            # rejects the request. Changed retry arguments cannot reuse it.
            candidate_key = arguments.get("request_key") if type(arguments) is dict else None
            if type(candidate_key) is str and 1 <= len(candidate_key) <= 192:
                key = digest({"tool": tool, "key": candidate_key})
                with self.store.transaction():
                    previous = self.store.db.execute("SELECT * FROM requests WHERE key=?", (key,)).fetchone()
                    if previous is not None:
                        if previous["digest"] != request_digest:
                            reject("E_HIA_REQUEST_CONFLICT", "request key is already bound to different arguments")
                        if previous["state"] == "completed":
                            cached = decode_data(previous["response"])
                            try:
                                self._check_object_target_replay(tool, arguments, cached)
                            except (ValueError, TypeError, OSError, OverflowError, RecursionError, sqlite3.Error) as error:
                                # Observing an old completed reply cannot publish
                                # a new response or charge another effect.
                                return self._error(request_id, error)
                            if tool == "hia_verify" and cached.get("status") == "completed":
                                self._replay_verification(cached, arguments)
                            return cached
                        reject("E_HIA_REQUEST_UNKNOWN", "original request has durable intent but no confirmed terminal result",
                               retry_action="observe_original")
                    self.store.db.execute("INSERT INTO requests VALUES (?,?,?,?,?,?)",
                        (key, request_digest, tool, "running", None, str(time.time_ns())))
                    reserved = True
            validate(arguments, self.tools[tool]["inputSchema"])
            if tool != "hia_describe" and arguments["catalog_sha256"] != self.catalog_sha256:
                reject("E_HIA_CATALOG_STALE", "tool catalog digest differs from installed catalog")
            if installation_manifest() != self.identities:
                reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed during this service session")
            if "context" in arguments:
                context = self._context(arguments["context"])
                context_id = arguments["context"]["id"]
                if tool not in {"hia_inspect", "hia_rollback"}:
                    self._budget(context, candidate=tool == "hia_candidate")
            # Slot effect and exact response journal commit together. A crash
            # cannot leave a changed slot with a replayable uncommitted result.
            if tool in {"hia_adopt", "hia_rollback"}:
                with self.store.transaction():
                    result = getattr(self, "_" + tool)(arguments)
                    response = {"contract_version": VERSION, "request_id": request_id,
                                "status": "completed", "result": result}
                    validate(response, self.tools[tool]["outputSchema"], "result")
                    if reserved:
                        self.store.db.execute("UPDATE requests SET state='completed',response=? WHERE key=?",
                                              (wire(response).decode(), key))
                        reserved = False
            else:
                # A signal between the effect, response assignment, validation
                # and publication must leave the admitted verify intent unknown.
                proof_preparing = tool == "hia_verify"
                result = getattr(self, "_" + tool)(arguments)
                response = {"contract_version": VERSION, "request_id": request_id,
                            "status": "completed", "result": result}
                validate(response, self.tools[tool]["outputSchema"], "result")
                if tool == "hia_verify":
                    self._check_machine_proof_deadline(context, result["checks"])
                    prepared = self._prepare_proof_publication(arguments, response)
                    # Equivalence results have no machine-proof association.
                    # Preparation still spends their original context budget.
                    self._check_machine_proof_deadline(context, result["checks"])
                    if prepared is not None:
                        with self.store.proof_publication_transaction():
                            self._retain_proof_publication(prepared, response)
                            self._check_machine_proof_deadline(context, result["checks"])
                            # Once terminal publication begins, an unconfirmed
                            # COMMIT must never be followed by a replacement row.
                            proof_terminal_started = True
                            self.store.db.execute("INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)",
                                (context_id, tool, request_id, str(time.monotonic_ns() - started), response["status"],
                                 wire({"error": None, "replayed": False}).decode()))
                            self._write_proof_response(prepared, wire(response))
                        reserved = False
        except (ValueError, TypeError, OSError, OverflowError, RecursionError, sqlite3.Error) as exc:
            if proof_terminal_started:
                raise
            try:
                response = self._error(request_id, exc)
            except BaseException:
                # A failure inside this handler is not caught by the sibling
                # BaseException clause. Never finalize the earlier completed
                # proof response when its rejection could not be constructed.
                if proof_preparing:
                    proof_terminal_started = True
                raise
        except BaseException:
            if proof_preparing:
                proof_terminal_started = True
            raise
        finally:
            if response is not None and not proof_terminal_started:
                # Preserve every attempted request, including malformed, slower,
                # timed-out and rejected candidates; exact replay costs no effect.
                self.store.db.execute("INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)",
                    (context_id, str(tool), request_id, str(time.monotonic_ns() - started), response["status"],
                     wire({"error": response.get("error"), "replayed": False}).decode()))
                if reserved:
                    self.store.db.execute("UPDATE requests SET state='completed',response=? WHERE key=?",
                                          (wire(response).decode(), key))
        return response

    def _require_execution_profile(self, operation):
        if self.object_target is not None:
            reject("E_HIA_OBJECT_TARGET", operation + " is unavailable for the selected hosted object-only target")

    def _check_object_target_replay(self, tool, arguments, cached):
        """Keep portable cached results bound to their original configured scope."""
        if type(cached) is not dict or cached.get("status") != "completed":
            return
        if tool != "hia_context" and "context" not in arguments:
            return
        record = None
        if tool == "hia_context":
            record, _ = self.store.get_json(cached["result"]["manifest"], kind="context")
        elif "context" in arguments:
            ref = arguments["context"]
            row = self.store.db.execute("SELECT artifact FROM contexts WHERE id=?", (ref["id"],)).fetchone()
            if row is not None:
                record, _ = self.store.get_json(decode_data(row["artifact"]), kind="context")
        if self.object_target is None and (record is None or record.get("hosted_object_target") is None):
            return
        if installation_manifest() != self.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed before portable result replay")
        if record is None or record.get("installation") != self.identities:
            reject("E_HIA_CONTEXT_STALE", "cached object result belongs to a different installed target scope")
        if tool == "hia_context":
            self._profile(arguments["compiler_profile"], "compiler")
            self._profile(arguments["target_profile"], "target")
        elif "context" in arguments:
            self._context(arguments["context"])
        if tool == "hia_emit":
            result = cached["result"]
            self._profile(arguments["backend_profile"], "backend")
            self._build_inputs(result["build_receipt"], arguments["context"], result["native_artifact"])

    def _profile(self, ref, name):
        return self.store.check_profile(ref, self.profiles[name])

    def _program(self, ref):
        data, _ = self.store.get(ref)
        return verify_program(decode_json(data))

    def _context(self, ref):
        keys(ref, ("id", "sha256"), label="context reference")
        row = self.store.db.execute("SELECT * FROM contexts WHERE id=?", (ref["id"],)).fetchone()
        if row is None or row["sha256"] != ref["sha256"]:
            reject("E_HIA_CONTEXT_IDENTITY", "context is not a retained server record", "context")
        context, _ = self.store.get_json(decode_data(row["artifact"]), kind="context")
        if context["installation"] != self.identities or context["catalog_sha256"] != self.catalog_sha256:
            reject("E_HIA_CONTEXT_STALE", "context binds a different installed implementation", "context")
        for name in ("compiler", "target"):
            self._profile(context[name + "_profile"], name)
        context["ref"] = ref
        return context

    def _budget(self, context, *, candidate=False):
        row = self.store.db.execute("SELECT * FROM contexts WHERE id=?", (context["ref"]["id"],)).fetchone()
        limits = context["budget"]
        if time.time_ns() - int(row["created_ns"]) > limits["max_total_wall_ms"] * 1_000_000:
            reject("E_HIA_BUDGET", "context total wall budget has expired", "context")
        if candidate:
            self._consume_attempt(context)

    def _consume_attempt(self, context):
        if self._candidate_budget is not None:
            return self._candidate_budget.consume(context['ref']['id'], context['budget']['max_candidates'])
        return self._reference_consume_attempt(context)

    def _reference_consume_attempt(self, context):
        changed = self.store.db.execute("UPDATE contexts SET attempts=attempts+1 WHERE id=? AND attempts<?",
            (context["ref"]["id"], context['budget']['max_candidates'])).rowcount
        if changed != 1:
            reject("E_HIA_BUDGET", "candidate attempt budget exhausted", "context")

    def _remaining_ms(self, context):
        row = self.store.db.execute("SELECT created_ns FROM contexts WHERE id=?", (context["ref"]["id"],)).fetchone()
        deadline = int(row["created_ns"]) + context["budget"]["max_total_wall_ms"] * 1_000_000
        return max(0, (deadline - time.time_ns()) // 1_000_000)

    def _check_machine_proof_deadline(self, context, checks):
        """Refuse decisive proof results after artifact or schema preparation.

        Both proved and refuted equivalence results consume the frozen budget.
        An unknown result retains its evidence without becoming a conclusion.
        The existing machine-proof entry point also covers that shared boundary.
        """
        machine_proved = any(check["status"] == "proved"
                             and check["checker"]["method"] in INDEPENDENT_MACHINE_METHODS
                             for check in checks)
        equivalence_decided = any(check["claim"] == "behavior_equivalence"
                                  and check["status"] in {"proved", "refuted"}
                                  for check in checks)
        if (machine_proved or equivalence_decided) and self._remaining_ms(context) <= 0:
            result = "machine proof" if machine_proved else "behavior equivalence result"
            reject("E_HIA_BUDGET", "context deadline expired while retaining or publishing " + result,
                   "verification")

    def _hia_describe(self, args):
        from .hia_opcodes import opcode_catalog
        if "cursor" in args:
            reject("E_HIA_CURSOR", "discovery has no further page for this bounded manifest")
        if "backend_profile" in args and args["backend_profile"] != self.profiles["backend"]["id"]:
            reject("E_HIA_PROFILE", "requested backend profile is unavailable")
        language_schema = args.get("language_schema", "hepta.hia.program.v8")
        language = opcode_catalog(language_schema)
        profile, language_ref = self.store.profile(language_schema, language)
        section = args["section"]
        resources = {
            "manifest": [self.manifest, self.resources["tool_catalog"]],
            "language": [self.resources["schema_registry"], self.resources["assembly_grammar"], self.resources["core_language"], language_ref],
            "backend": [self.profile_artifacts["backend"], self.profile_artifacts["lowering"], self.profile_artifacts["target"],
                        self.resources["byte_bootstrap_guide"], self.resources["self_hosting_core_guide"],
                        self.resources["self_hosting_core_support"], self.profile_artifacts["validation"],
                        self.resources["machine_validation_guide"], self.resources["proof_contract_guide"],
                        self.resources["buffer_lifecycle_guide"]],
            "examples": [self.resources["examples"], self.resources["verification_examples"]],
            "diagnostics": [self.resources["diagnostics"]],
            "plans": [self.profile_artifacts["plan"], self.resources["plan_schema"],
                      self.resources["machine_plan_guide"], self.resources["macro_policy"],
                      self.resources["macro_policy_guide"]],
        }[section]
        return {"catalog_sha256": self.catalog_sha256, "manifest": self.manifest,
            "language_catalogs": [profile], "backend_profiles": [self.profiles["backend"]],
            "artifact_profiles": [self.profiles["artifact"]], "resources": resources, "next_cursor": None}

    def _hia_artifact(self, args):
        self._profile(args["artifact_profile"], "artifact")
        source = args["source"]
        if source["kind"] == "utf8":
            data = source["text"].encode("utf-8")
        else:
            data = capture_path(source["path"], self.artifact_roots, int(source["max_bytes"]))
            expected = source["expected_sha256"]
            if expected is not None and expected != sha256(data).hexdigest():
                reject("E_HIA_ARTIFACT_CHANGED", "captured bytes differ from the expected digest")
        ref = self.store.put(data, "input")
        return {"artifact": ref, "byte_length": str(len(data)), "content_admitted_as_program": False,
                "execution_authority_granted": False}

    def _hia_read(self, args):
        ref = args["artifact"]
        data, _ = self.store.get(ref)
        offset = 0
        if "cursor" in args:
            row = self.store.db.execute("SELECT * FROM cursors WHERE id=?", (args["cursor"],)).fetchone()
            if row is None or row["artifact_id"] != ref["id"] or row["sha256"] != ref["sha256"]:
                reject("E_HIA_CURSOR", "cursor is not bound to this exact artifact")
            offset = row["offset"]
        limit = int(args.get("max_bytes", 65536))
        chunk = data[offset:offset + limit]
        encoding = "utf8"
        try:
            # Decode the complete artifact once to decide binary vs UTF-8, then
            # only trim a page boundary. Never silently discard invalid bytes.
            data.decode("utf-8")
            while True:
                try:
                    content = chunk.decode("utf-8")
                    break
                except UnicodeDecodeError:
                    chunk = chunk[:-1]
        except UnicodeDecodeError:
            encoding, content = "base64", base64.b64encode(chunk).decode("ascii")
        # MCP JSON escaping can expand control characters sixfold. Bound the
        # serialized page independently from the raw-byte content budget.
        # The runtime exposes both structuredContent and a text JSON rendering.
        # The latter escapes quotes/backslashes a second time. Budget both
        # representations, not merely the first escaped content string.
        while len(wire(content)) + len(wire(wire(content).decode("utf-8"))) > 230000:
            chunk = chunk[:max(1, len(chunk) // 2)]
            if encoding == "base64":
                content = base64.b64encode(chunk).decode("ascii")
            else:
                while True:
                    try:
                        content = chunk.decode("utf-8")
                        break
                    except UnicodeDecodeError:
                        chunk = chunk[:-1]
        next_cursor = None
        if offset + len(chunk) < len(data):
            next_cursor = "page-" + digest({"artifact": ref, "offset": offset + len(chunk)})
            self.store.db.execute("INSERT OR IGNORE INTO cursors VALUES (?,?,?,?)",
                (next_cursor, ref["id"], ref["sha256"], offset + len(chunk)))
        return {"artifact": ref, "encoding": encoding, "content": content, "next_cursor": next_cursor}

    def _hia_context(self, args):
        from .hia_agent_buffers import export_manifest, buffer_size, MAX_WORKLOAD_BUFFER_BYTES
        self._profile(args["compiler_profile"], "compiler")
        self._profile(args["target_profile"], "target")
        workload, _ = self.store.get_json(args["workload"])
        objective, _ = self.store.get_json(args["objective"])
        cost_policy, _ = self.store.get_json(args["budget"]["cost_policy"])
        validate(workload, WORKLOAD_SCHEMA, "workload")
        foreign_buffer_exports = export_manifest(workload)
        if self.object_target is not None and foreign_buffer_exports:
            reject("E_HIA_OBJECT_TARGET", "hosted ARM object contexts admit unsigned scalar workloads only", "context")
        if self.producer is not None and foreign_buffer_exports:
            reject("E_HIA_SELFHOST_PROFILE", "selfhost contexts admit scalar workloads only", "context")
        snapshot_bytes = sum(buffer_size(value) for case in workload["cases"]
                             for value in case["arguments"] if type(value) is dict)
        if snapshot_bytes > MAX_WORKLOAD_BUFFER_BYTES:
            reject("E_HIA_BUFFER_BUDGET", "frozen workload exceeds 32 MiB of external byte snapshots", "context")
        validate(objective, OBJECTIVE_SCHEMA, "objective")
        validate(cost_policy, COST_POLICY_SCHEMA, "cost_policy")
        for name in ("max_candidates", "max_model_tokens", "max_total_wall_ms", "max_native_wall_ms"):
            args["budget"][name] = int(args["budget"][name])
        uint64(cost_policy["expected_invocations"], "expected_invocations")
        memory = uint64(args["budget"]["max_memory_bytes"], "max_memory_bytes")
        if not 64 * 1024**2 <= memory <= 4 * 1024**3:
            reject("E_HIA_BUDGET", "execution profile admits 64 MiB..4 GiB address-space budgets", "context")
        if args["budget"]["max_native_wall_ms"] > args["budget"]["max_total_wall_ms"]:
            reject("E_HIA_BUDGET", "native wall budget exceeds total wall budget", "context")
        for name in ("model_wall_ns", "discovery_wall_ns"):
            if cost_policy["external_costs"][name] is not None:
                uint64(cost_policy["external_costs"][name], name)
        tokens = cost_policy["external_costs"]["model_tokens"]
        if tokens is not None and tokens > args["budget"]["max_model_tokens"]:
            reject("E_HIA_BUDGET", "reported model tokens exceed the frozen budget", "context")
        if cost_policy["external_costs_complete"] and any(v is None for v in cost_policy["external_costs"].values()):
            reject("E_HIA_COST", "complete external cost report cannot contain unknown fields", "context")
        baseline_sha = None
        if args["baseline_program"] is not None:
            baseline_sha = self._program(args["baseline_program"]).sha256
        sampled = _now()
        record = {"schema": "hepta.hia.agent.context.v1", "catalog_sha256": self.catalog_sha256,
            "installation": self.identities, "compiler_profile": args["compiler_profile"],
            "target_profile": args["target_profile"], "baseline_program": args["baseline_program"],
            "baseline_core_sha256": baseline_sha, "workload": args["workload"], "objective": args["objective"],
            "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports],
            "budget": args["budget"], "sampled_at": sampled,
            "target_observation": {"system": platform.system(), "machine": platform.machine(),
                "cpu_count": os.cpu_count(), "observation_only": True},
            "resource_reservation_held": False, "context_is_execution_authority": False}
        if self.object_target is not None:
            record["hosted_object_target"] = self.object_target.name
            record["build_host_observation"] = record["target_observation"]
            record["target_observation"] = {"target": self.object_target.target,
                "status": "not_observed", "observation_only": True, "hosted_cross_emission": True}
        manifest = self.store.json(record, "context")
        context = {"id": "ctx-" + uuid.uuid4().hex, "sha256": manifest["sha256"]}
        self.store.db.execute("INSERT INTO contexts VALUES (?,?,?,?,0)",
            (context["id"], context["sha256"], wire(manifest).decode(), str(time.time_ns())))
        self.store.execution_budgets.create(context["id"])
        return {"context": context, "manifest": manifest, "sampled_at": sampled,
            "compiler_profile": args["compiler_profile"], "target_profile": args["target_profile"],
            "resource_reservation_held": False, "context_is_execution_authority": False}

    def _hia_inspect(self, args):
        from .hia_program_tools import inspect_program
        from .hia_edit_query import prepare_edit
        from .hia_program_native import emit_program_machine
        program = self._program(args["program"])
        selector = args.get("selector", {})
        if "cursor" in args:
            reject("E_HIA_CURSOR", "inspection returns an immutable artifact; paginate it through hia_read")
        view, query = args["view"], None
        if view == "summary":
            result = inspect_program(program)
        elif view == "lowering":
            self._require_execution_profile("lowering inspection")
            if self.producer is not None:
                reject("E_HIA_SELFHOST_PROFILE", "selfhost lowering inspection is unavailable", "codegen")
            context = self._context(args["context"])
            image = emit_program_machine(program,
                foreign_buffer_exports=tuple(map(tuple, context.get("foreign_buffer_exports", []))))
            result = {"schema": "hepta.hia.agent.lowering-view.v1", "core_sha256": program.sha256,
                "text_sha256": sha256(image.text_bytes).hexdigest(), "object_sha256": image.sha256,
                "text_bytes": str(len(image.text_bytes)), "frames": dict(image.function_frames),
                "lowering_profile": self.profiles["lowering"], "optimizer_used": False,
                "object": self.store.put(image.object_bytes, "lowering-object")}
        elif view == "dependencies":
            if not all(k in selector for k in ("function", "block", "output")):
                reject("E_HIA_SELECTOR", "dependencies require function, block and output")
            prepared = prepare_edit(program, function=selector["function"], block=selector["block"],
                                    output=selector["output"], fields=["op", "args", "attrs"])
            result = prepared
            query = self.store.json(prepared, "edit-query")
        else:
            if "function" not in selector:
                reject("E_HIA_SELECTOR", "function view requires an exact function")
            functions = {fn["name"]: fn for fn in program.as_dict()["functions"]}
            if selector["function"] not in functions:
                reject("E_HIA_SELECTOR", "function is not in this program")
            result = functions[selector["function"]]
            if view == "block":
                blocks = {b["id"]: b for b in result["blocks"]}
                if selector.get("block") not in blocks:
                    reject("E_HIA_SELECTOR", "block is not in this function")
                result = blocks[selector["block"]]
        return {"program": args["program"], "view_artifact": self.store.json(result, "inspection"),
                "query_artifact": query, "next_cursor": None}

    def _hia_candidate(self, args):
        from .hia_agent_assembly import assemble_program
        from .hia_program_tools import apply_program_patch
        change, base, native_payloads = args["change"], None, None
        if change["kind"] == "import":
            data, _ = self.store.get(change["source"])
            program = assemble_program(data) if change["format"] == "hia-asm.v1" else verify_program(decode_json(data))
            diagnostics = {"schema": "hepta.hia.agent.candidate-diagnostics.v1", "whole_program_checked": True,
                           "input_sha256": program.input_sha256, "core_sha256": program.sha256}
        else:
            base = change["base_program"]
            selected = os.environ.get('HEPTA_HIA_CORE_PATCH_MANIFEST')
            if selected:
                from .hia_agent_candidate_native import apply_candidate_patch
                original_bytes, _ = self.store.get(base)
                patch_bytes, _ = self.store.get(change["patch"])
                native_payloads = apply_candidate_patch(selected, original_bytes, patch_bytes, change["patch_schema"])
            else:
                original = self._program(base)
                patch, _ = self.store.get_json(change["patch"])
                if patch.get("schema") != change["patch_schema"]:
                    reject("E_HIA_PATCH_SCHEMA", "patch artifact differs from declared patch schema")
                program, diagnostics = apply_program_patch(original, patch)
        candidate = self.store.put(native_payloads[0] if native_payloads is not None else program.canonical_bytes,
                                   "core", {"context": args["context"]})
        diagnostic_artifact = (self.store.put(native_payloads[1], "candidate-diagnostics") if native_payloads is not None
                               else self.store.json(diagnostics, "candidate-diagnostics"))
        return {"candidate": candidate, "base_program": base,
            "diagnostics": diagnostic_artifact, "core_admitted": True,
            "behavior_equivalence_proved": False, "adopted": False}

    def _behavior_equivalence(self, original, revised, timeout_ms):
        """A conservative proof decision, separate from workload testing."""
        # The caller has already debited request admission from the frozen
        # context. Preparation, observations and the fallback share this one
        # deadline; none may start another full copy of that remaining budget.
        deadline = time.monotonic_ns() + min(10000, timeout_ms) * 1_000_000

        def expired():
            return time.monotonic_ns() >= deadline

        def exhausted(**evidence):
            return "unknown", "Verification cannot exceed the frozen context deadline", {
                "method": "context_budget_exhausted", "reason": "context wall budget exhausted",
                "deadline_met": False, **evidence}

        if expired():
            return exhausted()
        from .hia_optimization import PURE, DEFAULT_POLICY, verify_optimization
        from .hia_program import WIDTHS, integer_range
        if expired():
            return exhausted()
        if original.canonical_bytes == revised.canonical_bytes:
            evidence = {
                "method": "canonical_core_identity", "base_sha256": original.sha256,
                "candidate_sha256": revised.sha256, "all_inputs": True}
            if expired():
                return exhausted()
            return "proved", "Reflexivity for the exact admitted canonical Core bytes, including resources and traps", evidence
        left = original.as_dict()
        if expired():
            return exhausted()
        right = revised.as_dict()
        if expired():
            return exhausted()
        signatures = _signatures(original)
        if expired():
            return exhausted()
        finite = signatures == _signatures(revised) and bool(signatures)
        if expired():
            return exhausted()
        # Only pure scalar functions without calls, allocation or ownership can
        # use finite value enumeration as complete semantic evidence. The
        # structural resource/effect checker is used for wider programs.
        for document in (left, right):
            for fn in document["functions"]:
                if expired():
                    return exhausted()
                if len(fn["blocks"]) > 128 or sum(len(b["ops"]) for b in fn["blocks"]) > 4096:
                    finite = False
                if set(fn["effects"]) - {"trap"} or any(op["op"] not in PURE for b in fn["blocks"] for op in b["ops"]):
                    finite = False
                blocks = {b["id"]: b for b in fn["blocks"]}
                visiting, done = set(), set()

                def acyclic(name):
                    if expired():
                        return False
                    if name in visiting:
                        return False
                    if name in done:
                        return True
                    visiting.add(name)
                    term = blocks[name]["term"]
                    targets = ([term["target"]] if term["op"] == "jump" else
                               [term["then"]["target"], term["else"]["target"]] if term["op"] == "branch" else [])
                    if not all(acyclic(target) for target in targets):
                        return False
                    visiting.remove(name)
                    done.add(name)
                    return True
                if not acyclic(fn["entry"]):
                    finite = False
                if expired():
                    return exhausted()
        interface = lambda d: {fn["name"]: {k: fn[k] for k in ("params", "returns", "effects")} for fn in d["functions"]}
        left_interface = interface(left)
        if expired():
            return exhausted()
        if left_interface != interface(right):
            finite = False
        if expired():
            return exhausted()
        domains, total = {}, 0
        if finite:
            for name, signature in signatures.items():
                if expired():
                    return exhausted()
                bits = sum(1 if typ == "bool" else WIDTHS.get(typ, 1000000) for typ in signature["params"])
                if bits > 12 or total + (1 << bits) > 4096:
                    finite = False
                    break
                domains[name] = [[False, True] if typ == "bool" else range(integer_range(typ)[0], integer_range(typ)[1] + 1)
                                 for typ in signature["params"]]
                total += 1 << bits
        if expired():
            return exhausted()
        if finite:
            transcript = sha256()
            checked = 0

            def finite_exhausted():
                return exhausted(method="finite_domain", checked=checked,
                                 required=total, complete=False)

            for name, input_domains in domains.items():
                for arguments in itertools.product(*input_domains):
                    if expired():
                        return finite_exhausted()
                    case = {"function": name, "arguments": list(arguments)}
                    before = _vm_observation(original, case, steps=10000)
                    if expired():
                        return finite_exhausted()
                    after = _vm_observation(revised, case, steps=10000)
                    if expired():
                        return finite_exhausted()
                    if "budget_exceeded" in {before["status"], after["status"]}:
                        return "unknown", "Pure acyclic scalar finite domain; reference budget prevented completeness", {
                            "method": "finite_domain", "checked": checked, "required": total, "complete": False}
                    observables = lambda row: {"status": row["status"], "values": row.get("values"),
                        "first_trap": row.get("trap_code"), "resources": row["ledger"]["resources"]}
                    first, second = observables(before), observables(after)
                    transcript.update(wire({"case": case, "before": first, "after": second}))
                    if expired():
                        return finite_exhausted()
                    checked += 1
                    if first != second:
                        evidence = {
                            "method": "finite_domain", "counterexample": case, "before": first, "after": second,
                            "checked": checked, "required": total, "complete": False}
                        if expired():
                            return finite_exhausted()
                        return "refuted", "All scalar inputs in a finite pure acyclic domain; return/first-trap/resource observations", evidence
            evidence = {
                "method": "finite_domain", "checked": checked, "required": total, "complete": True,
                "all_inputs_in_declared_widths": True, "transcript_sha256": transcript.hexdigest(),
                "base_sha256": original.sha256, "candidate_sha256": revised.sha256}
            if expired():
                return finite_exhausted()
            return "proved", "Exhaustive complete pure acyclic scalar domain (at most 12 total input bits), including first trap and resource ledger", evidence
        remaining_ms = min(5000, max(0, (deadline - time.monotonic_ns()) // 1_000_000))
        if remaining_ms <= 0:
            return exhausted()
        report = verify_optimization(original, revised, {**DEFAULT_POLICY, "timeout_ms": remaining_ms})
        status = {"verified": "proved", "rejected": "refuted", "unknown": "unknown", "timeout": "unknown"}[report["status"]]
        if expired():
            # Retain the checker's exact report and digest instead of changing
            # its conclusion to disguise a late result as timely evidence.
            return exhausted(checker_report=report, completed_checker_report=report)
        return status, "Existing compositional v1-v7 scalar/effect/trap verifier with identical CFG/interface/ordered effects", report


    def _subject(self, args, program):
        subject = args["subject"]
        if subject["kind"] != "core":
            self._profile(subject["backend_profile"], "backend")
        if subject["kind"] == "canonical_lowering":
            self._profile(subject["lowering_profile"], "lowering")
        if subject["kind"] == "agent_machine_plan":
            if self.object_target is not None:
                reject("E_HIA_OBJECT_TARGET", "hosted ARM object targets do not admit Agent machine plans", "verification")
            if self.producer is not None:
                reject("E_HIA_SELFHOST_PROFILE", "selfhost does not admit Agent machine plans", "verification")
            from .hia_program_native import validate_block_layout_plan
            self._profile(subject["plan_profile"], "plan")
            plan, _ = self.store.get_json(subject["plan"])
            validate(plan, PLAN_SCHEMA, "machine_plan")
            return validate_block_layout_plan(program, plan)
        if subject["kind"] == "native_artifact":
            receipt = self._build_receipt(subject["build_receipt"], args["context"],
                                          subject["native_artifact"])
            if receipt["candidate"] != args["candidate"]:
                reject("E_HIA_SUBJECT", "native build receipt belongs to a different candidate", "verification")
        return None

    def _hia_verify(self, args):
        context = self._context(args["context"])
        self._profile(args["validation_profile"], "validation")
        program = self._program(args["candidate"])
        original = None if args["base_program"] is None else self._program(args["base_program"])
        plan = self._subject(args, program)
        binding = {"context": args["context"], "candidate": args["candidate"],
            "candidate_core_sha256": program.sha256, "base_program": args["base_program"],
            "base_core_sha256": None if original is None else original.sha256,
            "subject": args["subject"]}
        scoped_subject = proof_subject(binding, context["target_profile"])
        checks = []
        for claim in args["claims"]:
            if claim == "core_admission":
                status, domain, evidence = "proved", "Exact canonical Core accepted by the installed whole-program checker; no behavioral or native claim", {
                    "checker": "hepta.hia_program.verify_program", "core_sha256": program.sha256,
                    "input_sha256": program.input_sha256, "canonical_bytes": str(len(program.canonical_bytes))}
            elif claim == "behavior_equivalence":
                if original is None:
                    reject("E_HIA_SUBJECT", "behavior equivalence requires a base program", "verification")
                status, domain, evidence = self._behavior_equivalence(original, program, self._remaining_ms(context))
            elif claim == "lowering_refinement":
                if args["subject"]["kind"] == "native_artifact":
                    status, domain, evidence = self._independent_native_refinement(args, program, context)
                elif plan is None:
                    domain = ("Whole Core-to-ARM refinement of canonical lowering is not proved by this profile"
                              if self.object_target is not None else
                              "Whole Core-to-x86 refinement of canonical lowering is not proved by this profile")
                    status, evidence = "unsupported", {
                        "reason": "native qualification and deterministic reemission are not a universal semantic refinement proof"}
                else:
                    from .hia_program_native import emit_program_machine
                    exports = tuple(map(tuple, context.get("foreign_buffer_exports", [])))
                    image = emit_program_machine(program, machine_plan=plan, foreign_buffer_exports=exports)
                    canonical = emit_program_machine(program, foreign_buffer_exports=exports)
                    from .hia_machine_plan import preservation_checks
                    choice_checks = preservation_checks(plan, program)
                    status, domain = "proved", "Checked explicit machine choices preserve canonical CFG, scalar value lifetimes and path effects, conditional on canonical lowering/encoder correctness"
                    evidence = {"method": "checked_explicit_machine_choices", "choice_checks": choice_checks, "core_sha256": program.sha256,
                        "plan": plan, "canonical_object_sha256": canonical.sha256,
                        "planned_object_sha256": image.sha256,
                        "same_slots": not any(plan.get("value_registers", {}).values()),
                        "same_frame_sizes": dict(canonical.function_frames) == dict(image.function_frames),
                        "canonical_frame_bytes": dict(canonical.function_frames),
                        "planned_frame_bytes": dict(image.function_frames),
                        "implicit_optimizer_used": False}
            elif claim == "encoding_check":
                subject = args["subject"]
                built, actual, original_object, _ = self._build_inputs(
                    subject["build_receipt"], args["context"], subject["native_artifact"])
                exports = tuple(map(tuple, context.get("foreign_buffer_exports", [])))
                reemitted, rebuilt = self._compile(program, built["output_kind"], built["machine_plan"], self._remaining_ms(context),
                    **({"foreign_buffer_exports": exports} if exports else {}))
                bytes_equal = actual == reemitted
                rederived_object, _ = self.store.get(rebuilt["object_artifact"], kind="build-object")
                object_equal = original_object == rederived_object
                matches = bytes_equal and object_equal
                status = "proved" if matches else "refuted"
                domain = "Exact actual artifact equals reverified Core/plan reemission and linkage by the same installed implementation, with checked closed symbol/ABI inventory; no independent semantic refinement claim"
                evidence = {"method": "complete_native_rederivation", "actual_sha256": sha256(actual).hexdigest(),
                    "rederived_sha256": sha256(reemitted).hexdigest(), "bytes_equal": bytes_equal,
                    "object_identity_equal": object_equal,
                    "object_bytes_equal": object_equal,
                    "native_build": rebuilt, "no_llvm_or_external_assembler": True}
            else:
                reject("E_HIA_CLAIM", "unimplemented verification claim", "verification")
            scoped = proof_result(claim=claim, status=status, domain=domain, subject=scoped_subject,
                profile=args["validation_profile"], installation=self.identities, evidence=evidence)
            if claim == "behavior_equivalence" and status in {"proved", "refuted"} and self._remaining_ms(context) <= 0:
                status = "unknown"
                domain = "The frozen context deadline expired before equivalence publication"
                evidence = {"method": "context_budget_exhausted", "deadline_met": False,
                    "reason": domain, "checker_evidence": evidence}
                scoped = proof_result(claim=claim, status=status, domain=domain, subject=scoped_subject,
                    profile=args["validation_profile"], installation=self.identities, evidence=evidence)
            elif (type(evidence.get("method")) is str and evidence["method"] in INDEPENDENT_MACHINE_METHODS
                    and status == "proved" and self._remaining_ms(context) <= 0):
                status = "unknown"
                evidence.update(outcome=status, deadline_met=False,
                                reason="the frozen context deadline expired before proof publication")
                scoped = proof_result(claim=claim, status=status, domain=domain, subject=scoped_subject,
                    profile=args["validation_profile"], installation=self.identities, evidence=evidence)
            checks.append({**scoped,
                "assumptions_artifact": self.store.json(assumptions_document(scoped), "verification-assumptions"),
                "evidence_artifact": self.store.json({**evidence, "proof_binding": scoped}, "verification-evidence")})
        receipt = self.store.json({"schema": "hepta.hia.agent.verification.v1", "context": args["context"],
            "candidate": args["candidate"], "candidate_core_sha256": program.sha256,
            "base_program": args["base_program"], "base_core_sha256": None if original is None else original.sha256,
            "validation_profile": args["validation_profile"], "subject": args["subject"],
            "checks": checks, "installation": self.identities}, "verification-receipt")
        self._check_machine_proof_deadline(context, checks)
        return {"candidate": args["candidate"], "subject": args["subject"],
                "verification_receipt": receipt, "checks": checks, "adopted": False}

    def _verification(self, ref, context, candidate=None):
        record, _ = self.store.get_json(ref, kind="verification-receipt")
        if (record["context"] != context or record["installation"] != self.identities
                or candidate is not None and record["candidate"] != candidate):
            reject("E_HIA_RECEIPT_BINDING", "verification receipt belongs to a different context, candidate or implementation", "verification")
        self._profile(record["validation_profile"], "validation")
        program = self._program(record["candidate"])
        if program.sha256 != record["candidate_core_sha256"]:
            reject("E_HIA_RECEIPT_BINDING", "verification Core identity changed", "verification")
        original = None if record["base_program"] is None else self._program(record["base_program"])
        if record["base_core_sha256"] != (None if original is None else original.sha256):
            reject("E_HIA_RECEIPT_BINDING", "verification base Core identity changed", "verification")
        self._subject(record, program)
        context_record = self._context(context)
        subject = proof_subject(record, context_record["target_profile"])
        checks_schema = self.tools["hia_verify"]["outputSchema"]["properties"]["result"]["properties"]["checks"]
        try:
            validate(record["checks"], checks_schema, "verification.checks")
        except AgentRejected as exc:
            reject("E_HIA_PROOF_SCOPE", "missing or invalid proof scope; rerun verification with a fresh request key: " + str(exc), "verification")
        if len({check["claim"] for check in record["checks"]}) != len(record["checks"]):
            reject("E_HIA_PROOF_SCOPE", "verification repeats a proof property", "verification")
        for check in record["checks"]:
            evidence, _ = self.store.get_json(check["evidence_artifact"], kind="verification-evidence")
            assumptions, _ = self.store.get_json(check["assumptions_artifact"], kind="verification-assumptions")
            if type(evidence.get("method")) is str and evidence["method"] in INDEPENDENT_MACHINE_METHODS:
                self._check_native_refinement_evidence(evidence, record["subject"], context, program)
            expected = proof_result(claim=check["claim"], status=check["status"], domain=check["domain"],
                subject=subject, profile=record["validation_profile"], installation=self.identities, evidence=evidence)
            actual = {key: value for key, value in check.items()
                      if key not in {"assumptions_artifact", "evidence_artifact"}}
            if (actual != expected or evidence.get("proof_binding") != expected
                    or assumptions != assumptions_document(expected)):
                reject("E_HIA_PROOF_SCOPE", "proof scope or retained checker conclusion differs; rerun verification with a fresh request key", "verification")
        return record

    def _checked_verification_response(self, response, arguments):
        """Check exact retained scope without publishing or upgrading it."""
        try:
            validate(response, self.tools["hia_verify"]["outputSchema"], "replayed verification")
        except AgentRejected as exc:
            reject("E_HIA_PROOF_SCOPE", "cached proof lacks current scope; rerun verification with a fresh request key: " + str(exc), "verification")
        if installation_manifest() != self.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed during verification replay")
        result = response["result"]
        retained = self._verification(result["verification_receipt"], arguments["context"], arguments["candidate"])
        if (result["candidate"] != retained["candidate"] or result["subject"] != retained["subject"]
                or result["checks"] != retained["checks"] or retained["subject"] != arguments["subject"]
                or retained["base_program"] != arguments["base_program"]
                or retained["validation_profile"] != arguments["validation_profile"]
                or [check["claim"] for check in retained["checks"]] != arguments["claims"]):
            reject("E_HIA_PROOF_SCOPE", "cached proof differs from the original subject or retained conclusion; rerun verification with a fresh request key", "verification")
        return retained

    def _replay_verification(self, response, arguments):
        """Observe an original result; old receipts never gain an association."""
        retained = self._checked_verification_response(response, arguments)
        ref = response["result"]["verification_receipt"]
        row = self.store.db.execute("SELECT * FROM selfhost_proof_bindings WHERE verification_id=?",
                                    (ref["id"],)).fetchone()
        if row is not None:
            material = self._selfhost_proof_material(retained)
            self._checked_proof_association(row, ref, material)

    @staticmethod
    def _has_selfhost_proof(checks):
        return any(check["claim"] == "lowering_refinement" and check["status"] == "proved"
                   and check["checker"]["method"] == SELFHOST_SCALAR_METHOD for check in checks)

    def _selfhost_proof_material(self, record):
        """Reobserve supplied bytes and scope; this is not execution admission."""
        from .hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact
        from .hia_safe_core import _selfhost_scalar_profile
        if not self._has_selfhost_proof(record["checks"]):
            reject("E_HIA_PROOF_BINDING", "association requires a proved selfhost scalar refinement")
        subject = record["subject"]
        built, final_bytes, object_bytes, program = self._build_inputs(
            subject["build_receipt"], record["context"], subject["native_artifact"])
        _selfhost_scalar_profile(program)
        entry = program.as_dict()["functions"][0]["name"]
        image = bind_selfhost_scalar_artifact(object_bytes, final_bytes, entry)["binding"]
        offset = image["linked_text_file_offset"] + image["entry_offset"]
        signatures = _signatures(program)
        if set(signatures) != {entry} or type(offset) is not int or not 0 <= offset < len(final_bytes):
            reject("E_HIA_PROOF_BINDING", "actual scalar entry does not bind the complete signature inventory")
        row = self.store.db.execute("SELECT artifact,created_ns FROM contexts WHERE id=?",
                                    (record["context"]["id"],)).fetchone()
        check = next(check for check in record["checks"] if check["claim"] == "lowering_refinement")
        evidence, _ = self.store.get_json(check["evidence_artifact"], kind="verification-evidence")
        material = {"verification": record,
            "origin_context": {"reference": record["context"], "artifact": decode_data(row["artifact"]),
                               "created_ns": row["created_ns"]},
            "artifact_binding": self._native_refinement_binding(subject, built, program, object_bytes, final_bytes),
            "image_binding": image, "signatures": signatures,
            "expected_symbol_file_offsets": {entry: offset},
            "proof_evidence": {"artifact": check["evidence_artifact"], "queries": evidence["queries"],
                "source_identity": evidence["source_identity"], "solver": evidence["solver"]},
            "installation": self.identities, "catalog_sha256": self.catalog_sha256,
            "global_safety_proved": False, "execution_authority_granted": False,
            "live_execution_bytes_observed": False}
        # No mutable Core, context, response or producer dictionary is retained.
        return decode_data(wire(material))

    def _prepare_proof_publication(self, arguments, response):
        """Compute outside the write transaction, after output validation."""
        if not self._has_selfhost_proof(response["result"]["checks"]):
            return None
        record = self._checked_verification_response(response, arguments)
        request_digest = digest({"tool": "hia_verify", "arguments": arguments})
        if response["request_id"] != "r-" + request_digest:
            reject("E_HIA_PROOF_BINDING", "proof response differs from its admitted request identity")
        return wire({"verification_receipt": response["result"]["verification_receipt"],
            "material": self._selfhost_proof_material(record),
            "publication": {"key": digest({"tool": "hia_verify", "key": arguments["request_key"]}),
                "request_key": arguments["request_key"], "digest": request_digest,
                "request_id": response["request_id"], "response_sha256": sha256(wire(response)).hexdigest()}})

    def _retain_proof_publication(self, prepared, response):
        """Tentative association only; caller commits it with the exact response."""
        if type(prepared) is not bytes or not self.store.db.in_transaction:
            raise RuntimeError("proof publication requires frozen bytes and an active transaction")
        value = decode_data(prepared)
        publication, ref = value["publication"], value["verification_receipt"]
        if wire(value) != prepared or sha256(wire(response)).hexdigest() != publication["response_sha256"]:
            reject("E_HIA_PROOF_BINDING", "prepared proof response identity changed")
        request = self.store.db.execute("SELECT * FROM requests WHERE key=?", (publication["key"],)).fetchone()
        if (request is None or request["tool"] != "hia_verify" or request["state"] != "running"
                or request["response"] is not None or request["digest"] != publication["digest"]):
            reject("E_HIA_PROOF_BINDING", "proof publication lacks its exact durable running request")
        existing = self.store.db.execute("SELECT * FROM selfhost_proof_bindings WHERE verification_id=?",
                                         (ref["id"],)).fetchone()
        if existing is not None:
            # An identical fresh verification may deduplicate its receipt. Keep
            # the original publisher and witness; another request cannot own it.
            self._checked_proof_association(existing, ref, value["material"])
            return
        binding = self.store.json({"schema": "hepta.hia.agent.selfhost-proof-binding.v1", **value},
                                  "selfhost-proof-binding", {"verification_receipt": ref})
        self.store.db.execute("INSERT INTO selfhost_proof_bindings VALUES (?,?,?,?,?,?)",
            (ref["id"], wire(binding).decode(), publication["key"], publication["digest"],
             publication["request_id"], publication["response_sha256"]))

    def _write_proof_response(self, prepared, response_bytes):
        value = decode_data(prepared)
        publication = value["publication"]
        if (not self.store.db.in_transaction or type(response_bytes) is not bytes
                or sha256(response_bytes).hexdigest() != publication["response_sha256"]):
            raise RuntimeError("proof terminal publication differs from its frozen response")
        changed = self.store.db.execute(
            "UPDATE requests SET state='completed',response=? WHERE key=? AND digest=? AND tool='hia_verify' AND state='running' AND response IS NULL",
            (response_bytes.decode("utf-8"), publication["key"], publication["digest"])).rowcount
        if changed != 1:
            raise RuntimeError("proof terminal publication lost its original running request")

    def _checked_proof_association(self, row, ref, material):
        binding_ref = decode_data(row["binding"])
        data, metadata = self.store.get(binding_ref, kind="selfhost-proof-binding")
        binding = decode_data(data)
        if (wire(binding) != data or set(binding) != {"schema", "verification_receipt", "material", "publication"}
                or binding["schema"] != "hepta.hia.agent.selfhost-proof-binding.v1"
                or wire(binding["verification_receipt"]) != wire(ref)
                or wire(metadata) != wire({"verification_receipt": ref})
                or wire(binding["material"]) != wire(material)):
            reject("E_HIA_PROOF_BINDING", "retained proof association differs from its actual scope")
        witness = binding["publication"]
        expected = {"key": row["request_key"], "digest": row["request_digest"],
            "request_id": row["request_id"], "response_sha256": row["response_sha256"],
            "request_key": witness.get("request_key")}
        if (wire(witness) != wire(expected) or type(witness["request_key"]) is not str
                or witness["key"] != digest({"tool": "hia_verify", "key": witness["request_key"]})
                or witness["request_id"] != "r-" + witness["digest"]):
            reject("E_HIA_PROOF_BINDING", "retained publication identity differs from its original request")
        request = self.store.db.execute("SELECT * FROM requests WHERE key=?", (witness["key"],)).fetchone()
        if (request is None or request["tool"] != "hia_verify" or request["state"] != "completed"
                or request["digest"] != witness["digest"] or type(request["response"]) is not str
                or sha256(request["response"].encode("utf-8")).hexdigest() != witness["response_sha256"]):
            reject("E_HIA_PROOF_BINDING", "retained proof association lacks its exact completed journal witness")
        result = material["verification"]
        expected_response = {"contract_version": VERSION, "request_id": witness["request_id"],
            "status": "completed", "result": {"candidate": result["candidate"], "subject": result["subject"],
                "verification_receipt": ref, "checks": result["checks"], "adopted": False}}
        if request["response"].encode("utf-8") != wire(expected_response):
            reject("E_HIA_PROOF_BINDING", "publication witness does not retain this exact proof response")
        return binding_ref, binding

    def _retained_selfhost_proof_binding(self, ref, context, candidate):
        """Read an existing association; never backfill or authorize execution."""
        if installation_manifest() != self.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed during proof association lookup")
        record = self._verification(ref, context, candidate)
        row = self.store.db.execute("SELECT * FROM selfhost_proof_bindings WHERE verification_id=?",
                                    (ref["id"],)).fetchone()
        if row is None:
            reject("E_HIA_PROOF_BINDING", "verification has no retained selfhost proof association")
        return self._checked_proof_association(row, ref, self._selfhost_proof_material(record))

    def _selfhost_operation_snapshot(self, operation_context):
        """Freeze a current operation identity; do not claim its execution budget."""
        context = self._context(operation_context)
        row = self.store.db.execute("SELECT artifact,created_ns FROM contexts WHERE id=?",
                                    (operation_context["id"],)).fetchone()
        artifact = decode_data(row["artifact"])
        if artifact["sha256"] != operation_context["sha256"]:
            reject("E_HIA_CONTEXT_IDENTITY", "operation context differs from its retained artifact")
        return wire({"record": context, "artifact": artifact, "created_ns": row["created_ns"],
            "deadline_ns": str(int(row["created_ns"]) + context["budget"]["max_total_wall_ms"] * 1_000_000)})

    def _check_selfhost_observation_context(self, operation_context):
        if type(operation_context) is not bytes:
            raise TypeError("operation context observation must be immutable bytes")
        frozen = decode_data(operation_context)
        if time.time_ns() >= int(frozen["deadline_ns"]):
            reject("E_HIA_BUDGET", "operation deadline expired during retained proof observation", "verification")
        ref = frozen["record"]["ref"]
        if self._selfhost_operation_snapshot(ref) != operation_context:
            reject("E_HIA_CONTEXT_IDENTITY", "operation context changed during retained proof observation")
        if installation_manifest() != self.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed during retained proof observation")
        if time.time_ns() >= int(frozen["deadline_ns"]):
            reject("E_HIA_BUDGET", "operation deadline expired during retained identity checks", "verification")
        return frozen["record"]

    def _selfhost_association_observations(self, operation_context):
        """Bounded server-owned lookup hints; a match still needs full admission."""
        self._check_selfhost_observation_context(operation_context)
        rows = self.store.db.execute("SELECT * FROM selfhost_proof_bindings ORDER BY verification_id LIMIT ?",
                                    (_SELFHOST_PROOF_SCAN_ROWS + 1,)).fetchall()
        if len(rows) > _SELFHOST_PROOF_SCAN_ROWS:
            reject("E_HIA_PROOF_LOOKUP_BOUND", "retained proof association inventory exceeds the observation bound")
        observations, total = [], 0
        for row in rows:
            self._check_selfhost_observation_context(operation_context)
            row = dict(row)
            total += len(wire(row))
            if total > _SELFHOST_PROOF_SCAN_BYTES:
                reject("E_HIA_PROOF_LOOKUP_BOUND", "retained proof association bytes exceed the observation bound")
            ref = decode_data(row["binding"])
            data, metadata = self.store.get(ref, kind="selfhost-proof-binding")
            total += len(data)
            if total > _SELFHOST_PROOF_SCAN_BYTES:
                reject("E_HIA_PROOF_LOOKUP_BOUND", "retained proof association bytes exceed the observation bound")
            value = decode_data(data)
            try:
                if (wire(value) != data
                        or set(value) != {"schema", "verification_receipt", "material", "publication"}
                        or value["schema"] != "hepta.hia.agent.selfhost-proof-binding.v1"
                        or value["verification_receipt"]["id"] != row["verification_id"]
                        or wire(metadata) != wire({"verification_receipt": value["verification_receipt"]})):
                    reject("E_HIA_PROOF_BINDING", "association lookup differs from its retained publication")
                native = value["material"]["artifact_binding"]["native_artifact"]
                if (type(native) is not dict or set(native) != {"id", "sha256", "uri"}
                        or any(type(item) is not str for item in native.values())):
                    reject("E_HIA_PROOF_BINDING", "association lookup lacks an exact native reference")
            except (KeyError, TypeError, ValueError):
                reject("E_HIA_PROOF_BINDING", "association lookup contains an incomplete retained publication")
            observations.append({"row": row, "binding_artifact": ref, "binding": value})
        result = wire(observations)
        self._check_selfhost_observation_context(operation_context)
        return result

    def _observe_selfhost_image_proof(self, native_ref, *, origin_context, operation_context,
                                      associations, selected_build_receipt=None):
        """Reobserve one origin's proof under a separate operation deadline."""
        self._check_selfhost_observation_context(operation_context)
        final_bytes, metadata, program = self._native(native_ref, origin_context)
        if metadata["output_kind"] != "shared":
            reject("E_HIA_PROOF_BINDING", "retained proof observation requires a shared selfhost image")
        matching, scope = [], None
        for item in decode_data(associations):
            self._check_selfhost_observation_context(operation_context)
            hinted = item["binding"]
            if wire(hinted["material"]["artifact_binding"]["native_artifact"]) != wire(native_ref):
                continue
            verification = hinted["verification_receipt"]
            binding_ref, binding = self._retained_selfhost_proof_binding(
                verification, origin_context, metadata["candidate"])
            row = self.store.db.execute("SELECT * FROM selfhost_proof_bindings WHERE verification_id=?",
                                        (verification["id"],)).fetchone()
            if (row is None or wire(dict(row)) != wire(item["row"])
                    or wire(binding_ref) != wire(item["binding_artifact"])
                    or wire(binding) != wire(hinted)):
                reject("E_HIA_PROOF_BINDING", "retained proof association changed during observation")
            material = binding["material"]
            actual_scope = {key: material[key] for key in
                ("origin_context", "image_binding", "signatures", "installation", "catalog_sha256")}
            actual_scope["artifact_binding"] = {key: value for key, value in material["artifact_binding"].items()
                                                if key != "build_receipt"}
            if scope is not None and wire(scope) != wire(actual_scope):
                reject("E_HIA_PROOF_BINDING", "matching retained proofs disagree about their native scope")
            scope = actual_scope
            # An explicit candidate build is a selection key, never an authority.
            # Even other matching publications are checked before this filter.
            if (selected_build_receipt is None
                    or wire(material["artifact_binding"]["build_receipt"]) == wire(selected_build_receipt)):
                matching.append((binding_ref, binding))
        if not matching:
            reject("E_HIA_PROOF_BINDING", "native image lacks a complete retained proof association")
        # The server index was sorted by verification ID. Preserve this fixed
        # choice and every eligible association; do not fall back past corruption.
        binding_ref, binding = matching[0]
        built_ref = binding["material"]["artifact_binding"]["build_receipt"]
        built, observed_final, object_bytes, observed_program = self._build_inputs(
            built_ref, origin_context, native_ref)
        if (observed_final != final_bytes or observed_program.canonical_bytes != program.canonical_bytes
                or wire(metadata["signatures"]) != wire(binding["material"]["signatures"])):
            reject("E_HIA_PROOF_BINDING", "native observation changed after retained proof lookup")
        result = wire({"native_artifact": native_ref, "origin_context": binding["material"]["origin_context"],
            "candidate": metadata["candidate"], "build_receipt": built_ref,
            "object_artifact": built["object_artifact"], "core_sha256": program.sha256,
            "core_bytes_base64": base64.b64encode(program.canonical_bytes).decode("ascii"),
            "object_bytes_base64": base64.b64encode(object_bytes).decode("ascii"),
            "final_bytes_base64": base64.b64encode(final_bytes).decode("ascii"),
            "selected_binding_artifact": binding_ref, "selected_binding": binding,
            "matching_binding_artifacts": [ref for ref, _ in matching],
            "signatures": metadata["signatures"], "execution_authority_granted": False,
            "live_execution_bytes_observed": False})
        self._check_selfhost_observation_context(operation_context)
        return result

    def _observe_selfhost_proof_pair(self, *, operation_context, request_key, baseline_artifact,
                                    candidate_artifact, build_receipt, verification_receipts):
        """Return frozen comparison evidence only; no target execution or publication."""
        from .hia_agent_buffers import validate_cases
        if self.producer is None or self.producer.linker is None:
            reject("E_HIA_PROOF_BINDING", "proof-pair observation requires the selected selfhost shared profile")
        # Freeze caller aliases once. The public catalog is unchanged; these are
        # existing evaluate selection fields, not caller-supplied proof facts.
        arguments = decode_data(wire({"catalog_sha256": self.catalog_sha256,
            "context": operation_context, "request_key": request_key,
            "baseline_artifact": baseline_artifact, "candidate_artifact": candidate_artifact,
            "build_receipt": build_receipt, "verification_receipts": verification_receipts}))
        validate(arguments, self.tools["hia_evaluate"]["inputSchema"], "proof observation selections")
        operation = self._selfhost_operation_snapshot(arguments["context"])
        context = self._check_selfhost_observation_context(operation)
        if context["baseline_program"] is None or context["baseline_core_sha256"] is None:
            reject("E_HIA_BASELINE", "proof-pair observation requires a frozen nonempty baseline Core")
        _data, baseline_meta, baseline_program = self._native(arguments["baseline_artifact"])
        _data, candidate_meta, _program = self._native(arguments["candidate_artifact"], arguments["context"])
        if (wire(context["baseline_program"]) != wire(baseline_meta["candidate"])
                or context["baseline_core_sha256"] != baseline_program.sha256
                or self._program(context["baseline_program"]).canonical_bytes != baseline_program.canonical_bytes):
            reject("E_HIA_BASELINE", "selected baseline differs from the operation's frozen Core")
        associations = self._selfhost_association_observations(operation)
        selections = (("baseline", arguments["baseline_artifact"], baseline_meta["context"], None),
                      ("candidate", arguments["candidate_artifact"], candidate_meta["context"], arguments["build_receipt"]))
        observed = {role: self._observe_selfhost_image_proof(ref, origin_context=origin,
            operation_context=operation, associations=associations, selected_build_receipt=built)
            for role, ref, origin, built in selections}
        baseline, candidate = (decode_data(observed[role]) for role in ("baseline", "candidate"))
        if wire(baseline["signatures"]) != wire(candidate["signatures"]):
            reject("E_HIA_ABI", "baseline and candidate frozen public ABI differ")
        objective = self._required_claims(context, arguments["candidate_artifact"],
                                          arguments["verification_receipts"], baseline_program.sha256)
        workload, _ = self.store.get_json(context["workload"])
        validate(workload, WORKLOAD_SCHEMA, "workload")
        validate_cases(baseline["signatures"], workload["cases"])
        policy, _ = self.store.get_json(context["budget"]["cost_policy"])
        validate(policy, COST_POLICY_SCHEMA, "cost_policy")
        if self._selfhost_association_observations(operation) != associations:
            reject("E_HIA_PROOF_BINDING", "retained association inventory changed during pair observation")
        for role, ref, origin, built in selections:
            if self._observe_selfhost_image_proof(ref, origin_context=origin,
                    operation_context=operation, associations=associations,
                    selected_build_receipt=built) != observed[role]:
                reject("E_HIA_PROOF_BINDING", "retained image proof changed during pair observation")
        request_digest = digest({"tool": "hia_evaluate", "arguments": arguments})
        result = wire({"schema": "hepta.hia.agent.selfhost-proof-pair-observation.v1",
            "operation_context": decode_data(operation),
            "prospective_request": {"arguments": arguments, "digest": request_digest,
                "request_id": "r-" + request_digest, "durable_request_created": False},
            "baseline": baseline, "candidate": candidate, "workload": workload,
            "objective": objective, "cost_policy": policy,
            "installation": self.identities, "catalog_sha256": self.catalog_sha256,
            "association_scan_limits": {"rows": _SELFHOST_PROOF_SCAN_ROWS, "bytes": _SELFHOST_PROOF_SCAN_BYTES},
            "observation_only": True, "target_execution_observed": False,
            "execution_authority_granted": False, "live_execution_bytes_observed": False,
            "execution_budget_owner_claimed": False, "behavior_equivalence_proved_here": False,
            "net_optimization_benefit_proved": False, "global_safety_proved": False})
        if len(result) > _SELFHOST_PROOF_OBSERVATION_BYTES:
            reject("E_HIA_PROOF_LOOKUP_BOUND", "frozen proof-pair observation exceeds its byte bound")
        self._check_selfhost_observation_context(operation)
        return result

    def _compile_object_target(self, program, kind, machine_plan, timeout_ms, *, foreign_buffer_exports=()):
        if kind != "object" or machine_plan is not None or foreign_buffer_exports:
            reject("E_HIA_OBJECT_TARGET", "hosted ARM targets admit canonical scalar objects without machine plans or buffers", "codegen")
        deadline = time.monotonic() + timeout_ms / 1000
        with tempfile.TemporaryDirectory(prefix="hosted-object-", dir=self.store.root) as directory:
            output = Path(directory) / "program.o"
            receipt = self.object_target.build(program.as_dict(), output)
            data = output.read_bytes()
        receipt.pop("output", None)
        self.object_target.check_receipt(receipt, program, data)
        if installation_manifest() != self.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "hosted object implementation changed before publication", "codegen")
        if time.monotonic() >= deadline:
            reject("E_HIA_BUDGET", "frozen context deadline expired during hosted object emission", "codegen")
        object_artifact = self.store.put(data, "build-object", {
            "schema": "hepta.hia.agent.build-object.v1", "core_sha256": program.sha256,
            "machine_plan_sha256": None, "installation": self.identities,
            "hosted_object_target": self.object_target.name})
        return data, {"schema": "hepta.hia.agent.hosted-object-build.v1",
            "kind": "object", "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "implementation_sha256": self.identities["backend_sha256"],
            "hosted_object_target": self.object_target.name, "target": self.object_target.target,
            "profile": self.object_target.profile, "producer_receipt": receipt,
            "source_snapshot_sha256": receipt["source_snapshot_sha256"],
            "foreign_buffer_exports": [], "machine_plan_sha256": None,
            "object_artifact": object_artifact, "object_sha256": sha256(data).hexdigest(),
            "artifact_sha256": sha256(data).hexdigest(), "commands": []}

    def _compile(self, program, kind, machine_plan, timeout_ms, *, foreign_buffer_exports=()):
        if timeout_ms <= 0:
            reject("E_HIA_BUDGET", "frozen context deadline expired before emission", "codegen")
        if self.object_target is not None:
            return self._compile_object_target(program, kind, machine_plan, timeout_ms,
                                               foreign_buffer_exports=foreign_buffer_exports)
        if self.producer is not None:
            if self._selfhost_shared():
                return self._compile_selfhost_shared(program, kind, machine_plan, timeout_ms,
                                                     foreign_buffer_exports=foreign_buffer_exports)
            return self._compile_selfhost(program, kind, machine_plan, timeout_ms,
                                          foreign_buffer_exports=foreign_buffer_exports)
        from .hia_program_native import emit_program_machine, compile_program_machine
        deadline = time.monotonic() + timeout_ms / 1000
        image = emit_program_machine(program, machine_plan=machine_plan, foreign_buffer_exports=foreign_buffer_exports)
        object_bytes = image.object_bytes
        if type(object_bytes) is not bytes:
            reject("E_HIA_RECEIPT_BINDING", "emission did not produce immutable object bytes", "codegen")
        commands = []
        with tempfile.TemporaryDirectory(prefix="build-", dir=self.store.root) as directory:
            output = Path(directory) / ("program.o" if kind == "object" else "program.so")
            result = compile_program_machine(image, program=program, output=output, kind=kind,
                linker="ld", command_log=commands, machine_plan=machine_plan, parent_death_guard=True,
                timeout_seconds=min(3600, max(0, deadline - time.monotonic())))
            data = output.read_bytes()
        result.pop("output", None)
        result["commands"] = commands
        if (result.get("object_sha256") != sha256(object_bytes).hexdigest()
                or result.get("core_sha256") != program.sha256
                or result.get("artifact_sha256") != sha256(data).hexdigest()
                or kind == "object" and data != object_bytes):
            reject("E_HIA_RECEIPT_BINDING", "native build metadata differs from the actual emitted bytes", "codegen")
        result["object_artifact"] = self.store.put(object_bytes, "build-object", {
            "schema": "hepta.hia.agent.build-object.v1", "core_sha256": program.sha256,
            "machine_plan_sha256": result["machine_plan_sha256"], "installation": self.identities})
        return data, result

    def _compile_selfhost(self, program, kind, machine_plan, timeout_ms, *, foreign_buffer_exports=()):
        deadline = time.monotonic() + timeout_ms / 1000
        if kind == "shared":
            if self.producer.linker is None or machine_plan is not None or foreign_buffer_exports:
                reject("E_HIA_SELFHOST_SHARED_PROFILE", "shared selfhost delivery requires its explicit scalar delivery profile", "codegen")
            from .hia_selfhost_link import admit_shared_scalar
            admit_shared_scalar(program)
        elif kind != "object":
            reject("E_HIA_SELFHOST_PROFILE", "selfhost output kind is unsupported", "codegen")
        link_receipt = None
        with tempfile.TemporaryDirectory(prefix="selfhost-build-", dir=self.store.root) as directory:
            output = Path(directory) / "program.o"
            raw = self.producer.build(program, output, kind="object", machine_plan=machine_plan,
                foreign_buffer_exports=foreign_buffer_exports,
                timeout_seconds=min(3600, deadline - time.monotonic()))
            object_bytes = output.read_bytes()
            raw.pop("output", None)
            self.producer.check_receipt(raw, program, object_bytes)
            data = object_bytes
            if kind == "shared":
                shared = Path(directory) / "program.so"
                link_receipt = self.producer.linker.link(program, object_bytes, raw, shared,
                    timeout_seconds=deadline - time.monotonic())
                data = shared.read_bytes()
                self.producer.linker.check_receipt(link_receipt, program, object_bytes, data)
        producer = self.producer.description()
        if time.monotonic() >= deadline:
            reject("E_HIA_BUDGET", "frozen context deadline expired during selfhost emission", "codegen")
        object_artifact = self.store.put(object_bytes, "build-object", {
            "schema": "hepta.hia.agent.build-object.v2", "core_sha256": program.sha256,
            "machine_plan_sha256": None, "installation": self.identities, "producer": producer})
        result = {"schema": "hepta.hia.agent.selfhost-build.v1",
            "kind": kind, "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "implementation_sha256": self.identities["backend_sha256"],
            "producer": producer, "producer_receipt": raw, "foreign_buffer_exports": [],
            "machine_plan_sha256": None, "object_artifact": object_artifact,
            "object_sha256": raw["object_sha256"], "artifact_sha256": raw["artifact_sha256"],
            "commands": []}
        if link_receipt is not None:
            result.update(schema="hepta.hia.agent.selfhost-linked-build.v1",
                delivery_profile=link_receipt["delivery_profile"], link_receipt=link_receipt,
                artifact_sha256=link_receipt["artifact_sha256"], commands=link_receipt["commands"])
        return data, result

    def _compile_selfhost_shared(self, program, kind, machine_plan, timeout_ms, *, foreign_buffer_exports=()):
        if (not self._selfhost_shared() or kind != "shared" or machine_plan is not None
                or foreign_buffer_exports != ()):
            reject("E_HIA_SELFHOST_PROFILE", "the selected shared profile admits canonical pure-u8 shared output only", "codegen")
        from .hia_selfhost_scalar_shared import build_verified_selfhost_scalar_shared
        deadline = time.monotonic() + timeout_ms / 1000
        with tempfile.TemporaryDirectory(prefix="selfhost-shared-build-", dir=self.store.root) as directory:
            output, query_directory = Path(directory) / "program.so", Path(directory) / "queries"
            linked = build_verified_selfhost_scalar_shared(program, output,
                manifest=self.producer.manifest, manifest_sha256=self.producer.selection.sha256,
                selected_producer=self.producer, timeout_seconds=min(60, deadline - time.monotonic()),
                query_directory=query_directory)
            data, object_bytes = output.read_bytes(), bytes.fromhex(linked["object_bytes_hex"])
            queries = [{"name": path.name, "sha256": sha256(path.read_bytes()).hexdigest(),
                        "artifact": self.store.put(path.read_bytes(), "machine-validation-query")}
                       for path in sorted(query_directory.glob("*.smt2"))]
        linked.pop("output", None)
        producer = self.producer.description()
        self.producer.check_receipt(linked["producer_receipt"], program, object_bytes)
        if (linked["object_sha256"] != sha256(object_bytes).hexdigest()
                or linked["artifact_sha256"] != sha256(data).hexdigest()
                or len(queries) != 5 or time.monotonic() >= deadline):
            reject("E_HIA_RECEIPT_BINDING", "shared object/final proof or original build deadline differs", "codegen")
        object_artifact = self.store.put(object_bytes, "build-object", {
            "schema": "hepta.hia.agent.build-object.v2", "core_sha256": program.sha256,
            "machine_plan_sha256": None, "installation": self.identities, "producer": producer})
        return data, {"schema": "hepta.hia.agent.selfhost-shared-build.v1", "kind": "shared",
            "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "implementation_sha256": self.identities["backend_sha256"],
            "producer": producer, "producer_receipt": linked["producer_receipt"],
            "delivery_profile": SELFHOST_SCALAR_SHARED_DELIVERY,
            "build_deadline_met": True,
            "linked_receipt": self.store.json(linked, "selfhost-linked-receipt"),
            "linked_validation_queries": queries,
            "foreign_buffer_exports": [], "machine_plan_sha256": None,
            "object_artifact": object_artifact, "object_sha256": sha256(object_bytes).hexdigest(),
            "artifact_sha256": sha256(data).hexdigest(), "commands": linked["commands"]}

    def _hia_emit(self, args):
        self._profile(args["backend_profile"], "backend")
        context = self._context(args["context"])
        program = self._program(args["candidate"])
        for ref in args["verification_receipts"]:
            self._verification(ref, args["context"], args["candidate"])
        codegen, plan = args["codegen"], None
        if self.object_target is not None and (codegen["kind"] != "canonical" or args["output_kind"] != "object"):
            reject("E_HIA_OBJECT_TARGET", "hosted ARM targets admit canonical object emission only", "codegen")
        if self.producer is not None:
            allowed_kinds = ({"shared"} if self._selfhost_shared() else
                             {"object", "shared"} if self.producer.linker is not None else {"object"})
            if codegen["kind"] != "canonical" or args["output_kind"] not in allowed_kinds:
                reject("E_HIA_SELFHOST_PROFILE", "selected selfhost producer does not support this output or plan", "codegen")
        if codegen["kind"] == "canonical":
            self._profile(codegen["lowering_profile"], "lowering")
        else:
            self._profile(codegen["plan_profile"], "plan")
            plan, _ = self.store.get_json(codegen["plan"])
            validate(plan, PLAN_SCHEMA, "machine_plan")
            receipt = self._verification(codegen["verification_receipt"], args["context"], args["candidate"])
            expected_subject = {"kind": "agent_machine_plan", "backend_profile": args["backend_profile"],
                                "plan_profile": codegen["plan_profile"], "plan": codegen["plan"]}
            if receipt["subject"] != expected_subject or not any(c["claim"] == "lowering_refinement" and c["status"] == "proved" for c in receipt["checks"]):
                reject("E_HIA_PLAN_RECEIPT", "plan lacks an exact subject-bound qualified layout receipt", "codegen")
        exports = tuple(map(tuple, context.get("foreign_buffer_exports", [])))
        data, native_build = self._compile(program, args["output_kind"], plan, self._remaining_ms(context),
                                          **({"foreign_buffer_exports": exports} if exports else {}))
        if (self._selfhost_shared() or self.object_target is not None) and self._remaining_ms(context) <= 0:
            reject("E_HIA_BUDGET", "frozen shared-delivery deadline expired before artifact publication", "codegen")
        metadata = {"context": args["context"], "candidate": args["candidate"],
            "core_sha256": program.sha256, "output_kind": args["output_kind"], "codegen": codegen,
            "machine_plan": plan, "installation": self.identities, "signatures": _signatures(program, exports),
            "foreign_buffer_exports": [list(pair) for pair in exports],
            "object_artifact": native_build["object_artifact"], "object_sha256": native_build["object_sha256"]}
        if self.object_target is not None:
            metadata["hosted_object_target"] = self.object_target.name
        if self.producer is not None:
            metadata["producer"] = native_build["producer"]
            if args["output_kind"] == "shared":
                metadata["delivery_profile"] = native_build["delivery_profile"]
        artifact = self.store.put(data, "native", metadata)
        receipt = self.store.json({"schema": ("hepta.hia.agent.build.v1" if self.producer is None
                                             else "hepta.hia.agent.build.v3" if args["output_kind"] == "shared"
                                             else "hepta.hia.agent.build.v2"), **metadata,
            "native_artifact": artifact, "native_build": native_build,
            "backend_profile": args["backend_profile"], "target_profile": context["target_profile"],
            "verification_receipts": args["verification_receipts"]}, "build-receipt")
        if self._selfhost_shared() or self.object_target is not None:
            self._build_inputs(receipt, args["context"], artifact)
            if self._remaining_ms(context) <= 0:
                reject("E_HIA_BUDGET", "frozen shared-delivery deadline expired before result publication", "codegen")
        result = {"candidate": args["candidate"], "native_artifact": artifact, "build_receipt": receipt,
            "backend_profile": args["backend_profile"], "target_profile": context["target_profile"],
            "codegen_backend": "hia-direct" if self.producer is None else "hia-selfhost",
            "llvm_codegen_used": False, "external_assembler_used": False,
            "linker_used": args["output_kind"] == "shared", "native_execution_observed": False, "adopted": False}
        if self._selfhost_shared():
            result["selfhost_delivery_profile"] = SELFHOST_SCALAR_SHARED_DELIVERY
        elif self.producer is not None and args["output_kind"] == "shared":
            result["delivery_profile"] = native_build["delivery_profile"]
        return result

    def _native(self, ref, context=None):
        data, metadata = self.store.get(ref, kind="native")
        if metadata["installation"] != self.identities or context is not None and metadata["context"] != context:
            reject("E_HIA_RECEIPT_BINDING", "native artifact belongs to a different context or implementation")
        if metadata.get("hosted_object_target") != (None if self.object_target is None else self.object_target.name):
            reject("E_HIA_RECEIPT_BINDING", "native object belongs to a different hosted target selection")
        program = self._program(metadata["candidate"])
        retained_context = self._context(metadata["context"])
        exports = tuple(map(tuple, retained_context.get("foreign_buffer_exports", [])))
        if (metadata["core_sha256"] != program.sha256 or _signatures(program, exports) != metadata["signatures"]
                or metadata.get("foreign_buffer_exports", []) != [list(pair) for pair in exports]):
            reject("E_HIA_RECEIPT_BINDING", "native artifact's admitted Core identity differs")
        return data, metadata, program

    def _build_receipt(self, ref, context, artifact):
        return self._build_inputs(ref, context, artifact)[0]

    def _build_inputs(self, ref, context, artifact):
        """Capture and validate one immutable Core/object/final build observation."""
        record, _ = self.store.get_json(ref, kind="build-receipt")
        if (record["context"] != context or record["native_artifact"] != artifact or record["installation"] != self.identities
                or record.get("target_profile") != self.profiles["target"]
                or record.get("backend_profile") != self.profiles["backend"]):
            reject("E_HIA_RECEIPT_BINDING", "build receipt belongs to a different native subject")
        data, metadata, program = self._native(artifact, context)
        if any(record.get(name) != value for name, value in metadata.items()):
            reject("E_HIA_RECEIPT_BINDING", "build record differs from retained native metadata")
        built = record.get("native_build")
        expected_schema = ("hepta.hia.agent.build.v1" if self.producer is None else
                           "hepta.hia.agent.build.v3" if record["output_kind"] == "shared" else
                           "hepta.hia.agent.build.v2")
        if record.get("schema") != expected_schema:
            reject("E_HIA_RECEIPT_BINDING", "build receipt schema differs from the selected producer")
        if (type(built) is not dict or type(record.get("object_artifact")) is not dict
                or record["object_artifact"] != built.get("object_artifact")
                or record.get("object_sha256") != built.get("object_sha256")
                or built.get("core_sha256") != program.sha256
                or built.get("input_sha256") != program.input_sha256
                or built.get("implementation_sha256") != self.identities["backend_sha256"]
                or built.get("kind") != record["output_kind"]
                or built.get("foreign_buffer_exports") != record.get("foreign_buffer_exports", [])
                or built.get("artifact_sha256") != sha256(data).hexdigest()):
            reject("E_HIA_RECEIPT_BINDING", "build record differs from actual artifact bytes")
        object_bytes, object_metadata = self.store.get(record["object_artifact"], kind="build-object")
        expected_metadata = {"schema": "hepta.hia.agent.build-object.v1", "core_sha256": program.sha256,
            "machine_plan_sha256": built.get("machine_plan_sha256"), "installation": self.identities}
        if self.object_target is not None:
            if (built.get("schema") != "hepta.hia.agent.hosted-object-build.v1"
                    or record.get("hosted_object_target") != self.object_target.name
                    or built.get("hosted_object_target") != self.object_target.name
                    or built.get("target") != self.object_target.target
                    or built.get("profile") != self.object_target.profile
                    or record["output_kind"] != "object" or record["machine_plan"] is not None
                    or record["codegen"]["kind"] != "canonical"
                    or built.get("machine_plan_sha256") is not None
                    or built.get("foreign_buffer_exports") != [] or built.get("commands") != []):
                reject("E_HIA_RECEIPT_BINDING", "hosted object build differs from the selected target profile")
            self.object_target.check_receipt(built.get("producer_receipt"), program, object_bytes)
            if built.get("source_snapshot_sha256") != built["producer_receipt"]["source_snapshot_sha256"]:
                reject("E_HIA_RECEIPT_BINDING", "hosted object source snapshot differs from its producer receipt")
            expected_metadata["hosted_object_target"] = self.object_target.name
        if self.producer is not None:
            producer = self.producer.description()
            shared = record["output_kind"] == "shared"
            expected_build = ("hepta.hia.agent.selfhost-shared-build.v1" if self._selfhost_shared() else
                              "hepta.hia.agent.selfhost-linked-build.v1" if shared else
                              "hepta.hia.agent.selfhost-build.v1")
            allowed_kinds = ({"shared"} if self._selfhost_shared() else
                             {"object", "shared"} if self.producer.linker is not None else {"object"})
            if (record.get("producer") != producer or built.get("producer") != producer
                    or record["output_kind"] not in allowed_kinds or record["machine_plan"] is not None
                    or record["codegen"]["kind"] != "canonical"
                    or built.get("machine_plan_sha256") is not None
                    or built.get("foreign_buffer_exports") != []
                    or built.get("schema") != expected_build):
                reject("E_HIA_RECEIPT_BINDING", "selfhost build does not match its selected producer profile")
            self.producer.check_receipt(built.get("producer_receipt"), program, object_bytes)
            if shared and not self._selfhost_shared():
                from .hia_selfhost_link import SHARED_SCALAR_LINK_V1
                link_receipt = built.get("link_receipt")
                if (self.producer.linker is None or record.get("delivery_profile") != SHARED_SCALAR_LINK_V1
                        or built.get("delivery_profile") != SHARED_SCALAR_LINK_V1
                        or type(link_receipt) is not dict
                        or built.get("commands") != link_receipt.get("commands")):
                    reject("E_HIA_RECEIPT_BINDING", "shared build differs from its selected delivery profile")
                self.producer.linker.check_receipt(link_receipt, program, object_bytes, data)
            expected_metadata.update(schema="hepta.hia.agent.build-object.v2", producer=producer)
        if (object_metadata != expected_metadata or sha256(object_bytes).hexdigest() != record["object_sha256"]
                or record["object_artifact"]["sha256"] != record["object_sha256"]
                or record["output_kind"] == "object" and object_bytes != data):
            reject("E_HIA_RECEIPT_BINDING", "retained object differs from its exact build binding")
        if self._selfhost_shared():
            self._check_selfhost_shared_build(ref, record, program, object_bytes, data)
        return record, data, object_bytes, program

    def _check_selfhost_shared_build(self, ref, record, program, object_bytes, final_bytes):
        """Consume the original linked receipt without treating it as a new proof."""
        from .hia_selfhost_scalar_shared import PROFILE, _source_identity
        from .hia_program_selfhost import TARGET
        from .hia_safe_core_selfhost_leaf_elf import SELFHOST_SCALAR_LAYOUT, bind_selfhost_scalar_artifact
        from .hia_selfhost_shared_proof import consume
        built = record["native_build"]
        if (record.get("delivery_profile") != SELFHOST_SCALAR_SHARED_DELIVERY
                or built.get("delivery_profile") != SELFHOST_SCALAR_SHARED_DELIVERY
                or built.get("build_deadline_met") is not True):
            reject("E_HIA_RECEIPT_BINDING", "shared delivery identity or original build deadline differs")
        linked, _ = self.store.get_json(built.get("linked_receipt"), kind="selfhost-linked-receipt")
        expected = {"schema": "hepta.hia.selfhost-scalar-shared-build.v1", "ok": True,
            "profile": PROFILE, "target": TARGET, "kind": "shared",
            "status": "independently_smt_validated_not_executed", "artifact_layout": SELFHOST_SCALAR_LAYOUT,
            "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "object_sha256": sha256(object_bytes).hexdigest(), "object_bytes": len(object_bytes),
            "object_bytes_hex": object_bytes.hex(), "artifact_sha256": sha256(final_bytes).hexdigest(),
            "artifact_bytes": len(final_bytes), "exports": sorted(program.scalar_entrypoints),
            "producer": self.producer.description(), "producer_receipt": built["producer_receipt"],
            "source_identity": _source_identity(), "commands": built.get("commands"),
            "flags": ["-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack", "-z", "relro",
                      "-z", "now", "--build-id=none", "--hash-style=both"],
            "claims": {"native_compiler_executed": True, "python_emitter_used": False,
                "fallback_used": False, "external_assembler_used": False, "external_linker_used": True,
                "fresh_independent_actual_byte_validation": True, "generated_program_executed": False,
                "actual_loaded_bytes_observed": False, "serialized_receipt_authorizes_execution": False,
                "whole_worker_self_hosted": False, "whole_language_soundness_proved": False,
                "loaded_python_correspondence_proved": False, "mcp_profile_enabled": True,
                "production_activated": False}}
        if (type(linked) is not dict or any(not exact_json(linked.get(key), value) for key, value in expected.items())
                or "output" in linked or type(linked.get("validation")) is not dict):
            reject("E_HIA_RECEIPT_BINDING", "linked receipt differs from the retained object, final image or selected producer")
        validation = linked["validation"]
        try:
            binding = bind_selfhost_scalar_artifact(object_bytes, final_bytes, expected["exports"][0])
        except ValueError as exc:
            reject("E_HIA_RECEIPT_BINDING", "retained selfhost shared bytes fail their independent layout: " + str(exc))
        if validation.get("image_binding") != binding["binding"]:
            reject("E_HIA_RECEIPT_BINDING", "linked proof does not bind the complete retained body and wrapper")
        self._check_machine_queries(built.get("linked_validation_queries"), validation)
        subject = {"candidate_core_sha256": program.sha256,
                   "native_artifact": record["native_artifact"], "build_receipt": ref}
        evidence = {"method": SELFHOST_SHARED_METHOD, "outcome": "proved",
            "profile": validation.get("profile"), "service_profile": SELFHOST_SHARED_SERVICE_PROFILE,
            "delivery_profile": SELFHOST_SCALAR_SHARED_DELIVERY,
            "artifact_binding": self._native_refinement_binding(subject, record, program, object_bytes, final_bytes),
            "source_identity": validation.get("source_identity"),
            "checker_sha256": digest(validation.get("source_identity")),
            "solver": validation.get("solver"), "validation": validation,
            "deadline_met": built["build_deadline_met"]}
        consume("proved", subject, evidence)

    @staticmethod
    def _native_refinement_binding(subject, built, program, object_bytes, final_bytes):
        binding = {"candidate_core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "native_artifact": subject["native_artifact"], "build_receipt": subject["build_receipt"],
            "object_artifact": built["object_artifact"], "object_sha256": sha256(object_bytes).hexdigest(),
            "final_image_sha256": sha256(final_bytes).hexdigest(), "output_kind": built["output_kind"],
            "entry_symbols": [fn["name"] for fn in program.as_dict()["functions"]],
            "foreign_buffer_exports": built["native_build"].get("foreign_buffer_exports")}
        if built.get("delivery_profile") == SELFHOST_SCALAR_SHARED_DELIVERY:
            from .hia_safe_core_selfhost_leaf_elf import SELFHOST_SCALAR_LAYOUT
            binding.update(delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY,
                           artifact_layout=SELFHOST_SCALAR_LAYOUT)
        return binding

    def _independent_native_refinement(self, args, program, context):
        if self.object_target is not None:
            subject = args["subject"]
            built, final_bytes, object_bytes, retained = self._build_inputs(
                subject["build_receipt"], args["context"], subject["native_artifact"])
            if retained.sha256 != program.sha256:
                reject("E_HIA_RECEIPT_BINDING", "retained ARM object differs from the requested Core", "verification")
            domain = "Independent ARM machine refinement is unavailable for this hosted object-only target"
            return "unsupported", domain, {
                "method": "canonical_lowering_unsupported", "outcome": "unsupported",
                "hosted_object_target": self.object_target.name,
                "profile": self.object_target.profile, "target": self.object_target.target,
                "context": args["context"], "target_profile": context["target_profile"],
                "backend_profile": subject["backend_profile"],
                "artifact_binding": self._native_refinement_binding(subject, built, program, object_bytes, final_bytes),
                "reason": "the selected hosted ARM target has no independent machine checker or execution admission",
                "solver": None, "validation": None, "queries": []}
        from .hia_safe_core import (ARTIFACT_PROFILE, ARTIFACT_OBLIGATIONS, SafeCoreRejected,
            _profile, _checker_source_identity, validate_safe_core_artifact)
        selfhost = self.producer is not None and self.producer.linker is not None
        method, artifact_profile = SAFE_CORE_METHOD, ARTIFACT_PROFILE
        service_profile, domain = SAFE_CORE_SERVICE_PROFILE, SAFE_CORE_DOMAIN
        identity_provider, validator = _checker_source_identity, validate_safe_core_artifact
        selected_shared, validation_options = self._selfhost_shared(), {}
        if selfhost:
            from .hia_safe_core import (SELFHOST_SCALAR_ARTIFACT_PROFILE,
                _selfhost_scalar_checker_source_identity, _selfhost_scalar_profile,
                validate_selfhost_scalar_artifact)
            method, artifact_profile = SELFHOST_SCALAR_METHOD, SELFHOST_SCALAR_ARTIFACT_PROFILE
            service_profile, domain = SELFHOST_SCALAR_SERVICE_PROFILE, SELFHOST_SCALAR_DOMAIN
            identity_provider, validator = (_selfhost_scalar_checker_source_identity,
                                            validate_selfhost_scalar_artifact)
        elif selected_shared:
            from .hia_safe_core import SELFHOST_LEAF_ARTIFACT_PROFILE
            from .hia_safe_core_selfhost_leaf_elf import SELFHOST_SCALAR_LAYOUT
            method, artifact_profile = SELFHOST_SHARED_METHOD, SELFHOST_LEAF_ARTIFACT_PROFILE
            service_profile, domain = SELFHOST_SHARED_SERVICE_PROFILE, SELFHOST_SHARED_DOMAIN
            validation_options["artifact_layout"] = SELFHOST_SCALAR_LAYOUT
        subject = args["subject"]
        built, final_bytes, object_bytes, retained = self._build_inputs(
            subject["build_receipt"], args["context"], subject["native_artifact"])
        if retained.sha256 != program.sha256:
            reject("E_HIA_RECEIPT_BINDING", "retained machine subject differs from the requested Core", "verification")
        identity = identity_provider()
        evidence = {"method": method, "profile": artifact_profile,
            "service_profile": service_profile,
            "artifact_binding": self._native_refinement_binding(subject, built, program, object_bytes, final_bytes),
            "source_identity": identity, "checker_sha256": digest(identity), "solver": None,
            "validation": None, "queries": [], "deadline_met": False}
        if selected_shared:
            evidence["delivery_profile"] = SELFHOST_SCALAR_SHARED_DELIVERY

        def finish(status, reason=None):
            evidence["outcome"] = status
            if reason is not None:
                evidence["reason"] = reason
            return status, domain, evidence

        if built["output_kind"] != "shared" or built["native_build"].get("foreign_buffer_exports") != []:
            return finish("unsupported", "Agent machine validation admits final shared ELF with scalar entries only")
        if self.producer is not None and not (selfhost or selected_shared):
            return finish("unsupported", "selfhost shared delivery requires separate independent service proof qualification")
        try:
            if selfhost:
                _selfhost_scalar_profile(program)
            elif selected_shared:
                from .hia_selfhost_scalar_shared import _admit
                _admit(program)
            else:
                _profile(program, foreign_buffer_exports=())
        except SafeCoreRejected as exc:
            return finish("unsupported", str(exc))
        except ValueError as exc:
            if not selected_shared:
                raise
            return finish("unsupported", str(exc))
        remaining = min(60000, self._remaining_ms(context))
        if remaining < 100:
            return finish("unknown", "less than the minimum 100 ms remains in the frozen verification budget")
        if selfhost:
            evidence["requested_timeout_ms"] = remaining
        status, reason = "unknown", None
        with tempfile.TemporaryDirectory(prefix="machine-proof-", dir=self.store.root) as directory:
            query_directory = Path(directory) / "queries"
            try:
                evidence["validation"] = validator(program, object_bytes, final_bytes,
                    timeout_ms=remaining, query_directory=query_directory, **validation_options)
                status = "proved"
            except SafeCoreRejected as exc:
                evidence["validation"] = exc.validation
                if (selfhost and type(exc.validation) is dict
                        and exc.validation.get("phase") == "preparation"
                        and exc.validation.get("status") == "unknown"
                        and exc.validation.get("complete") is False
                        and exc.validation.get("claims") == {}):
                    # Preparation has no completed byte binding or solver identity.
                    # Keep that diagnostic without presenting it as a raw proof.
                    evidence["preparation_failure"] = exc.validation
                    evidence["validation"] = None
                counterexample = exc.counterexample
                violation_names = {name for name, expected in ARTIFACT_OBLIGATIONS if expected == "unsat"}
                if (type(counterexample) is dict and counterexample.get("obligation") in violation_names
                        and type(exc.validation) is dict and exc.validation.get("status") == "refuted"):
                    status = "refuted"
                    evidence["counterexample"] = counterexample
                reason = str(exc)
            except ValueError as exc:
                status, reason = "unsupported", str(exc)
            validation = evidence["validation"]
            if validation is not None:
                evidence["solver"] = validation["solver"]
            for path in sorted(query_directory.glob("*.smt2")):
                data = path.read_bytes()
                evidence["queries"].append({"name": path.name, "sha256": sha256(data).hexdigest(),
                    "artifact": self.store.put(data, "machine-validation-query")})
        evidence["deadline_met"] = self._remaining_ms(context) > 0
        if not evidence["deadline_met"]:
            status, reason = "unknown", "the frozen context deadline expired before proof publication"
        return finish(status, reason)

    def _check_native_refinement_evidence(self, evidence, subject, context, program):
        if self.object_target is not None:
            reject("E_HIA_PROOF_SCOPE", "the selected hosted ARM target cannot consume an independent x86 machine proof", "verification")
        if subject.get("kind") != "native_artifact":
            reject("E_HIA_PROOF_SCOPE", "independent machine evidence requires its exact native subject", "verification")
        built, final_bytes, object_bytes, retained = self._build_inputs(
            subject["build_receipt"], context, subject["native_artifact"])
        expected = self._native_refinement_binding(subject, built, retained, object_bytes, final_bytes)
        if program.sha256 != retained.sha256 or evidence.get("artifact_binding") != expected:
            reject("E_HIA_PROOF_SCOPE", "machine evidence differs from retained Core/object/final build bytes", "verification")
        selfhost = self.producer is not None and self.producer.linker is not None
        expected_method = (SELFHOST_SCALAR_METHOD if selfhost else
                           SELFHOST_SHARED_METHOD if self._selfhost_shared() else SAFE_CORE_METHOD)
        if evidence.get("method") != expected_method:
            reject("E_HIA_PROOF_SCOPE", "machine proof method differs from the selected producer profile", "verification")
        validation = evidence.get("validation")
        if type(validation) is dict:
            from .hia_safe_core_elf import bind_final_artifact
            binder = bind_final_artifact
            if selfhost:
                from .hia_safe_core import _selfhost_scalar_profile
                from .hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact
                _selfhost_scalar_profile(retained)
                binder = bind_selfhost_scalar_artifact
            elif self._selfhost_shared():
                from .hia_selfhost_scalar_shared import _admit
                from .hia_safe_core_selfhost_leaf_elf import bind_selfhost_scalar_artifact as binder
                _admit(retained)
            binding = binder(object_bytes, final_bytes, retained.as_dict()["functions"][0]["name"])
            if validation.get("image_binding") != binding["binding"]:
                reject("E_HIA_PROOF_SCOPE", "machine proof's ELF binding differs from the actual retained bytes", "verification")
        self._check_machine_queries(evidence.get("queries"), validation)

    def _check_machine_queries(self, queries, validation):
        if type(queries) is not list:
            reject("E_HIA_PROOF_SCOPE", "machine proof lacks retained query identities", "verification")
        reports = [] if validation is None else validation.get("obligations", [])
        if (type(reports) is not list or any(type(report) is not dict for report in reports)
                or validation is not None and len(queries) != len(reports)):
            reject("E_HIA_PROOF_SCOPE", "machine proof query inventory differs", "verification")
        for index, query in enumerate(queries):
            if type(query) is not dict or set(query) != {"name", "sha256", "artifact"}:
                reject("E_HIA_PROOF_SCOPE", "machine proof query reference is invalid", "verification")
            data, _ = self.store.get(query["artifact"], kind="machine-validation-query")
            if (sha256(data).hexdigest() != query["sha256"]
                    or validation is not None and (query["sha256"] != reports[index].get("query_sha256")
                        or query["name"] != reports[index].get("query_file"))):
                reject("E_HIA_PROOF_SCOPE", "machine proof query bytes differ", "verification")

    def _required_claims(self, context, candidate_artifact, refs, baseline_core_sha=None):
        _data, native, _program = self._native(candidate_artifact, context["ref"])
        objective, _ = self.store.get_json(context["objective"])
        receipts = [self._verification(ref, context["ref"], native["candidate"]) for ref in refs]
        for claim in objective["required_claims"]:
            qualified = False
            for receipt in receipts:
                if not any(c["claim"] == claim and c["status"] == "proved" for c in receipt["checks"]):
                    continue
                subject = receipt["subject"]
                if claim == "encoding_check":
                    if subject["kind"] != "native_artifact" or subject["native_artifact"] != candidate_artifact:
                        continue
                    self._build_receipt(subject["build_receipt"], context["ref"], candidate_artifact)
                elif claim == "behavior_equivalence":
                    if receipt["base_core_sha256"] != baseline_core_sha:
                        continue
                elif claim == "lowering_refinement":
                    if subject["kind"] == "native_artifact":
                        if subject["native_artifact"] != candidate_artifact:
                            continue
                        self._build_receipt(subject["build_receipt"], context["ref"], candidate_artifact)
                    elif native["machine_plan"] is None or subject["kind"] != "agent_machine_plan" or subject["plan"] != native["codegen"]["plan"]:
                        continue
                qualified = True
            if not qualified:
                reject("E_HIA_CLAIM_REQUIRED", "missing exact proved acceptance claim: " + claim, "verification")
        return objective

    def _cost_ledger(self, context, evaluation_wall_ns, native_wall_ns):
        rows = self.store.db.execute("SELECT * FROM costs WHERE context_id=? OR context_id IS NULL ORDER BY sequence LIMIT 10001",
                                     (context["ref"]["id"],)).fetchall()
        truncated = len(rows) > 10000
        rows = rows[:10000]
        entries = [{"sequence": row["sequence"], "tool": row["tool"], "request_id": row["request_id"],
                    "context_id": row["context_id"], "wall_ns": row["wall_ns"], "status": row["status"],
                    "details": decode_data(row["details"])} for row in rows]
        policy, _ = self.store.get_json(context["budget"]["cost_policy"])
        external = dict(policy["external_costs"])
        # A caller may record measured zero; an incomplete model ledger cannot
        # convert a placeholder zero into an observed zero-cost model call.
        if not policy["external_costs_complete"]:
            external = {name: None for name in external}
        attributed = sum(int(row["wall_ns"]) for row in rows if row["context_id"] == context["ref"]["id"])
        unscoped = sum(int(row["wall_ns"]) for row in rows if row["context_id"] is None)
        return {"schema": "hepta.hia.agent.cost-ledger.v1", "context": context["ref"],
            "entries": entries, "entries_truncated": truncated,
            "context_tool_wall_ns_before_evaluation": str(attributed),
            "unattributed_discovery_artifact_read_wall_ns": str(unscoped),
            "evaluation_wall_ns_through_report": str(evaluation_wall_ns),
            "native_child_wall_ns": str(native_wall_ns),
            "external_costs": external, "external_cost_source": "caller-supplied report, independently unmeasured",
            "external_costs_complete": policy["external_costs_complete"],
            "adoption_wall_ns": None, "future_execution_count": policy["expected_invocations"],
            "failed_attempts_retained": True, "full_search_cost_complete": False,
            "net_optimization_benefit_proved": False,
            "scope": "observed request prefix; unscoped calls cannot be uniquely attributed and adoption/future/model cost may be unknown"}

    def _hia_evaluate(self, args):
        self._require_execution_profile("evaluation")
        if self._selfhost_shared():
            reject("E_HIA_EXECUTION_PROFILE", "this selfhost scalar shared delivery profile does not enable evaluation", "execution")
        if self.producer is not None and self.producer.linker is not None:
            reject("E_HIA_SELFHOST_LIFECYCLE", "selfhost shared evaluation requires separate qualification", "execution")
        from .hia_agent_runner import run_native_batch, run_reference_batch
        from .hia_agent_buffers import validate_cases
        started = time.monotonic_ns()
        context = self._context(args["context"])
        baseline_bytes, baseline_meta, baseline_program = self._native(args["baseline_artifact"], args["context"])
        candidate_bytes, candidate_meta, candidate_program = self._native(args["candidate_artifact"], args["context"])
        built = self._build_receipt(args["build_receipt"], args["context"], args["candidate_artifact"])
        if baseline_meta["output_kind"] != "shared" or candidate_meta["output_kind"] != "shared":
            reject("E_HIA_EXECUTION_PROFILE", "evaluation requires retained direct shared images", "execution")
        if baseline_meta["signatures"] != candidate_meta["signatures"]:
            reject("E_HIA_ABI", "baseline and candidate frozen public ABI differ", "execution")
        if context["baseline_core_sha256"] is not None and context["baseline_core_sha256"] != baseline_program.sha256:
            reject("E_HIA_BASELINE", "evaluation baseline differs from the frozen Core snapshot", "execution")
        objective = self._required_claims(context, args["candidate_artifact"],
                                         args["verification_receipts"], baseline_program.sha256)
        workload, _ = self.store.get_json(context["workload"])
        validate(workload, WORKLOAD_SCHEMA, "workload")
        validate_cases(baseline_meta["signatures"], workload["cases"])
        exports = tuple(map(tuple, context.get("foreign_buffer_exports", [])))
        observations, normal, trapping = [], [], []
        correct, complete, budget_exceeded = True, True, False
        reference_started = time.monotonic_ns()
        context_row = self.store.db.execute("SELECT created_ns FROM contexts WHERE id=?", (args["context"]["id"],)).fetchone()
        context_deadline = int(context_row["created_ns"]) + context["budget"]["max_total_wall_ms"] * 1_000_000

        def remaining_total_ms():
            return max(0, (context_deadline - time.time_ns()) // 1_000_000)

        references = {}
        for label, program in (("baseline", baseline_program), ("candidate", candidate_program)):
            reference = run_reference_batch(program, workload["cases"], timeout_ms=remaining_total_ms(),
                memory_bytes=uint64(context["budget"]["max_memory_bytes"], "max_memory_bytes"),
                foreign_buffer_exports=exports)
            references[label] = reference
            if reference["status"] != "returned" or not reference["report"]["complete"]:
                complete = False
                budget_exceeded = reference["status"] == "budget_exceeded" or reference["report"] is not None and any(
                    row["status"] == "budget_exceeded" for row in reference["report"]["observations"])
                if not budget_exceeded:
                    correct = False
                break
        for index, case in enumerate(workload["cases"]):
            if not complete:
                break
            if remaining_total_ms() <= 0:
                complete, budget_exceeded = False, True
                break
            expected = references["baseline"]["report"]["observations"][index]
            candidate_reference = references["candidate"]["report"]["observations"][index]
            row = {"index": index, "function": case["function"], "arguments": case["arguments"],
                   "baseline_vm": expected, "candidate_vm": candidate_reference}
            observations.append(row)
            if "budget_exceeded" in {expected["status"], candidate_reference["status"]}:
                complete, budget_exceeded = False, True
                break
            expected_value = _value_observation(expected)
            if "expected" in case:
                declared_scope = expected_value if "buffers" in case["expected"] else {
                    key: value for key, value in expected_value.items() if key != "buffers"}
                if case["expected"] != declared_scope:
                    reject("E_HIA_WORKLOAD_EXPECTATION", "declared case expectation differs from baseline Core at index " + str(index), "execution")
            # A native result cannot excuse a reference-level first-trap or
            # resource behavior difference. This is an observation at this
            # workload, separate from an equivalence proof over all inputs.
            observables = lambda x: {"value": _value_observation(x), "first_trap": x.get("trap_code"),
                                     "resources": x["ledger"]["resources"]}
            if observables(expected) != observables(candidate_reference):
                correct = False
            prepared = {"function": case["function"], "arguments": case["arguments"], "expected": expected_value}
            if expected["status"] == "trapped":
                trapping.append((index, prepared))
            else:
                normal.append((index, prepared))
        reference_ns = time.monotonic_ns() - reference_started
        runs, native_started = {}, time.monotonic_ns()
        owner = digest({"tool": "hia_evaluate", "key": args["request_key"]})
        budget_claim = self.store.execution_budgets.claim(args["context"]["id"], owner,
            context["budget"]["max_native_wall_ms"], native_started)
        for label, data, metadata in (("baseline", baseline_bytes, baseline_meta), ("candidate", candidate_bytes, candidate_meta)):
            runs[label] = {"normal": None, "traps": [], "total_native_ns": "0"}
            if not complete:
                continue

            def run(cases, warmup, repetitions):
                return budget_claim.run(run_native_batch, data, metadata["signatures"], cases,
                    now=time.monotonic_ns(), total_ms=remaining_total_ms(),
                    warmup=int(warmup), repetitions=int(repetitions),
                    memory_bytes=uint64(context["budget"]["max_memory_bytes"], "max_memory_bytes"))

            if normal:
                outcome = run([case for _, case in normal], workload["warmup_iterations"], workload["repetitions"])
                runs[label]["normal"] = outcome
                if outcome["status"] != "returned":
                    correct = False
                    complete = False
                    budget_exceeded = outcome["status"] == "budget_exceeded"
                    continue
                report = outcome["report"]
                if report["completed_cases"] != len(normal) or len(report["observations"]) != len(normal):
                    reject("E_HIA_NATIVE_REPORT", "native report did not account for every planned case", "execution")
                runs[label]["total_native_ns"] = report["total_native_ns"]
                for (index, case), observed in zip(normal, report["observations"]):
                    value = _value_observation(observed)
                    observations[index][label + "_native"] = observed
                    if observed["mismatch"] or value != case["expected"]:
                        correct = False
            for index, case in trapping:
                outcome = run([case], 0, 1)
                runs[label]["traps"].append({"index": index, **outcome})
                observations[index][label + "_native"] = {"status": outcome["status"], "returncode": outcome["returncode"]}
                if "buffers" in case["expected"]:
                    actual_buffers = outcome.get("buffer_snapshots", [{}])[0].get("buffers")
                    observations[index][label + "_native"]["buffers"] = actual_buffers
                    if actual_buffers != case["expected"]["buffers"]:
                        correct = False
                if outcome["status"] != "trapped":
                    correct = False
                    if outcome["status"] in {"budget_exceeded", "faulted", "invalid_report"}:
                        complete = False
                        budget_exceeded = outcome["status"] == "budget_exceeded"
                        break
        # A nonterminal crash leaves the owner fenced and never refunds an
        # unknown native cost. Only the confirmed terminal path releases it.
        budget_claim.complete()
        native_ns = budget_claim.native_ns
        if complete:
            complete = len(observations) == len(workload["cases"]) and all(
                "baseline_native" in row and "candidate_native" in row for row in observations)
        if objective["metric"] == "artifact_bytes":
            before, after = len(baseline_bytes), len(candidate_bytes)
        else:
            before = int(runs.get("baseline", {}).get("total_native_ns", "0"))
            after = int(runs.get("candidate", {}).get("total_native_ns", "0"))
        ratio = (before - after) / before if before else 0.0
        if budget_exceeded:
            outcome = "budget_exceeded"
        elif not correct:
            outcome = "incorrect"
        elif not complete or objective["metric"] == "latency_ns" and trapping:
            outcome = "inconclusive"
        elif after < before and ratio >= objective["min_improvement_ratio"]:
            outcome = "improved"
        elif after > before:
            outcome = "regressed"
        else:
            outcome = "unchanged"
        measurements = self.store.json({"schema": "hepta.hia.agent.measurements.v1", "context": args["context"],
            "workload": context["workload"], "objective": context["objective"],
            "baseline_artifact": args["baseline_artifact"], "candidate_artifact": args["candidate_artifact"],
            "metric": objective["metric"], "baseline_value": str(before), "candidate_value": str(after),
            "improvement_ratio": ratio, "reference_wall_ns": str(reference_ns),
            "planned_cases": len(workload["cases"]), "observations": observations, "native_runs": runs,
            "reference_runs": references,
            "native_correctness_scope": "frozen workload return/trap behavior and all external snapshot bytes; VM first-trap/resource observations recorded separately",
            "universal_equivalence_or_native_refinement_proved": False,
            "measurement_scope": "same host and immutable workload, baseline then candidate; call latency includes ctypes FFI overhead; snapshot reset/hash outside call timing is included in subprocess wall cost",
            "outcome": outcome, "planned_workload_complete": complete}, "measurements")
        costs = self._cost_ledger(context, time.monotonic_ns() - started, native_ns)
        ledger = self.store.json(costs, "cost-ledger")
        receipt = self.store.json({"schema": "hepta.hia.agent.evaluation.v1", "context": args["context"],
            "installation": self.identities, "baseline_artifact": args["baseline_artifact"],
            "candidate_artifact": args["candidate_artifact"], "baseline_core_sha256": baseline_program.sha256,
            "candidate_core_sha256": candidate_program.sha256, "build_receipt": args["build_receipt"],
            "verification_receipts": args["verification_receipts"], "report_complete": True,
            "planned_workload_complete": complete, "termination_confirmed": True, "outcome": outcome,
            "measurements": measurements, "full_cost_ledger": ledger,
            "net_optimization_benefit_proved": False, "adopted": False}, "evaluation-receipt")
        return {"baseline_artifact": args["baseline_artifact"], "candidate_artifact": args["candidate_artifact"],
            "evaluation_receipt": receipt, "report_complete": True, "planned_workload_complete": complete,
            "termination_confirmed": True, "outcome": outcome, "measurements": measurements,
            "full_cost_ledger": ledger, "adopted": False}

    def _slot_snapshot(self, slot):
        if self._slot_ledger is not None:
            return self._slot_ledger.snapshot(slot)
        return self._reference_slot_snapshot(slot)

    def _reference_slot_snapshot(self, slot):
        row = self.store.db.execute("SELECT * FROM slots WHERE name=?", (slot,)).fetchone()
        if row is None:
            return {"target_slot": slot, "current": {"generation": "0", "epoch": "0"},
                    "active_artifact": None, "context": None, "in_flight_leases": 0,
                    "snapshot_is_adoption_authority": False}
        version = self.store.db.execute("SELECT artifact FROM versions WHERE slot=? AND generation=?",
                                        (slot, row["generation"])).fetchone()
        count = self.store.db.execute("SELECT COUNT(*) FROM leases WHERE slot=? AND active=1", (slot,)).fetchone()[0]
        return {"target_slot": slot, "current": {"generation": row["generation"], "epoch": row["epoch"]},
                "active_artifact": decode_data(version["artifact"]), "context": row["context_id"],
                "in_flight_leases": count, "snapshot_is_adoption_authority": False}

    def inspect_slot(self, target_slot):
        """Authorized local consumer observation; no user-derived authority."""
        return self._slot_snapshot(target_slot)

    def _conditional_slot(self, args):
        if self._slot_ledger is not None:
            return self._slot_ledger.conditional(args, self._slot_snapshot)
        return self._reference_slot_conditional(args)

    def _reference_slot_conditional(self, args):
        for name in ("generation", "epoch"):
            uint64(args["expected_current"][name], name)
        snapshot = self._slot_snapshot(args["target_slot"])
        if snapshot["current"] != args["expected_current"]:
            error = AgentRejected("E_HIA_GENERATION_STALE", "slot changed; read the retained current snapshot and choose a fresh conditional request",
                                  "adoption", retry_action="refresh_context")
            error.pending_slot_snapshot = snapshot
            raise error
        return snapshot

    def _hia_adopt(self, args):
        self._require_execution_profile("adoption")
        if self._selfhost_shared():
            reject("E_HIA_EXECUTION_PROFILE", "this selfhost scalar shared delivery profile does not enable adoption", "adoption")
        if self.producer is not None and self.producer.linker is not None:
            reject("E_HIA_SELFHOST_LIFECYCLE", "selfhost shared adoption requires separate qualification", "adoption")
        context = self._context(args["context"])
        evaluation, _ = self.store.get_json(args["evaluation_receipt"], kind="evaluation-receipt")
        if (evaluation["context"] != args["context"] or evaluation["candidate_artifact"] != args["candidate_artifact"]
                or evaluation["installation"] != self.identities):
            reject("E_HIA_RECEIPT_BINDING", "evaluation does not authorize this candidate/context", "adoption")
        self._build_receipt(evaluation["build_receipt"], args["context"], args["candidate_artifact"])
        objective = self._required_claims(context, args["candidate_artifact"], args["verification_receipts"], evaluation["baseline_core_sha256"])
        if self._slot_ledger is not None:
            self._slot_ledger.admit_evaluation(evaluation, objective)
        else:
            self._reference_adoption_evaluation(evaluation, objective)
        self.store.get(evaluation["measurements"], kind="measurements")
        self.store.get(evaluation["full_cost_ledger"], kind="cost-ledger")
        if self._slot_ledger is not None:
            self._slot_ledger.admit_net_benefit(objective)
        else:
            self._reference_adoption_net_benefit(objective)
        _data, metadata, _program = self._native(args["candidate_artifact"], args["context"])
        _baseline_data, baseline, _baseline_program = self._native(evaluation["baseline_artifact"], args["context"])
        if metadata["signatures"] != baseline["signatures"]:
            reject("E_HIA_ABI", "candidate and baseline are not ABI compatible", "adoption")
        snapshot = self._conditional_slot(args)
        abi = digest(metadata["signatures"])
        if self._slot_ledger is not None:
            current = self._slot_ledger.adopt(args, snapshot, evaluation, abi, self._native)
        else:
            current = self._reference_slot_adopt(args, snapshot, evaluation, abi)
        receipt = self.store.json({"schema": "hepta.hia.agent.adoption.v1", "context": args["context"],
            "target_slot": args["target_slot"], "previous": snapshot["current"], "current": current,
            "active_artifact": args["candidate_artifact"], "retained_baseline": evaluation["baseline_artifact"],
            "evaluation_receipt": args["evaluation_receipt"], "verification_receipts": args["verification_receipts"],
            "future_calls_only": True, "in_flight_versions_retained": True,
            "consumer_api": "acquire_slot -> invoke_lease -> release_slot"}, "adoption-receipt")
        return {"target_slot": args["target_slot"], "previous": snapshot["current"], "current": current,
                "active_artifact": args["candidate_artifact"], "adoption_receipt": receipt, "future_calls_only": True}

    def _reference_adoption_evaluation(self, evaluation, objective):
        if (not evaluation["report_complete"] or not evaluation["planned_workload_complete"]
                or not evaluation["termination_confirmed"] or evaluation["outcome"] not in
                ({"improved", "unchanged"} if objective["allow_unchanged"] else {"improved"})):
            reject("E_HIA_EVALUATION_REQUIRED", "evaluation did not meet the frozen correctness/performance acceptance", "adoption")

    def _reference_adoption_net_benefit(self, objective):
        if objective.get("require_net_benefit", False):
            reject("E_HIA_COST_INCOMPLETE", "full model/discovery/adoption/future-use cost is not established by this prefix; net-benefit requirement cannot pass", "adoption")

    def _reference_slot_adopt(self, args, snapshot, evaluation, abi):
        if snapshot["active_artifact"] is None:
            self.store.db.execute("INSERT INTO slots VALUES (?,?,?,?,?)",
                (args["target_slot"], args["context"]["id"], "0", "0", abi))
            self.store.db.execute("INSERT INTO versions VALUES (?,?,?)",
                (args["target_slot"], "0", wire(evaluation["baseline_artifact"]).decode()))
        else:
            current = self.store.db.execute("SELECT * FROM slots WHERE name=?", (args["target_slot"],)).fetchone()
            if current["abi_sha256"] != abi:
                reject("E_HIA_ABI", "candidate changes the live slot ABI", "adoption")
            active_data, _active_meta, _ = self._native(snapshot["active_artifact"])
            if sha256(active_data).hexdigest() != evaluation["baseline_artifact"]["sha256"]:
                reject("E_HIA_BASELINE", "evaluation baseline is not the currently active image", "adoption")
        generations = self.store.db.execute("SELECT generation FROM versions WHERE slot=?", (args["target_slot"],)).fetchall()
        generation = max(int(row["generation"]) for row in generations) + 1
        epoch = int(snapshot["current"]["epoch"]) + 1
        if max(generation, epoch) >= 1 << 64:
            reject("E_HIA_GENERATION_EXHAUSTED", "u64 generation or epoch space is exhausted", "adoption")
        current = {"generation": str(generation), "epoch": str(epoch)}
        self.store.db.execute("INSERT INTO versions VALUES (?,?,?)",
            (args["target_slot"], current["generation"], wire(args["candidate_artifact"]).decode()))
        self.store.db.execute("UPDATE slots SET generation=?,epoch=?,context_id=? WHERE name=?",
            (current["generation"], current["epoch"], args["context"]["id"], args["target_slot"]))
        return current

    def _hia_rollback(self, args):
        self._require_execution_profile("rollback")
        if self._selfhost_shared():
            reject("E_HIA_EXECUTION_PROFILE", "this selfhost scalar shared delivery profile does not enable rollback", "adoption")
        if self.producer is not None and self.producer.linker is not None:
            reject("E_HIA_SELFHOST_LIFECYCLE", "selfhost shared rollback requires separate qualification", "adoption")
        if self._slot_ledger is not None:
            self._slot_ledger.validate_u64(args["retained_generation"], "retained_generation")
        else:
            uint64(args["retained_generation"], "retained_generation")
        snapshot = self._conditional_slot(args)
        if self._slot_ledger is not None:
            current, artifact = self._slot_ledger.rollback(args, snapshot, self._native)
        else:
            current, artifact = self._reference_slot_rollback(args, snapshot)
        receipt = self.store.json({"schema": "hepta.hia.agent.rollback.v1", "context": args["context"],
            "target_slot": args["target_slot"], "previous": snapshot["current"], "current": current,
            "active_artifact": artifact, "reason": args["reason"], "future_calls_only": True,
            "past_effects_reversed": False, "in_flight_versions_retained": True}, "rollback-receipt")
        return {"target_slot": args["target_slot"], "previous": snapshot["current"], "current": current,
                "active_artifact": artifact, "rollback_receipt": receipt, "future_calls_only": True, "past_effects_reversed": False}

    def _reference_slot_rollback(self, args, snapshot):
        if snapshot["active_artifact"] is None:
            reject("E_HIA_SLOT", "slot has no retained generation", "adoption")
        row = self.store.db.execute("SELECT artifact FROM versions WHERE slot=? AND generation=?",
                                    (args["target_slot"], args["retained_generation"])).fetchone()
        if row is None:
            reject("E_HIA_GENERATION", "requested generation is not retained", "adoption")
        artifact = decode_data(row["artifact"])
        _data, metadata, _program = self._native(artifact)
        current_row = self.store.db.execute("SELECT * FROM slots WHERE name=?", (args["target_slot"],)).fetchone()
        if digest(metadata["signatures"]) != current_row["abi_sha256"]:
            reject("E_HIA_ABI", "retained generation is not ABI compatible", "adoption")
        epoch = int(snapshot["current"]["epoch"]) + 1
        if epoch >= 1 << 64:
            reject("E_HIA_GENERATION_EXHAUSTED", "u64 epoch space is exhausted", "adoption")
        current = {"generation": args["retained_generation"], "epoch": str(epoch)}
        self.store.db.execute("UPDATE slots SET generation=?,epoch=?,context_id=? WHERE name=?",
            (current["generation"], current["epoch"], args["context"]["id"], args["target_slot"]))
        return current, artifact

    def acquire_slot(self, target_slot):
        """Pin the observed active generation for a real future native call."""
        self._require_execution_profile("slot acquisition")
        with self.store.transaction():
            if self._slot_ledger is not None:
                return self._slot_ledger.acquire(target_slot, self._slot_snapshot, self._native)
            return self._reference_slot_acquire(target_slot)

    def _reference_slot_acquire(self, target_slot):
        snapshot = self._slot_snapshot(target_slot)
        if snapshot["active_artifact"] is None:
            reject("E_HIA_SLOT", "slot has no active generation")
        self._native(snapshot["active_artifact"])
        lease = {"id": "lease-" + uuid.uuid4().hex, "slot": target_slot,
            "generation": snapshot["current"]["generation"], "artifact": snapshot["active_artifact"]}
        self.store.db.execute("INSERT INTO leases VALUES (?,?,?,?,1)",
            (lease["id"], target_slot, lease["generation"], wire(lease["artifact"]).decode()))
        return lease

    def _lease(self, lease):
        if self._slot_ledger is not None:
            return self._slot_ledger.lease(lease)
        return self._reference_slot_lease(lease)

    def _reference_slot_lease(self, lease):
        keys(lease, ("id", "slot", "generation", "artifact"), label="generation lease")
        row = self.store.db.execute("SELECT * FROM leases WHERE id=?", (lease["id"],)).fetchone()
        if (row is None or row["active"] != 1 or row["slot"] != lease["slot"]
                or row["generation"] != lease["generation"] or decode_data(row["artifact"]) != lease["artifact"]):
            reject("E_HIA_LEASE", "lease is released, unknown or modified")
        # Use the retained row after admission. The caller can keep and mutate
        # its lease dictionary while a native child runs; neither returned
        # identities nor captured-buffer metadata may read that alias later.
        return {"id": row["id"], "slot": row["slot"], "generation": row["generation"],
                "artifact": decode_data(row["artifact"])}

    def invoke_lease(self, lease, function, arguments):
        self._require_execution_profile("lease invocation")
        from .hia_agent_runner import run_native_batch
        from .hia_agent_buffers import validate_arguments
        lease = self._lease(lease)
        data, metadata, _program = self._native(lease["artifact"])
        if metadata["output_kind"] != "shared":
            reject("E_HIA_ABI", "slot generation is not an executable shared image")
        signature = metadata["signatures"].get(function) if type(function) is str else None
        if signature is None:
            reject("E_HIA_ARGUMENTS", "call does not match the retained public ABI")
        # Freeze before validation: mutable caller dictionaries/lists must not
        # change between admission and the disposable child's invocation.
        arguments = decode_data(wire(list(arguments) if type(arguments) is tuple else arguments))
        validate_arguments(signature, arguments)
        context = self._context(metadata["context"])
        result = run_native_batch(data, metadata["signatures"], [{"function": function, "arguments": arguments}],
            timeout_ms=context["budget"]["max_native_wall_ms"],
            memory_bytes=uint64(context["budget"]["max_memory_bytes"], "max_memory_bytes"), capture_buffers=True)
        buffers = []
        for captured in result.pop("captured_buffers", []):
            data = captured.pop("data")
            buffers.append({**captured, "artifact": self.store.put(data, "invocation-buffer", {
                "lease": lease["id"], "generation": lease["generation"], "artifact": lease["artifact"],
                "function": function, "argument": captured["argument"], "termination_confirmed": True})})
        external = {"buffers": buffers} if signature.get("abi") else {}
        if result["status"] == "returned":
            observation = result["report"]["observations"][0]
            if observation["status"] == "returned":
                return {"status": "returned", "values": observation["values"], "generation": lease["generation"],
                        "artifact": lease["artifact"], "termination_confirmed": True, **external}
            return {"status": observation["status"], "generation": lease["generation"],
                    "artifact": lease["artifact"], "termination_confirmed": True, **external}
        return {"status": result["status"], "generation": lease["generation"], "artifact": lease["artifact"],
                "termination_confirmed": result["termination_confirmed"], **external}

    def release_slot(self, lease):
        with self.store.transaction():
            if self._slot_ledger is not None:
                return self._slot_ledger.release(lease)
            return self._reference_slot_release(lease)

    def _reference_slot_release(self, lease):
        lease = self._lease(lease)
        self.store.db.execute("UPDATE leases SET active=0 WHERE id=?", (lease["id"],))
        return {"released": True, "generation": lease["generation"], "artifact_retained": True}
