"""Consume explicit v9 word64 proofs for exact retained Agent build inputs.

This module selects the existing independent Safe Core profile3 model. It
neither emits code nor grants loading authority. The service re-admits the
original Core, frozen workload/foreign origin, object, final ELF and queries
before each receipt consumption.
"""
from __future__ import annotations

from copy import deepcopy
import importlib

from .hia_agent_store import digest, reject

METHOD = "independent_borrowed_word64_supplied_elf_validation"
SERVICE_PROFILE = "hia.agent.safe-core.borrowed-word64-supplied-elf.x86_64.v1"
CALL_SERVICE_PROFILE = "hia.agent.safe-core.borrowed-word64-calls-supplied-elf.x86_64.v1"
CALL_DOMAIN = (
    CALL_SERVICE_PROFILE + ": exact retained primitive v9 Core/object/final shared ELF; "
    "two to four reachable straight-line functions with one unchanged explicitly frozen "
    "borrowed range and at most six SysV argument words per call. All-input "
    "return/abort/caller-byte refinement, complete word bounds, per-callee permissions, "
    "packed loan transfer and saved state under the independent model assumptions."
)
CHECKER = "hepta.hia_safe_core.validate_safe_core_artifact"
DOMAIN = (
    SERVICE_PROFILE + ": exact retained primitive v9 Core/object/final shared ELF; "
    "one unsigned acyclic function with zero or one explicitly frozen borrowed range "
    "and at most six SysV argument words. All-input return/abort/caller-byte refinement, "
    "memory bounds, saved state and model termination under the original caller, "
    "loader, independent model and solver assumptions."
)
PROPERTY = (
    "For every modeled input to this exact retained final ELF, the independent v9 "
    "Core/x86/ELF models preserve return/abort and caller bytes, including eight-byte "
    "little/big-endian and unaligned accesses, complete bounds checks and preceding "
    "writes on abort. Owned memory, selfhost lowering, arbitrary caller pointers, "
    "the complete hardware ISA and the whole language remain unproved."
)


def _require(condition, message):
    if not condition:
        reject("E_HIA_PROOF_SCOPE", message, "verification")


def frozen_origin(store, context):
    """Rebind the actual immutable workload and its issued context, not request fields."""
    from .hia_agent_buffers import export_manifest
    from .hia_agent_contract import WORKLOAD_SCHEMA, validate
    original = {key: value for key, value in context.items() if key != "ref"}
    _require(digest(original) == context["ref"]["sha256"],
             "word64 origin differs from the original context bytes")
    workload, _ = store.get_json(context["workload"])
    validate(workload, WORKLOAD_SCHEMA, "word64.workload")
    manifest = [list(pair) for pair in export_manifest(workload)]
    _require(context.get("foreign_buffer_exports") == manifest,
             "word64 foreign origin differs from the retained workload")
    return {"context": deepcopy(context["ref"]), "workload": deepcopy(context["workload"]),
            "foreign_buffer_exports": manifest}


def profile_body(common):
    """Project the original checker declaration; do not maintain another opcode inventory."""
    from .hia_safe_core import (
        ARTIFACT_PROFILE_V3, LIMITS, OPERATIONS_V3, WIDTHS_V2, LOANS,
        WORD_MEMORY, WORD_MEMORY_CLAIMS, ARTIFACT_OBLIGATIONS, ASSUMPTIONS,
        UNPROVED_OBLIGATIONS,
    )
    return {**common, "schema": "hepta.hia.agent.word64-validation-profile.v1",
        "method": METHOD, "service_profile": SERVICE_PROFILE,
        "artifact_profile": ARTIFACT_PROFILE_V3, "profile_version": 3,
        "claims": ["lowering_refinement"], "subject_kind": "native_artifact",
        "output_kind": "shared", "base_program": None,
        "core_schemas": ["hepta.hia.program.v9"], "primitive_core_required": True,
        "value_types": sorted(WIDTHS_V2), "borrowed_types": sorted(LOANS),
        "operations": sorted(OPERATIONS_V3), "word_memory_operations": sorted(WORD_MEMORY),
        "limits": dict(LIMITS), "proof_scope": DOMAIN,
        "foreign_origin": "exact original workload.v1/v2 and context; no implicit range or caller pointer",
        "conditional_word_claims": dict(WORD_MEMORY_CLAIMS),
        "obligations": [{"name": name, "expected": expected} for name, expected in ARTIFACT_OBLIGATIONS],
        "assumptions": list(ASSUMPTIONS),
        "unproved_obligations": [dict(row) for row in UNPROVED_OBLIGATIONS],
        "producer_reemission_used": False, "execution_authority_granted": False,
        "default_validation_profile_changed": False,
        "receipt_consumption": "exact retained Core, origin, object, final bytes and queries; same explicit profile on replay, evaluation and adoption"}


