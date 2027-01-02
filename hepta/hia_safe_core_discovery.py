"""Discover bounded machine checkers and any explicitly issued Agent profiles.

Without an issued Agent profile this describes only the library/checkout
checker. Discovery never invokes a solver, compiler, loader or native image.
"""
from __future__ import annotations

from .hia_safe_core import (
    ARTIFACT_OBLIGATIONS, ARTIFACT_PROPERTY, ASSUMPTIONS, PINNED_Z3_VERSION,
    SCALAR_CALL_ARTIFACT_PROFILE, SCALAR_CALL_LAYOUT, SCALAR_CALL_LIMITS,
    SCALAR_CALL_OPERATIONS, UNPROVED_OBLIGATIONS, WIDTHS_V2,
    _checker_source_identity,
)


def checked_shift_validation_description():
    """Describe the explicit all-input supplied-byte shift model, without running it."""
    from .hia_safe_core import (
        CHECKED_SHIFT_ARTIFACT_PROFILE, CHECKED_SHIFT_LAYOUT, CHECKED_SHIFT_LIMITS,
        CHECKED_SHIFT_OPERATIONS, CHECKED_SHIFT_CLAIMS,
    )
    return {
        "schema": "hepta.hia.safe-core.checked-shifts.discovery.v1",
        "artifact_profile": CHECKED_SHIFT_ARTIFACT_PROFILE,
        "available_via_hia_verify": False,
        "available_via_python_api": True,
        "available_via_source_tree_cli": True,
        "proof_receipt_consumable_via_hia_evaluate_or_hia_adopt": False,
        "execution_authority_granted": False,
        "whole_language_soundness_proved": False,
        "selection": {"profile_version": 2, "artifact_layout": CHECKED_SHIFT_LAYOUT},
        "scope": {
            "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
            "primitive_core_required": True, "functions": 1,
            "acyclic_cfg_required": True, "returns_per_function": 1,
            "value_types": sorted(WIDTHS_V2), "allowed_declared_effects": ["trap"],
            "operations": sorted(CHECKED_SHIFT_OPERATIONS),
            "terminators": ["ret", "trap", "jump", "branch"],
            "checked_shift_required": True,
            "count_rule": "unsigned complete count < operand width; otherwise first abort",
            "left_shift_result": "low operand-width bits; discarded high bits do not trap",
            "right_shift_result": "logical right shift",
            "machine_rule": "64-bit register SHL/SHR by CL[5:0]; no preceding guard is assumed",
            "zero_masked_count": "destination, CF and ZF are unchanged",
            "flags_consumable": ["CF", "ZF"],
            "other_flag_consumers": "rejected during complete-byte decoding, including unreachable bytes",
            "native_trap_observation": "nonreturning abort, without distinguishing HIA trap codes",
            "proved_subject": "complete exported invocation of exact supplied object/final shared ELF",
        },
        "limits": dict(CHECKED_SHIFT_LIMITS), "property": ARTIFACT_PROPERTY,
        "conditional_claims": dict(CHECKED_SHIFT_CLAIMS),
        "obligations": [{"name": name, "expected": expected}
                        for name, expected in ARTIFACT_OBLIGATIONS],
        "assumptions": list(ASSUMPTIONS),
        "unproved_obligations": [dict(row) for row in UNPROVED_OBLIGATIONS],
        "excluded": ["signed shifts", "borrowed or owned memory", "calls", "loops",
                     "recursive calls", "multiple results", "floating point", "SIMD", "concurrency"],
        "checker": {
            "name": "hepta.hia_safe_core.validate_safe_core_artifact",
            "source_identity": _checker_source_identity(), "producer_reemission_used": False,
            "required_solver": {"name": "Z3", "version": PINNED_Z3_VERSION},
        },
        "python_api": {
            "module": "hepta.hia_safe_core", "callable": "validate_safe_core_artifact",
            "positional_inputs": ["original_core", "object_bytes", "final_bytes"],
            "required_keyword_arguments": {"profile_version": 2,
                                           "artifact_layout": CHECKED_SHIFT_LAYOUT},
        },
        "source_tree_cli": {
            "requires_source_checkout": True,
            "argv_template": ["python3", "-B", "tools/check_hia_safe_core.py",
                "--source", "<source.core.json>", "--object", "<candidate.o>",
                "--image", "<candidate.so>", "--profile-version", "2",
                "--artifact-layout", CHECKED_SHIFT_LAYOUT, "--output", "<new-output-directory>"],
            "successful_status": "smt_validated_not_executed",
        },
        "optimized_direct_build_selection": "safe-core-checked-shifts",
        "structural_proof_implies_machine_support": False,
        "default_validation_profile_changed": False,
        "prefix_verified_accepted": False,
    }


