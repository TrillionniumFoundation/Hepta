"""Agent routing for an explicitly enabled NEW dual-borrow Q32 proof profile.

The constructor flag selects only this proof capability. Context, objective,
cost, build, evaluation, adoption and lease gates remain the service's own.
"""
from hashlib import sha256
from pathlib import Path
import tempfile

from .hia_agent_store import decode_data, digest, reject
from .hia_dual_q32_proof import METHOD, SERVICE_PROFILE, DOMAIN


def selected(service, profile):
    return (getattr(service, "dual_q32_proof", False) is True
            and "validation_dual_q32" in service.profiles
            and profile == service.profiles["validation_dual_q32"])


def require_scope(subject, claims, base_program):
    if subject.get("kind") != "native_artifact" or claims != ["lowering_refinement"] or base_program is not None:
        reject("E_HIA_PROOF_SCOPE",
               "dual Q32 validation requires its native subject, one lowering_refinement claim and no base program",
               "verification")


def profile_body(common, proof_schema, proved_meaning):
    from .hia_safe_core_dual_validation import ARTIFACT_PROFILE, LIMITS, SCHEMA
    return {
        **common, "schema": "hepta.hia.agent.dual-q32-validation-profile.v1",
        "method": METHOD, "service_profile": SERVICE_PROFILE, "artifact_profile": ARTIFACT_PROFILE,
        "raw_validation_schema": SCHEMA, "claims": ["lowering_refinement"],
        "subject_kind": "native_artifact", "output_kind": "shared", "base_program": None,
        "entry_abi": "exact readbuf,mutbuf -> u32; four raw ABI words; extent 88",
        "limits": dict(LIMITS), "proof_scope": DOMAIN, "producer_reemission_used": False,
        "explicit_administrator_selection_required": True, "explicit_validation_profile_required": True,
        "proof_result_schema": proof_schema, "proved_meaning": proved_meaning,
        "execution_authority_granted": False, "default_validation_profile_changed": False,
        "receipt_consumption": "exact retained Core/object/final bytes, every original SMT query and full result companion",
    }


def _check_queries(service, queries, validation):
    """Keep the dual six-field protocol separate from legacy scalar queries."""
    if (type(queries) is not list
            or validation is not None and type(validation) is not dict):
        reject("E_HIA_PROOF_SCOPE", "dual query inventory is invalid", "verification")
    reports = [] if validation is None else validation.get("obligations")
    if (type(reports) is not list or len(queries) != len(reports)
            or any(type(row) is not dict for row in reports)):
        reject("E_HIA_PROOF_SCOPE", "dual query/result inventory differs", "verification")
    fields = {"name", "sha256", "artifact", "result_name", "result_sha256", "result_artifact"}
    for query, row in zip(queries, reports):
        if type(query) is not dict or set(query) != fields:
            reject("E_HIA_PROOF_SCOPE", "dual query/result reference is invalid", "verification")
        data, _ = service.store.get(query["artifact"], kind="machine-validation-query")
        result_data, _ = service.store.get(
            query["result_artifact"], kind="dual-machine-validation-query-result")
        if (sha256(data).hexdigest() != query["sha256"]
                or query["sha256"] != row.get("query_sha256")
                or query["name"] != row.get("query_file")
                or query["result_name"] != query["name"] + ".result.json"
                or sha256(result_data).hexdigest() != query["result_sha256"]):
            reject("E_HIA_PROOF_SCOPE", "dual query/result original bytes differ", "verification")
        result_row = decode_data(result_data)
        if type(result_row) is not dict or result_row != row:
            reject("E_HIA_PROOF_SCOPE", "dual original companion differs from its full result row", "verification")


