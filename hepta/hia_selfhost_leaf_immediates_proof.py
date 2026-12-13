"""Exact immediate-v2 proof receipts; v1 proofs grant no v2 authority."""
from .hia_agent_leaf_versions import LEAF_IMMEDIATES_V2
from .hia_agent_store import digest
from .hia_selfhost_leaf_proof import (
    CHECKER, PROPERTY, assumptions, claims, require, _consume_raw_validation)

METHOD = LEAF_IMMEDIATES_V2.method
SERVICE_PROFILE = LEAF_IMMEDIATES_V2.service_profile
DOMAIN = LEAF_IMMEDIATES_V2.domain
DELIVERY = LEAF_IMMEDIATES_V2.delivery
INSTRUCTION_PROFILE = LEAF_IMMEDIATES_V2.instruction_profile


def consume(status, subject, evidence):
    from .hia_safe_core import (LEAF_IMMEDIATE_ARTIFACT_PROFILE, ARTIFACT_PROPERTY,
        ARTIFACT_OBLIGATIONS, SCHEMA, LIMITS, UNPROVED_OBLIGATIONS,
        _checker_source_identity, _solver_identity)
    from .hia_safe_core_leaf_elf import LEAF_LAYOUT
    require(evidence.get("method") == METHOD and evidence.get("outcome") == status
            and evidence.get("profile") == LEAF_IMMEDIATE_ARTIFACT_PROFILE
            and evidence.get("service_profile") == SERVICE_PROFILE
            and evidence.get("delivery_profile") == DELIVERY,
            "selfhost scalar leaf checker conclusion or explicit profile differs")
    binding = evidence.get("artifact_binding")
    require(type(binding) is dict and binding.get("candidate_core_sha256") == subject["candidate_core_sha256"]
            and binding.get("native_artifact") == subject["native_artifact"]
            and binding.get("build_receipt") == subject["build_receipt"]
            and binding.get("final_image_sha256") == subject["native_artifact"]["sha256"]
            and type(binding.get("object_artifact")) is dict
            and binding["object_artifact"].get("sha256") == binding.get("object_sha256")
            and binding.get("delivery_profile") == DELIVERY
            and binding.get("artifact_layout") == LEAF_LAYOUT
            and binding.get("scalar_instruction_profile") == INSTRUCTION_PROFILE
            and type(binding.get("machine_plan_sha256")) is str
            and len(binding["machine_plan_sha256"]) == 64,
            "selfhost scalar leaf proof belongs to different retained build inputs")
    validation = evidence.get("validation")
    if validation is not None:
        require(type(validation) is dict and binding.get("output_kind") == "shared"
                and binding.get("foreign_buffer_exports") == []
                and type(binding.get("entry_symbols")) is list and len(binding["entry_symbols"]) == 1,
                "selfhost scalar leaf proof exceeds its shared single-entry scope")
    entry = None if validation is None else binding["entry_symbols"][0]
    raw_subject = None if validation is None else {"core_sha256": subject["candidate_core_sha256"], "input_sha256": binding.get("input_sha256"),
        "object_sha256": binding["object_sha256"], "final_image_sha256": binding["final_image_sha256"],
        "entry_symbol": entry, "foreign_buffer_exports": [], "artifact_layout": LEAF_LAYOUT,
        "scalar_instruction_profile": INSTRUCTION_PROFILE}
    return _consume_raw_validation(status, raw_subject, evidence, delivery_profile=DELIVERY)


def consume_execution_validation(validation, raw_subject, *, deadline_met):
    """Check the fresh child result's complete scope, without granting load authority.

    The execution owner must call the semantic checker on the supplied bytes in
    that same child before this consumer. Retained data never skips that call.
    """
    from .hia_safe_core_leaf_elf import LEAF_LAYOUT
    require(type(validation) is dict and type(raw_subject) is dict
            and set(raw_subject) == {"core_sha256", "input_sha256", "object_sha256",
                "final_image_sha256", "entry_symbol", "foreign_buffer_exports", "artifact_layout",
                "scalar_instruction_profile"}
            and raw_subject["foreign_buffer_exports"] == []
            and raw_subject["artifact_layout"] == LEAF_LAYOUT
            and raw_subject["scalar_instruction_profile"] == INSTRUCTION_PROFILE,
            "execution validation requires the closed selfhost scalar leaf subject")
    return _consume_raw_validation("proved", raw_subject, {
        "source_identity": validation.get("source_identity"),
        "checker_sha256": digest(validation.get("source_identity")),
        "solver": validation.get("solver"), "validation": validation, "deadline_met": deadline_met},
        delivery_profile=DELIVERY)


