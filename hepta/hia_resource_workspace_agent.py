"""Content-bound compile-only resource workspace artifacts for HIAAgentService.

Only the administrator-selected four-owner producer reaches this module.
The service namespace and retained metadata bind a workspace to its canonical
Core, entry and installation. This is the existing service trust model, not
a cryptographic claim that privileged database writes are impossible.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import shutil
import tempfile

from .hia_agent_contract import installation_manifest
from .hia_agent_store import decode_data, keys, reject, stable_read, wire
from .hia_program import verify_program
from .hia_resource_workspace_producer import (
    PROFILE, INSTALLED_BINDING_SCHEMA, INSTALLED_BUILD_SCHEMA, SOURCE_SCOPE,
    MODULE_OBJECT_PROFILE, BUILD_PROFILE, KERNEL_POLICY, MEMORY_AUTHORITY_REQUIRED,
    TARGET, selected_resource_workspace_producer,
)

CANDIDATE_SCHEMA = "hepta.hia.agent.resource-workspace-candidate.v1"
BINDING_SCHEMA = "hepta.hia.agent.resource-workspace-binding.v1"
BUILD_SCHEMA = "hepta.hia.agent.build.resource-workspace-elf.v1"
NATIVE_SCHEMA = "hepta.hia.agent.resource-workspace-native.v1"
RAW_SCHEMA = "hepta.hia.agent.resource-workspace-build-files.v1"
MAX_RETAINED_BYTES = 64 << 20
MAX_MODULES = 64
MAX_FILES = MAX_MODULES * 4 + 6


def _json(value):
    return decode_data(wire(value))


def selection_fields(service):
    producer = service.resource_workspace
    if producer is None:
        return {}
    return {"resource_workspace_profile": producer.profile,
            "target_triple": TARGET, "object_format": "elf"}


def check_current(service, context=None):
    producer = service.resource_workspace
    if producer is None or selected_resource_workspace_producer() is not producer:
        reject("E_HIA_RESOURCE_WORKSPACE_PROFILE",
               "the current service has no matching resource workspace producer")
    producer.check_selection()
    if installation_manifest() != service.identities:
        reject("E_HIA_IMPLEMENTATION_STALE", "resource workspace installation changed")
    if context is not None:
        service._budget(context)
        if service._remaining_ms(context) <= 0:
            reject("E_HIA_BUDGET", "resource workspace context deadline expired")
    return producer


def current_binding(service, context=None):
    producer = check_current(service, context)
    identities = producer.composition.identity()
    return _json({
        "schema": INSTALLED_BINDING_SCHEMA,
        "source_scope": SOURCE_SCOPE,
        "producer_profile": PROFILE,
        "module_object_profile": MODULE_OBJECT_PROFILE,
        "build_profile": BUILD_PROFILE, "kernel_policy": KERNEL_POLICY,
        "memory_authority_required": MEMORY_AUTHORITY_REQUIRED,
        "target_triple": TARGET, "object_format": "elf",
        "installation": service.identities,
        "native_images": identities["native_images"],
        "compiler_sha256": identities["compiler_sha256"],
    })


def _check_graph(graph, raw, canonical, binding):
    if (type(graph) is not dict
            or graph.get("schema") != "hepta.hia.borrowed-workspace-internal-core.v1"
            or graph.get("status") != "VERIFIED_INTERNAL_UNPUBLISHED"
            or graph.get("workspace_sha256") != sha256(raw).hexdigest()
            or graph.get("linked_core_sha256") != sha256(canonical).hexdigest()
            or graph.get("native_image_sha256") != binding["native_images"][0]["image_sha256"]
            or graph.get("core_scalar_exports") != []
            or graph.get("core_scalar_export_eligibility_claimed") is not False
            or graph.get("external_borrowed_ABI_issued") is not False
            or graph.get("original_logical_entry_names_preserved") is not True
            or graph.get("whole_native_workspace_qualified") is not False
            or graph.get("production_activated") is not False):
        reject("E_HIA_RECEIPT_BINDING", "resource graph receipt differs from its original inputs or owner")


def _context(service, context_ref):
    context = service._context(context_ref)
    if (context.get("resource_workspace_profile") != PROFILE
            or context.get("resource_workspace_entry") is None
            or context.get("baseline_program") is not None
            or context.get("foreign_buffer_exports") != []):
        reject("E_HIA_RESOURCE_WORKSPACE_PROFILE", "resource workspace requires its issued compile-only context")
    return context


def create_candidate(service, args):
    context = _context(service, args["context"])
    producer = check_current(service, context)
    change = args["change"]
    if (change["kind"] != "import"
            or change.get("format") != "core-workspace-json.v1"):
        reject("E_HIA_RESOURCE_WORKSPACE_PROFILE",
               "the selected resource producer admits only explicit workspace imports")
    raw, _ = service.store.get(change["source"], kind="input")
    program, graph, binding = producer.admit_workspace(
        raw, entry=context["resource_workspace_entry"])
    binding = _json(binding)
    if binding != current_binding(service, context):
        reject("E_HIA_RECEIPT_BINDING", "resource workspace admission installation differs")
    _check_graph(graph, raw, program.canonical_bytes, binding)
    graph_ref = service.store.json(graph, "resource-workspace-graph", {
        "context": args["context"], "workspace": change["source"],
        "installation": service.identities})
    record = {
        "schema": BINDING_SCHEMA, "context": args["context"],
        "workspace": change["source"], "workspace_sha256": sha256(raw).hexdigest(),
        "entry": context["resource_workspace_entry"],
        "canonical_core_sha256": program.sha256,
        "graph_receipt": graph_ref, "installed_binding": binding,
        "installation": service.identities, "producer_profile": PROFILE,
        "target_executed": False, "independent_refinement_proved": False,
    }
    record_ref = service.store.json(record, "resource-workspace-binding")
    candidate = service.store.put(program.canonical_bytes, "core", {
        "schema": CANDIDATE_SCHEMA, "context": args["context"],
        "resource_workspace_binding": record_ref,
        "installation": service.identities})
    check_current(service, context)
    diagnostic = service.store.json({
        "schema": "hepta.hia.agent.candidate-diagnostic.v1",
        "core_admitted": True, "core_sha256": program.sha256,
        "resource_workspace_binding": record_ref, "graph_receipt": graph_ref,
        "frontend_object_or_linker_called": False,
        "behavior_equivalence_proved": False, "target_executed": False,
    }, "candidate-diagnostic")
    return {"candidate": candidate, "base_program": None,
            "diagnostics": diagnostic, "core_admitted": True,
            "behavior_equivalence_proved": False, "adopted": False}


def candidate_inputs(service, candidate_ref, context_ref=None, *, fresh_admission):
    """Read issued raw bytes; optionally repeat graph/Core, never object/linker."""
    check_current(service)
    canonical, metadata = service.store.get(candidate_ref, kind="core")
    keys(metadata, ("schema", "context", "resource_workspace_binding", "installation"),
         label="resource candidate metadata")
    if (metadata["schema"] != CANDIDATE_SCHEMA
            or metadata["installation"] != service.identities
            or context_ref is not None and metadata["context"] != context_ref):
        reject("E_HIA_RECEIPT_BINDING", "candidate is not an issued resource workspace for this context")
    context_ref = metadata["context"]
    context = _context(service, context_ref)
    record, _ = service.store.get_json(
        metadata["resource_workspace_binding"], kind="resource-workspace-binding")
    keys(record, ("schema", "context", "workspace", "workspace_sha256", "entry",
                  "canonical_core_sha256", "graph_receipt", "installed_binding",
                  "installation", "producer_profile", "target_executed",
                  "independent_refinement_proved"), label="resource workspace binding")
    if (record["schema"] != BINDING_SCHEMA or record["context"] != context_ref
            or record["entry"] != context["resource_workspace_entry"]
            or record["installation"] != service.identities
            or record["producer_profile"] != PROFILE
            or record["target_executed"] is not False
            or record["independent_refinement_proved"] is not False
            or record["canonical_core_sha256"] != sha256(canonical).hexdigest()
            or record["installed_binding"] != current_binding(service)):
        reject("E_HIA_RECEIPT_BINDING", "retained resource workspace binding differs")
    raw, _ = service.store.get(record["workspace"], kind="input")
    if record["workspace_sha256"] != sha256(raw).hexdigest():
        reject("E_HIA_RECEIPT_BINDING", "retained original workspace differs")
    graph, graph_metadata = service.store.get_json(
        record["graph_receipt"], kind="resource-workspace-graph")
    if graph_metadata != {"context": context_ref, "workspace": record["workspace"],
                          "installation": service.identities}:
        reject("E_HIA_RECEIPT_BINDING", "retained graph observation has a different origin")
    _check_graph(graph, raw, canonical, record["installed_binding"])
    if fresh_admission:
        producer = check_current(service, context)
        program, fresh_graph, binding = producer.admit_workspace(raw, entry=record["entry"])
        if (program.canonical_bytes != canonical or _json(fresh_graph) != graph
                or _json(binding) != record["installed_binding"]):
            reject("E_HIA_RECEIPT_BINDING", "fresh workspace admission differs from the issued candidate")
        check_current(service, context)
    else:
        # Completed emit replay checks original bytes and current identities.
        # It neither regenerates objects nor invokes the selected graph owner.
        program = verify_program(canonical)
        if program.canonical_bytes != canonical:
            reject("E_HIA_RECEIPT_BINDING", "retained resource Core is not its exact canonical form")
        fresh_graph = None
    from .hia_resource_modules import _resource_profile_source
    _resource_profile_source(program)
    return {"program": program, "canonical": canonical, "workspace_raw": raw,
            "context": context, "record": record, "graph_receipt": graph,
            "fresh_graph_receipt": fresh_graph,
            "binding_artifact": metadata["resource_workspace_binding"]}


def core_admission_evidence(info):
    if info["fresh_graph_receipt"] is None:
        reject("E_HIA_RECEIPT_BINDING", "a fresh resource admission observation is required")
    return {
        "resource_workspace_binding": info["binding_artifact"],
        "workspace": info["record"]["workspace"], "entry": info["record"]["entry"],
        "original_graph_receipt": info["record"]["graph_receipt"],
        "completed_graph_receipt": info["fresh_graph_receipt"],
        "installed_binding": info["record"]["installed_binding"],
        "observation_semantics": "completed graph and canonical Core admission for this input; not object, linker, execution or machine-refinement evidence",
    }


def check_core_admission_evidence(evidence, info):
    observation = evidence.get("resource_workspace_admission")
    if type(observation) is not dict:
        reject("E_HIA_RECEIPT_BINDING", "resource Core receipt lacks its original workspace observation")
    expected = core_admission_evidence(info)
    if observation != expected:
        reject("E_HIA_RECEIPT_BINDING", "resource Core receipt belongs to another workspace, entry or installation")


def _read_payload(directory):
    entries = list(directory.iterdir())
    if len(entries) > MAX_FILES:
        reject("E_HIA_ARTIFACT_LIMIT", "resource build exceeds the fixed retained file bound")
    result, total = {}, 0
    for path in sorted(entries, key=lambda item: item.name):
        if (path.name not in {"workspace.json", "linked-core.json", "linked.elf", "build.json",
                                     "linked.resource.bin", "entry-abi.bin"}
                and re.fullmatch(r"module-(0|[1-9][0-9]?)\.(hepta|packet\.bin|packet\.json|o)", path.name) is None):
            reject("E_HIA_RECEIPT_BINDING", "resource build published an unexpected path")
        data = stable_read(path, MAX_RETAINED_BYTES)
        total += len(data)
        if total > MAX_RETAINED_BYTES:
            reject("E_HIA_ARTIFACT_LIMIT", "resource build exceeds the fixed aggregate retained byte bound")
        result[path.name] = data
    return result


def _validate_payload(service, info, files):
    """Recheck complete original bytes and the existing descriptor consumer.

    This path invokes no selected graph/frontend/object/linker and maps no
    produced image. The ABI declaration never supplies storage ownership.
    """
    from .hia_resource_module_native import packet_assembly, unpack_linked
    from .hia_resource_modules import _resource_frame_inputs, _resource_entry
    try:
        record = decode_data(files["build.json"])
    except (KeyError, ValueError, TypeError) as error:
        reject("E_HIA_RECEIPT_BINDING", "resource build lacks its complete original build.json: " + str(error))
    if type(record) is not dict:
        reject("E_HIA_RECEIPT_BINDING", "resource build.json is not an object")
    binding = current_binding(service)
    linked, prepared = _resource_frame_inputs(
        info["workspace_raw"], info["program"], info["graph_receipt"])
    linked_entry, parameters, effect_mask, entry_symbol = _resource_entry(
        linked, info["graph_receipt"], info["record"]["entry"])
    if (record.get("schema") != INSTALLED_BUILD_SCHEMA
            or record.get("profile") != BUILD_PROFILE
            or record.get("module_object_profile") != MODULE_OBJECT_PROFILE
            or record.get("kernel_policy") != KERNEL_POLICY
            or record.get("producer_profile") != PROFILE
            or record.get("status") != "NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED"
            or record.get("installed_binding") != binding
            or record.get("native_images") != binding["native_images"]
            or record.get("compiler_sha256") != binding["compiler_sha256"]
            or record.get("workspace_sha256") != sha256(info["workspace_raw"]).hexdigest()
            or record.get("core_sha256") != info["program"].sha256
            or record.get("entry") != linked_entry
            or record.get("logical_entry_source_name") != info["record"]["entry"]
            or record.get("entry_symbol") != entry_symbol.decode("ascii")
            or record.get("core_scope") != "complete-internal-resource-core-without-scalar-exports"
            or record.get("logical_entry_export_names") != info["graph_receipt"]["logical_entry_export_names"]
            or record.get("native_graph_receipt") != info["graph_receipt"]
            or record.get("target_executed") is not False
            or record.get("all_input_refinement_proved") is not False
            or record.get("host_JSON_Core_admission_module_slicing_and_filesystem_custody") is not True
            or record.get("mutation_semantics") != "ordered-byte-stores-prefix-visible-on-trap"
            or record.get("intraprocedural_backedges_admitted") is not True
            or record.get("host_assembly_or_packet_rendering") is not False
            or record.get("host_instruction_or_relocation_emission") is not False
            or record.get("frontend_grants_semantic_admission") is not False
            or record.get("resource_pointer_ownership_established") is not False
            or record.get("memory_authority_established_by_build") is not False
            or record.get("memory_authority_requested") != MEMORY_AUTHORITY_REQUIRED
            or record.get("os_entry_is_borrowed_C_ABI") is not False
            or record.get("os_entry_action") != "trap"
            or record.get("call_recursion_admitted") is not False
            or record.get("allocation_or_returned_loan_admitted") is not False
            or record.get("general_Core_or_selfhost_compiler_closed") is not False
            or record.get("ordinary_SysV_ELF_object_compatibility") is not False
            or record.get("default_MCP_or_compiler_activated") is not False
            or record.get("ordinary_mcp_producer_selected") is not True
            or "source_manifest" in record):
        reject("E_HIA_RECEIPT_BINDING", "actual resource build receipt differs from selected inputs")
    modules = record.get("modules")
    if (type(modules) is not list or not 1 <= len(modules) <= MAX_MODULES
            or len(modules) != len(prepared)):
        reject("E_HIA_RECEIPT_BINDING", "resource build module inventory is invalid")
    names = {"workspace.json", "linked-core.json", "linked.elf", "build.json",
             "linked.resource.bin", "entry-abi.bin"}
    objects = []
    for index, (row, source) in enumerate(zip(modules, prepared, strict=True)):
        prefix = "module-" + str(index)
        if (type(row) is not dict or set(row) != {
                "module_index", "module", "imports", "exports", "source_sha256",
                "packet_sha256", "object_path", "object_bytes", "object_sha256",
                "native_module_frontend_input"}
                or type(row.get("module_index")) is not int or row["module_index"] != index
                or row.get("module") != source["module"]
                or row.get("imports") != source["imports"] or row.get("exports") != source["exports"]
                or row.get("object_path") != prefix + ".o"
                or type(row.get("object_bytes")) is not int or row["object_bytes"] <= 0):
            reject("E_HIA_RECEIPT_BINDING", "resource module row differs from its actual source position")
        for suffix, hash_field in ((".hepta", "source_sha256"),
                                   (".packet.bin", "packet_sha256"), (".o", "object_sha256")):
            name = prefix + suffix
            names.add(name)
            if name not in files or sha256(files[name]).hexdigest() != row.get(hash_field):
                reject("E_HIA_RECEIPT_BINDING", "resource raw module bytes differ from producer receipt")
        input_name = prefix + ".packet.json"
        names.add(input_name)
        if files.get(input_name) != source["packet_json"]:
            reject("E_HIA_RECEIPT_BINDING", "retained resource frontend input differs from admitted Core")
        packet, assembly = files[prefix + ".packet.bin"], files[prefix + ".hepta"]
        if packet_assembly(packet) != assembly:
            reject("E_HIA_RECEIPT_BINDING", "resource packet and complete assembly differ")
        expected_frontend = {
            "path": input_name, "bytes": len(source["packet_json"]),
            "sha256": sha256(source["packet_json"]).hexdigest(),
            "output_profile": source["output_profile"],
            "output_assembly_sha256": sha256(assembly).hexdigest(),
            "output_packet_sha256": sha256(packet).hexdigest(),
        }
        if row["native_module_frontend_input"] != expected_frontend:
            reject("E_HIA_RECEIPT_BINDING", "resource frontend observation differs from exact raw input/output")
        obj = files[prefix + ".o"]
        if len(obj) != row["object_bytes"]:
            reject("E_HIA_RECEIPT_BINDING", "resource object byte length differs")
        objects.append(obj)
    entries = record.get("native_entries")
    if (type(entries) is not dict or set(entries) != {
            "graph", "module_frontend", "module_object", "resource_linker"}
            or any(type(value) is not int for value in entries.values())
            or entries != {"graph": 1, "module_frontend": len(modules),
                           "module_object": len(modules), "resource_linker": 1}):
        reject("E_HIA_RECEIPT_BINDING", "resource build owner entry counts differ")
    if (set(files) != names or files["workspace.json"] != info["workspace_raw"]
            or files["linked-core.json"] != info["canonical"]
            or sha256(files["linked.elf"]).hexdigest() != record.get("executable_sha256")):
        reject("E_HIA_RECEIPT_BINDING", "resource raw workspace/Core/object/ELF inventory differs")
    for key, name in (("linked_payload", "linked.resource.bin"), ("entry_descriptor", "entry-abi.bin")):
        if record.get(key) != {"path": name, "bytes": len(files[name]),
                              "sha256": sha256(files[name]).hexdigest()}:
            reject("E_HIA_RECEIPT_BINDING", "resource linked payload or descriptor identity differs")
    image, descriptor, abi = unpack_linked(
        files["linked.resource.bin"], tuple(objects), entry_symbol, parameters, effect_mask)
    if (image != files["linked.elf"] or descriptor != files["entry-abi.bin"]
            or record.get("entry_abi") != abi
            or abi["object_index"] != info["graph_receipt"]["entry_module_index"]):
        reject("E_HIA_RECEIPT_BINDING", "resource original object/ELF/descriptor/signature join differs")
    check_current(service)
    return record, tuple(objects)


def _retain_payload(service, files):
    retained = {}
    for name, data in sorted(files.items()):
        retained[name] = {
            "artifact": service.store.put(data, "resource-workspace-build-raw",
                                          {"filename": name, "installation": service.identities}),
            "byte_length": str(len(data)), "sha256": sha256(data).hexdigest()}
    return service.store.json({
        "schema": RAW_SCHEMA, "installation": service.identities,
        "files": retained}, "resource-workspace-build-files")


def _load_payload(service, ref):
    manifest, _ = service.store.get_json(ref, kind="resource-workspace-build-files")
    keys(manifest, ("schema", "installation", "files"), label="resource raw build inventory")
    if manifest["schema"] != RAW_SCHEMA or manifest["installation"] != service.identities:
        reject("E_HIA_RECEIPT_BINDING", "resource raw build inventory belongs to another installation")
    rows = manifest["files"]
    if type(rows) is not dict or not 10 <= len(rows) <= MAX_FILES:
        reject("E_HIA_RECEIPT_BINDING", "resource raw build file count differs")
    files, total = {}, 0
    for name, row in rows.items():
        keys(row, ("artifact", "byte_length", "sha256"), label="resource raw build file")
        data, metadata = service.store.get(row["artifact"], kind="resource-workspace-build-raw")
        if (metadata != {"filename": name, "installation": service.identities}
                or row["byte_length"] != str(len(data))
                or row["sha256"] != sha256(data).hexdigest()):
            reject("E_HIA_RECEIPT_BINDING", "retained resource raw build file differs")
        total += len(data)
        if total > MAX_RETAINED_BYTES:
            reject("E_HIA_ARTIFACT_LIMIT", "retained resource build aggregate byte bound differs")
        files[name] = data
    return files


def _native_metadata(service, info, args, raw_files):
    return {
        "schema": NATIVE_SCHEMA, "context": args["context"], "candidate": args["candidate"],
        "workspace_binding": info["binding_artifact"], "workspace": info["record"]["workspace"],
        "entry": info["record"]["entry"], "installation": service.identities,
        "core_sha256": info["program"].sha256,
        "backend_profile": service.profiles["backend"], "target_profile": service.profiles["target"],
        "output_kind": "executable", "codegen": args["codegen"],
        "raw_build_files": raw_files,
        "memory_authority_required": MEMORY_AUTHORITY_REQUIRED,
        "resource_pointer_ownership_established": False,
        "target_executed": False,
        **selection_fields(service),
    }


def emit_candidate(service, args):
    context = _context(service, args["context"])
    producer = check_current(service, context)
    service._profile(args["backend_profile"], "backend")
    if args["output_kind"] != "executable" or args["codegen"]["kind"] != "canonical":
        reject("E_HIA_RESOURCE_WORKSPACE_PROFILE", "resource workspaces permit only canonical unexecuted ELF output")
    service._profile(args["codegen"]["lowering_profile"], "lowering")
    info = candidate_inputs(service, args["candidate"], args["context"], fresh_admission=False)
    receipts = [service._verification(ref, args["context"], args["candidate"])
                for ref in args["verification_receipts"]]
    if not any(receipt["subject"] == {"kind": "core"}
               and receipt["base_program"] is None
               and any(check["claim"] == "core_admission" and check["status"] == "proved"
                       for check in receipt["checks"]) for receipt in receipts):
        reject("E_HIA_CLAIM_REQUIRED", "resource emission requires an exact retained Core-admission receipt")
    check_current(service, context)
    parent = Path(tempfile.mkdtemp(prefix="resource-workspace-build-", dir=service.store.root))
    directory = parent / "payload"
    completed = False
    try:
        output = producer.build_workspace(info["workspace_raw"], directory,
            entry=info["record"]["entry"], expected_canonical_core=info["canonical"])
        if Path(output) != directory / "linked.elf":
            reject("E_HIA_RECEIPT_BINDING", "resource producer returned a different publication path")
        check_current(service, context)
        files = _read_payload(directory)
        producer_record, _objects = _validate_payload(service, info, files)
        raw_files = _retain_payload(service, files)
        metadata = _native_metadata(service, info, args, raw_files)
        native_ref = service.store.put(files["linked.elf"], "native", metadata)
        build = {
            **metadata, "schema": BUILD_SCHEMA, "native_artifact": native_ref,
            "producer_receipt": producer_record,
            "producer_receipt_artifact": service.store.get_json(
                raw_files, kind="resource-workspace-build-files")[0]["files"]["build.json"]["artifact"],
            "verification_receipts": args["verification_receipts"],
            "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False,
            "linker_used": True, "native_execution_observed": False,
            "machine_refinement_proved": False, "adopted": False,
        }
        build_ref = service.store.json(build, "build-receipt")
        check_current(service, context)
        read_build(service, build_ref, args["context"], native_ref, args["candidate"])
        check_current(service, context)
        completed = True
        return {
            "candidate": args["candidate"], "native_artifact": native_ref,
            "build_receipt": build_ref, "backend_profile": service.profiles["backend"],
            "target_profile": service.profiles["target"], "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False,
            "linker_used": True, "native_execution_observed": False, "adopted": False,
            **selection_fields(service),
        }
    except (ValueError, TypeError, OSError, OverflowError, KeyError) as error:
        # Keep the private directory if publication fails. A diagnostic states
        # the actual retention depth; failure never returns a successful build.
        retained, capture_error = None, None
        try:
            if directory.exists():
                retained = _retain_payload(service, _read_payload(directory))
        except (ValueError, TypeError, OSError, OverflowError, KeyError) as capture:
            capture_error = type(capture).__name__ + ": " + str(capture)
        try:
            error.details_artifact = service.store.json({
                "schema": "hepta.hia.agent.resource-workspace-build-diagnostic.v1",
                "approved": False, "context": args["context"], "candidate": args["candidate"],
                "retained_private_directory": str(parent), "raw_build_files": retained,
                "capture_error": capture_error, "target_executed": False,
                "error": {"type": type(error).__name__, "message": str(error)},
            }, "resource-workspace-build-diagnostic")
        except (ValueError, TypeError, OSError, OverflowError):
            pass
        raise
    finally:
        if completed:
            shutil.rmtree(parent)


def read_build(service, receipt_ref, context_ref, native_ref, candidate_ref=None):
    """Consume original raw bytes and identities; invoke no graph/object/linker."""
    check_current(service)
    record, _ = service.store.get_json(receipt_ref, kind="build-receipt")
    if (record.get("schema") != BUILD_SCHEMA or record.get("context") != context_ref
            or record.get("native_artifact") != native_ref
            or record.get("installation") != service.identities
            or candidate_ref is not None and record.get("candidate") != candidate_ref):
        reject("E_HIA_RECEIPT_BINDING", "resource build belongs to another issued subject")
    info = candidate_inputs(service, record["candidate"], context_ref, fresh_admission=False)
    data, metadata = service.store.get(native_ref, kind="native")
    expected = _native_metadata(service, info, {
        "context": context_ref, "candidate": record["candidate"],
        "codegen": {"kind": "canonical", "lowering_profile": service.profiles["lowering"]},
    }, record["raw_build_files"])
    if metadata != expected or any(record.get(name) != value for name, value in expected.items()
                                  if name != "schema"):
        reject("E_HIA_RECEIPT_BINDING", "resource native metadata differs from its selected source")
    files = _load_payload(service, record["raw_build_files"])
    producer_record, objects = _validate_payload(service, info, files)
    raw_manifest, _ = service.store.get_json(record["raw_build_files"], kind="resource-workspace-build-files")
    if (record.get("producer_receipt") != producer_record
            or record.get("producer_receipt_artifact") != raw_manifest["files"]["build.json"]["artifact"]
            or data != files["linked.elf"]
            or record.get("codegen_backend") != service.resource_workspace.codegen_backend
            or record.get("llvm_codegen_used") is not False
            or record.get("external_assembler_used") is not False
            or record.get("linker_used") is not True
            or record.get("native_execution_observed") is not False
            or record.get("machine_refinement_proved") is not False
            or record.get("adopted") is not False):
        reject("E_HIA_RECEIPT_BINDING", "resource original build record or final ELF differs")
    check_current(service)
    return record, data, objects, info["program"]


def discovery_examples():
    """Data-only resource templates; discovery invokes none of the four owners."""
    def parameter(name, typ):
        return {"name": name, "type": typ}

    def function(name, parameters, operations, result):
        return {"name": name, "params": parameters, "returns": ["u64"],
                "effects": ["read", "write", "trap"], "entry": "b0",
                "blocks": [{"id": "b0", "params": parameters, "ops": operations,
                            "term": {"op": "ret", "values": [result]}}]}

    parameters = [parameter("source", "readbuf"), parameter("destination", "mutbuf")]
    app = {"schema": "hepta.hia.program.v8", "module": "app", "functions": [
        function("entry", parameters, [
            {"op": "call", "args": ["source", "destination"],
             "out": [parameter("answer", "u64")], "attrs": {"function": "copy_first"}}],
            "answer")]}
    library = {"schema": "hepta.hia.program.v8", "module": "library", "functions": [
        function("copy", parameters, [
            {"op": "const", "args": [], "out": [parameter("index", "usize")],
             "attrs": {"value": 0}},
            {"op": "buffer.load", "args": ["source", "index"],
             "out": [parameter("value", "u8")], "attrs": {}},
            {"op": "buffer.store", "args": ["destination", "index", "value"],
             "out": [], "attrs": {}},
            {"op": "const", "args": [], "out": [parameter("answer", "u64")],
             "attrs": {"value": 1}}], "answer")]}
    return {
        "schema": "hepta.hia.agent.resource-workspace-examples.v1",
        "workspace": {"schema": "hepta.hia.core-workspace.v1", "entry": "app", "modules": [
            {"core": app, "imports": [{"alias": "copy_first", "module": "library", "symbol": "copy"}],
             "exports": ["entry"]},
            {"core": library, "imports": [], "exports": ["copy"]}]},
        "workload": {"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": "entry"},
        "objective": {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission"], "allow_unchanged": True,
            "min_improvement_ratio": 0.0, "require_net_benefit": False},
        "cost_policy": {"schema": "hepta.hia.agent.cost-policy.v1",
            "external_costs": {"model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "0"},
        "change_format": "core-workspace-json.v1",
        "output_kind": "executable", "codegen_kind": "canonical",
        "examples_admitted_or_executed": False,
        "workspace_entry_names_module": True,
        "workload_entry_names_logical_resource_function": True,
        "live_buffers_or_pointers_accepted": False,
        "memory_authority_established": False,
        "evaluate_adopt_rollback_or_slot_execution_supported": False,
    }