def call_profile_body(common):
    """Project the same independently checked call model into an issued Agent profile."""
    from .hia_safe_core import (
        WORD64_CALL_ARTIFACT_PROFILE, WORD64_CALL_LAYOUT, WORD64_CALL_LIMITS,
        WORD64_CALL_CLAIMS, OPERATIONS_V3,
    )
    body = profile_body(common)
    body.update(schema="hepta.hia.agent.word64-call-validation-profile.v1",
        service_profile=CALL_SERVICE_PROFILE,
        artifact_profile=WORD64_CALL_ARTIFACT_PROFILE,
        artifact_layout=WORD64_CALL_LAYOUT, operations=sorted(OPERATIONS_V3 | {"call"}),
        limits=dict(WORD64_CALL_LIMITS), conditional_call_claims=dict(WORD64_CALL_CLAIMS),
        proof_scope=CALL_DOMAIN,
        entry_selection="the one exact entry in the issued workload's foreign manifest",
        function_binding="all source functions/signatures/effects and actual ELF-decoded complete text ranges",
        receipt_consumption="same explicit issued call profile; recompute source call graph and actual ELF bindings without repeating SMT")
    return body


def contract_description():
    return {"method": METHOD, "profile": CALL_SERVICE_PROFILE, "domain": CALL_DOMAIN,
        "explicit_validation_profile_required": True, "retained_object_required": True,
        "frozen_foreign_origin_required": True, "profile_version": 3,
        "core_schemas": ["hepta.hia.program.v9"], "producer_reemission_used": False,
        "whole_language_refinement": False, "proof_grants_execution_or_adoption": False}


def selected_domain(service_profile):
    _require(service_profile in (SERVICE_PROFILE, CALL_SERVICE_PROFILE),
             "word64 service profile is not a declared selection")
    return CALL_DOMAIN if service_profile == CALL_SERVICE_PROFILE else DOMAIN


def consume(status, subject, evidence):
    # The service separately binds this descriptor to the exact issued request
    # profile before receipt consumption, evaluation or adoption.
    calls = evidence.get("service_profile") == CALL_SERVICE_PROFILE
    return _consume(status, subject, evidence, calls=calls)


