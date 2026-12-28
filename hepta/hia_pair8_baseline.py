"""Optional static preflight for a frozen ordinary baseline and a specialist Pair8 candidate.

Only the original stores and pinned, issued operations are consumed. No images
are loaded, no evaluation receipt is manufactured and no slot is changed.
"""
from __future__ import annotations

from contextlib import closing
import re
import tempfile

from .hia_agent_contract import validate
from .hia_agent_store import canonical_digest, decode_data, digest, wire
from .hia_assurance_profile import release_objective
from .hia_pair8_package import _require
from .hia_pair8_release import _original_core, _read_snapshot, _release_scope
from .hia_proof_contract import SCALAR_V9_PROFILE, SCALAR_V9_SERVICE


def selected(args):
    prefix = getattr(args, "baseline_request_prefix", None)
    pins = [getattr(args, "expected_baseline_"+name+"_sha256", None)
            for name in ("equivalence", "build", "refinement")]
    if prefix is None and all(pin is None for pin in pins):
        return False
    _require(getattr(args, "recheck_native_build_root", None) is not None
             and getattr(args, "new_native_build_root", None) is None
             and type(prefix) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,170}", prefix)
             and all(canonical_digest(pin) for pin in pins) and len(set(pins)) == 3,
             "baseline preflight requires the retained build, the original Worker prefix and all three pins")
    return True


def _inputs(service, context):
    """Compare content across the two disjoint artifact namespaces."""
    _require(context.get("baseline_program") is not None and context["foreign_buffer_exports"] == []
             and context["context_is_execution_authority"] is False and context["resource_reservation_held"] is False
             and "acceptance_profile" not in context and not service._checked_execution(), "wrong baseline context")
    db, ref = service.store.db, context["ref"]
    attempts, = db.execute("SELECT attempts FROM contexts WHERE id=?", (ref["id"],)).fetchone()
    usage, = db.execute("SELECT used_native_ns,owner FROM execution_budgets WHERE context_id=?", (ref["id"],))
    _require(attempts == 2 and tuple(usage) == ("0", None)
             and db.execute("SELECT 1 FROM slots WHERE context_id=? LIMIT 1", (ref["id"],)).fetchone() is None,
             "changed baseline attempts, used native budget or existing slot")
    budget = dict(context["budget"])
    cost = budget.pop("cost_policy")
    values = {}
    for label, ref in (("baseline", context["baseline_program"]), ("workload", context["workload"]),
                       ("objective", context["objective"]), ("cost", cost)):
        raw, metadata = service.store.get(ref, kind="input")
        _require(metadata == {}, "unexpected baseline input metadata")
        values[label] = raw
    _require(values["objective"] == wire(release_objective()), "missing checked-release claims")
    return dict(**values, budget=wire(budget))


