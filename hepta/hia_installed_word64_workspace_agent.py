"""Server-issued installed word64 candidates and unexecuted linked artifacts.

The fresh controller and native child have separate actual owner admissions.
Stored replay checks original bytes and their original record relationships;
it never reconstitutes live inode custody or transfers old process authority.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import tempfile

from .hia_agent_contract import installation_manifest
from .hia_agent_store import AgentRejected, decode_data, keys, reject, wire
from .hia_program import verify_program
from .hia_installed_word64_workspace_selection import (
    PROFILE, TARGET, InstalledWord64Selection, selected_word64_workspace, ENTRY_PROTOCOL, SCOPE,
)
from . import hia_installed_word64_workspace_bridge as bridge
from . import hia_installed_word64_workspace_owner as native

CANDIDATE_SCHEMA = "hepta.hia.agent.installed-word64-candidate.v1"
BINDING_SCHEMA = "hepta.hia.agent.installed-word64-binding.v1"
BUILD_SCHEMA = "hepta.hia.agent.build.installed-word64-elf.v1"
NATIVE_SCHEMA = "hepta.hia.agent.installed-word64-native.v1"
RAW_SCHEMA = "hepta.hia.agent.installed-word64-originals.v2"
OBSERVATION_SCHEMA = "hepta.hia.agent.installed-word64-owned-observation.v1"
MAX_FILES = native.MAX_OUTPUT_FILES + bridge.MAX_CONTROLLER_FILES + 1
MAX_ORIGINAL_CHUNK_BYTES = 1 << 20
same, digest = native.same, native.digest


def _require(condition, message):
    if not condition:
        reject("E_HIA_INSTALLED_WORD64", message)


def _json(value):
    return decode_data(wire(value))


def selection_fields(service):
    check_current(service)
    return {"word64_workspace_profile": PROFILE, "target_triple": TARGET, "object_format": "elf"}


def check_current(service, context=None):
    selected = service.word64_workspace
    _require(type(selected) is InstalledWord64Selection and selected_word64_workspace() is selected,
             "no current exclusive installed word64 selection")
    selected.check_selection()
    _require(same(installation_manifest(), service.identities), "installed word64 implementation changed")
    if context is not None:
        service._budget(context)
        if service._remaining_ms(context) <= 0:
            reject("E_HIA_BUDGET", "original word64 context deadline expired")
    return selected


def current_binding(service, context=None):
    return _json({"schema": "hepta.hia.agent.installed-word64-selection.v1",
        "producer_profile": PROFILE, "installation": service.identities,
        "selection": check_current(service, context).identity(),
        "entry_protocol": ENTRY_PROTOCOL, "scope": SCOPE})


def _context(service, context_ref):
    context = service._context(context_ref)
    _require(context.get("word64_workspace_profile") == PROFILE
             and type(context.get("word64_workspace_entry")) is str
             and context.get("baseline_program") is None
             and same(context.get("foreign_buffer_exports"), [])
             and context.get("compile_only") is True and context.get("execution_workload") is False,
             "an issued compile-only installed word64 context is required")
    return context


def _original_name(name):
    _require(type(name) is str
             and (Path(name).name == name or name == "native/" + Path(name).name)
             and Path(name).name not in ("", ".", ".."), "closed original operation name required")


def _original_length(value):
    _require(type(value) is str and 1 <= len(value) <= len(str(bridge.MAX_RETAINED_BYTES))
             and value.isascii() and value.isdecimal(),
             "retained original length must be a bounded decimal string")
    result = int(value)
    _require(str(result) == value and result <= bridge.MAX_RETAINED_BYTES,
             "retained original length is noncanonical or exceeds its fixed bound")
    return result


def _original_hash(value):
    _require(type(value) is str and len(value) == 64
             and all(char in "0123456789abcdef" for char in value),
             "retained original digest must be a lowercase SHA256")


def _chunk_metadata(service, context_ref, operation, name, length, file_hash, offset, size):
    return {"filename": name, "context": context_ref, "operation": operation,
            "installation": service.identities, "offset": str(offset),
            "byte_length": str(size), "file_byte_length": str(length), "file_sha256": file_hash}


def _retain(service, files, context_ref, operation):
    _require(type(files) is dict and 0 < len(files) <= MAX_FILES,
             "complete original operation retention exceeds its fixed bound")
    total = 0
    # Admit the entire inventory before writing any chunk. Chunking changes
    # transport extent only: every original byte remains in the same 64 MiB sum.
    for name, raw in files.items():
        _original_name(name)
        _require(type(raw) is bytes, "original operation bytes required")
        total += len(raw)
        _require(total <= bridge.MAX_RETAINED_BYTES,
                 "complete original operation retention exceeds its fixed bound")
    rows = {}
    for name, raw in sorted(files.items()):
        length, file_hash = len(raw), digest(raw)
        chunks = []
        # An empty original has exactly one zero-length chunk at offset zero.
        for offset in range(0, max(1, length), MAX_ORIGINAL_CHUNK_BYTES):
            chunk = raw[offset:offset + MAX_ORIGINAL_CHUNK_BYTES]
            chunk_hash = digest(chunk)
            reference = service.store.put(chunk, "installed-word64-original-chunk",
                _chunk_metadata(service, context_ref, operation, name, length,
                                file_hash, offset, len(chunk)))
            chunks.append({"artifact": reference, "offset": str(offset),
                           "byte_length": str(len(chunk)), "sha256": chunk_hash})
        rows[name] = {"byte_length": str(length), "sha256": file_hash, "chunks": chunks}
    return service.store.json({"schema": RAW_SCHEMA, "installation": service.identities,
        "context": context_ref, "operation": operation, "files": rows,
        "chunk_byte_limit": str(MAX_ORIGINAL_CHUNK_BYTES),
        "historical_inode_custody_restored": False}, "installed-word64-originals")


def _load(service, reference, context_ref, operation):
    value, _ = service.store.get_json(reference, kind="installed-word64-originals")
    keys(value, ("schema", "installation", "context", "operation", "files",
                 "chunk_byte_limit", "historical_inode_custody_restored"),
         label="word64 original inventory")
    _require(value["schema"] == RAW_SCHEMA and same(value["installation"], service.identities)
             and same(value["context"], context_ref) and value["operation"] == operation
             and value["chunk_byte_limit"] == str(MAX_ORIGINAL_CHUNK_BYTES)
             and value["historical_inode_custody_restored"] is False
             and type(value["files"]) is dict and 0 < len(value["files"]) <= MAX_FILES,
             "retained originals belong to another installation, context or operation")
    total = 0
    # Check every declared file extent and every canonical chunk boundary before
    # fetching any raw artifact or allocating a reconstructed original.
    for name, row in value["files"].items():
        _original_name(name)
        keys(row, ("byte_length", "sha256", "chunks"), label="word64 original file")
        length = _original_length(row["byte_length"])
        _original_hash(row["sha256"])
        total += length
        _require(total <= bridge.MAX_RETAINED_BYTES, "retained original aggregate bound exceeded")
        count = max(1, (length + MAX_ORIGINAL_CHUNK_BYTES - 1) // MAX_ORIGINAL_CHUNK_BYTES)
        _require(type(row["chunks"]) is list and len(row["chunks"]) == count,
                 "retained original chunk inventory is incomplete or noncanonical")
        for index, chunk in enumerate(row["chunks"]):
            keys(chunk, ("artifact", "offset", "byte_length", "sha256"), label="word64 original chunk")
            offset = index * MAX_ORIGINAL_CHUNK_BYTES
            size = min(MAX_ORIGINAL_CHUNK_BYTES, length - offset)
            _require(chunk["offset"] == str(offset) and chunk["byte_length"] == str(size),
                     "retained original chunk order or extent differs")
            _original_hash(chunk["sha256"])
            keys(chunk["artifact"], ("id", "sha256", "uri"), label="word64 original chunk reference")
            _require(chunk["artifact"]["sha256"] == chunk["sha256"],
                     "retained original chunk reference digest differs")
    files = {}
    for name, row in value["files"].items():
        length, parts = int(row["byte_length"]), []
        for chunk in row["chunks"]:
            raw, metadata = service.store.get(chunk["artifact"], kind="installed-word64-original-chunk")
            _require(type(raw) is bytes and len(raw) <= MAX_ORIGINAL_CHUNK_BYTES
                     and chunk["byte_length"] == str(len(raw)) and chunk["sha256"] == digest(raw)
                     and same(metadata, _chunk_metadata(service, context_ref, operation, name,
                         length, row["sha256"], int(chunk["offset"]), len(raw))),
                     "retained original chunk bytes or server custody metadata differ")
            parts.append(raw)
        raw = b"".join(parts)
        _require(len(raw) == length and digest(raw) == row["sha256"],
                 "reconstructed original length or digest differs")
        files[name] = raw
    return files, value


def _operation(service, context, workspace, entry, operation, expected_core=None):
    check_current(service, context)
    parent = Path(tempfile.mkdtemp(prefix="installed-word64-", dir=service.store.root))
    try:
        result = bridge.invoke(service, context, workspace, entry, parent / "controller",
                               operation=operation, expected_core=expected_core)
        check_current(service, context)
        originals = _retain(service, result["files"], context["ref"], operation)
        check_current(service, context)
        return result, originals
    except BaseException as error:
        # Original private controller/native files remain in this directory,
        # including failures and incomplete owners. Nothing is retried.
        try:
            error.details_artifact = service.store.json({
                "schema": "hepta.hia.agent.installed-word64-diagnostic.v1",
                "approved": False, "context": context["ref"], "operation": operation,
                "retained_private_directory": str(parent),
                "complete_public_original_inventory": False, "target_executed": False,
                "error": {"type": type(error).__name__, "message": str(error)[:4096]},
            }, "installed-word64-diagnostic")
        except BaseException as retention:
            error.add_note("word64 diagnostic retention failed: " + type(retention).__name__)
        raise AgentRejected("E_HIA_REQUEST_UNKNOWN",
            "installed word64 operation is HOLD; observe its original owner and retained directory",
            "codegen", retry_action="observe_original",
            details_artifact=getattr(error, "details_artifact", None)) from error


class _RetainedControls:
    """Immutable service artifacts, labelled historical; never a live directory FD."""
    def __init__(self, files, path):
        self.files, self.path = files, Path(path)

    def capture_file(self, path, limit, *, allow_empty=False):
        path = Path(path)
        _require(path.parent == self.path and path.name in self.files,
                 "historical original reference escapes its closed inventory")
        raw = self.files[path.name]
        _require(type(raw) is bytes and len(raw) <= limit and (allow_empty or len(raw) > 0),
                 "historical original byte bound differs")
        # The control validators consume raw bytes only. No inode is invented.
        class Original:
            pass
        captured = Original()
        captured.raw = raw
        return captured


def _review_originals(service, files, context_ref, operation, workspace, entry, expected_core=None):
    """Rebind issued raw originals. This does not observe a new process or inode."""
    from .hia_installed_word64_owner_view import owner_specs
    from .hia_word64_workspace_products import (
        reconcile_retained_mutable_records, reconcile_compiled_result, reconcile_graph_result,
    )
    from . import hia_word64_workspace_transport as transport
    outer = native.decode(files["worker-admission.json"])
    request = bridge.validate_request(native.decode(files["controller-request.json"]))
    _require(request["operation"] == operation and request["entry"] == entry
             and same(request["context"]["context_ref"], context_ref)
             and same(request["selection"], check_current(service).identity())
             and same(request["implementation"], native.package_bindings(service.word64_workspace.original))
             and request["wrapper_sha256"] == service.word64_workspace.sha256
             and request["wrapper_path"] == str(service.word64_workspace.path)
             and request["workspace"]["bytes"] == len(workspace)
             and request["workspace"]["sha256"] == digest(workspace)
             and files["workspace.json"] == workspace,
             "retained invocation belongs to another installed workspace or context")
    _require(type(outer) is dict and outer.get("schema") == bridge.ADMISSION_SCHEMA
             and outer.get("status") == "OWNED_CONTROLLER_AND_NATIVE_ADMITTED_UNEXECUTED"
             and outer.get("operation") == operation
             and outer.get("target_image_executed") is False and outer.get("machine_refinement_proved") is False
             and outer.get("outer_Worker_deadline_available") is False
             and outer.get("actual_controller_terminal_and_ECHILD") is True
             and outer.get("actual_native_terminal_and_ECHILD") is True
             and outer.get("complete_guarded_output_recheck") is True
             and same(outer.get("selection"), request["selection"])
             and same(outer.get("original_context_projection"), request["context"])
             and outer.get("request_sha256") == digest(files["controller-request.json"]),
             "original Worker admission is not the completed bounded operation")
    pins = {name: {"bytes": len(raw), "sha256": digest(raw)}
            for name, raw in files.items() if name != "worker-admission.json"}
    _require(same(pins, outer.get("original_file_pins")), "complete retained original inventory differs")
    process_original = native.decode(files["owner.json.request.json"])
    controls = _RetainedControls({name: raw for name, raw in files.items() if "/" not in name},
                                 process_original["cwd"])
    bridge._read_inputs(controls, request)
    binding, process, exit_ns = bridge._terminal(
        controls, request, digest(files["controller-request.json"]), outer["owner"])
    _require(outer["controller_binding_sha256"] == digest(files["controller-binding.json"])
             and outer["controller_result_sha256"] == digest(files["controller-result.json"]),
             "original controller result bytes differ")
    result = native.decode(files["controller-result.json"])
    _require(result.get("schema") == bridge.RESULT_SCHEMA
             and result.get("status") == "RETURNED_AWAITING_WORKER_ADMISSION"
             and result.get("request_sha256") == digest(files["controller-request.json"])
             and result.get("controller_binding_sha256") == digest(files["controller-binding.json"])
             and result.get("operation") == operation and result.get("source_unchanged") is True
             and result.get("target_image_executed") is False and result.get("machine_refinement_proved") is False,
             "original controller result lacks its exact completed binding")
    inner_files = {name[7:]: raw for name, raw in files.items() if name.startswith("native/")}
    inner_request = native.validate_request(native.decode(inner_files["request.json"]))
    inner = native.decode(inner_files["admission.json"])
    observed = native.decode(inner_files["native-result.json"])
    complete_observed, assembly_calls, semantic_workspace = observed, 0, workspace
    assembly_representation = None
    inner_process = native.decode(inner_files["owner.json.request.json"])
    original_binding = native.decode(inner_files["child-process-binding.json"])
    inner_controls = _RetainedControls(inner_files, inner_process["cwd"])
    _require(inner_request["schema"] == native.OPERATION_SCHEMA
             and inner_request["operation"] == operation
             and same(inner_request["controller_binding"], binding)
             and same(inner_request["parent"], binding["controller"])
             and same(inner_request["selection"], service.word64_workspace.view.identity())
             and same(inner_request["implementation"], request["implementation"])
             and inner_files["workspace.json"] == workspace
             and inner_request["workspace"]["bytes"] == len(workspace)
             and inner_request["workspace"]["sha256"] == digest(workspace)
             and inner_request["controller_deadline_ns"] == process["deadline_ns"],
             "original inner request belongs to another fresh controller")
    native.validate_owner_terminal(inner["owner"], native.decode(inner_files["owner.json"]),
        inner_process, inner_request, digest(inner_files["request.json"]), inner_controls)
    inner_exit = native.bind_current_child(inner["owner"], inner_process, original_binding,
                                           inner_request, digest(inner_files["request.json"]))
    _require(inner["owner"]["receipt_sha256"] == digest(inner_files["owner.json"])
             and inner["owner"]["request_sha256"] == digest(inner_files["owner.json.request.json"])
             and process["started_ns"] <= inner_process["started_ns"] <= inner_exit <= exit_ns
             and result.get("native_admission_sha256") == outer.get("inner_admission_sha256")
                == digest(inner_files["admission.json"])
             and result.get("native_request_sha256") == inner.get("request_sha256")
                == digest(inner_files["request.json"]),
             "original nested owner/request/terminal sequence differs")
    if operation == "assembly_graph_admit":
        from .hia_installed_word64_assembly import compiler_report, request_extension
        _require(same(inner_request["assembly"], request_extension(
            service.word64_workspace.original, workspace, entry)),
            "retained assembly request changed its original input or installed frontend")
        observed, assembly_report = compiler_report(complete_observed, inner_request)
        assembly_calls = assembly_report["completed_native_calls"]
    _require(inner.get("schema") == native.ADMISSION_SCHEMA
             and inner.get("status") == ("OWNED_GRAPH_CORE_ADMITTED_UNEXECUTED" if operation in ("graph_admit", "assembly_graph_admit")
                                        else "OWNED_WORKSPACE_COMPILED_UNEXECUTED")
             and inner.get("actual_terminal_and_ECHILD_verified") is True
             and inner.get("original_product_checks_completed") is True
             and inner.get("target_execution_authority") is False
             and inner.get("ordinary_Worker_or_MCP_admission") is False
             and inner.get("process_binding_sha256") == digest(inner_files["child-process-binding.json"])
             and inner.get("native_sha256") == digest(inner_files["native-result.json"])
             and observed.get("schema") == native.NATIVE_SCHEMA
             and observed.get("status") == "RETURNED_AWAITING_PARENT_ADMISSION"
             and observed.get("request_sha256") == digest(inner_files["request.json"])
             and observed.get("process_binding_sha256") == digest(inner_files["child-process-binding.json"])
             and observed.get("source_unchanged") is True and observed.get("target_executed") is False
             and observed.get("ordinary_Worker_or_MCP_admission") is False
             and same(observed.get("selection"), inner_request["selection"])
             and same(inner.get("result"), observed.get("result")),
             "original native result is not the admitted operation")
    compiled = observed["result"]
    rows = observed.get("observations")
    module_count = (compiled.get("module_count") if operation in ("graph_admit", "assembly_graph_admit")
                    else len(compiled.get("modules", [])))
    _require(type(rows) is list and native.integer(observed.get("completed_native_calls"), minimum=1)
             and observed["completed_native_calls"] == len(rows)
             and type(inner.get("completed_native_calls")) is int
             and inner["completed_native_calls"] == len(rows) + assembly_calls
             and type(inner.get("actual_guarded_mutable_files_reconciled")) is int
             and inner["actual_guarded_mutable_files_reconciled"] == 2 * (len(rows) + assembly_calls)
             and set(inner_files) == native.operation_output_names(inner_request, module_count, len(rows) + assembly_calls)
                | {"admission.json"}
             and native.integer(compiled.get("started_ns")) and native.integer(compiled.get("completed_ns"))
             and inner_process["started_ns"] <= compiled["started_ns"] <= compiled["completed_ns"] <= inner_exit,
             "retained original finite call inventory or interval differs")
    outer_names = set(bridge.CONTROLLER_FILES) | {"worker-admission.json"}
    if operation == "full_compile":
        outer_names.add("expected-core.json")
        _require(type(expected_core) is bytes and files["expected-core.json"] == expected_core
                 and inner_files["expected-core.json"] == expected_core
                 and inner_files["complete-core.json"] == expected_core
                 and inner_request["expected_core"]["bytes"] == len(expected_core)
                 and inner_request["expected_core"]["sha256"] == digest(expected_core)
                 and same(inner_request["expected_core"], request["expected_core"]),
                 "retained full compilation differs from the issued exact Core")
    else:
        _require(expected_core is None and inner_request["expected_core"] is None,
                 "retained graph admission cannot claim an issued full compilation")
    _require(set(name for name in files if "/" not in name) == outer_names,
             "retained controller original names differ")
    specs = owner_specs()
    sequence = (("graph",) if operation in ("graph_admit", "assembly_graph_admit")
                else ("graph",) + ("frontend", "object") * module_count + ("linker",))
    previous = compiled["started_ns"]
    _require(len(sequence) == len(rows), "retained owner role sequence differs")
    for index, (row, role) in enumerate(zip(rows, sequence, strict=True)):
        _require(type(row) is dict and type(row.get("sequence")) is int and row["sequence"] == index
                 and row.get("role") == role and row.get("ABI") == "classic-six-C-arguments"
                 and row.get("image_sha256") == specs[role]["sha256"]
                 and native.integer(row.get("core_u32"), maximum=0xffffffff)
                 and native.integer(row.get("native_started_ns")) and native.integer(row.get("native_finished_ns"))
                 and previous <= row["native_started_ns"] <= row["native_finished_ns"] <= compiled["completed_ns"]
                 and same(native.decode(inner_files["call-%03d.observation.json" % index]), row),
                 "retained original call role, full-width result or timing differs")
        previous = row["native_finished_ns"]
        source = inner_files["call-%03d.input.bin" % index]
        public = compiled["modules"][(index - 1) // 2]["public"] if role == "frontend" else None
        out, scratch = native.original_initials(role, source, public)
        _require(type(row.get("output_bytes")) is int and type(row.get("workspace_bytes")) is int
                 and row["output_bytes"] == len(out) and row["workspace_bytes"] == len(scratch)
                 and row["output_initial_sha256"] == digest(out)
                 and row["workspace_initial_sha256"] == digest(scratch),
                 "retained original native allocation or initialization differs")
    recorded = inner.get("output_files")
    _require(type(recorded) is dict and set(recorded) == set(inner_files) - {"admission.json"},
             "original native custody inventory differs")

    class RetainedOriginalCaptures:
        # These identities are read from the original owner admission and
        # cross-checked against original call records. They are historical
        # witness fields, never a stat of current mutable storage.
        ROLES = {role: (spec["source"], spec["source_sha256"], spec["sha256"], spec["bytes"])
                 for role, spec in specs.items()}
        recorded_names = frozenset(inner_files)
        path = inner_controls.path

        @staticmethod
        def capture_file(path, limit):
            path = Path(path)
            _require(path.parent == inner_controls.path and path.name in recorded,
                     "historical product read escapes the issued original inventory")
            raw = inner_files[path.name]
            row = recorded[path.name]
            _require(type(row) is dict and set(row) == {"pin", "limit", "allow_empty"}
                     and type(row["limit"]) is int and len(raw) <= row["limit"]
                     and type(row["allow_empty"]) is bool and (row["allow_empty"] or len(raw) > 0),
                     "original capture bounds differ")
            pin = row["pin"]
            _require(type(pin) is dict and set(pin) == {"bytes", "sha256", "identity"}
                     and type(pin["bytes"]) is int and pin["bytes"] == len(raw)
                     and pin["sha256"] == digest(raw) and len(raw) <= limit
                     and type(pin["identity"]) is list and len(pin["identity"]) == 9
                     and all(type(number) is int for number in pin["identity"])
                     and pin["identity"][6] == len(raw),
                     "original byte and recorded physical witness differ")
            return native._Capture(path, raw, tuple(pin["identity"]))

    for name in recorded:
        RetainedOriginalCaptures.capture_file(inner_controls.path / name, (64 << 20) + 96)
    if operation == "assembly_graph_admit":
        from .hia_installed_word64_assembly import reconcile_representation
        assembly_representation = reconcile_representation(RetainedOriginalCaptures,
            inner_request, complete_observed, original_binding, inner_process, inner_exit, workspace,
            expected_producer=inner_request["assembly"]["producer"], retained=True)
        _require(assembly_representation["assembly_calls"] == assembly_calls
                 and same(assembly_representation["compiler"], observed),
                 "retained assembly and graph readbacks differ")
        semantic_workspace = assembly_representation["workspace"]
    before = native.decode(inner_files["installed-word64-selection.before.json"])
    after = native.decode(inner_files["installed-word64-selection.after.json"])
    _require(same(before, inner_request["selection"]) and after.get("composition_returned") is True
             and same(after.get("selection"), before)
             and after.get("fresh_process_owner_verified") is False
             and after.get("guarded_mutable_outputs_reconciled_by_parent") is False,
             "original child selection snapshots differ")
    _require(reconcile_retained_mutable_records(inner_controls.path, observed, RetainedOriginalCaptures)
             == 2 * len(rows), "retained guarded mutable originals are incomplete")
    count = (reconcile_graph_result(inner_controls.path, observed, RetainedOriginalCaptures, entry, semantic_workspace)
             if operation in ("graph_admit", "assembly_graph_admit") else
             reconcile_compiled_result(inner_controls.path, observed, RetainedOriginalCaptures, transport, entry, workspace))
    _require(count == len(rows), "retained graph/Core/module/object/linker originals differ")
    program = verify_program(inner_files["complete-core.json"])
    _require(program.canonical_bytes == inner_files["complete-core.json"],
             "retained complete Core bytes are not their admitted canonical form")
    original_worker = bridge._original_worker(files["worker-request.original.json"], context_ref, operation)
    bridge._payload_binding(original_worker, workspace, program.canonical_bytes, completed=True)
    return {"program": program, "canonical": program.canonical_bytes, "compiled": compiled,
            "inner": inner, "outer": outer, "native_calls": count + assembly_calls,
            "workspace_raw": semantic_workspace,
            "assembly_manifest": (None if assembly_representation is None else assembly_representation["manifest"]),
            "assembly_producer": (None if assembly_representation is None else inner_request["assembly"]["producer"]),
            "read_only_original_replay": True, "new_process_observed": False,
            "historical_inode_custody_restored": False}


def _observation(service, context_ref, workspace, entry, operation, result, originals):
    record = {"schema": OBSERVATION_SCHEMA, "operation": operation, "context": context_ref,
        "workspace_sha256": digest(workspace), "entry": entry,
        "canonical_core_sha256": digest(result["canonical_core"]),
        "installed_binding": current_binding(service), "originals": originals,
        "controller_admission_sha256": digest(result["files"]["worker-admission.json"]),
        "native_admission_sha256": digest(result["files"]["native/admission.json"]),
        "original_terminal_and_ECHILD_verified": True,
        "target_executed": False, "machine_refinement_proved": False}
    return service.store.json(record, "installed-word64-observation", {
        "context": context_ref, "operation": operation, "installation": service.identities})


def _read_observation(service, reference, context_ref, workspace, entry, operation, canonical=None):
    record, metadata = service.store.get_json(reference, kind="installed-word64-observation")
    keys(record, ("schema", "operation", "context", "workspace_sha256", "entry", "canonical_core_sha256",
                  "installed_binding", "originals", "controller_admission_sha256", "native_admission_sha256",
                  "original_terminal_and_ECHILD_verified", "target_executed", "machine_refinement_proved"),
         label="installed word64 original observation")
    _require(same(metadata, {"context": context_ref, "operation": operation, "installation": service.identities})
             and record["schema"] == OBSERVATION_SCHEMA and record["operation"] == operation
             and same(record["context"], context_ref) and record["workspace_sha256"] == digest(workspace)
             and record["entry"] == entry and same(record["installed_binding"], current_binding(service))
             and record["original_terminal_and_ECHILD_verified"] is True
             and record["target_executed"] is False and record["machine_refinement_proved"] is False,
             "issued observation belongs to another original workspace or selected installation")
    files, inventory = _load(service, record["originals"], context_ref, operation)
    checked = _review_originals(service, files, context_ref, operation, workspace, entry,
                                expected_core=canonical if operation == "full_compile" else None)
    _require(record["controller_admission_sha256"] == digest(files["worker-admission.json"])
             and record["native_admission_sha256"] == digest(files["native/admission.json"])
             and record["canonical_core_sha256"] == digest(checked["canonical"])
             and (canonical is None or checked["canonical"] == canonical),
             "issued observation differs from its original controller/native/Core bytes")
    return {"record": record, "files": files, "inventory": inventory, "checked": checked,
            "original_worker_request": native.decode(files["worker-request.original.json"])}


def _assembly_workspace_metadata(service, context_ref, record):
    return {"schema": "hepta.hia.agent.installed-word64-derived-workspace.v1",
        "context": context_ref, "source": record["source"], "source_sha256": record["source_sha256"],
        "source_format": record["source_format"], "assembly_graph_receipt": record["graph_receipt"],
        "installation": service.identities}


def _assembly_relation(record):
    return {"schema": "hepta.hia.agent.installed-word64-assembly-derived-relation.v1",
        "source_format": record["source_format"], "source": record["source"],
        "source_sha256": record["source_sha256"], "workspace": record["workspace"],
        "workspace_sha256": record["workspace_sha256"],
        "representation_manifest_sha256": record["representation_manifest_sha256"],
        "assembly_producer": record["assembly_producer"],
        "assembly_graph_receipt": record["graph_receipt"]}


def _create_assembly_candidate(service, args, context):
    from .hia_installed_word64_assembly import (
        FORMAT, BINDING_SCHEMA as ASSEMBLY_BINDING_SCHEMA, OPERATION, capture_input,
    )
    change = args["change"]
    _require(change["kind"] == "import" and change.get("format") == FORMAT,
             "explicit installed assembly workspace import required")
    raw, _ = service.store.get(change["source"], kind="input")
    submitted = capture_input(raw, entry=context["word64_workspace_entry"], target=TARGET)
    result, originals = _operation(service, context, raw, context["word64_workspace_entry"], OPERATION)
    program = verify_program(result["canonical_core"])
    _require(program.canonical_bytes == result["canonical_core"]
             and result["inner"]["completed_native_calls"] == len(submitted.modules) + 1
             and result["inner"]["result"]["frontend_object_linker_called"] is False,
             "assembly candidate requires every actual assembly call, one graph and exact canonical Core")
    graph_ref = _observation(service, args["context"], raw, context["word64_workspace_entry"],
                             OPERATION, result, originals)
    admitted = _read_observation(service, graph_ref, args["context"], raw,
        context["word64_workspace_entry"], OPERATION, canonical=program.canonical_bytes)
    represented = admitted["checked"]["workspace_raw"]
    _require(represented == result["files"]["native/represented-workspace.json"]
             and admitted["checked"]["assembly_manifest"] is not None
             and admitted["checked"]["native_calls"] == len(submitted.modules) + 1,
             "original assembly relation differs from the returned represented workspace")
    record = {"schema": ASSEMBLY_BINDING_SCHEMA, "context": args["context"],
        "source_format": FORMAT, "source": change["source"], "source_sha256": digest(raw),
        "workspace_sha256": digest(represented), "entry": context["word64_workspace_entry"],
        "canonical_core_sha256": program.sha256, "graph_receipt": graph_ref,
        "assembly_producer": admitted["checked"]["assembly_producer"],
        "representation_manifest_sha256": digest(admitted["files"]["native/assembly-manifest.json"]),
        "installed_binding": current_binding(service), "installation": service.identities,
        "producer_profile": PROFILE, "target_executed": False, "independent_refinement_proved": False}
    record["workspace"] = service.store.put(represented, "installed-word64-derived-workspace",
        _assembly_workspace_metadata(service, args["context"], record))
    binding_ref = service.store.json(record, "installed-word64-binding")
    candidate = service.store.put(program.canonical_bytes, "core", {
        "schema": CANDIDATE_SCHEMA, "context": args["context"],
        "word64_workspace_binding": binding_ref, "installation": service.identities})
    check_current(service, context)
    diagnostic = service.store.json({"schema": "hepta.hia.agent.candidate-diagnostic.v1",
        "core_admitted": True, "core_sha256": program.sha256, "word64_workspace_binding": binding_ref,
        "graph_receipt": graph_ref, "frontend_object_linker_called": False,
        "behavior_equivalence_proved": False, "target_executed": False,
        "assembly_derived_relation": _assembly_relation(record)}, "candidate-diagnostic")
    return {"candidate": candidate, "base_program": None, "diagnostics": diagnostic,
            "core_admitted": True, "behavior_equivalence_proved": False, "adopted": False}


def _assembly_candidate_inputs(service, candidate_ref, canonical, metadata, record, context, *,
                               fresh_admission):
    from .hia_installed_word64_assembly import (
        FORMAT, BINDING_SCHEMA as ASSEMBLY_BINDING_SCHEMA, OPERATION, producer_binding,
    )
    context_ref = metadata["context"]
    keys(record, ("schema", "context", "source_format", "source", "source_sha256",
                  "workspace", "workspace_sha256", "entry", "canonical_core_sha256",
                  "graph_receipt", "assembly_producer", "representation_manifest_sha256",
                  "installed_binding", "installation", "producer_profile", "target_executed",
                  "independent_refinement_proved"), label="installed assembly workspace binding")
    _require(record["schema"] == ASSEMBLY_BINDING_SCHEMA and record["source_format"] == FORMAT
             and same(record["context"], context_ref) and record["entry"] == context["word64_workspace_entry"]
             and same(record["installation"], service.identities) and record["producer_profile"] == PROFILE
             and record["target_executed"] is False and record["independent_refinement_proved"] is False
             and record["canonical_core_sha256"] == digest(canonical)
             and same(record["installed_binding"], current_binding(service))
             and same(record["assembly_producer"], producer_binding(service.word64_workspace.original)),
             "issued assembly source, entry, frontend, Core or installation changed")
    source, _ = service.store.get(record["source"], kind="input")
    workspace, workspace_metadata = service.store.get(record["workspace"], kind="installed-word64-derived-workspace")
    _require(digest(source) == record["source_sha256"]
             and digest(workspace) == record["workspace_sha256"]
             and same(workspace_metadata, _assembly_workspace_metadata(service, context_ref, record)),
             "original assembly bytes or server-issued derived workspace custody changed")
    original = _read_observation(service, record["graph_receipt"], context_ref, source,
                                  record["entry"], OPERATION, canonical=canonical)
    original_request = original["original_worker_request"]
    _require(original_request["tool"] == "hia_candidate"
             and original_request["arguments"]["change"].get("kind") == "import"
             and original_request["arguments"]["change"].get("format") == FORMAT
             and same(original_request["arguments"]["change"]["source"], record["source"])
             and original["checked"]["workspace_raw"] == workspace
             and same(original["checked"]["assembly_producer"], record["assembly_producer"])
             and digest(original["files"]["native/assembly-manifest.json"])
                 == record["representation_manifest_sha256"],
             "issued workspace is not the exact retained native derivation of this original assembly import")
    fresh = None
    if fresh_admission:
        result, originals = _operation(service, context, workspace, record["entry"], "graph_admit")
        _require(result["canonical_core"] == canonical, "fresh graph admitted a different represented canonical Core")
        fresh = _observation(service, context_ref, workspace, record["entry"], "graph_admit", result, originals)
        _read_observation(service, fresh, context_ref, workspace, record["entry"],
                          "graph_admit", canonical=canonical)
        check_current(service, context)
    check_current(service, context)
    return {"program": original["checked"]["program"], "canonical": canonical, "workspace_raw": workspace,
        "context": context, "record": record, "graph_receipt": original["record"],
        "fresh_graph_receipt": fresh, "binding_artifact": metadata["word64_workspace_binding"],
        "candidate_ref": candidate_ref, "_service": service}


def create_candidate(service, args):
    context = _context(service, args["context"])
    check_current(service, context)
    change = args["change"]
    if change.get("kind") == "import" and change.get("format") == "hia-asm-workspace.v1":
        return _create_assembly_candidate(service, args, context)
    _require(change["kind"] == "import" and change.get("format") == "core-workspace-json.v1",
             "installed word64 admits only explicit original workspace imports")
    raw, _ = service.store.get(change["source"], kind="input")
    result, originals = _operation(service, context, raw, context["word64_workspace_entry"], "graph_admit")
    program = verify_program(result["canonical_core"])
    _require(program.canonical_bytes == result["canonical_core"]
             and result["inner"]["completed_native_calls"] == 1
             and result["inner"]["result"]["frontend_object_linker_called"] is False,
             "candidate admission must be graph-only and exact canonical Core")
    graph_ref = _observation(service, args["context"], raw, context["word64_workspace_entry"],
                             "graph_admit", result, originals)
    _read_observation(service, graph_ref, args["context"], raw, context["word64_workspace_entry"],
                      "graph_admit", canonical=program.canonical_bytes)
    record = {"schema": BINDING_SCHEMA, "context": args["context"], "workspace": change["source"],
        "workspace_sha256": digest(raw), "entry": context["word64_workspace_entry"],
        "canonical_core_sha256": program.sha256, "graph_receipt": graph_ref,
        "installed_binding": current_binding(service), "installation": service.identities,
        "producer_profile": PROFILE, "target_executed": False, "independent_refinement_proved": False}
    binding_ref = service.store.json(record, "installed-word64-binding")
    candidate = service.store.put(program.canonical_bytes, "core", {
        "schema": CANDIDATE_SCHEMA, "context": args["context"],
        "word64_workspace_binding": binding_ref, "installation": service.identities})
    check_current(service, context)
    diagnostic = service.store.json({"schema": "hepta.hia.agent.candidate-diagnostic.v1",
        "core_admitted": True, "core_sha256": program.sha256, "word64_workspace_binding": binding_ref,
        "graph_receipt": graph_ref, "frontend_object_linker_called": False,
        "behavior_equivalence_proved": False, "target_executed": False}, "candidate-diagnostic")
    return {"candidate": candidate, "base_program": None, "diagnostics": diagnostic,
            "core_admitted": True, "behavior_equivalence_proved": False, "adopted": False}


def candidate_inputs(service, candidate_ref, context_ref=None, *, fresh_admission):
    check_current(service)
    _require(type(fresh_admission) is bool, "explicit fresh/read-only admission required")
    canonical, metadata = service.store.get(candidate_ref, kind="core")
    keys(metadata, ("schema", "context", "word64_workspace_binding", "installation"),
         label="word64 candidate metadata")
    _require(metadata["schema"] == CANDIDATE_SCHEMA and same(metadata["installation"], service.identities)
             and (context_ref is None or same(metadata["context"], context_ref)),
             "candidate is not an issued installed word64 candidate")
    context_ref = metadata["context"]
    context = _context(service, context_ref)
    record, _ = service.store.get_json(metadata["word64_workspace_binding"], kind="installed-word64-binding")
    if type(record) is dict and record.get("schema") == "hepta.hia.agent.installed-word64-assembly-binding.v1":
        return _assembly_candidate_inputs(service, candidate_ref, canonical, metadata, record, context,
                                          fresh_admission=fresh_admission)
    keys(record, ("schema", "context", "workspace", "workspace_sha256", "entry",
                  "canonical_core_sha256", "graph_receipt", "installed_binding", "installation",
                  "producer_profile", "target_executed", "independent_refinement_proved"),
         label="word64 workspace binding")
    _require(record["schema"] == BINDING_SCHEMA and same(record["context"], context_ref)
             and record["entry"] == context["word64_workspace_entry"]
             and same(record["installation"], service.identities) and record["producer_profile"] == PROFILE
             and record["target_executed"] is False and record["independent_refinement_proved"] is False
             and record["canonical_core_sha256"] == digest(canonical)
             and same(record["installed_binding"], current_binding(service)),
             "issued workspace entry, Core or installation changed")
    raw, _ = service.store.get(record["workspace"], kind="input")
    _require(digest(raw) == record["workspace_sha256"], "original issued workspace bytes changed")
    original = _read_observation(service, record["graph_receipt"], context_ref, raw, record["entry"],
                                 "graph_admit", canonical=canonical)
    original_request = original["original_worker_request"]
    _require(original_request["tool"] == "hia_candidate"
             and same(original_request["arguments"]["change"]["source"], record["workspace"]),
             "original graph admission was not this issued workspace import")
    fresh = None
    if fresh_admission:
        result, originals = _operation(service, context, raw, record["entry"], "graph_admit")
        _require(result["canonical_core"] == canonical, "fresh original graph admitted a different canonical Core")
        fresh = _observation(service, context_ref, raw, record["entry"], "graph_admit", result, originals)
        # Each invocation is checked separately. PID/path/time records are not
        # compared to the first call, and no previous native result is reused.
        _read_observation(service, fresh, context_ref, raw, record["entry"], "graph_admit", canonical=canonical)
        check_current(service, context)
    return {"program": original["checked"]["program"], "canonical": canonical, "workspace_raw": raw,
        "context": context, "record": record, "graph_receipt": original["record"],
        "fresh_graph_receipt": fresh, "binding_artifact": metadata["word64_workspace_binding"],
        "candidate_ref": candidate_ref, "_service": service}


def core_admission_evidence(info):
    _require(info["fresh_graph_receipt"] is not None
             and not same(info["fresh_graph_receipt"], info["record"]["graph_receipt"]),
             "verification requires its own fresh graph owner observation")
    return {"workspace_binding": info["binding_artifact"], "workspace": info["record"]["workspace"],
        "entry": info["record"]["entry"], "canonical_core_sha256": digest(info["canonical"]),
        "installed_binding": info["record"]["installed_binding"],
        "original_graph_receipt": info["record"]["graph_receipt"],
        "completed_graph_receipt": info["fresh_graph_receipt"],
        "scope": "fresh graph and hosted whole-Core admission; no object, linker, target execution or machine refinement"}


def check_core_admission_evidence(evidence, info):
    actual = evidence.get("word64_workspace_admission")
    _require(type(actual) is dict and set(actual) == {
        "workspace_binding", "workspace", "entry", "canonical_core_sha256", "installed_binding",
        "original_graph_receipt", "completed_graph_receipt", "scope"},
        "verification lacks its original installed word64 admission")
    expected = {"workspace_binding": info["binding_artifact"], "workspace": info["record"]["workspace"],
        "entry": info["record"]["entry"], "canonical_core_sha256": digest(info["canonical"]),
        "installed_binding": info["record"]["installed_binding"],
        "original_graph_receipt": info["record"]["graph_receipt"],
        "scope": "fresh graph and hosted whole-Core admission; no object, linker, target execution or machine refinement"}
    _require(same({key: value for key, value in actual.items() if key != "completed_graph_receipt"}, expected)
             and not same(actual["completed_graph_receipt"], actual["original_graph_receipt"]),
             "Core evidence reused or changed its original candidate admission")
    completed = _read_observation(info["_service"], actual["completed_graph_receipt"],
        info["context"]["ref"], info["workspace_raw"], info["record"]["entry"],
        "graph_admit", canonical=info["canonical"])
    request = completed["original_worker_request"]
    _require(request["tool"] == "hia_verify"
             and same(request["arguments"]["candidate"], info["candidate_ref"])
             and same(request["arguments"]["context"], info["context"]["ref"])
             and request["arguments"].get("base_program") is None
             and same(request["arguments"].get("subject"), {"kind": "core"})
             and same(request["arguments"].get("claims"), ["core_admission"]),
             "completed graph observation belongs to another original verification request")


def _core_receipts(service, references, context_ref, candidate_ref):
    records = [service._verification(ref, context_ref, candidate_ref) for ref in references]
    _require(any(same(record.get("subject"), {"kind": "core"})
                 and record.get("base_program") is None
                 and any(check.get("claim") == "core_admission" and check.get("status") == "proved"
                         for check in record.get("checks", [])) for record in records),
             "word64 emission requires its issued exact Core-admission receipt")
    return records


def _native_metadata(service, info, args, observation_ref, originals):
    return {"schema": NATIVE_SCHEMA, "context": args["context"], "candidate": args["candidate"],
        "workspace_binding": info["binding_artifact"], "workspace": info["record"]["workspace"],
        "entry": info["record"]["entry"], "installation": service.identities,
        "core_sha256": info["program"].sha256, "backend_profile": service.profiles["backend"],
        "target_profile": service.profiles["target"], "output_kind": "executable", "codegen": args["codegen"],
        "word64_workspace_profile": PROFILE, "target_triple": TARGET, "object_format": "elf",
        "owned_compile_observation": observation_ref, "raw_build_files": originals}


def emit_candidate(service, args):
    context = _context(service, args["context"])
    selected = check_current(service, context)
    service._profile(args["backend_profile"], "backend")
    _require(args["output_kind"] == "executable" and args["codegen"]["kind"] == "canonical",
             "installed word64 emits canonical unexecuted linked ELF only")
    service._profile(args["codegen"]["lowering_profile"], "lowering")
    info = candidate_inputs(service, args["candidate"], args["context"], fresh_admission=False)
    _core_receipts(service, args["verification_receipts"], args["context"], args["candidate"])
    result, originals = _operation(service, context, info["workspace_raw"], info["record"]["entry"],
                                    "full_compile", expected_core=info["canonical"])
    _require(result["canonical_core"] == info["canonical"] and type(result["image"]) is bytes
             and type(result["descriptor"]) is bytes,
             "full owned compilation did not retain the exact issued Core and linked output")
    observation = _observation(service, args["context"], info["workspace_raw"], info["record"]["entry"],
                               "full_compile", result, originals)
    reviewed = _read_observation(service, observation, args["context"], info["workspace_raw"],
        info["record"]["entry"], "full_compile", canonical=info["canonical"])
    metadata = _native_metadata(service, info, args, observation, originals)
    native_ref = service.store.put(result["image"], "native", metadata)
    build = {**metadata, "schema": BUILD_SCHEMA, "native_artifact": native_ref,
        "producer_receipt": reviewed["record"], "verification_receipts": args["verification_receipts"],
        "producer_receipt_artifact": observation, "codegen_backend": selected.codegen_backend,
        "llvm_codegen_used": False, "external_assembler_used": False, "linker_used": True,
        "native_execution_observed": False, "machine_refinement_proved": False, "adopted": False,
        "compiler_entry_abi_source": "original four-role word64 linker descriptor",
        "descriptor_sha256": digest(result["descriptor"]), "historical_inode_custody_restored": False}
    build_ref = service.store.json(build, "build-receipt")
    read_build(service, build_ref, args["context"], native_ref, args["candidate"])
    check_current(service, context)
    # The public result identifies this exact selected compile-only domain.
    # Original descriptor and complete native custody remain in issued artifacts.
    return {"candidate": args["candidate"], "native_artifact": native_ref, "build_receipt": build_ref,
        "backend_profile": service.profiles["backend"], "target_profile": service.profiles["target"],
        "codegen_backend": selected.codegen_backend, "llvm_codegen_used": False,
        "external_assembler_used": False, "linker_used": True,
        "native_execution_observed": False, "adopted": False, **selection_fields(service)}


def read_build(service, receipt_ref, context_ref, native_ref, candidate_ref=None):
    check_current(service)
    record, _ = service.store.get_json(receipt_ref, kind="build-receipt")
    _require(record.get("schema") == BUILD_SCHEMA and same(record.get("context"), context_ref)
             and same(record.get("native_artifact"), native_ref)
             and same(record.get("installation"), service.identities)
             and (candidate_ref is None or same(record.get("candidate"), candidate_ref)),
             "build belongs to another issued installed word64 subject")
    info = candidate_inputs(service, record["candidate"], context_ref, fresh_admission=False)
    data, metadata = service.store.get(native_ref, kind="native")
    expected = _native_metadata(service, info, {"context": context_ref, "candidate": record["candidate"],
        "codegen": {"kind": "canonical", "lowering_profile": service.profiles["lowering"]}},
        record["owned_compile_observation"], record["raw_build_files"])
    _require(same(metadata, expected)
             and all(same(record.get(key), value) for key, value in expected.items() if key != "schema"),
             "native metadata differs from its selected original build")
    reviewed = _read_observation(service, record["owned_compile_observation"], context_ref,
        info["workspace_raw"], info["record"]["entry"], "full_compile", canonical=info["canonical"])
    files = reviewed["files"]
    original = reviewed["original_worker_request"]
    _require(original["tool"] == "hia_emit"
             and same(original["arguments"]["context"], context_ref)
             and same(original["arguments"]["candidate"], record["candidate"])
             and same(original["arguments"]["backend_profile"], record["backend_profile"])
             and all(same(original["arguments"][key], record[key])
                     for key in ("codegen", "output_kind", "verification_receipts"))
             and same(record.get("producer_receipt"), reviewed["record"])
             and same(record.get("producer_receipt_artifact"), record["owned_compile_observation"])
             and same(record.get("raw_build_files"), reviewed["record"]["originals"])
             and data == files["native/compiled.elf"]
             and record.get("descriptor_sha256") == digest(files["native/compiled.abi"])
             and record.get("codegen_backend") == service.word64_workspace.codegen_backend
             and record.get("linker_used") is True
             and all(record.get(key) is False for key in (
                 "llvm_codegen_used", "external_assembler_used", "native_execution_observed",
                 "machine_refinement_proved", "adopted", "historical_inode_custody_restored")),
             "issued linked ELF differs from its original request, owner or descriptor")
    _core_receipts(service, record["verification_receipts"], context_ref, record["candidate"])
    modules = reviewed["checked"]["compiled"]["modules"]
    objects = tuple(files["native/module-%03d.o" % index] for index in range(len(modules)))
    check_current(service)
    return record, data, objects, info["program"]


def replay(service, tool, result, args):
    if tool == "hia_candidate":
        info = candidate_inputs(service, result["candidate"], args["context"], fresh_admission=False)
        if info["record"]["schema"] == "hepta.hia.agent.installed-word64-assembly-binding.v1":
            _require(args["change"]["kind"] == "import" and args["change"].get("format") == "hia-asm-workspace.v1"
                     and same(info["record"]["source"], args["change"]["source"]),
                     "cached assembly candidate differs from its exact original source artifact")
            diagnostic, _ = service.store.get_json(result["diagnostics"], kind="candidate-diagnostic")
            _require(same(diagnostic.get("assembly_derived_relation"), _assembly_relation(info["record"]))
                     and same(diagnostic.get("word64_workspace_binding"), info["binding_artifact"])
                     and diagnostic.get("core_sha256") == digest(info["canonical"])
                     and diagnostic.get("core_admitted") is True
                     and diagnostic.get("target_executed") is False
                     and diagnostic.get("behavior_equivalence_proved") is False,
                     "cached assembly diagnostic changed its original derived relation")
        else:
            _require(args["change"]["kind"] == "import" and args["change"].get("format") == "core-workspace-json.v1"
                     and same(info["record"]["workspace"], args["change"]["source"]),
                     "cached word64 candidate differs from its original workspace")
    elif tool == "hia_emit":
        _require(same(result.get("candidate"), args["candidate"])
                 and same(result.get("backend_profile"), service.profiles["backend"])
                 and same(result.get("target_profile"), service.profiles["target"])
                 and result.get("codegen_backend") == service.word64_workspace.codegen_backend,
                 "cached word64 linked artifact differs from the current selection")
        record = read_build(service, result["build_receipt"], args["context"],
                            result["native_artifact"], args["candidate"])[0]
        _require(all(same(record[key], args[key]) for key in ("codegen", "output_kind", "verification_receipts")),
                 "cached word64 build differs from its original emit arguments")


def retained_originals_profile():
    """Project transport and full-capture limits from their actual owners."""
    return {"schema": RAW_SCHEMA,
        "aggregate_byte_limit": str(bridge.MAX_RETAINED_BYTES),
        "chunk_byte_limit": str(MAX_ORIGINAL_CHUNK_BYTES),
        "guarded_backing_capacity_included": True,
        "duplicate_logical_files_counted": True,
        "complete_actual_inventory_required": True,
        "module_wire_lengths_affect_capture_capacity": True}


def profile_bodies(service):
    """Describe only this fixed selected compile-only route; invoke no owner."""
    producer = check_current(service).description()
    common = {"implementation": service.identities, "catalog_sha256": service.catalog_sha256}
    return {
        "compiler": {**common, "schema": "hepta.hia.agent.compiler-profile.v1",
            "backend": producer["codegen_backend"], "producer": producer,
            "implicit_profitability_optimizer": False, "llvm_codegen": False, "external_assembler": False},
        "target": {"schema": "hepta.hia.agent.target-profile.v1", "triple": TARGET,
            "isa": "x86-64", "operating_system": "Linux",
            "abi": "original word64 linker descriptor: readbuf, mutbuf, mutbuf -> u32; unexecuted",
            "features": ["baseline-x86-64"], "compile_only": True,
            "target_hardware_observed": False, "target_execution_enabled": False,
            "min_memory_bytes": str(64 << 20), "max_memory_bytes": str(4 << 30),
            "native_compiler_limits": {"cpu_seconds": 10, "address_space_bytes": 256 << 20,
                                       "stack_bytes": 8 << 20, "core_bytes": 0}},
        "backend": {**common, "schema": "hepta.hia.agent.backend-profile.v1",
            "profile": PROFILE, "target": TARGET, "producer": producer,
            "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
            "candidate_import_format": "core-workspace-json.v1", "entry_protocol": ENTRY_PROTOCOL,
            "candidate_import_formats": ["core-workspace-json.v1", "hia-asm-workspace.v1"],
            "assembly_workspace_frontend": producer["assembly_workspace_frontend"],
            "workload_schema": "hepta.hia.agent.compile-only-workload.v1",
            "workspace_modules": 64, "workspace_modules_bound_kind": "graph-syntax-upper-bound",
            "workspace_bytes": 8 << 20, "retained_originals": retained_originals_profile(),
            "per_module_limits": {"functions_including_imports": 128, "blocks": 1536,
                                  "operations": 8192, "imports": 127, "exports": 128,
                                  "parameters_per_function": 16},
            "global_graph_limits": {"functions": 1024, "imports": 4096, "calls": 16384, "exports": 1024},
            "source_partitioning": "caller supplies explicit modules; no automatic splitting",
            "output_kinds": ["executable"], "object_format": "elf", "codegen_kinds": ["canonical"],
            "machine_plans": False, "linker": "original selected M3 word64 linker",
            "public_zero_argument_scalar_entry": False, "scalar_f0_substitution": False,
            "whole_Core_admission": "original hosted verifier following one native graph call",
            "native_graph_admission": True, "native_Core_helper_called": False,
            "scope": SCOPE, "target_execution_enabled": False, "whole_worker_self_hosted": False,
            "whole_native_delivery_qualified": False, "universal_backend_refinement_proved": False},
        "validation": {**common, "schema": "hepta.hia.agent.validation-profile.v1",
            "supported_claims": ["core_admission"], "supported_subjects": ["core"],
            "core_admission": "fresh graph-only owner plus original hosted whole-Core verification",
            "retained_inputs": "actual Worker wire, context, workspace, both owner requests/terminals/streams, native guarded files and exact Core",
            "behavior_equivalence": "unsupported", "machine_plan_refinement": "unsupported",
            "encoding_check": "unsupported", "independent_native_refinement": {"available": False,
                "reason": "compile-only borrowed-entry production does not execute or refine the target"},
            "sample_tests_are_proofs": False, "unscoped_legacy_receipts_accepted": False},
        "lowering": {**common, "schema": "hepta.hia.agent.lowering-profile.v1",
            "profile": PROFILE, "codegen_kinds": ["canonical"], "machine_plans": False,
            "candidate_Core_equality": "fresh full-compile graph Core must equal the issued original bytes",
            "frontend_frame_check": "original independent hosted exact frame",
            "object_and_linker": "fixed original M3 images under their new owned invocation",
            "target_execution_enabled": False, "independent_machine_refinement": False},
        "plan": {**common, "schema": "hepta.hia.agent.machine-plan-profile.v1",
            "profile": PROFILE, "supported": False, "supported_schemas": [], "operations": [],
            "reason": "this explicit route admits canonical owned word64 compilation only",
            "implicit_profitability_optimizer": False},
    }


def discovery_examples():
    """Complete data-only source example; admission belongs to each real call."""
    from .hia_installed_word64_assembly import input_example, input_profile
    return {"schema": "hepta.hia.agent.installed-word64-examples.v1",
        "assembly_workspace": input_example(), "assembly_workspace_profile": input_profile(),
        "assembly_change_format": "hia-asm-workspace.v1",
        "assembly_import_retains_source_to_derived_workspace_relation": True,
        "workspace": {
            "schema": "hepta.hia.core-workspace.v1",
            "entry": "app",
            "modules": [
                {
                    "core": {
                        "schema": "hepta.hia.program.v9",
                        "module": "app",
                        "functions": [
                            {
                                "name": "entry",
                                "params": [
                                    {
                                        "name": "source",
                                        "type": "readbuf"
                                    },
                                    {
                                        "name": "target",
                                        "type": "mutbuf"
                                    },
                                    {
                                        "name": "result",
                                        "type": "mutbuf"
                                    }
                                ],
                                "returns": [
                                    "u32"
                                ],
                                "effects": [
                                    "read",
                                    "write",
                                    "trap"
                                ],
                                "entry": "start",
                                "blocks": [
                                    {
                                        "id": "start",
                                        "params": [
                                            {
                                                "name": "source",
                                                "type": "readbuf"
                                            },
                                            {
                                                "name": "target",
                                                "type": "mutbuf"
                                            },
                                            {
                                                "name": "result",
                                                "type": "mutbuf"
                                            }
                                        ],
                                        "ops": [
                                            {
                                                "op": "call",
                                                "args": [
                                                    "source",
                                                    "target",
                                                    "result"
                                                ],
                                                "out": [
                                                    {
                                                        "name": "copied",
                                                        "type": "u32"
                                                    }
                                                ],
                                                "attrs": {
                                                    "function": "copy_word"
                                                }
                                            }
                                        ],
                                        "term": {
                                            "op": "ret",
                                            "values": [
                                                "copied"
                                            ]
                                        }
                                    }
                                ]
                            }
                        ]
                    },
                    "imports": [
                        {
                            "alias": "copy_word",
                            "module": "word",
                            "symbol": "copy_word"
                        }
                    ],
                    "exports": [
                        "entry"
                    ]
                },
                {
                    "core": {
                        "schema": "hepta.hia.program.v9",
                        "module": "word",
                        "functions": [
                            {
                                "name": "copy_word",
                                "params": [
                                    {
                                        "name": "source",
                                        "type": "readbuf"
                                    },
                                    {
                                        "name": "target",
                                        "type": "mutbuf"
                                    },
                                    {
                                        "name": "result",
                                        "type": "mutbuf"
                                    }
                                ],
                                "returns": [
                                    "u32"
                                ],
                                "effects": [
                                    "read",
                                    "write",
                                    "trap"
                                ],
                                "entry": "start",
                                "blocks": [
                                    {
                                        "id": "start",
                                        "params": [
                                            {
                                                "name": "source",
                                                "type": "readbuf"
                                            },
                                            {
                                                "name": "target",
                                                "type": "mutbuf"
                                            },
                                            {
                                                "name": "result",
                                                "type": "mutbuf"
                                            }
                                        ],
                                        "ops": [
                                            {
                                                "op": "const",
                                                "args": [],
                                                "out": [
                                                    {
                                                        "name": "zero",
                                                        "type": "usize"
                                                    }
                                                ],
                                                "attrs": {
                                                    "value": 0
                                                }
                                            },
                                            {
                                                "op": "buffer.load.u64.le",
                                                "args": [
                                                    "source",
                                                    "zero"
                                                ],
                                                "out": [
                                                    {
                                                        "name": "word",
                                                        "type": "u64"
                                                    }
                                                ],
                                                "attrs": {}
                                            },
                                            {
                                                "op": "buffer.store.u64.le",
                                                "args": [
                                                    "target",
                                                    "zero",
                                                    "word"
                                                ],
                                                "out": [],
                                                "attrs": {}
                                            },
                                            {
                                                "op": "buffer.store.u64.be",
                                                "args": [
                                                    "result",
                                                    "zero",
                                                    "word"
                                                ],
                                                "out": [],
                                                "attrs": {}
                                            },
                                            {
                                                "op": "const",
                                                "args": [],
                                                "out": [
                                                    {
                                                        "name": "copied",
                                                        "type": "u32"
                                                    }
                                                ],
                                                "attrs": {
                                                    "value": 8
                                                }
                                            }
                                        ],
                                        "term": {
                                            "op": "ret",
                                            "values": [
                                                "copied"
                                            ]
                                        }
                                    }
                                ]
                            }
                        ]
                    },
                    "imports": [],
                    "exports": [
                        "copy_word"
                    ]
                }
            ]
        },
        "retained_originals": retained_originals_profile(),
        "workload": {"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": "entry"},
        "objective": {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission"], "allow_unchanged": True,
            "min_improvement_ratio": 0.0, "require_net_benefit": False},
        "cost_policy": {"schema": "hepta.hia.agent.cost-policy.v1",
            "external_costs": {"model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "0"},
        "change_format": "core-workspace-json.v1", "workspace_schema": "hepta.hia.core-workspace.v1",
        "workspace_entry_names_module": True, "workload_entry_names_public_borrowed_function": True,
        "required_entry_signature": ENTRY_PROTOCOL, "output_kind": "executable", "codegen_kind": "canonical",
        "module_body_policy": "supply original complete Core modules and explicit imports/exports; no synthesized scalar export",
        "graph_admission_calls_frontend_object_or_linker": False,
        "verification_repeats_graph_with_new_owned_originals": True,
        "emission_repeats_graph_and_compares_issued_Core_before_native_modules": True,
        "examples_admitted_or_executed": False, "generated_target_execution": False}