def run(service, args, program, context):
    from .hia_safe_core import ARTIFACT_OBLIGATIONS, SafeCoreRejected
    from .hia_safe_core_dual_source import dual_profile
    from .hia_safe_core_dual_validation import (
        ARTIFACT_PROFILE, checker_source_identity, validate_dual_q32_artifact,
    )
    if not selected(service, args["validation_profile"]):
        reject("E_HIA_PROOF_SCOPE", "dual Q32 proof was not explicitly selected", "verification")
    require_scope(args["subject"], args["claims"], args["base_program"])
    subject = args["subject"]
    built, final_bytes, object_bytes, retained = service._build_inputs(
        subject["build_receipt"], args["context"], subject["native_artifact"])
    if retained.sha256 != program.sha256:
        reject("E_HIA_RECEIPT_BINDING", "dual retained machine subject differs from requested Core", "verification")
    binding = service._native_refinement_binding(subject, built, program, object_bytes, final_bytes)
    identity = checker_source_identity()
    evidence = {
        "method": METHOD, "profile": ARTIFACT_PROFILE, "service_profile": SERVICE_PROFILE,
        "artifact_binding": binding, "source_identity": identity, "checker_sha256": digest(identity),
        "solver": None, "validation": None, "queries": [], "deadline_met": False,
    }

    def finish(status, reason=None):
        evidence["outcome"] = status
        if reason is not None:
            evidence["reason"] = reason
        return status, DOMAIN, evidence

    entries = binding["entry_symbols"]
    if (built["output_kind"] != "shared" or len(entries) != 1
            or binding["foreign_buffer_exports"] != [[entries[0], 88]]):
        return finish("unsupported", "dual Q32 requires one shared export with the exact extent-88 foreign manifest")
    manifest = ((entries[0], 88),)
    try:
        dual_profile(program, foreign_buffer_exports=manifest)
    except SafeCoreRejected as error:
        return finish("unsupported", str(error))
    remaining = min(60000, service._remaining_ms(context))
    if remaining < 100:
        return finish("unknown", "less than 100 ms remains in the original frozen verification context")
    status, reason = "unknown", None
    with tempfile.TemporaryDirectory(prefix="dual-q32-proof-", dir=service.store.root) as directory:
        query_directory = Path(directory) / "queries"
        try:
            evidence["validation"] = validate_dual_q32_artifact(
                program, object_bytes, final_bytes, foreign_buffer_exports=manifest,
                timeout_ms=remaining, query_directory=query_directory)
            status = "proved"
        except SafeCoreRejected as error:
            evidence["validation"] = error.validation
            violation_names = {name for name, expected in ARTIFACT_OBLIGATIONS if expected == "unsat"}
            if (type(error.counterexample) is dict and error.counterexample.get("obligation") in violation_names
                    and type(error.validation) is dict and error.validation.get("status") == "refuted"):
                status = "refuted"
                evidence["counterexample"] = error.counterexample
            reason = str(error)
        except ValueError as error:
            status, reason = "unsupported", str(error)
        validation = evidence["validation"]
        if validation is not None:
            evidence["solver"] = validation["solver"]
        for path in sorted(query_directory.glob("*.smt2")):
            data = path.read_bytes()
            result_path = path.with_name(path.name + ".result.json")
            result_data = result_path.read_bytes()
            evidence["queries"].append({
                "name": path.name, "sha256": sha256(data).hexdigest(),
                "artifact": service.store.put(data, "machine-validation-query"),
                "result_name": result_path.name, "result_sha256": sha256(result_data).hexdigest(),
                "result_artifact": service.store.put(result_data, "dual-machine-validation-query-result"),
            })
        _check_queries(service, evidence["queries"], validation)
    evidence["deadline_met"] = service._remaining_ms(context) > 0
    if not evidence["deadline_met"]:
        status, reason = "unknown", "the original context deadline expired before dual proof publication"
    return finish(status, reason)


def check_retained(service, evidence, subject, context, program):
    """Rebind actual retained bytes and query contents; do not rerun SMT."""
    from .hia_safe_core_dual_source import dual_profile
    from .hia_safe_core_elf import bind_final_artifact
    if not service.dual_q32_proof or subject.get("kind") != "native_artifact":
        reject("E_HIA_PROOF_SCOPE", "dual proof is not selected for this native subject", "verification")
    built, final_bytes, object_bytes, retained = service._build_inputs(
        subject["build_receipt"], context, subject["native_artifact"])
    binding = service._native_refinement_binding(subject, built, retained, object_bytes, final_bytes)
    if (evidence.get("method") != METHOD or program.sha256 != retained.sha256
            or evidence.get("artifact_binding") != binding):
        reject("E_HIA_PROOF_SCOPE", "dual evidence differs from retained Core/object/final bytes", "verification")
    validation = evidence.get("validation")
    if type(validation) is dict:
        entries = binding["entry_symbols"]
        if (built["output_kind"] != "shared" or len(entries) != 1
                or binding["foreign_buffer_exports"] != [[entries[0], 88]]):
            reject("E_HIA_PROOF_SCOPE", "retained dual manifest or output kind differs", "verification")
        try:
            fn, _ = dual_profile(retained, foreign_buffer_exports=((entries[0], 88),))
            image = bind_final_artifact(object_bytes, final_bytes, fn["name"])
        except ValueError as error:
            reject("E_HIA_PROOF_SCOPE", "retained dual Core/ELF profile differs: " + str(error), "verification")
        if (validation.get("image_binding") != image["binding"]
                or validation.get("core_schema") != retained.as_dict()["schema"]):
            reject("E_HIA_PROOF_SCOPE", "retained dual ELF binding or Core schema differs", "verification")
    _check_queries(service, evidence.get("queries"), validation)
