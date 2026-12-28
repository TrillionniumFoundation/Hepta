"""Issue or reconsume ordinary HIA build and native proof receipts for original Pair8 bytes."""
from __future__ import annotations

from contextlib import closing
import os
import sqlite3
import tempfile
import time

from .hia_agent_store import canonical_digest, decode_data, digest, wire
from .hia_assurance_profile import release_objective
from .hia_pair8_native_proof import METHOD, SERVICE
from . import hia_pair8_baseline as baseline
from .hia_pair8_package import _require
from .hia_pair8_release import _read_snapshot
from .hia_pair8_worker import _identity


def select_native_build(args, require_worker):
    new = getattr(args, "new_native_build_root", None)
    old = getattr(args, "recheck_native_build_root", None)
    linker, build, refinement = (getattr(args, "expected_"+name+"_sha256", None)
                                 for name in ("linker", "build_receipt", "refinement_receipt"))
    baseline.selected(args)
    if all(item is None for item in (new, old, linker, build, refinement)):
        return False
    _require(require_worker and (new is None) != (old is None) and canonical_digest(linker)
             and ((old is None and build is refinement is None) or
                  (new is None and canonical_digest(build) and canonical_digest(refinement))),
             "select the original Worker, linker and exactly one native build mode with its required pins")
    root = new if old is None else old
    _require(root.is_absolute() and root == root.resolve() and (old is not None or not os.path.lexists(root)),
             "expected a fresh or retained canonical absolute build directory")
    _identity(root.parent if old is None else root, directory=True)
    for source in (args.worker_state_root, args.core_state_root, args.worker_artifact_root):
        if source is not None:
            _require(not root.is_relative_to(source) and not source.is_relative_to(root),
                     "native build storage must be separate from Worker inputs and proof stores")
    return True