def _ordinary(service, args, specialist, namespace):
    doc, db, profiles = specialist.document, service.store.db, service.profiles
    prefix = args.baseline_request_prefix
    journal = {}
    scope = _release_scope(service)
    _require(wire({k: specialist.approval[k] for k in scope}) == wire(scope), "ordinary release selection changed")

    def step(tool, name, **arguments):
        key = prefix+"/"+name
        request = dict(**arguments, request_key=key, catalog_sha256=service.catalog_sha256)
        owner = digest(dict(tool=tool, key=key))
        row, = db.execute("SELECT digest,tool,state,response FROM requests WHERE key=?", (owner,))
        message = decode_data(row["response"])
        validate(request, service.tools[tool]["inputSchema"], "ordinary baseline request")
        validate(message, service.tools[tool]["outputSchema"], "ordinary baseline result")
        _require(row["digest"] == digest(service._journal_request_binding(tool, request))
                 and row["tool"] == tool and row["state"] == "completed"
                 and message["status"] == "completed" and message["request_id"] == "r-"+row["digest"]
                 and row["response"] == wire(message).decode(), "changed ordinary baseline journal")
        if tool == "hia_verify":
            _require(message["result"]["adopted"] is False, "incorrect baseline verification status")
            service._replay_verification(message, request)
        journal[name] = digest(message)
        return message["result"]

    core = _original_core(service, prefix+"/equivalence", args.expected_baseline_equivalence_sha256, doc)
    journal["equivalence"] = service.store.observed["verification"]
    row, = db.execute("SELECT id,uri,sha256 FROM artifacts WHERE kind='verification-receipt' AND sha256=? LIMIT 2",
                      (core["receipt_sha256"],))
    record, _ = service.store.get_json(dict(row), kind="verification-receipt")
    context = record["context"]
    ctx = service._context(context)
    inputs = _inputs(service, ctx)
    _require(inputs["baseline"].hex() == doc["subjects"]["base"]
             and ctx["baseline_core_sha256"] == doc["subject_sha256"]["base"]
             and context["sha256"] == core["context_sha256"], "different frozen baseline program")
    frozen = step("hia_context", "context", **{name:ctx[name] for name in (
        "compiler_profile", "target_profile", "workload", "objective", "baseline_program", "budget")})
    row, = db.execute("SELECT artifact FROM contexts WHERE id=?", (context["id"],))
    _require(frozen["context"] == context and frozen["manifest"]["sha256"] == context["sha256"]
             and row["artifact"] == wire(frozen["manifest"]).decode()
             and frozen["compiler_profile"] == profiles["compiler"] and frozen["target_profile"] == profiles["target"]
             and frozen["sampled_at"] == ctx["sampled_at"] and frozen["context_is_execution_authority"] is False
             and frozen["resource_reservation_held"] is False, "different ordinary context")
    for name, field in (("base","base_program"), ("candidate","candidate")):
        key = digest(dict(sha256=doc["subject_sha256"][name],kind="input",metadata={}))
        source, = db.execute("SELECT id,uri,sha256 FROM artifacts WHERE content_key=?", (key,))
        _require(service.store.get(dict(source),kind="input") == (bytes.fromhex(doc["subjects"][name]),{}),
                 "different original baseline input")
        result = step("hia_candidate", "admit-"+name, context=context,
                      change=dict(kind="import",format="core-json",source=dict(source)))
        _require(result["candidate"] == record[field] and result["core_admitted"] is True
                 and result["adopted"] is False, "different admitted candidate")
        service.store.get_json(result["diagnostics"],kind="candidate-diagnostics")
    baseline = record["base_program"]
    admission = step("hia_verify", "admission", context=context, candidate=baseline, base_program=None,
                     validation_profile=profiles["validation"],subject=dict(kind="core"),claims=["core_admission"])
    admission_ref = admission["verification_receipt"]
    _require(admission["checks"][0]["status"] == "proved", "unproved baseline admission")
    built = step("hia_emit", "build", context=context, candidate=baseline, verification_receipts=[admission_ref],
                 backend_profile=profiles["backend"], output_kind="shared",
                 codegen=dict(kind="canonical",lowering_profile=profiles["lowering"]))
    receipt, image = built["build_receipt"], built["native_artifact"]
    _require(receipt["sha256"] == args.expected_baseline_build_sha256
             and built["candidate"] == baseline and built["codegen_backend"] == "hia-direct"
             and built["target_profile"] == profiles["target"] and built["backend_profile"] == profiles["backend"]
             and built["native_execution_observed"] is False and built["adopted"] is False,
             "different baseline build or candidate")
    subject = dict(kind="native_artifact",backend_profile=profiles["backend"],build_receipt=receipt,native_artifact=image)
    proof = step("hia_verify", "refinement", context=context, candidate=baseline, base_program=None,
                 validation_profile=profiles[SCALAR_V9_PROFILE],subject=subject,claims=["lowering_refinement"])
    checked = proof["verification_receipt"]
    check, = proof["checks"]
    _require(checked["sha256"] == args.expected_baseline_refinement_sha256 and check["status"] == "proved"
             and check["execution_authority_granted"] is False, "different or unproved baseline refinement")
    build, data, _, program = service._build_inputs(receipt, context, image)
    native, metadata, _ = service._native(image, context)
    _require(native == data and program.canonical_bytes == inputs["baseline"] and program.sha256 == ctx["baseline_core_sha256"]
             and built["linker_used"] is True and built["llvm_codegen_used"] is built["external_assembler_used"] is False
             and build["native_build"]["toolchain"]["sha256"] == specialist.linker
             and build["verification_receipts"] == [admission_ref] and build["candidate"] == baseline,
             "baseline build differs from frozen Core")
    service._budget(ctx)
    _require(service._current_installation() == service.identities, "baseline implementation changed")
    evidence, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
    binding = dict(schema="hepta.hia.pair8-frozen-baseline.v1", baseline_service_profile=SCALAR_V9_SERVICE,
        ordinary_context_sha256=context["sha256"], ordinary_core_proof=core,
        admission_receipt_sha256=admission_ref["sha256"], baseline_core_sha256=program.sha256,
        baseline_build_receipt_sha256=receipt["sha256"], baseline_refinement_receipt_sha256=checked["sha256"],
        baseline_image_sha256=image["sha256"], baseline_object_sha256=build["object_sha256"],
        workload_sha256=ctx["workload"]["sha256"], objective_sha256=ctx["objective"]["sha256"],
        ordinary_journal_sha256=digest(journal), baseline_machine_query_sha256=[q["sha256"] for q in evidence["queries"]],
        eligibility_only=True, execution_authority=False)
    return dict(context=ctx, inputs=inputs, program=program, metadata=metadata, binding=binding,
                originals=(namespace, service.store.observed, digest(binding)))


def snapshot(args, specialist):
    from .hia_agent_service import HIAAgentService
    root = args.core_state_root if args.core_state_root is not None else args.worker_state_root
    with tempfile.TemporaryDirectory(prefix="hia-pair8-baseline-") as scratch, closing(
            HIAAgentService(scratch, artifact_roots=[args.worker_artifact_root])) as ordinary:
        _require(ordinary.identities == specialist.approval["installation"], "different ordinary Worker")
        with _read_snapshot(root, ordinary) as (consumer, namespace):
            return _ordinary(consumer, args, specialist, namespace)


def bind(baseline, service, context, image, receipt, checked):
    """Check the actual evaluation inputs with both original contexts before the release claim gate."""
    _require(_inputs(service,context) == baseline["inputs"], "different frozen evaluation inputs")
    _, metadata, candidate = service._native(image, context["ref"])
    for selected_context in (baseline["context"], context):
        service._check_evaluation_subjects(selected_context, baseline["metadata"], metadata, baseline["program"])
    _require(candidate.canonical_bytes.hex() == service.document["subjects"]["candidate"]
             and image["sha256"] == service.document["subject_sha256"]["image"],
             "different specialist candidate")
    baseline["candidate_context"] = context
    baseline["binding"].update(specialist_context_sha256=context["ref"]["sha256"],
        specialist_candidate_core_sha256=candidate.sha256, specialist_image_sha256=image["sha256"],
        specialist_build_receipt_sha256=receipt["sha256"], specialist_refinement_receipt_sha256=checked["sha256"],
        matched_frozen_inputs=True, matched_public_abi=True)
    return baseline["program"].sha256
