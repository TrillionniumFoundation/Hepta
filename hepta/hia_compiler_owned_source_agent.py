"""Compile-only Agent bridge for the fixed original compiler source export.

The selected producer, its complete source authority and four original owners
remain mandatory. Retained graph/Core observations describe completed work.
They never authorize code execution or establish live R/W/W storage ownership.
The original v2 UNEXECUTED record and independent compiler policy stay separate.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import islice
from pathlib import Path
import shutil
import tempfile

from .hia_agent_contract import installation_manifest
from .hia_agent_store import decode_data, keys, reject, stable_read, wire
from .hia_compiler_owned_profile import MEMORY_AUTHORITY, policy
from .hia_compiler_owned_source_producer import (
    PROFILE, SOURCE_SCOPE, CompilerWorkspaceAdmission, FILE_LIMITS,
    MAX_RETAINED_BYTES, fixed_candidate, selected_compiler_owned_source_producer,
    _validate_retained, _verify_core_for_request, _wire as producer_wire,
)

TARGET = "x86_64-unknown-linux-gnu"
CANDIDATE_SCHEMA = "hepta.hia.agent.compiler-owned-source-candidate.v1"
BINDING_SCHEMA = "hepta.hia.agent.compiler-owned-source-candidate-binding.v1"
BUILD_SCHEMA = "hepta.hia.agent.build.compiler-owned-source-elf.v1"
NATIVE_SCHEMA = "hepta.hia.agent.compiler-owned-source-native.v1"
RAW_SCHEMA = "hepta.hia.agent.compiler-owned-source-build-files.v1"


def selection_fields(service):
    producer = service.compiler_owned_source
    if producer is None:
        return {}
    return {"compiler_owned_source_profile": producer.profile,
            "target_triple": TARGET, "object_format": "elf"}


def check_current(service, context=None):
    producer = service.compiler_owned_source
    if producer is None or selected_compiler_owned_source_producer() is not producer:
        reject("E_HIA_COMPILER_OWNED_SOURCE_PROFILE",
               "the service requires its explicit original compiler source producer")
    producer.check_selection()
    if installation_manifest() != service.identities:
        reject("E_HIA_IMPLEMENTATION_STALE", "compiler source-export identity changed")
    if context is not None:
        service._budget(context)
        if service._remaining_ms(context) <= 0:
            reject("E_HIA_BUDGET", "compiler source context deadline expired")
    return producer


def current_binding(service, context=None):
    return check_current(service, context).source_binding()


def _context(service, context_ref):
    context = service._context(context_ref)
    if (context.get("compiler_owned_source_profile") != PROFILE
            or context.get("compiler_owned_source_entry") != "f0"
            or context.get("baseline_program") is not None
            or context.get("foreign_buffer_exports") != []
            or context.get("compile_only") is not True
            or context.get("execution_workload") is not False):
        reject("E_HIA_COMPILER_OWNED_SOURCE_PROFILE",
               "the fixed original compiler requires its issued compile-only f0 context")
    return context


def _observation_metadata(service, context_ref, workspace_ref):
    return {"context": context_ref, "workspace": workspace_ref,
            "installation": service.identities}


def _check_admission(service, admission, context=None):
    """Verify complete retained values without mapping or invoking an owner."""
    if type(admission) is not CompilerWorkspaceAdmission:
        reject("E_HIA_RECEIPT_BINDING", "complete original compiler admission is required")
    provenance, sources = fixed_candidate(admission.workspace_raw, entry="f0")
    binding = current_binding(service, context)
    if (admission.provenance_raw != provenance
            or admission.source_binding_raw != producer_wire(binding)
            or sources != producer_wire(binding["source_manifest"])):
        reject("E_HIA_RECEIPT_BINDING", "complete fixed compiler source/provenance binding differs")
    program = _verify_core_for_request(admission.canonical_core)
    if program.canonical_bytes != admission.canonical_core:
        reject("E_HIA_RECEIPT_BINDING", "retained compiler Core is not exactly canonical")
    graph = decode_data(admission.graph_receipt_raw)
    functions = program.as_dict()["functions"]
    rows = graph.get("function_names") if type(graph) is dict else None
    if (type(graph) is not dict
            or graph.get("schema") != "hepta.hia.borrowed-workspace-internal-core.v1"
            or graph.get("status") != "VERIFIED_INTERNAL_UNPUBLISHED"
            or graph.get("workspace_sha256") != sha256(admission.workspace_raw).hexdigest()
            or graph.get("linked_core_sha256") != program.sha256
            or graph.get("native_image_sha256") != binding["native_images"][0]["image_sha256"]
            or type(graph.get("entry_module_index")) is not int
            or graph["entry_module_index"] != 0
            or producer_wire(graph.get("module_order")) != producer_wire([0])
            or type(rows) is not list or len(rows) != 125
            or any(type(row) is not dict for row in rows)
            or [row.get("source_name") for row in rows] != ["f" + str(n) for n in range(125)]
            or any(type(row.get("module_index")) is not int or row["module_index"] != 0
                   for row in rows)
            or [row.get("linked_name") for row in rows] != [fn["name"] for fn in functions]
            or graph.get("logical_entry_export_names") != [rows[0]["linked_name"]]
            or graph.get("core_scalar_exports") != []
            or graph.get("core_scalar_export_eligibility_claimed") is not False
            or graph.get("external_borrowed_ABI_issued") is not False
            or graph.get("original_logical_entry_names_preserved") is not True
            or graph.get("whole_native_workspace_qualified") is not False
            or graph.get("production_activated") is not False):
        reject("E_HIA_RECEIPT_BINDING", "original compiler graph observation differs")
    from .hia_resource_modules_v2 import _resource_profile_source
    from .hia_scalar_modules import _declared_effect_mask
    from .hia_compiler_owned_profile import require_signature
    linked = _resource_profile_source(program)
    first = linked["functions"][0]
    require_signature(tuple(param["type"] for param in first["params"]),
                      first["returns"][0], _declared_effect_mask(first["effects"]))
    check_current(service, context)
    return program, graph, binding


def create_candidate(service, args):
    context = _context(service, args["context"])
    producer = check_current(service, context)
    change = args["change"]
    if change["kind"] != "import" or change.get("format") != "core-workspace-json.v1":
        reject("E_HIA_COMPILER_OWNED_SOURCE_PROFILE",
               "only the complete fixed original f0 workspace may be imported")
    raw, _ = service.store.get(change["source"], kind="input")
    admission = producer.admit_workspace(raw, entry="f0")
    program, _graph, _binding = _check_admission(service, admission, context)
    metadata = _observation_metadata(service, args["context"], change["source"])
    observations = {}
    for name, body in (("graph_receipt", admission.graph_receipt_raw),
                       ("compiler_provenance", admission.provenance_raw),
                       ("source_binding", admission.source_binding_raw)):
        observations[name] = service.store.put(body, "compiler-owned-source-" + name, metadata)
    record = {
        "schema": BINDING_SCHEMA, "context": args["context"],
        "workspace": change["source"], "workspace_sha256": sha256(raw).hexdigest(),
        "entry": "f0", "canonical_core_sha256": program.sha256,
        **observations, "installation": service.identities,
        "producer_profile": PROFILE, "source_scope": SOURCE_SCOPE,
        "target_executed": False, "ownership_established": False,
        "independent_refinement_proved": False,
    }
    record_ref = service.store.json(record, "compiler-owned-source-binding")
    candidate = service.store.put(program.canonical_bytes, "core", {
        "schema": CANDIDATE_SCHEMA, "context": args["context"],
        "compiler_owned_source_binding": record_ref, "installation": service.identities})
    check_current(service, context)
    diagnostic = service.store.json({
        "schema": "hepta.hia.agent.candidate-diagnostic.v1",
        "core_admitted": True, "core_sha256": program.sha256,
        "compiler_owned_source_binding": record_ref, **observations,
        "frontend_object_or_linker_called": False,
        "behavior_equivalence_proved": False, "target_executed": False,
        "ownership_established": False,
    }, "candidate-diagnostic")
    return {"candidate": candidate, "base_program": None, "diagnostics": diagnostic,
            "core_admitted": True, "behavior_equivalence_proved": False, "adopted": False}


def candidate_inputs(service, candidate_ref, context_ref=None, *, fresh_admission):
    """Read all five original admission values; fresh admission is explicit."""
    check_current(service)
    canonical, metadata = service.store.get(candidate_ref, kind="core")
    keys(metadata, ("schema", "context", "compiler_owned_source_binding", "installation"),
         label="compiler source candidate metadata")
    if (metadata["schema"] != CANDIDATE_SCHEMA
            or metadata["installation"] != service.identities
            or context_ref is not None and metadata["context"] != context_ref):
        reject("E_HIA_RECEIPT_BINDING", "candidate is not the issued compiler source candidate")
    context_ref = metadata["context"]
    context = _context(service, context_ref)
    record, _ = service.store.get_json(
        metadata["compiler_owned_source_binding"], kind="compiler-owned-source-binding")
    keys(record, ("schema", "context", "workspace", "workspace_sha256", "entry",
        "canonical_core_sha256", "graph_receipt", "compiler_provenance", "source_binding",
        "installation", "producer_profile", "source_scope", "target_executed",
        "ownership_established", "independent_refinement_proved"),
        label="compiler source candidate binding")
    if (record["schema"] != BINDING_SCHEMA or record["context"] != context_ref
            or record["entry"] != "f0" or record["installation"] != service.identities
            or record["producer_profile"] != PROFILE or record["source_scope"] != SOURCE_SCOPE
            or record["target_executed"] is not False or record["ownership_established"] is not False
            or record["independent_refinement_proved"] is not False
            or record["canonical_core_sha256"] != sha256(canonical).hexdigest()):
        reject("E_HIA_RECEIPT_BINDING", "retained compiler source candidate binding differs")
    raw, _ = service.store.get(record["workspace"], kind="input")
    if record["workspace_sha256"] != sha256(raw).hexdigest():
        reject("E_HIA_RECEIPT_BINDING", "retained complete compiler workspace differs")
    originals = {}
    expected_metadata = _observation_metadata(service, context_ref, record["workspace"])
    for name in ("graph_receipt", "compiler_provenance", "source_binding"):
        body, observed = service.store.get(record[name], kind="compiler-owned-source-" + name)
        if observed != expected_metadata:
            reject("E_HIA_RECEIPT_BINDING", "compiler observation belongs to a different candidate")
        originals[name] = body
    admission = CompilerWorkspaceAdmission(raw, originals["compiler_provenance"],
        canonical, originals["graph_receipt"], originals["source_binding"])
    program, graph, binding = _check_admission(service, admission, context)
    fresh = None
    if fresh_admission:
        fresh = check_current(service, context).admit_workspace(raw, entry="f0")
        if fresh != admission:
            reject("E_HIA_RECEIPT_BINDING", "fresh complete compiler admission differs")
        check_current(service, context)
    return {"program": program, "canonical": canonical, "workspace_raw": raw,
            "context": context, "record": record, "admission": admission,
            "graph_receipt": graph, "source_binding": binding, "fresh_admission": fresh,
            "binding_artifact": metadata["compiler_owned_source_binding"]}


def _admission_evidence(info):
    return {
        "compiler_owned_source_binding": info["binding_artifact"],
        "workspace": info["record"]["workspace"], "entry": "f0",
        "original_graph_receipt": info["record"]["graph_receipt"],
        "completed_graph_receipt": info["graph_receipt"],
        "compiler_provenance": info["record"]["compiler_provenance"],
        "source_binding": info["record"]["source_binding"],
        "observation_semantics": "completed graph and canonical Core admission for the exact original compiler; retained evidence does not authorize an owner or establish R/W/W storage",
    }


def core_admission_evidence(info):
    if info["fresh_admission"] is None:
        reject("E_HIA_RECEIPT_BINDING", "an actual fresh compiler admission is required")
    return _admission_evidence(info)


def check_core_admission_evidence(evidence, info):
    # Retained verification/replay is an observation of complete original bytes.
    # A fresh native owner is not called to manufacture replay authority.
    if evidence.get("compiler_owned_source_admission") != _admission_evidence(info):
        reject("E_HIA_RECEIPT_BINDING", "compiler Core proof belongs to another original admission")


def _check_files(files, *, complete):
    if (type(files) is not dict or not set(files) <= set(FILE_LIMITS)
            or complete and set(files) != set(FILE_LIMITS)):
        reject("E_HIA_RECEIPT_BINDING", "compiler build file inventory differs")
    total = 0
    for name, data in files.items():
        if type(data) is not bytes or len(data) > FILE_LIMITS[name]:
            reject("E_HIA_ARTIFACT_LIMIT", "compiler original file exceeds its fixed bound")
        total += len(data)
        if total > MAX_RETAINED_BYTES:
            reject("E_HIA_ARTIFACT_LIMIT", "compiler original files exceed the fixed aggregate bound")


def _read_partial_payload(directory):
    # Failure preservation only. It neither accepts a build nor invokes owners.
    names = list(islice(directory.iterdir(), len(FILE_LIMITS) + 1))
    if len(names) > len(FILE_LIMITS) or any(path.name not in FILE_LIMITS for path in names):
        reject("E_HIA_RECEIPT_BINDING", "partial compiler output contains an unexpected path")
    files = {path.name: stable_read(path, FILE_LIMITS[path.name]) for path in names}
    _check_files(files, complete=False)
    return files


def _retain_payload(service, files, *, complete):
    _check_files(files, complete=complete)
    retained = {}
    for name, data in sorted(files.items()):
        retained[name] = {
            "artifact": service.store.put(data, "compiler-owned-source-build-raw",
                {"filename": name, "installation": service.identities}),
            "byte_length": str(len(data)), "sha256": sha256(data).hexdigest()}
    return service.store.json({
        "schema": RAW_SCHEMA, "installation": service.identities,
        "complete": complete, "files": retained}, "compiler-owned-source-build-files")


def _load_payload(service, ref):
    manifest, _ = service.store.get_json(ref, kind="compiler-owned-source-build-files")
    keys(manifest, ("schema", "installation", "complete", "files"),
         label="compiler original build inventory")
    if (manifest["schema"] != RAW_SCHEMA or manifest["installation"] != service.identities
            or manifest["complete"] is not True or type(manifest["files"]) is not dict
            or set(manifest["files"]) != set(FILE_LIMITS)):
        reject("E_HIA_RECEIPT_BINDING", "a complete current compiler build inventory is required")
    files = {}
    for name, row in manifest["files"].items():
        keys(row, ("artifact", "byte_length", "sha256"), label="compiler original build file")
        data, metadata = service.store.get(row["artifact"], kind="compiler-owned-source-build-raw")
        if (metadata != {"filename": name, "installation": service.identities}
                or row["byte_length"] != str(len(data))
                or row["sha256"] != sha256(data).hexdigest()):
            reject("E_HIA_RECEIPT_BINDING", "complete compiler original file identity differs")
        files[name] = data
    _check_files(files, complete=True)
    return files, manifest


def _validate_payload(service, info, files):
    _check_files(files, complete=True)
    binding = current_binding(service)
    if producer_wire(binding) != info["admission"].source_binding_raw:
        reject("E_HIA_RECEIPT_BINDING", "retained source/owner binding differs before raw validation")
    record = _validate_retained(files, info["admission"], binding["native_images"],
                                binding["source_manifest"])
    check_current(service)
    return record, (files["module-0.o"],)


def _native_metadata(service, info, args, raw_files):
    return {
        "schema": NATIVE_SCHEMA, "context": args["context"], "candidate": args["candidate"],
        "workspace_binding": info["binding_artifact"], "workspace": info["record"]["workspace"],
        "entry": "f0", "installation": service.identities,
        "core_sha256": info["program"].sha256,
        "backend_profile": service.profiles["backend"], "target_profile": service.profiles["target"],
        "output_kind": "executable", "codegen": args["codegen"], "raw_build_files": raw_files,
        "source_scope": SOURCE_SCOPE, "memory_authority_requested": MEMORY_AUTHORITY,
        "resource_pointer_ownership_established": False, "target_executed": False,
        "whole_f0_execution_or_bootstrap_qualified": False,
        **selection_fields(service),
    }


def emit_candidate(service, args):
    context = _context(service, args["context"])
    producer = check_current(service, context)
    service._profile(args["backend_profile"], "backend")
    if args["output_kind"] != "executable" or args["codegen"]["kind"] != "canonical":
        reject("E_HIA_COMPILER_OWNED_SOURCE_PROFILE",
               "compiler source permits only canonical unexecuted ELF delivery")
    service._profile(args["codegen"]["lowering_profile"], "lowering")
    info = candidate_inputs(service, args["candidate"], args["context"], fresh_admission=False)
    receipts = [service._verification(ref, args["context"], args["candidate"])
                for ref in args["verification_receipts"]]
    if not any(receipt["subject"] == {"kind": "core"} and receipt["base_program"] is None
               and any(check["claim"] == "core_admission" and check["status"] == "proved"
                       for check in receipt["checks"]) for receipt in receipts):
        reject("E_HIA_CLAIM_REQUIRED", "compiler emission requires its retained Core-admission receipt")
    check_current(service, context)
    parent = Path(tempfile.mkdtemp(prefix="compiler-owned-source-build-", dir=service.store.root))
    directory = parent / "payload"
    completed = False
    try:
        # The real producer repeats the entire admission before byte production.
        # Passing this record is a comparison input, never execution authority.
        output = producer.build_workspace(info["workspace_raw"], directory,
            entry="f0", expected_admission=info["admission"])
        if Path(output) != directory / "linked.elf":
            reject("E_HIA_RECEIPT_BINDING", "compiler producer returned another output path")
        check_current(service, context)
        files, original = producer.read_retained_build(
            directory, expected_admission=info["admission"])
        producer_record, _objects = _validate_payload(service, info, files)
        if original != producer_record:
            reject("E_HIA_RECEIPT_BINDING", "original compiler build records differ")
        raw_files = _retain_payload(service, files, complete=True)
        inventory, _ = service.store.get_json(raw_files, kind="compiler-owned-source-build-files")
        metadata = _native_metadata(service, info, args, raw_files)
        native_ref = service.store.put(files["linked.elf"], "native", metadata)
        build = {
            **metadata, "schema": BUILD_SCHEMA, "native_artifact": native_ref,
            "producer_receipt": producer_record,
            "producer_receipt_artifact": inventory["files"]["build.json"]["artifact"],
            "compiler_provenance_artifact": inventory["files"]["compiler-provenance.json"]["artifact"],
            "compiler_policy_artifact": inventory["files"]["compiler-owned-policy.json"]["artifact"],
            "verification_receipts": args["verification_receipts"],
            "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False,
            "linker_used": True, "native_execution_observed": False,
            "machine_refinement_proved": False, "adopted": False,
        }
        build_ref = service.store.json(build, "build-receipt")
        read_build(service, build_ref, args["context"], native_ref, args["candidate"])
        check_current(service, context)
        completed = True
        return {
            "candidate": args["candidate"], "native_artifact": native_ref,
            "build_receipt": build_ref, "backend_profile": service.profiles["backend"],
            "target_profile": service.profiles["target"], "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False, "linker_used": True,
            "native_execution_observed": False, "adopted": False, **selection_fields(service),
        }
    except (ValueError, TypeError, OSError, OverflowError, KeyError) as error:
        retained, capture_error = None, None
        try:
            if directory.exists():
                retained = _retain_payload(service, _read_partial_payload(directory), complete=False)
        except (ValueError, TypeError, OSError, OverflowError, KeyError) as capture:
            capture_error = type(capture).__name__ + ": " + str(capture)
        try:
            error.details_artifact = service.store.json({
                "schema": "hepta.hia.agent.compiler-owned-source-build-diagnostic.v1",
                "approved": False, "context": args["context"], "candidate": args["candidate"],
                "retained_private_directory": str(parent), "raw_build_files": retained,
                "capture_error": capture_error, "target_executed": False,
                "error": {"type": type(error).__name__, "message": str(error)},
            }, "compiler-owned-source-build-diagnostic")
        except (ValueError, TypeError, OSError, OverflowError):
            pass
        raise
    finally:
        if completed:
            shutil.rmtree(parent)


def read_build(service, receipt_ref, context_ref, native_ref, candidate_ref=None):
    """Read complete original v2 files/policy, without invoking any native owner."""
    check_current(service)
    record, _ = service.store.get_json(receipt_ref, kind="build-receipt")
    if (record.get("schema") != BUILD_SCHEMA or record.get("context") != context_ref
            or record.get("native_artifact") != native_ref
            or record.get("installation") != service.identities
            or candidate_ref is not None and record.get("candidate") != candidate_ref):
        reject("E_HIA_RECEIPT_BINDING", "compiler build belongs to another issued subject")
    info = candidate_inputs(service, record["candidate"], context_ref, fresh_admission=False)
    data, metadata = service.store.get(native_ref, kind="native")
    expected = _native_metadata(service, info, {
        "context": context_ref, "candidate": record["candidate"],
        "codegen": {"kind": "canonical", "lowering_profile": service.profiles["lowering"]},
    }, record["raw_build_files"])
    if metadata != expected or any(record.get(name) != value for name, value in expected.items()
                                  if name != "schema"):
        reject("E_HIA_RECEIPT_BINDING", "compiler native metadata differs from its source selection")
    files, inventory = _load_payload(service, record["raw_build_files"])
    producer_record, objects = _validate_payload(service, info, files)
    if (record.get("producer_receipt") != producer_record
            or record.get("producer_receipt_artifact") != inventory["files"]["build.json"]["artifact"]
            or record.get("compiler_provenance_artifact") != inventory["files"]["compiler-provenance.json"]["artifact"]
            or record.get("compiler_policy_artifact") != inventory["files"]["compiler-owned-policy.json"]["artifact"]
            or data != files["linked.elf"]
            or record.get("codegen_backend") != service.compiler_owned_source.codegen_backend
            or record.get("llvm_codegen_used") is not False
            or record.get("external_assembler_used") is not False
            or record.get("linker_used") is not True
            or record.get("native_execution_observed") is not False
            or record.get("machine_refinement_proved") is not False
            or record.get("adopted") is not False):
        reject("E_HIA_RECEIPT_BINDING", "original compiler build/policy/provenance or ELF differs")
    check_current(service)
    return record, data, objects, info["program"]


def discovery_examples():
    """A fixed-source recipe; a small illustrative program is not an f0 candidate."""
    from .hia_compiler_owned_profile import COMPILER_SOURCE_SHA256, COMPILER_SOURCE_BYTES
    return {
        "schema": "hepta.hia.agent.compiler-owned-source-examples.v1",
        "workspace": None, "workspace_example_is_accepted_input": False,
        "workspace_source": {
            "constructor": "tools.hia_compiler_resource_workspace_v2.compiler_resource_workspace",
            "entry": "f0", "serialization": "hepta.hia_program_tools.bounded_json_wire",
            "compiler_source_sha256": COMPILER_SOURCE_SHA256,
            "compiler_source_bytes": COMPILER_SOURCE_BYTES,
            "must_supply_complete_actual_constructor_workspace": True,
        },
        "workload": {"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": "f0"},
        "objective": {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission"], "allow_unchanged": True,
            "min_improvement_ratio": 0.0, "require_net_benefit": False},
        "cost_policy": {"schema": "hepta.hia.agent.cost-policy.v1", "external_costs": {
            "model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "0"},
        "target_executed": False, "independent_policy": policy(),
        "ownership_established": False, "whole_f0_execution_or_bootstrap_qualified": False,
    }


def profile_bodies(service, common):
    """Explicit selected capabilities; no owner entry is issued by discovery."""
    producer = check_current(service).description()
    return {
        "compiler": {**common, "schema": "hepta.hia.agent.compiler-profile.v1",
            "backend": producer["codegen_backend"], "producer": producer,
            "implicit_profitability_optimizer": False, "llvm_codegen": False,
            "external_assembler": False},
        "backend": {**common, "schema": "hepta.hia.agent.backend-profile.v1",
            "profile": PROFILE, "target": TARGET, "producer": producer,
            "source_scope": SOURCE_SCOPE, "source_export_required": True,
            "installed_worker_alias": False, "core_schemas": ["hepta.hia.program.v8"],
            "workspace_schema": "hepta.hia.core-workspace.v1",
            "candidate_import_format": "core-workspace-json.v1",
            "workload_schema": "hepta.hia.agent.compile-only-workload.v1",
            "entry": "f0", "output_kinds": ["executable"], "object_format": "elf",
            "codegen_kinds": ["canonical"], "runtime_imports": [],
            "parameter_types": ["readbuf", "mutbuf", "mutbuf"], "returns": ["u32"],
            "fixed_complete_workspace_required": True, "arbitrary_workspace_supported": False,
            "native_images": producer["native_images"],
            "compiler_source_sha256": producer["compiler_source_sha256"],
            "compiler_source_bytes": producer["compiler_source_bytes"],
            "independent_policy": producer["independent_policy"],
            "whole_workspace_core_admission": "native graph and complete private Core for the exact original 125-function compiler",
            "type_interface_match": "original resource-v2 HIA frontend/object/linker and unchanged complete raw validators",
            "memory_authority_established": False, "live_resource_inputs_accepted": False,
            "foreign_buffer_exports": False, "machine_plans": False,
            "object_emission_external_tool": False, "external_assembler_used": False,
            "linker": "operator-pinned original HIA resource-v2 ELF static linker",
            "evaluate_supported": False, "adopt_supported": False, "rollback_supported": False,
            "slot_invocation_supported": False, "selection_implies_native_entry": False,
            "whole_worker_self_hosted": False, "whole_native_delivery_qualified": False,
            "whole_f0_execution_or_bootstrap_qualified": False,
            "universal_backend_refinement_proved": False},
        "validation": {**common, "schema": "hepta.hia.agent.validation-profile.v1",
            "supported_claims": ["core_admission"], "supported_subjects": ["core"],
            "core_admission": "actual graph plus unchanged whole-Core and fixed original source/provenance checks",
            "retained_inputs": "all five original admission byte values and complete source-export/four-owner identities",
            "behavior_equivalence": "unsupported", "machine_plan_refinement": "unsupported",
            "encoding_check": "unsupported", "canonical_core_to_machine_refinement": "unsupported",
            "independent_native_refinement": {"available": False,
                "reason": "compilation does not prove native refinement, establish R/W/W storage or execute f0"},
            "sample_tests_are_proofs": False, "unscoped_legacy_receipts_accepted": False},
    }