def scalar_call_validation_description(*, agent_profile=None):
    """Return fresh, source-bound metadata; this is not a proof receipt."""
    result = {
        "schema": "hepta.hia.safe-core.scalar-calls.discovery.v1",
        "artifact_profile": SCALAR_CALL_ARTIFACT_PROFILE,
        "available_via_hia_verify": False,
        "available_via_python_api": True,
        "available_via_source_tree_cli": True,
        "proof_receipt_consumable_via_hia_evaluate_or_hia_adopt": False,
        "execution_authority_granted": False,
        "whole_language_soundness_proved": False,
        "selection": {"profile_version": 2, "artifact_layout": SCALAR_CALL_LAYOUT},
        "scope": {
            "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
            "primitive_core_required": True, "explicit_exported_entries": 1,
            "minimum_functions": 2, "all_functions_reachable": True,
            "acyclic_call_graph_required": True, "blocks_per_function": 1,
            "returns_per_function": 1, "value_types": sorted(WIDTHS_V2),
            "allowed_declared_effects": ["trap"],
            "operations": sorted(SCALAR_CALL_OPERATIONS | {"call"}),
            "terminators": ["ret", "trap"],
            "proved_subject": "complete exported invocation; no reusable external callee contract",
            "machine_layout": {
                "function_extents_exactly_partition_text": True,
                "unowned_inter_function_or_trailing_padding_supported": False,
                "machine_plan_admission_implies_artifact_admission": False,
                "alignment_value_alone_decides_artifact_admission": False,
                "checked_input": "actual supplied object/final function extents and complete text bytes",
                "alignment_rule": "A valid explicit alignment plan can emit padding outside function symbols; "
                    "that artifact is unsupported by this profile. Alignment 1 avoids alignment padding "
                    "but does not establish the other ELF or semantic obligations.",
            },
        },
        "limits": dict(SCALAR_CALL_LIMITS),
        "property": ARTIFACT_PROPERTY,
        "obligations": [{"name": name, "expected": expected}
                        for name, expected in ARTIFACT_OBLIGATIONS],
        "assumptions": list(ASSUMPTIONS),
        "unproved_obligations": [dict(row) for row in UNPROVED_OBLIGATIONS],
        "excluded": ["source branches", "loops", "recursive calls", "multiple results",
                     "borrowed or owned memory", "signed integers", "floating point",
                     "SIMD", "concurrency"],
        "checker": {
            "name": "hepta.hia_safe_core.validate_safe_core_artifact",
            "source_identity": _checker_source_identity(),
            "producer_reemission_used": False,
            "required_solver": {"name": "Z3", "version": PINNED_Z3_VERSION},
        },
        "python_api": {
            "module": "hepta.hia_safe_core", "callable": "validate_safe_core_artifact",
            "positional_inputs": ["original_core", "object_bytes", "final_bytes"],
            "required_keyword_arguments": {"profile_version": 2,
                                           "artifact_layout": SCALAR_CALL_LAYOUT},
            "inputs": "exact original primitive Core and supplied object/final ELF bytes",
        },
        "source_tree_cli": {
            "requires_source_checkout": True,
            "argv_template": ["python3", "-B", "tools/check_hia_safe_core.py",
                "--source", "<source.hepta>", "--object", "<candidate.o>",
                "--image", "<candidate.so>", "--profile-version", "2",
                "--artifact-layout", SCALAR_CALL_LAYOUT, "--output", "<new-output-directory>"],
            "successful_status": "smt_validated_not_executed",
        },
        "remaining_tool_integration": (
            "A distinct explicit Agent selection, true exported-entry binding and independent "
            "receipt consumer are still required. The existing hia_verify single-function "
            "profile and its receipt boundary remain unchanged."
        ),
    }
    if agent_profile is not None:
        from copy import deepcopy
        from .hia_scalar_call_proof import METHOD, SERVICE_PROFILE
        result.update(
            available_via_hia_verify=True,
            proof_receipt_consumable_via_hia_evaluate_or_hia_adopt=True,
            agent_method=METHOD, agent_service_profile=SERVICE_PROFILE,
            agent_validation_profile=deepcopy(agent_profile),
            hia_verify_selection={"validation_profile": deepcopy(agent_profile),
                                  "claims": ["lowering_refinement"],
                                  "subject_kind": "native_artifact", "base_program": None},
            receipt_consumption=("The issued exact native proof is independently consumed on replay, "
                "evaluation and adoption. A frozen objective must require lowering_refinement to demand "
                "that claim. Ordinary build, ownership, evaluation and slot gates remain necessary; "
                "the proof receipt alone grants no execution authority."),
            remaining_tool_integration=("Resources, loops, recursive calls, independently callable internal "
                "callee contracts and changed v8/v9 call-program equivalence remain outside this profile. "
                "The default single-function validation profile and default objective remain unchanged."),
        )
    return result


