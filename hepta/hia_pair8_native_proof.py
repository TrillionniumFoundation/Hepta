"""Proof contract for the explicitly selected static Pair8 build service."""
from __future__ import annotations
from .hia_agent_store import digest, reject, wire

METHOD = "independent_safe_core_machine_validation"
SERVICE = "hia.agent.pair8.checked-build.x86_64.v1"
DOMAIN = SERVICE + " verifies one pure primitive v9 function of two u32 arguments and one u32 result."
PROPERTY = ("For every pair of arguments, the independent Core and x86-64 models establish the return value, "
            "stack and saved-state preservation, memory bounds and termination of the supplied eight-byte entry. "
            "No loaded-image or execution claim is made.")


def require(ok, reason):
    if not ok:
        reject("E_HIA_PROOF_SCOPE", reason, "verification")


def validation_profile(installation):
    from .hia_safe_core import PAIR8_ARTIFACT_PROFILE
    return dict(schema="hepta.hia.agent.validation-profile.v1", implementation=installation,
                service_profile=SERVICE, method=METHOD, artifact_profile=PAIR8_ARTIFACT_PROFILE,
                required_claims=["core_admission", "behavior_equivalence", "lowering_refinement"],
                native_subject="native_artifact", output_kind="shared", execution_authority=False)


def consume(status, subject, evidence):
    """No other method, incomplete solver result or unbound native record is a Pair8 proof."""
    import z3
    from . import hia_safe_core as safe
    from .hia_safe_core_leaf_elf import PAIR8_LAYOUT
    from .hia_selfhost_leaf_proof import assumptions, claims

    require(status == evidence.get("outcome") == "proved" and evidence.get("method") == METHOD
            and evidence.get("service_profile") == SERVICE and evidence.get("profile") == safe.PAIR8_ARTIFACT_PROFILE
            and evidence.get("deadline_met") is True and "counterexample" not in evidence and "reason" not in evidence
            and subject["kind"] == "native_artifact" and subject["base_program"] is None,
            "Pair8 requires a complete independent final-image proof")
    binding = evidence["artifact_binding"]
    require(binding["candidate_core_sha256"] == subject["candidate_core_sha256"] == binding["input_sha256"]
            and binding["native_artifact"] == subject["native_artifact"]
            and binding["build_receipt"] == subject["build_receipt"]
            and binding["final_image_sha256"] == subject["native_artifact"]["sha256"]
            and binding["object_sha256"] == binding["object_artifact"]["sha256"]
            and binding["artifact_layout"] == PAIR8_LAYOUT and binding["foreign_buffer_exports"] == []
            and binding["output_kind"] == "shared", "different Pair8 build subject")
    entry, = binding["entry_symbols"]
    original = dict(core_sha256=subject["candidate_core_sha256"], input_sha256=binding["input_sha256"],
        object_sha256=binding["object_sha256"], final_image_sha256=binding["final_image_sha256"],
        entry_symbol=entry, foreign_buffer_exports=[], artifact_layout=PAIR8_LAYOUT)
    sources = safe._checker_source_identity()
    solver = safe._solver_identity(z3)
    validation = evidence["validation"]
    checker = dict(name="hepta.hia_safe_core.validate_safe_core_artifact", source_identity=sources,
                   solver=solver, producer_reemission_used=False)
    scope = dict(schema=safe.SCHEMA, profile=safe.PAIR8_ARTIFACT_PROFILE, ok=True, complete=True,
        status="smt_validated", artifact_input_profile=safe.PAIR8_ARTIFACT_PROFILE,
        validation_mode="independent_supplied_bytes", subject=original, property=safe.ARTIFACT_PROPERTY,
        checker=checker, unproved_obligations=safe.UNPROVED_OBLIGATIONS, core_sha256=original["core_sha256"],
        input_sha256=original["input_sha256"], core_schema="hepta.hia.program.v9",
        backend_implementation_sha256=None, source_identity=sources, solver=solver, function=entry,
        foreign_buffer_exports=[], claims=claims(), assumptions=assumptions(), limits=safe.LIMITS)
    require(evidence["source_identity"] == sources and evidence["checker_sha256"] == digest(sources)
            and solver == evidence["solver"] and wire({k: validation[k] for k in scope}) == wire(scope),
            "Pair8 checker, solver or proof scope differs")
    image = validation["image_binding"]
    require(image["object_sha256"] == original["object_sha256"]
            and image["final_image_sha256"] == original["final_image_sha256"]
            and image["entry_symbol"] == entry and image["layout"] == PAIR8_LAYOUT
            and image["dynamic_imports"] == image["relocations"] == [],
            "different Pair8 ELF binding")
    rows, queries = validation["obligations"], evidence["queries"]
    require(len(rows) == len(queries) == len(safe.ARTIFACT_OBLIGATIONS), "incomplete Pair8 proof")
    for index, (name, answer) in enumerate(safe.ARTIFACT_OBLIGATIONS):
        row, query = rows[index], queries[index]
        require(row["name"] == name and row["result"] == row["expected"] == answer
                and row["reason_unknown"] is None and row["query_file"] == query["name"] == f"{index:02}-{name}.smt2"
                and row["query_sha256"] == query["sha256"] == query["artifact"]["sha256"],
                "changed Pair8 proof query")
    return METHOD
