"""Bind one actual ordinary native admission to the counted proof input.

The original selected owner observes exactly one successful verify_program
entry. Only afterwards is the existing reference trace prepared independently.
The latter is an additional premise, never a fallback for native refusal. This
finite binding does not prove the native checker's implementation soundness.
"""
from __future__ import annotations

from tools.hia_capability_trace import canonical, identity, require, selected_reference_checker
from tools import hia_counted_call_cfg as counted

SCHEMA = "hepta.hia.native-counted-admission.v1"
PROFILE = "native-core-v8-counted-call-cfg-entry-binding-v1"
OWNER_PROFILE = "hepta.hia.program.arm64-scalar-hia-lowering-object.v2"


def bind_trace(admission, trace):
    """Check exact input equality; this data comparison grants no authority."""
    require(type(admission) is dict and admission.get("schema") == SCHEMA
            and admission.get("profile") == PROFILE,
            "native counted admission profile differs")
    raw = admission["raw_core_text"].encode("utf-8")
    canonical_raw = admission["canonical_core_text"].encode("utf-8")
    require(admission["raw_core"] == identity(raw)
            and admission["canonical_core"] == identity(canonical_raw),
            "native counted input identity differs")
    observation = admission["native_admission_observation"]
    require(observation["native_entry_completed"] is True
            and type(observation["return_status"]) is int
            and observation["return_status"] == 0
            and observation["canonical_bytes"] == len(canonical_raw)
            and observation["canonical_core_sha256"] == identity(canonical_raw)["sha256"],
            "native admission did not accept this canonical input")
    require(trace["source"] == identity(raw) and trace["raw_core_text"].encode("utf-8") == raw,
            "counted proof has another original input")
    resource = trace["resource_trace"]
    require(resource["raw_core_text"].encode("utf-8") == raw
            and resource["canonical_core_text"].encode("utf-8") == canonical_raw,
            "counted proof has another canonical Core")
    return {"raw_core": identity(raw), "canonical_core": identity(canonical_raw),
            "counted_trace": identity(canonical(trace).encode("utf-8")),
            "exact_original_and_canonical_bytes_equal": True,
            "receipt_authorizes_execution": False}


def capture(raw, selection):
    """Use the ordinary selected Core route before preparing any proof trace."""
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "bounded exact Core bytes required")
    require(type(selection) is tuple and len(selection) == 7
            and selection[0] == OWNER_PROFILE,
            "explicit original three-owner selection required")
    # Refuse ambient selections and another request's scope; do not replace it.
    core = selected_reference_checker()
    from hepta import hia_native_helpers as helpers
    with helpers.native_helpers_scope(core_arm64_object_owner=selection):
        owners = helpers.require_core_arm64_composition(selection)
        checkpoint = helpers.begin_core_arm64_admission()
        checked = core.verify_program(raw)
        require(checked.structured_bytes is None, "primitive original Core required")
        canonical_raw = checked.canonical_bytes
        observation = helpers.core_arm64_admission_observation(canonical_raw, checkpoint)
        require(observation["owner_binding"] == owners,
                "native admission owner changed during the ordinary entry")
    # A failure above propagates before this independent reference preparation.
    trace = counted.capture(raw)
    admission = {"schema": SCHEMA, "profile": PROFILE,
        "ordinary_checker": "hepta.hia_program.verify_program",
        "raw_core_text": raw.decode("utf-8"), "raw_core": identity(raw),
        "canonical_core_text": canonical_raw.decode("utf-8"),
        "canonical_core": identity(canonical_raw),
        "native_admission_observation": observation,
        "native_refusal_falls_back_to_reference": False,
        "native_checker_general_refinement_proved": False,
        "kernel_checked": False, "receipt_authorizes_execution": False,
        "lowering_container_or_arm_target_executed": False}
    admission["proof_input_binding"] = bind_trace(admission, trace)
    return trace, admission