def borrowed_word64_validation_description(*, agent_profile=None):
    """Project the existing single-function v3 checker and explicit Agent selection.

    Discovery exposes a supported profile; only an issued profile reference can
    select it for an operation. Neither form is a proof or execution authority.
    """
    from copy import deepcopy
    from .hia_program_native import TARGET
    from .hia_word64_proof import CHECKER, METHOD, PROPERTY, SERVICE_PROFILE, profile_body
    declared = profile_body({})
    result = {
        "schema": "hepta.hia.safe-core.borrowed-word64.discovery.v1",
        "artifact_profile": declared["artifact_profile"],
        "target": TARGET,
        "available_via_hia_verify": False,
        "available_via_python_api": True,
        "available_via_source_tree_cli": True,
        "proof_receipt_consumable_via_hia_evaluate_or_hia_adopt": False,
        "execution_authority_granted": False,
        "whole_language_soundness_proved": False,
        "selection": {"profile_version": declared["profile_version"], "artifact_layout": None},
        "scope": {
            "core_schemas": deepcopy(declared["core_schemas"]),
            "primitive_core_required": declared["primitive_core_required"],
            "functions": declared["limits"]["functions"],
            "acyclic_cfg_required": True,
            "value_types": deepcopy(declared["value_types"]),
            "borrowed_types": deepcopy(declared["borrowed_types"]),
            "operations": deepcopy(declared["operations"]),
            "word_memory_operations": deepcopy(declared["word_memory_operations"]),
            "allowed_declared_effects": ["read", "write", "trap"],
            "terminators": ["ret", "trap", "jump", "branch"],
            "entry_abi": "SysV AMD64: at most six argument words; a borrowed range occupies pointer and length",
            "borrowed_result_abi": "exactly one u32 result; no returned pointer or owned resource",
            "foreign_origin": declared["foreign_origin"],
            "proved_subject": "complete invocation of the exact supplied object/final shared ELF and primitive v9 Core",
        },
        "limits": deepcopy(declared["limits"]),
        "property": PROPERTY,
        "conditional_word_claims": deepcopy(declared["conditional_word_claims"]),
        "obligations": deepcopy(declared["obligations"]),
        "assumptions": deepcopy(declared["assumptions"]),
        "unproved_obligations": deepcopy(declared["unproved_obligations"]),
        "excluded": ["owned memory", "calls", "multiple functions", "loops", "signed integers",
                     "floating point", "SIMD", "concurrency", "selfhost lowering",
                     "arbitrary caller pointer provenance or liveness"],
        "agent_integration": {
            "implemented": True, "method": METHOD, "service_profile": SERVICE_PROFILE,
            "profile_manifest_key": "validation_word64", "explicit_issued_selection_required": True,
            "default_validation_profile_changed": declared["default_validation_profile_changed"],
            "availability_source": "the selected service's issued profiles and profile_manifests",
        },
        "checker": {
            "name": CHECKER, "source_identity": _checker_source_identity(),
            "producer_reemission_used": declared["producer_reemission_used"],
            "required_solver": {"name": "Z3", "version": PINNED_Z3_VERSION},
        },
        "python_api": {
            "module": CHECKER.rsplit(".", 1)[0], "callable": CHECKER.rsplit(".", 1)[1],
            "positional_inputs": ["original_core", "object_bytes", "final_bytes"],
            "required_keyword_arguments": {"profile_version": declared["profile_version"]},
            "borrowed_input_keyword": "foreign_buffer_exports",
            "inputs": "exact primitive v9 Core and supplied object/final shared ELF; explicit foreign extent when borrowed",
        },
        "source_tree_cli": {
            "requires_source_checkout": True,
            "argv_template": ["python3", "-B", "tools/check_hia_safe_core.py",
                "--source", "<source.core.hepta>", "--object", "<candidate.o>",
                "--image", "<candidate.so>", "--profile-version", str(declared["profile_version"]),
                "--output", "<new-output-directory>"],
            "borrowed_arguments": ["--foreign-extent", "<explicit maximum caller buffer bytes>"],
            "successful_status": "smt_validated_not_executed",
        },
        "receipt_consumption": declared["receipt_consumption"],
        "remaining_scope": "Owned memory, calls, loops, selfhost lowering and universal hardware or language soundness remain outside this profile.",
    }
    if agent_profile is not None:
        result.update(
            available_via_hia_verify=True,
            proof_receipt_consumable_via_hia_evaluate_or_hia_adopt=True,
            agent_method=METHOD, agent_service_profile=SERVICE_PROFILE,
            agent_validation_profile=deepcopy(agent_profile),
            hia_verify_selection={"validation_profile": deepcopy(agent_profile),
                                  "claims": deepcopy(declared["claims"]),
                                  "subject_kind": declared["subject_kind"],
                                  "base_program": declared["base_program"]},
        )
    return result


