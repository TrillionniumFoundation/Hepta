"""Content-bound Agent route for explicit module selfhost object emission.

The original declared module input, native graph receipt and complete Core
remain separate retained artifacts. Reading and replay do not reissue code.
Core admission is not machine refinement and object bytes grant no execution.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from .hia_agent_contract import installation_manifest
from .hia_agent_store import decode_data, keys, reject, stable_read, wire
from .hia_module_interface import check_module_workspace_receipt
from .hia_module_selfhost_producer import (
    PROFILE, MCP_FORMAT, TARGET, MAX_WORKSPACE_BYTES, selected_module_selfhost_producer,
)
from .hia_program import HIAProgramRejected, verify_program
from .hia_program_selfhost import MAX_OBJECT_BYTES

CANDIDATE_SCHEMA = "hepta.hia.agent.module-selfhost-candidate.v1"
BINDING_SCHEMA = "hepta.hia.agent.module-selfhost-candidate-binding.v1"
BUILD_SCHEMA = "hepta.hia.agent.module-selfhost-build.v1"
NATIVE_SCHEMA = "hepta.hia.agent.module-selfhost-object.v1"


def _same_json(left, right):
    # JSON booleans and integers are distinct issued values even though Python
    # container equality considers False == 0 and True == 1.
    return wire(left) == wire(right)


def selection_fields(service):
    return {} if service.module_selfhost is None else {
        "module_selfhost_profile": PROFILE, "target_triple": TARGET, "object_format": "elf"}


def check_current(service, context=None):
    producer = service.module_selfhost
    if producer is None or selected_module_selfhost_producer() is not producer:
        reject("E_HIA_MODULE_SELFHOST_PROFILE", "the issued module selfhost producer is required")
    if not _same_json(installation_manifest(), service.identities):
        reject("E_HIA_IMPLEMENTATION_STALE", "module selfhost installation changed")
    if context is not None:
        service._budget(context)
        if service._remaining_ms(context) <= 0:
            reject("E_HIA_BUDGET", "module selfhost context deadline expired")
    return producer


def _context(service, ref):
    context = service._context(ref)
    if (context.get("module_selfhost_profile") != PROFILE
            or type(context.get("module_selfhost_entry")) is not str
            or context.get("baseline_program") is not None
            or context.get("foreign_buffer_exports") != []
            or context.get("compile_only") is not True
            or context.get("execution_workload") is not False):
        reject("E_HIA_MODULE_SELFHOST_PROFILE", "an issued compile-only module context is required")
    return context


def _seconds(service, context):
    check_current(service, context)
    return min(300.0, service._remaining_ms(context) / 1000,
               context["budget"]["max_native_wall_ms"] / 1000)


def _metadata(service, context_ref, source_ref):
    return {"context": context_ref, "source": source_ref, "installation": service.identities}


def _admit(service, raw, context):
    producer = check_current(service, context)
    result = producer.admit_workspace(raw, entry=context["module_selfhost_entry"],
                                      timeout_seconds=_seconds(service, context))
    check_current(service, context)
    return result


def _mapping(service, source_ref, raw, admitted, *, positioned, unavailable=None):
    # Mapping consumes the same completed graph and original position arena.
    from .hia_module_source_map import _mapping_for_module_link
    from .hia_context_source_map import _complete_mapping_for_module_link
    from .hia_complete_source_map import CompleteSourceMapUnavailable
    from .hia_source_map import publish_source_map
    try:
        if positioned is None:
            raise ValueError(unavailable or "original positions unavailable")
        report = {**admitted["interfaces"], "structural_origin": admitted["origin"]}
        mapping = _mapping_for_module_link(admitted["program"], report, positioned,
                                           source_name=source_ref["uri"], target=TARGET)
        result = {"source_map": publish_source_map(service.store, mapping)}
        try:
            complete = _complete_mapping_for_module_link(admitted["program"], report,
                positioned, source_name=source_ref["uri"], target=TARGET)
            result["complete_source_map"] = publish_source_map(service.store, complete)
            result["complete_source_mapping"] = {
                "status": "complete", "same_native_graph": True,
                "mapping_grants_admission": False, "mapping_grants_execution": False}
        except CompleteSourceMapUnavailable as error:
            result["complete_source_mapping"] = {
                "status": "unavailable", "complete": False, "reason": str(error)[:4096]}
        return {**result, "machine_mapping": {"status": "unavailable",
                "reason": "the pinned object continuation supplies no machine-location map"}}
    except (ValueError, KeyError, OverflowError, OSError, RuntimeError) as error:
        return {"source_mapping": {"status": "unavailable", "source_format": MCP_FORMAT,
                                   "reason": str(error)[:4096]},
                "machine_mapping": {"status": "unavailable",
                                   "reason": "source mapping is not a machine-location map"}}


def create_candidate(service, args):
    context = _context(service, args["context"])
    change = args["change"]
    if change["kind"] != "import" or change.get("format") != MCP_FORMAT:
        reject("E_HIA_MODULE_SELFHOST_PROFILE",
               "module selfhost imports only the explicit declared module-workspace format")
    raw, _ = service.store.get(change["source"], kind="input")
    check_current(service, context)
    from .hia_module_source_map import typed_module_positions
    positioned, mapping_unavailable = None, None
    try:
        positioned = typed_module_positions(raw)
    except (ValueError, KeyError, OverflowError, OSError, RuntimeError) as failure:
        # Position availability never replaces the original graph/Core outcome.
        mapping_unavailable = str(failure)[:4096]
    from .hia_module_interface import ModuleInterfaceRejected, _module_interface_source_scope
    try:
        with _module_interface_source_scope(raw):
            admitted = _admit(service, raw, context)
    except ModuleInterfaceRejected as error:
        from .hia_module_source_map import module_interface_rejection
        error.pending_module_interface_diagnostic = module_interface_rejection(
            error, raw, positioned=positioned, source_artifact=change["source"],
            unavailable=mapping_unavailable)
        raise
    except HIAProgramRejected as error:
        from .hia_module_source_map import module_rejection
        error.pending_core_diagnostic = module_rejection(
            error, raw, positioned=positioned, source_artifact=change["source"],
            target=TARGET, unavailable=mapping_unavailable)
        raise
    metadata = _metadata(service, args["context"], change["source"])
    interfaces_ref = service.store.json(admitted["interfaces"], "module-selfhost-interfaces", metadata)
    projection_ref = service.store.put(admitted["projection"], "module-selfhost-projection", metadata)
    origin_ref = service.store.json(admitted["origin"], "module-selfhost-origin", metadata)
    record = {
        "schema": BINDING_SCHEMA, "context": args["context"], "source": change["source"],
        "source_sha256": sha256(raw).hexdigest(), "input_format": MCP_FORMAT,
        "entry": context["module_selfhost_entry"],
        "canonical_core_sha256": admitted["program"].sha256,
        "interfaces": interfaces_ref, "projection": projection_ref, "origin": origin_ref,
        "selected_binding": admitted["binding"], "installation": service.identities,
        "profile": PROFILE, "target_executed": False, "machine_refinement_proved": False,
    }
    record_ref = service.store.json(record, "module-selfhost-binding")
    candidate = service.store.put(admitted["program"].canonical_bytes, "core", {
        "schema": CANDIDATE_SCHEMA, "context": args["context"],
        "module_selfhost_binding": record_ref, "installation": service.identities})
    mapping = _mapping(service, change["source"], raw, admitted,
                       positioned=positioned, unavailable=mapping_unavailable)
    check_current(service, context)
    diagnostic = service.store.json({
        "schema": "hepta.hia.agent.candidate-diagnostic.v1",
        "core_admitted": True, "core_sha256": admitted["program"].sha256,
        "module_selfhost_binding": record_ref, "interfaces": interfaces_ref,
        "projected_workspace": projection_ref, "original_source": change["source"],
        "native_graph_called": True, "selfhost_compiler_called": False,
        "behavior_equivalence_proved": False, "target_executed": False, **mapping,
    }, "candidate-diagnostic")
    return {"candidate": candidate, "base_program": None, "diagnostics": diagnostic,
            "core_admitted": True, "behavior_equivalence_proved": False, "adopted": False}


def candidate_inputs(service, candidate_ref, context_ref=None, *, fresh_admission):
    producer = check_current(service)
    canonical, metadata = service.store.get(candidate_ref, kind="core")
    keys(metadata, ("schema", "context", "module_selfhost_binding", "installation"),
         label="module selfhost candidate metadata")
    if (metadata["schema"] != CANDIDATE_SCHEMA or not _same_json(metadata["installation"], service.identities)
            or context_ref is not None and metadata["context"] != context_ref):
        reject("E_HIA_RECEIPT_BINDING", "candidate is not the issued module selfhost candidate")
    context_ref = metadata["context"]
    context = _context(service, context_ref)
    record, _ = service.store.get_json(metadata["module_selfhost_binding"], kind="module-selfhost-binding")
    keys(record, ("schema", "context", "source", "source_sha256", "input_format", "entry",
                  "canonical_core_sha256", "interfaces", "projection", "origin",
                  "selected_binding", "installation", "profile",
                  "target_executed", "machine_refinement_proved"),
         label="module selfhost candidate binding")
    if (record["schema"] != BINDING_SCHEMA or record["context"] != context_ref
            or record["entry"] != context["module_selfhost_entry"]
            or not _same_json(record["installation"], service.identities) or record["profile"] != PROFILE
            or record["input_format"] != MCP_FORMAT or record["target_executed"] is not False
            or record["machine_refinement_proved"] is not False
            or record["canonical_core_sha256"] != sha256(canonical).hexdigest()
            or not _same_json(record["selected_binding"], producer.binding())):
        reject("E_HIA_RECEIPT_BINDING", "module selfhost candidate binding differs")
    raw, _ = service.store.get(record["source"], kind="input")
    if len(raw) > MAX_WORKSPACE_BYTES or sha256(raw).hexdigest() != record["source_sha256"]:
        reject("E_HIA_RECEIPT_BINDING", "retained original module input differs")
    interfaces, observed = service.store.get_json(record["interfaces"], kind="module-selfhost-interfaces")
    expected_metadata = _metadata(service, context_ref, record["source"])
    projection, projection_metadata = service.store.get(record["projection"], kind="module-selfhost-projection")
    origin, origin_metadata = service.store.get_json(record["origin"], kind="module-selfhost-origin")
    if any(not _same_json(value, expected_metadata) for value in (observed, projection_metadata, origin_metadata)):
        reject("E_HIA_RECEIPT_BINDING", "retained module observations belong to another source")
    graph = {key: value for key, value in interfaces["graph"].items()
             if key not in ("native_graph_input_sha256", "native_graph_result_sha256")}
    if (check_module_workspace_receipt(raw, canonical, graph, interfaces, target=TARGET) != projection
            or graph["native_image_sha256"] != record["selected_binding"]["graph_image_sha256"]):
        reject("E_HIA_RECEIPT_BINDING", "retained module graph or projection differs")
    fresh = None
    if fresh_admission:
        fresh = _admit(service, raw, context)
        if (fresh["program"].canonical_bytes != canonical
                or not _same_json(fresh["interfaces"], interfaces) or fresh["projection"] != projection
                or not _same_json(fresh["origin"], origin) or not _same_json(fresh["binding"], record["selected_binding"])):
            reject("E_HIA_RECEIPT_BINDING", "fresh entire module admission differs from the issued candidate")
        program = fresh["program"]
    else:
        program = verify_program(canonical)
        if program.canonical_bytes != canonical:
            reject("E_HIA_RECEIPT_BINDING", "retained complete Core is not canonical")
    check_current(service, context)
    return {"program": program, "canonical": canonical, "original_raw": raw,
            "context": context, "record": record, "interfaces": interfaces,
            "origin": origin, "projection": projection,
            "binding_artifact": metadata["module_selfhost_binding"],
            "fresh_admission": fresh}


def _admission_evidence(info):
    return {"module_selfhost_binding": info["binding_artifact"],
            "source": info["record"]["source"], "entry": info["record"]["entry"],
            "interfaces": info["record"]["interfaces"], "projection": info["record"]["projection"],
            "canonical_core_sha256": info["record"]["canonical_core_sha256"],
            "selected_binding": info["record"]["selected_binding"],
            "observation_semantics": "completed original native module graph, explicit interfaces and whole-Core admission; not compiler execution or machine refinement"}


def core_admission_evidence(info):
    if info["fresh_admission"] is None:
        reject("E_HIA_RECEIPT_BINDING", "fresh complete module admission is required")
    return _admission_evidence(info)


def check_core_admission_evidence(evidence, info):
    if not _same_json(evidence.get("module_selfhost_admission"), _admission_evidence(info)):
        reject("E_HIA_RECEIPT_BINDING", "retained module evidence belongs to another candidate")


def _core_receipts(service, refs, context_ref, candidate_ref):
    if type(refs) is not list or not refs:
        reject("E_HIA_CLAIM_REQUIRED", "module object emission requires the original Core-admission receipt")
    records = [service._verification(ref, context_ref, candidate_ref) for ref in refs]
    if not any(record["subject"] == {"kind": "core"} and record["base_program"] is None
               and any(check["claim"] == "core_admission" and check["status"] == "proved"
                       for check in record["checks"]) for record in records):
        reject("E_HIA_CLAIM_REQUIRED", "module emission requires exact retained Core admission")
    return records


def _check_build(service, info, built, data):
    producer = check_current(service, info["context"])
    keys(built, ("schema", "status", "backend", "target", "kind", "interfaces",
                 "native", "binding", "claims"), label="original module selfhost build")
    inner = built["native"]
    producer.check_receipt(inner, info["program"], data)
    expected = {
        "schema": "hepta.hia.module-interface-selfhost-build.v1",
        "status": "VERIFIED_CORE_SELFHOST_BUILD", "backend": "selfhost",
        "target": TARGET, "kind": "object", "interfaces": info["interfaces"], "native": inner,
        "binding": {
            "linked_core_sha256": info["program"].sha256,
            "interface_sha256": info["interfaces"]["interface_sha256"],
            "workspace_input_sha256": info["interfaces"]["workspace_input_sha256"],
            "native_graph_image_sha256": info["record"]["selected_binding"]["graph_image_sha256"],
            "object_sha256": sha256(data).hexdigest(), "artifact_sha256": sha256(data).hexdigest(),
            "compiler_manifest_sha256": info["record"]["selected_binding"]["compiler"]["compiler_manifest_sha256"],
            "compiler_executable_sha256": info["record"]["selected_binding"]["compiler"]["compiler_executable_sha256"],
        },
        "claims": {
            "module_contracts_checked": True, "exact_linked_core_built": True,
            "original_selfhost_core_admission_called": True, "native_graph_receipt_retained": True,
            "direct_machine_code": True, "python_emitter_used": False, "llvm_codegen_used": False,
            "external_linker_used": False, "module_adapter_inlining_used": False,
            "fallback_used": False, "source_map_emitted": False, "machine_map_emitted": False,
            "backend_refinement_proved": False, "generated_program_executed": False,
            "MCP_available": False, "whole_language_self_hosted": False,
        },
    }
    if not _same_json(built, expected):
        reject("E_HIA_RECEIPT_BINDING", "original module continuation receipt differs from its complete inputs")
    return built


def _native_metadata(service, info, args, producer_receipt):
    return {
        "schema": NATIVE_SCHEMA, "context": args["context"], "candidate": args["candidate"],
        "module_selfhost_binding": info["binding_artifact"], "installation": service.identities,
        "core_sha256": info["program"].sha256, "backend_profile": service.profiles["backend"],
        "target_profile": service.profiles["target"], "output_kind": "object",
        "codegen": args["codegen"], "producer_receipt": producer_receipt,
        "target_executed": False, "machine_map_emitted": False, **selection_fields(service),
    }


def emit_candidate(service, args):
    context = _context(service, args["context"])
    producer = check_current(service, context)
    service._profile(args["backend_profile"], "backend")
    if args["output_kind"] != "object" or args["codegen"]["kind"] != "canonical":
        reject("E_HIA_MODULE_SELFHOST_PROFILE", "module selfhost emits only canonical unexecuted objects")
    service._profile(args["codegen"]["lowering_profile"], "lowering")
    info = candidate_inputs(service, args["candidate"], args["context"], fresh_admission=False)
    _core_receipts(service, args["verification_receipts"], args["context"], args["candidate"])
    parent = Path(tempfile.mkdtemp(prefix="module-selfhost-build-", dir=service.store.root))
    output = parent / "module.o"
    completed = False
    try:
        built = producer.build_workspace(
            info["original_raw"], output, entry=info["record"]["entry"],
            expected_canonical_core=info["canonical"], expected_interfaces=info["interfaces"],
            expected_binding=info["record"]["selected_binding"],
            timeout_seconds=_seconds(service, context))
        if built["native"].get("output") != str(output):
            reject("E_HIA_RECEIPT_BINDING", "module compiler returned a different output path")
        data = stable_read(output, MAX_OBJECT_BYTES)
        _check_build(service, info, built, data)
        producer_ref = service.store.json(built, "module-selfhost-producer-receipt",
            _metadata(service, args["context"], info["record"]["source"]))
        metadata = _native_metadata(service, info, args, producer_ref)
        native_ref = service.store.put(data, "native", metadata)
        record = {
            **metadata, "schema": BUILD_SCHEMA, "native_artifact": native_ref,
            "verification_receipts": args["verification_receipts"],
            "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False, "linker_used": False,
            "native_execution_observed": False, "machine_refinement_proved": False, "adopted": False,
        }
        build_ref = service.store.json(record, "build-receipt")
        read_build(service, build_ref, args["context"], native_ref, args["candidate"])
        check_current(service, context)
        shutil.rmtree(parent)
        check_current(service, context)
        completed = True
        return {
            "candidate": args["candidate"], "native_artifact": native_ref, "build_receipt": build_ref,
            "backend_profile": service.profiles["backend"], "target_profile": service.profiles["target"],
            "codegen_backend": producer.codegen_backend,
            "llvm_codegen_used": False, "external_assembler_used": False, "linker_used": False,
            "native_execution_observed": False, "adopted": False, **selection_fields(service),
        }
    except BaseException as error:
        retained, retention_error = None, None
        try:
            if output.exists():
                retained = service.store.put(stable_read(output, MAX_OBJECT_BYTES),
                    "module-selfhost-failed-object", _metadata(service, args["context"], info["record"]["source"]))
        except BaseException as capture:
            retention_error = type(capture).__name__ + ": " + str(capture)
        try:
            error.details_artifact = service.store.json({
                "schema": "hepta.hia.agent.module-selfhost-build-diagnostic.v1",
                "approved": False, "context": args["context"], "candidate": args["candidate"],
                "retained_private_directory": str(parent), "retained_object": retained,
                "retention_error": retention_error, "capture": getattr(error, "capture", None),
                "inner_stream_bodies_invented": False, "target_executed": False,
                "error": {"type": type(error).__name__, "message": str(error)},
            }, "module-selfhost-build-diagnostic")
        except BaseException as capture:
            error.add_note("module build diagnostic retention failed: " + type(capture).__name__)
        raise


def read_build(service, receipt_ref, context_ref, native_ref, candidate_ref=None):
    check_current(service)
    record, _ = service.store.get_json(receipt_ref, kind="build-receipt")
    if (record.get("schema") != BUILD_SCHEMA or record.get("context") != context_ref
            or record.get("native_artifact") != native_ref
            or not _same_json(record.get("installation"), service.identities)
            or candidate_ref is not None and record.get("candidate") != candidate_ref):
        reject("E_HIA_RECEIPT_BINDING", "module build belongs to another issued subject")
    info = candidate_inputs(service, record["candidate"], context_ref, fresh_admission=False)
    data, metadata = service.store.get(native_ref, kind="native")
    expected = _native_metadata(service, info, {
        "context": context_ref, "candidate": record["candidate"],
        "codegen": {"kind": "canonical", "lowering_profile": service.profiles["lowering"]}},
        record["producer_receipt"])
    if not _same_json(metadata, expected) or any(not _same_json(record.get(name), value) for name, value in expected.items()
                                  if name != "schema"):
        reject("E_HIA_RECEIPT_BINDING", "module object metadata differs")
    built, observed = service.store.get_json(record["producer_receipt"], kind="module-selfhost-producer-receipt")
    if not _same_json(observed, _metadata(service, context_ref, info["record"]["source"])):
        reject("E_HIA_RECEIPT_BINDING", "module producer receipt has a different original source")
    _check_build(service, info, built, data)
    if (len(data) > MAX_OBJECT_BYTES
            or record.get("codegen_backend") != service.module_selfhost.codegen_backend
            or any(record.get(name) is not False for name in (
                "llvm_codegen_used", "external_assembler_used", "linker_used",
                "native_execution_observed", "machine_refinement_proved", "adopted"))):
        reject("E_HIA_RECEIPT_BINDING", "retained module object exceeds its issued scope")
    _core_receipts(service, record.get("verification_receipts"), context_ref, record["candidate"])
    check_current(service, info["context"])
    return record, data, (data,), info["program"]


def replay(service, tool, result, args):
    if tool == "hia_candidate":
        info = candidate_inputs(service, result["candidate"], args["context"], fresh_admission=False)
        if (args["change"]["kind"] != "import" or args["change"].get("format") != MCP_FORMAT
                or info["record"]["source"] != args["change"]["source"]):
            reject("E_HIA_RECEIPT_BINDING", "cached module candidate differs from the original input")
    elif tool == "hia_emit":
        if (result.get("candidate") != args["candidate"]
                or result.get("backend_profile") != service.profiles["backend"]
                or result.get("target_profile") != service.profiles["target"]
                or result.get("codegen_backend") != service.module_selfhost.codegen_backend
                or any(result.get(name) != value for name, value in selection_fields(service).items())):
            reject("E_HIA_RECEIPT_BINDING", "cached module object differs from the selected producer")
        record = read_build(service, result["build_receipt"], args["context"],
                            result["native_artifact"], args["candidate"])[0]
        if any(not _same_json(record[name], args[name]) for name in ("codegen", "output_kind", "verification_receipts")):
            reject("E_HIA_RECEIPT_BINDING", "cached module build differs from the original request")


def profile_bodies(service, common):
    producer = check_current(service).description()
    return {
        "compiler": {**common, "schema": "hepta.hia.agent.compiler-profile.v1",
            "backend": "hia-selfhost-module", "producer": producer,
            "implicit_profitability_optimizer": False, "llvm_codegen": False, "external_assembler": False},
        "backend": {**common, "schema": "hepta.hia.agent.backend-profile.v1",
            "profile": PROFILE, "target": TARGET, "producer": producer,
            "core_schemas": producer["core_schemas"],
            "candidate_import_format": MCP_FORMAT, "candidate_import_formats": [MCP_FORMAT],
            "workspace_schemas": producer["workspace_schemas"],
            "workload_schema": "hepta.hia.agent.compile-only-workload.v1",
            "output_kinds": ["object"], "object_format": "elf", "codegen_kinds": ["canonical"],
            "foreign_buffer_exports": False, "machine_plans": False, "linker": None,
            "whole_workspace_core_admission": "original native module graph, declared interfaces and entire linked primitive Core",
            "retained_inputs": "original wrapper, exact projection, full canonical Core, graph/interface receipt and both operator selections",
            "module_adapter_inlining_used": False, "fallback_used": False,
            "machine_map_available": False, "target_execution_enabled": False,
            "evaluate_supported": False, "adopt_supported": False, "rollback_supported": False,
            "slot_invocation_supported": False, "whole_worker_self_hosted": False,
            "whole_native_delivery_qualified": False, "universal_backend_refinement_proved": False},
        "validation": {**common, "schema": "hepta.hia.agent.validation-profile.v1",
            "supported_claims": ["core_admission"], "supported_subjects": ["core"],
            "core_admission": "fresh original native graph, explicit import/export/effects/returned-loan contracts and whole-Core admission",
            "retained_inputs": "issued original workspace and exact full canonical Core, graph receipt and fixed compiler/graph selection",
            "behavior_equivalence": "unsupported", "machine_plan_refinement": "unsupported",
            "encoding_check": "unsupported", "independent_native_refinement": {"available": False,
                "reason": "module object emission neither proves machine refinement nor executes the generated object"},
            "sample_tests_are_proofs": False, "unscoped_legacy_receipts_accepted": False},
    }


def discovery_examples():
    # Reuse only the already public declared-module data template, not its
    # three-owner Typed selection, executable builder or native qualification.
    from .hia_typed_workspace_agent import discovery_examples as module_examples
    previous = module_examples()
    return {
        "schema": "hepta.hia.agent.module-selfhost-examples.v1",
        "module_workspace": previous["module_workspace"],
        "workload": previous["workload"], "objective": previous["objective"],
        "cost_policy": previous["cost_policy"], "change_format": MCP_FORMAT,
        "output_kind": "object", "codegen_kind": "canonical",
        "examples_admitted_or_executed": False,
        "workspace_entry_names_module": True,
        "workload_entry_names_scalar_public_export": True,
        "compiler_or_graph_selection_in_tool_arguments": False,
        "source_map_is_machine_map": False,
    }