def _protocol(service, *, pins=None, frozen_baseline=None):
    """Reconstruct each request. Replay never calls a producer or writes to the selected store."""
    from .hia_agent_contract import validate
    db, doc, profiles = service.store.db, service.document, service.profiles
    for ref in profiles.values():
        service.store.check_profile(ref, ref)
    requests = set()

    def step(tool, key, **kwargs):
        args = dict(request_key="pair8-build/"+key, catalog_sha256=service.catalog_sha256, **kwargs)
        request = digest(service._journal_request_binding(tool, args))
        record_key = digest(dict(tool=tool, key=args["request_key"]))
        requests.add(record_key)
        if pins is None:
            response = service.call(tool, args)
        else:
            row, = db.execute("SELECT digest,tool,state,response FROM requests WHERE key=?", (record_key,))
            response = decode_data(row["response"])
            _require((row["digest"], row["tool"], row["state"], row["response"])
                     == (request, tool, "completed", wire(response).decode()), "changed native request journal")
        _require(response["status"] == "completed" and response["request_id"] == "r-"+request,
                 f"static build request failed: {tool}")
        validate(response, service.tools[tool]["outputSchema"], "static result")
        if pins is not None and tool == "hia_verify":
            service._replay_verification(response, args)
        return response["result"]

    def upload(name, raw):
        result = step("hia_artifact", name, artifact_profile=profiles["artifact"],
                      source=dict(kind="utf8", text=raw.decode()))
        ref = result["artifact"]
        _require(service.store.get(ref, kind="input") == (raw, {})
                 and result["byte_length"] == str(len(raw)), "changed original static input")
        return ref

    inputs = {name: upload(name, bytes.fromhex(doc["subjects"][name])) for name in ("base", "candidate")}
    cost = upload("cost", wire(dict(schema="hepta.hia.agent.cost-policy.v1",
                  external_costs=dict(model_tokens=None, model_wall_ns=None, discovery_wall_ns=None),
                  external_costs_complete=False, expected_invocations="0")))
    # The context contract requires a workload. It is never evaluated.
    workload = upload("workload", wire(dict(schema="hepta.hia.agent.workload.v1", warmup_iterations=0,
                       repetitions=1, cases=[dict(function=doc["proof"]["entry_symbol"], arguments=[0, 0])])))
    objective = upload("objective", wire(release_objective()))
    frozen = dict(compiler_profile=profiles["compiler"], target_profile=profiles["target"], workload=workload,
                  baseline_program=inputs["base"], objective=objective, budget=dict(max_candidates=2,
                  max_model_tokens=0, max_total_wall_ms=600000, max_native_wall_ms=1000,
                  max_memory_bytes="536870912", cost_policy=cost))
    result = step("hia_context", "context", **frozen)
    context = result["context"]
    ctx = service._context(context)
    row, = db.execute("SELECT id, artifact, created_ns FROM contexts")
    _require(row["id"] == context["id"] and row["artifact"] == wire(result["manifest"]).decode()
             and 0 < int(row["created_ns"]) <= time.time_ns()
             and result["compiler_profile"] == profiles["compiler"] and result["target_profile"] == profiles["target"]
             and wire({key:ctx[key] for key in frozen}) == wire(frozen)
             and ctx["baseline_core_sha256"] == doc["subject_sha256"]["base"]
             and service.store.get_json(result["manifest"], kind="context")[0]
                 == {k:v for k,v in ctx.items() if k != "ref"}
             and result["manifest"]["sha256"] == context["sha256"]
             and result["sampled_at"] == ctx["sampled_at"]
             and "acceptance_profile" not in ctx and not service._checked_execution(), "wrong static context")
    service._budget(ctx)
    admitted = {}
    for name, source in inputs.items():
        result = step("hia_candidate", "admit-"+name, context=context,
                      change=dict(kind="import", format="core-json", source=source))
        service.store.get_json(result["diagnostics"], kind="candidate-diagnostics")
        admitted[name] = result["candidate"]
        service._original_program(admitted[name], name, context)
    common = dict(context=context, candidate=admitted["candidate"])
    verification = dict(**common, validation_profile=profiles["validation"])
    core = step("hia_verify", "core", **verification, claims=["core_admission", "behavior_equivalence"],
                base_program=admitted["base"], subject=dict(kind="core"))["verification_receipt"]
    build = step("hia_emit", "build", **common, backend_profile=profiles["backend"], output_kind="shared",
                 codegen=dict(kind="canonical", lowering_profile=profiles["lowering"]), verification_receipts=[core])
    image, receipt = build["native_artifact"], build["build_receipt"]
    record = service._build_inputs(receipt, context, image)[0]
    _require(record["verification_receipts"] == [core] and build["candidate"] == record["candidate"]
             and build["backend_profile"] == profiles["backend"] and build["target_profile"] == profiles["target"]
             and build["codegen_backend"] == "hia-direct" and build["linker_used"] is True
             and build["native_execution_observed"] is False, "changed build request or result")
    subject = dict(kind="native_artifact", backend_profile=profiles["backend"], native_artifact=image,
                   build_receipt=receipt)
    native = step("hia_verify", "native", **verification, claims=["lowering_refinement"],
                  subject=subject, base_program=None)
    checked = native["verification_receipt"]
    if pins is not None:
        _require((receipt["sha256"], checked["sha256"]) == pins, "incorrect build or native proof pin")
    baseline_sha = ctx["baseline_core_sha256"]
    if frozen_baseline is not None:
        _require(pins is not None, "frozen baseline requires the retained specialist build")
        baseline_sha = baseline.bind(frozen_baseline, service, ctx, image, receipt, checked)
    expected = service._required_claims(ctx, image, [core, checked], baseline_sha)
    check, = native["checks"]
    evidence, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
    _require(expected == release_objective() and check["status"] == "proved" and evidence["method"] == METHOD
             and sorted(r[0] for r in db.execute("SELECT key FROM requests LIMIT 12")) == sorted(requests)
             and service._current_installation() == service.identities, "incomplete or stale static proof")
    service._budget(ctx)
    if pins is not None:
        # Check all originals again after the last independent proof, including inputs
        # used only at admission. This store never receives writes or replacement data.
        for artifact_id in tuple(service.store.observed):
            row, = db.execute("SELECT id, uri, sha256 FROM artifacts WHERE id=?", (artifact_id,))
            service.store.get(dict(row))
    approval = service.approval
    result = dict(schema="hepta.hia.pair8-native-refinement.v1", profile=SERVICE, method=METHOD,
                installation=service.identities, selection=service.seal, subject_sha256=doc["subject_sha256"],
                build_receipt_sha256=receipt["sha256"], refinement_receipt_sha256=checked["sha256"],
                core_receipt_sha256=core["sha256"], required_claims_checked=expected["required_claims"],
                machine_query_sha256=[ref["sha256"] for ref in evidence["queries"]],
                checked_release_profile=approval["checked_release_profile"],
                checked_release_available=approval["checked_release_available"],
                outstanding=[name for name in approval["outstanding"] if name != "native_refinement"],
                native_build_receipt_checked=True, evaluation_baseline_bound=False, loaded_bytes_bound=False,
                native_execution_observed=False, slot_adopted=False, execution_authority=False,
                deployment_authority=False, release_qualified=False)
    if frozen_baseline is not None:
        result.update(schema="hepta.hia.pair8-native-refinement.v2", evaluation_baseline_bound=True,
                      frozen_baseline=frozen_baseline["binding"], evaluation_performed=False,
                      outstanding=[name for name in result["outstanding"] if name != "baseline_equivalence"])
    return result


def verify_build(args, payload, approval):
    from .hia_pair8_build_service import Pair8BuildService
    configuration = decode_data(payload), approval, args.expected_linker_sha256, args.timeout_ms
    bind_baseline = baseline.selected(args)
    root = args.new_native_build_root or args.recheck_native_build_root
    issued = None
    try:
        if args.new_native_build_root is not None:
            root.mkdir(mode=0o700)
            identity = _identity(root, directory=True)
            with closing(Pair8BuildService(root, *configuration)) as service:
                issued = _protocol(service)
            pins = issued["build_receipt_sha256"], issued["refinement_receipt_sha256"]
        else:
            identity = _identity(root, directory=True)
            pins = args.expected_build_receipt_sha256, args.expected_refinement_receipt_sha256
        with tempfile.TemporaryDirectory(prefix="hia-pair8-build-check-") as tmp, closing(
                Pair8BuildService(tmp, *configuration)) as service:
            with _read_snapshot(root, service) as (consumer, namespace):
                _require(identity == namespace[0], "changed build namespace")
                first = baseline.snapshot(args, service) if bind_baseline else None
                result = _protocol(consumer, pins=pins, frozen_baseline=first)
                if first is not None:
                    again = baseline.snapshot(args, service)
                    _require(again["originals"] == first["originals"], "ordinary baseline changed during replay")
                    consumer._budget(first["candidate_context"])
        _require(issued is None or wire(issued) == wire(result), "static replay differs from creation")
        return result
    except (KeyError, IndexError, TypeError, AttributeError, OverflowError,
            RuntimeError, RecursionError, sqlite3.Error) as exc:
        raise ValueError("E_HIA_PAIR8_PACKAGE: incomplete or changed build evidence") from exc