def borrowed_word64_call_validation_description(*, agent_profile=None):
    """Describe the explicit bounded call checker from its own model declaration."""
    from copy import deepcopy
    from .hia_word64_proof import METHOD, CALL_SERVICE_PROFILE, call_profile_body
    declared = call_profile_body({})
    result = borrowed_word64_validation_description()
    result.update(
        schema="hepta.hia.safe-core.borrowed-word64-calls.discovery.v1",
        artifact_profile=declared["artifact_profile"],
        selection={"profile_version": declared["profile_version"],
                   "artifact_layout": declared["artifact_layout"]},
        limits=deepcopy(declared["limits"]),
        conditional_call_claims=deepcopy(declared["conditional_call_claims"]),
        receipt_consumption=declared["receipt_consumption"],
        proof_scope=declared["proof_scope"],
        excluded=["owned memory", "recursive calls", "branching function calls",
                  "loops", "returned borrowed values", "signed integers",
                  "floating point", "SIMD", "concurrency", "selfhost lowering",
                  "arbitrary caller pointer provenance or liveness"],
        remaining_scope="Owned memory, recursive or branching calls, loops, returned loans, selfhost lowering and universal hardware or language soundness remain outside this profile.",
    )
    result["scope"].update(
        functions=declared["limits"]["functions"], minimum_functions=2,
        operations=deepcopy(declared["operations"]),
        straight_line_functions_required=True, acyclic_call_graph_required=True,
        every_function_reachable_required=True, unchanged_borrowed_range_required=True,
        terminators=["ret", "trap"],
        callee_result_abi="one unsigned scalar result per packed private call",
        entry_selection=declared["entry_selection"],
        function_binding=declared["function_binding"],
        proved_subject="complete invocation of the exact supplied object/final shared ELF and primitive v9 Core with the explicit bounded borrowed call graph",
    )
    result["agent_integration"].update(
        service_profile=CALL_SERVICE_PROFILE,
        profile_manifest_key="validation_word64_calls",
    )

    result["python_api"].update(
        required_keyword_arguments=deepcopy(result["selection"]),
        borrowed_input_required=True,
        inputs="exact primitive v9 Core and supplied object/final shared ELF; exactly one explicitly selected entry and bounded foreign extent",
    )
    result["source_tree_cli"].update(
        argv_template=["python3", "-B", "tools/check_hia_safe_core.py",
            "--source", "<source.core.hepta>", "--object", "<candidate.o>",
            "--image", "<candidate.so>", "--profile-version", str(declared["profile_version"]),
            "--artifact-layout", declared["artifact_layout"],
            "--entry-symbol", "<explicit borrowed entry>",
            "--foreign-extent", "<explicit maximum caller buffer bytes>",
            "--output", "<new-output-directory>"],
        borrowed_arguments_required=True,
    )
    if agent_profile is not None:
        result.update(
            available_via_hia_verify=True,
            proof_receipt_consumable_via_hia_evaluate_or_hia_adopt=True,
            agent_method=METHOD, agent_service_profile=CALL_SERVICE_PROFILE,
            agent_validation_profile=deepcopy(agent_profile),
            hia_verify_selection={"validation_profile": deepcopy(agent_profile),
                                  "claims": deepcopy(declared["claims"]),
                                  "subject_kind": declared["subject_kind"],
                                  "base_program": declared["base_program"]},
        )
    return result