def _consume(status, subject, evidence, *, calls):
    from .hia_safe_core import (
        ARTIFACT_PROFILE_V3, ARTIFACT_PROPERTY, ARTIFACT_OBLIGATIONS,
        ASSUMPTIONS, CLAIMS, WORD_MEMORY_CLAIMS, LIMITS, SCHEMA,
        UNPROVED_OBLIGATIONS, _checker_source_identity, _solver_identity,
        WORD64_CALL_ARTIFACT_PROFILE, WORD64_CALL_LAYOUT, WORD64_CALL_LIMITS,
        WORD64_CALL_CLAIMS,
    )
    artifact_profile = WORD64_CALL_ARTIFACT_PROFILE if calls else ARTIFACT_PROFILE_V3
    service_profile = CALL_SERVICE_PROFILE if calls else SERVICE_PROFILE
    limits = WORD64_CALL_LIMITS if calls else LIMITS
    _require(evidence.get("method") == METHOD and evidence.get("outcome") == status
             and evidence.get("profile") == artifact_profile
             and evidence.get("service_profile") == service_profile,
             "word64 checker conclusion or explicit profile differs")
    binding = evidence.get("artifact_binding")
    _require(type(binding) is dict and set(binding) == {
        "candidate_core_sha256", "input_sha256", "native_artifact", "build_receipt",
        "object_artifact", "object_sha256", "final_image_sha256", "output_kind",
        "entry_symbols", "foreign_buffer_exports", "core_schema", "profile_version",
        "foreign_buffer_context", "foreign_buffer_workload"} | ({"artifact_layout", "function_symbols"} if calls else set())
        and binding.get("candidate_core_sha256") == subject["candidate_core_sha256"]
        and binding.get("native_artifact") == subject["native_artifact"]
        and binding.get("build_receipt") == subject["build_receipt"]
        and binding.get("final_image_sha256") == subject["native_artifact"]["sha256"]
        and type(binding.get("object_artifact")) is dict
        and binding["object_artifact"].get("sha256") == binding.get("object_sha256")
        and type(binding.get("profile_version")) is int and binding["profile_version"] == 3
        and binding.get("foreign_buffer_context") == subject["context"]
        and type(binding.get("foreign_buffer_workload")) is dict
        and set(binding["foreign_buffer_workload"]) == {"id", "sha256", "uri"},
        "word64 evidence belongs to different retained native inputs or frozen origin")
    identity = _checker_source_identity()
    _require(evidence.get("source_identity") == identity
             and evidence.get("checker_sha256") == digest(identity),
             "word64 checker source identity differs")
    validation = evidence.get("validation")
    if validation is None:
        _require(status in {"unknown", "unsupported"} and type(evidence.get("reason")) is str
                 and evidence.get("solver") is None,
                 "absent word64 validation cannot prove or refute refinement")
        return METHOD
    entries, manifest = binding.get("entry_symbols"), binding.get("foreign_buffer_exports")
    _require(type(validation) is dict and binding.get("output_kind") == "shared"
             and binding.get("core_schema") == "hepta.hia.program.v9"
             and type(entries) is list and len(entries) == 1 and type(entries[0]) is str
             and type(manifest) is list and len(manifest) <= limits["borrowed_ranges"]
             and all(type(row) is list and len(row) == 2 and row[0] == entries[0]
                     and type(row[1]) is int and 1 <= row[1] <= limits["foreign_extent"]
                     for row in manifest),
             "word64 evidence exceeds its v9 shared single-entry or borrowed-range scope")
    entry = entries[0]
    if calls:
        functions = binding.get("function_symbols")
        _require(binding.get("artifact_layout") == WORD64_CALL_LAYOUT
                 and type(functions) is list and 2 <= len(functions) <= limits["functions"]
                 and all(type(name) is str for name in functions)
                 and len(set(functions)) == len(functions) and entry in functions
                 and len(manifest) == 1,
                 "word64 calls require their complete finite source and explicit foreign entry")
        model = validation.get("word64_call_profile")
        _require(type(model) is dict and model.get("entry") == entry
                 and model.get("functions") == functions
                 and set(model.get("signatures", {})) == set(functions)
                 and set(model.get("call_graph", {})) == set(functions),
                 "word64 call model differs from the exact function/signature binding")
    else:
        _require("word64_call_profile" not in validation,
                 "single-function word64 evidence cannot carry a call-model selection")
    raw_subject = {
        "core_sha256": subject["candidate_core_sha256"], "input_sha256": binding["input_sha256"],
        "object_sha256": binding["object_sha256"], "final_image_sha256": binding["final_image_sha256"],
        "entry_symbol": entry, "foreign_buffer_exports": manifest,
    }
    if calls:
        raw_subject["artifact_layout"] = WORD64_CALL_LAYOUT
    solver = evidence.get("solver")
    try:
        actual_solver = _solver_identity(importlib.import_module("z3"))
    except Exception:
        _require(False, "the word64 solver identity cannot be re-established")
    _require(solver == actual_solver and validation.get("solver") == solver,
             "word64 solver binding or native library differs")
    checker = {"name": CHECKER, "source_identity": identity, "solver": solver,
               "producer_reemission_used": False}
    _require(validation.get("schema") == SCHEMA
             and validation.get("profile") == artifact_profile
             and validation.get("artifact_input_profile") == artifact_profile
             and validation.get("validation_mode") == "independent_supplied_bytes"
             and validation.get("subject") == raw_subject
             and validation.get("property") == ARTIFACT_PROPERTY
             and validation.get("core_sha256") == raw_subject["core_sha256"]
             and validation.get("input_sha256") == raw_subject["input_sha256"]
             and validation.get("core_schema") == "hepta.hia.program.v9"
             and validation.get("function") == entry
             and validation.get("foreign_buffer_exports") == manifest
             and validation.get("backend_implementation_sha256") is None
             and validation.get("source_identity") == identity and validation.get("checker") == checker
             and validation.get("assumptions") == ASSUMPTIONS
             and validation.get("limits") == limits
             and validation.get("unproved_obligations") == UNPROVED_OBLIGATIONS,
             "raw word64 scope, original foreign manifest or exact input identity differs")
    image = validation.get("image_binding")
    _require(type(image) is dict and image.get("object_sha256") == raw_subject["object_sha256"]
             and image.get("final_image_sha256") == raw_subject["final_image_sha256"]
             and image.get("entry_symbol") == entry,
             "word64 complete object/final binding differs")
    rows = validation.get("obligations")
    _require(type(rows) is list and 0 <= len(rows) <= len(ARTIFACT_OBLIGATIONS)
             and all(type(row) is dict for row in rows)
             and tuple((row.get("name"), row.get("expected")) for row in rows) == ARTIFACT_OBLIGATIONS[:len(rows)],
             "word64 obligation order, names or expected outcomes differ")
    _require(all(type(row.get("query_sha256")) is str and len(row["query_sha256"]) == 64
                 and row.get("query_file") == f"{index:02d}-{row['name']}.smt2"
                 for index, row in enumerate(rows)), "word64 queries lack retained identities")
    if status == "proved":
        _require(evidence.get("deadline_met") is True and "counterexample" not in evidence
                 and validation.get("ok") is True and validation.get("complete") is True
                 and validation.get("status") == "smt_validated"
                 and validation.get("claims") == {**CLAIMS, **WORD_MEMORY_CLAIMS,
                     **(WORD64_CALL_CLAIMS if calls else {})}
                 and len(rows) == len(ARTIFACT_OBLIGATIONS)
                 and all(row.get("result") == row["expected"] for row in rows),
                 "incomplete, late or failing word64 obligations cannot establish refinement")
    elif status == "refuted":
        counterexample = evidence.get("counterexample")
        _require(evidence.get("deadline_met") is True and validation.get("ok") is False
                 and validation.get("complete") is False and validation.get("status") == "refuted"
                 and validation.get("claims") == {} and len(rows) >= 2
                 and all(row.get("result") == row["expected"] for row in rows[:-1])
                 and rows[-1].get("result") == "sat" and rows[-1]["expected"] == "unsat"
                 and type(counterexample) is dict and counterexample.get("obligation") == rows[-1]["name"]
                 and type(counterexample.get("abi_words")) is list
                 and type(counterexample.get("initial_rsp")) is int,
                 "word64 refutation lacks the actual violation counterexample")
    else:
        _require(status == "unknown" and type(evidence.get("reason")) is str
                 and (evidence.get("deadline_met") is False
                      or validation.get("complete") is False and validation.get("ok") is False
                         and validation.get("status") == "unknown"),
                 "word64 failure cannot be upgraded to a completed proof")
    return METHOD
