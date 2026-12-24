"""Explicit assembly input and original-byte relation for installed Word64.

This module adds no public tool, producer selection or execution authority.
The outer Worker retains its empty helper scope. Only the existing fresh
bounded native child may use OwnedAssemblyInvocation. All readback functions
consume original bytes and never load or invoke an image.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re
import struct

FORMAT = "hia-asm-workspace.v1"
SOURCE_SCHEMA = "hepta.hia.assembly-workspace-source.v1"
OPERATION = "assembly_graph_admit"
PRODUCER_SCHEMA = "hepta.hia.installed-word64-assembly-producer.v1"
REPORT_SCHEMA = "hepta.audit.installed-word64-assembly-calls.v1"
NATIVE_SCHEMA = "hepta.audit.installed-word64-assembly-native-result.v1"
BINDING_SCHEMA = "hepta.hia.agent.installed-word64-assembly-binding.v1"
MAX_SOURCE_BYTES = 8 << 20
MAX_RETAINED_BYTES = 64 << 20
MAX_MODULES = 64
MANIFEST_MEMBER = "originals/helpers/assembly-core/manifest.json"
SOURCE_MEMBER = "examples/hia_bootstrap/assembly_core_frontend.hepta"
FIXED_FILES = (
    "assembly-producer.before.json", "assembly-producer.after.json",
    "assembly-manifest.json", "assembly-report.json",
    "assembly-facts.bin", "assembly-budgets.json", "represented-workspace.json",
)
MODULE_SUFFIXES = (
    ".source.bin", ".imports.json", ".exports.json", ".core.json", ".positions.bin",
    ".producer-before.json", ".producer-after.json", ".request.json", ".observation.json",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(raw):
    require(type(raw) is bytes, "immutable original bytes required")
    return {"bytes": len(raw), "sha256": digest(raw)}


def wire(value):
    from .hia_program_tools import _reference_bounded_json_wire
    return _reference_bounded_json_wire(value, MAX_SOURCE_BYTES, ensure_ascii=False, sort_keys=True)


def decode(raw):
    from .hia_program_tools import decode_json_reference
    return decode_json_reference(raw)


def owner_binding_digest(value):
    from .hia_installed_word64_workspace_owner import wire as owner_wire
    return digest(owner_wire(value))


def same(left, right):
    return wire(left) == wire(right)


def integer(value, *, minimum=0, maximum=(1 << 63) - 1):
    return type(value) is int and minimum <= value <= maximum


def keys(value, expected, message):
    require(type(value) is dict and set(value) == set(expected), message)


@dataclass(frozen=True)
class AssemblyInput:
    raw: bytes
    entry_module: str
    entry: str
    target: str
    modules: tuple


def input_profile():
    """Metadata for this explicit envelope; no frontend image is loaded here."""
    from .hia_assembly_core_native import MAX_SOURCE_BYTES as MODULE_SOURCE_BYTES
    from .hia_assembly_workspace_native import POSITION_RECORD_SCHEMA
    return {"schema": "hepta.hia.installed-word64-assembly-input-profile.v1",
        "profile": "installed-module-m3-word64-workspace-elf-v1",
        "candidate_import_format": FORMAT, "source_schema": SOURCE_SCHEMA,
        "envelope_fields": ["schema", "entry_module", "modules"],
        "module_fields": ["namespace", "source_format", "core_schema", "source_name",
                          "source_utf8", "imports", "exports"],
        "module_source_formats": ["hia-asm.v1", "hia-asm.v2"],
        "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "target": "x86_64-unknown-linux-gnu",
        "source_byte_limit": MAX_SOURCE_BYTES, "module_source_byte_limit": MODULE_SOURCE_BYTES,
        "module_count_graph_syntax_limit": MAX_MODULES,
        "retained_original_byte_limit": MAX_RETAINED_BYTES,
        "all_module_counts_and_lengths_fit_capture_limit": False,
        "source_sha256_scope": "complete original uploaded envelope bytes",
        "parser_owner": "hia-native", "positions_owner": "same installed assembly-core image",
        "position_record_schema": POSITION_RECORD_SCHEMA,
        "native_invocation_owner": "original fresh native child with unchanged 20+3 bounds",
        "ambient_native_helpers_required": False, "host_assembly_expansion": False,
        "whole_Core_admission_owner": "original hosted verifier after selected native graph",
        "module_interface_wrapper_supported": False, "return_loans_supported": False,
        "generated_target_execution": False, "installed_MCP_profile_qualified": False}


def input_example():
    """Complete two-module source data; no native result or qualification is claimed."""
    app = ("hia-asm.v2 hepta.hia.program.v9 app\n"
           "fn entry(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)\n"
           "block start(*)\n"
           "  copied:u32 = call copy_word(source,target,result)\n"
           "  ret(copied)\n"
           "end\n")
    word = ("hia-asm.v2 hepta.hia.program.v9 word\n"
            "fn copy_word(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)\n"
            "block start(*)\n"
            "  zero:usize = const 0\n"
            "  word:u64 = buffer.load.u64.le(source,zero)\n"
            "  _ = buffer.store.u64.le(target,zero,word)\n"
            "  _ = buffer.store.u64.be(result,zero,word)\n"
            "  copied:u32 = const 8\n"
            "  ret(copied)\n"
            "end\n")
    return {"schema": SOURCE_SCHEMA, "entry_module": "app", "modules": [
        {"namespace": "app", "source_format": "hia-asm.v2", "core_schema": "hepta.hia.program.v9",
         "source_name": "app.hepta", "source_utf8": app,
         "imports": [{"alias": "copy_word", "module": "word", "symbol": "copy_word"}],
         "exports": ["entry"]},
        {"namespace": "word", "source_format": "hia-asm.v2", "core_schema": "hepta.hia.program.v9",
         "source_name": "word.hepta", "source_utf8": word, "imports": [], "exports": ["copy_word"]},
    ]}


def capture_input(raw, *, entry, target):
    """Decode one explicit envelope; never parse assembly or choose an image."""
    from .hia_assembly_workspace_native import AssemblyModuleSource, _input
    from .hia_word64_workspace_protocol import name, PUBLIC_IDENT
    require(type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE_BYTES,
            "assembly envelope exceeds the existing 8 MiB source artifact bound")
    require(type(entry) is str and PUBLIC_IDENT.fullmatch(entry) is not None
            and target == "x86_64-unknown-linux-gnu",
            "assembly input requires the original context entry and Word64 target")
    value = decode(raw)
    keys(value, ("schema", "entry_module", "modules"), "closed assembly envelope required")
    require(value["schema"] == SOURCE_SCHEMA and type(value["modules"]) is list
            and 1 <= len(value["modules"]) <= MAX_MODULES, "outside assembly envelope profile")
    name(value["entry_module"])
    submitted, total = [], 0
    # Finish the complete immutable input inventory before visibility checking
    # or any native frontend call. JSON decoding itself has its original bound.
    for row in value["modules"]:
        keys(row, ("namespace", "source_format", "core_schema", "source_name",
                   "source_utf8", "imports", "exports"), "closed assembly module input required")
        require(type(row["source_utf8"]) is str, "module source_utf8 must be text")
        source = row["source_utf8"].encode("utf-8")
        imports, exports = wire(row["imports"]), wire(row["exports"])
        total += len(source) + len(imports) + len(exports)
        require(total <= MAX_RETAINED_BYTES, "assembly byte fields exceed their existing aggregate bound")
        submitted.append(AssemblyModuleSource(row["namespace"], row["source_format"],
            row["core_schema"], row["source_name"], source, imports, exports))
    for item in submitted:
        _input(item)
    namespaces = [item.namespace for item in submitted]
    require(len(set(namespaces)) == len(namespaces) and value["entry_module"] in namespaces,
            "duplicate assembly namespace or missing entry module")
    require(len({item.core_schema for item in submitted}) == 1,
            "one explicit Core feature version required")
    return AssemblyInput(raw, value["entry_module"], entry, target, tuple(submitted))


def producer_binding(original):
    """Read the actual existing M3 component; a source envelope supplies no pin."""
    from .hia_installed_m3_core_producer import InstalledM3Selection
    require(type(original) is InstalledM3Selection and original.installed is True,
            "one original installed M3 selection required")
    original.check()
    component = original.value["components"]["assembly-core"]
    require(component["manifest_path"] == MANIFEST_MEMBER
            and component["selector"] == "HEPTA_HIA_ASSEMBLY_CORE_MANIFEST"
            and component["compiler_origin"] == "cold-B3", "fixed installed assembly component required")
    manifest = original.snapshots[MANIFEST_MEMBER]
    record = original.component_records["assembly-core"]
    require(same(decode(manifest.raw), record)
            and record["schema"] == "hepta.hia.assembly-core-native.v1",
            "captured assembly manifest differs from the original component")
    image_member = str(PurePosixPath(MANIFEST_MEMBER).parent / record["image_path"])
    source, image = original.source_snapshots[SOURCE_MEMBER], original.snapshots[image_member]
    require("/" not in record["image_path"] and record["image_path"] not in ("", ".", "..")
            and record["source_sha256"] == digest(source.raw)
            and record["image_sha256"] == digest(image.raw)
            and record["compiler_sha256"] == original.b3_sha256,
            "actual assembly source, image or B3 lineage differs")
    result = {"schema": PRODUCER_SCHEMA, "manifest_member": MANIFEST_MEMBER,
        "source_member": SOURCE_MEMBER, "image_member": image_member,
        "producer": {"manifest_sha256": digest(manifest.raw),
                     "source_sha256": digest(source.raw), "image_sha256": digest(image.raw)},
        "compiler_sha256": record["compiler_sha256"],
        "manifest": {**pin(manifest.raw), "identity": list(manifest.identity)},
        "source": {**pin(source.raw), "identity": list(source.identity)},
        "image": {**pin(image.raw), "identity": list(image.identity)},
        "original_m3_manifest_sha256": original.sha256}
    original.check()
    return result


def output_names(module_count):
    require(integer(module_count, minimum=1, maximum=MAX_MODULES),
            "closed assembly output inventory required")
    names = set(FIXED_FILES)
    for index in range(module_count):
        names.update("assembly-%03d%s" % (index, suffix) for suffix in MODULE_SUFFIXES)
        names.update("owned-workspace-%03d-%s.bin" % (index + 1, role)
                     for role in ("output", "workspace"))
    return frozenset(names)


def request_extension(original, raw, entry):
    source = capture_input(raw, entry=entry, target="x86_64-unknown-linux-gnu")
    return {"source_format": FORMAT, "module_count": len(source.modules),
            "producer": producer_binding(original)}


def validate_extension(value):
    keys(value, ("source_format", "module_count", "producer"), "closed assembly request extension required")
    require(value["source_format"] == FORMAT
            and integer(value["module_count"], minimum=1, maximum=MAX_MODULES),
            "invalid assembly request format or module count")
    producer = value["producer"]
    keys(producer, ("schema", "manifest_member", "source_member", "image_member", "producer",
                    "compiler_sha256", "manifest", "source", "image", "original_m3_manifest_sha256"),
         "closed installed assembly producer binding required")
    require(producer["schema"] == PRODUCER_SCHEMA and producer["manifest_member"] == MANIFEST_MEMBER
            and producer["source_member"] == SOURCE_MEMBER
            and type(producer["image_member"]) is str
            and PurePosixPath(producer["image_member"]).parent == PurePosixPath(MANIFEST_MEMBER).parent
            and PurePosixPath(producer["image_member"]).name not in ("", ".", ".."),
            "assembly producer changed its original closed members")
    keys(producer["producer"], ("manifest_sha256", "source_sha256", "image_sha256"),
         "three actual assembly loader identities required")
    hashes = [*producer["producer"].values(), producer["compiler_sha256"],
              producer["original_m3_manifest_sha256"]]
    for field in ("manifest", "source", "image"):
        row = producer[field]
        keys(row, ("bytes", "sha256", "identity"), "closed original assembly file pin required")
        require(integer(row["bytes"], minimum=1, maximum=8 << 20)
                and type(row["identity"]) is list and len(row["identity"]) == 8
                and all(type(number) is int for number in row["identity"]),
                "complete installed assembly copy identity required")
        hashes.append(row["sha256"])
    require(all(type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None
                for value in hashes), "assembly producer requires original lowercase hashes")
    require(all(producer[field]["sha256"] == producer["producer"][field + "_sha256"]
                for field in ("manifest", "source", "image")),
            "assembly producer hash fields disagree")
    return value


def readonly_representation(source, producer, read):
    """Rebuild representation from retained returned bytes, without a native call."""
    from .hia_assembly_workspace_native import (
        SCHEMA, PROFILE, SOURCE_FORMAT, WORKSPACE_SCHEMA, POSITION_RECORD_SCHEMA,
    )
    from .hia_assembly_source_positions import decode_positions
    from .hia_word64_workspace_protocol import capture_workspace
    require(type(source) is AssemblyInput, "captured immutable assembly envelope required")
    expected = wire(producer["producer"])
    require(read("assembly-producer.before.json", 1 << 20) == wire(producer)
            and read("assembly-producer.after.json", 1 << 20) == wire(producer),
            "retained assembly installed binding changed")
    document = {"schema": WORKSPACE_SCHEMA, "entry": source.entry_module, "modules": []}
    rows, retained = [], len(expected)
    for item in source.modules:
        retained += len(item.source) + len(item.imports_json) + len(item.exports_json)
    for index, item in enumerate(source.modules):
        require(retained + (8 << 20) + 128 * (len(item.source) + 1) + 2 * len(expected)
                    <= MAX_RETAINED_BYTES,
                "retained input could not have passed the original per-module output reservation")
        stem = "assembly-%03d" % index
        require(read(stem + ".source.bin", 1 << 20) == item.source
                and read(stem + ".imports.json", 8 << 20) == item.imports_json
                and read(stem + ".exports.json", 8 << 20) == item.exports_json,
                "retained module bytes differ from the original source envelope")
        core_raw = read(stem + ".core.json", 8 << 20)
        records = read(stem + ".positions.bin", min(MAX_RETAINED_BYTES, 128 * (len(item.source) + 1)))
        before, after = read(stem + ".producer-before.json", 1024), read(stem + ".producer-after.json", 1024)
        require(before == after == expected, "retained module belongs to another actual frontend")
        require(0 < len(core_raw) <= 8 << 20 and len(records) <= 128 * (len(item.source) + 1),
                "retained representation exceeds the native protocol")
        positions = decode_positions(item.source, records)
        require(any(row["path"] == "/module" and row.get("value") == item.namespace for row in positions),
                "retained module position differs")
        core = decode(core_raw)
        keys(core, ("schema", "module", "functions"), "retained Core has unsupported module interface fields")
        require(core["schema"] == item.core_schema and core["module"] == item.namespace
                and type(core["functions"]) is list, "retained Core version or namespace differs")
        for function in core["functions"]:
            require(type(function) is dict and "return_loans" not in function
                    and type(function.get("returns")) is list
                    and not any(type(value) is str and value in ("readbuf", "mutbuf")
                                for value in function["returns"]),
                    "retained Word64 representation contains an unsupported loan return")
        document["modules"].append({"core": core, "imports": decode(item.imports_json),
                                    "exports": decode(item.exports_json)})
        rows.append({"namespace": item.namespace, "source_format": item.source_format,
            "core_schema": item.core_schema, "source_name": item.source_name,
            "source": pin(item.source), "imports": pin(item.imports_json), "exports": pin(item.exports_json),
            "native_core": pin(core_raw), "native_positions": pin(records), "position_records": len(positions),
            "producer_before": pin(before), "producer_after": pin(after)})
        retained += len(core_raw) + len(records) + len(before) + len(after)
        require(retained <= MAX_RETAINED_BYTES, "retained representation byte sum exceeds its original bound")
    represented = wire(document)
    require(read("represented-workspace.json", 8 << 20) == represented,
            "derived workspace is not the exact representation of the retained native module outputs")
    captured = capture_workspace(represented, entry=source.entry, reference_json=True)
    require(read("assembly-facts.bin", 8 << 20) == captured.facts
            and read("assembly-budgets.json", 8 << 20) == captured.budgets_json,
            "derived workspace facts or budgets differ")
    manifest = {
        "schema": SCHEMA, "status": "REPRESENTED_PENDING_GRAPH_AND_CORE_ADMISSION",
        "target": source.target, "intended_profile": PROFILE,
        "source_format": SOURCE_FORMAT, "workspace_schema": WORKSPACE_SCHEMA,
        "entry_module": source.entry_module, "entry": source.entry,
        "entry_protocol": {"parameters": ["readbuf", "mutbuf", "mutbuf"], "returns": ["u32"],
                          "effects": ["read", "write", "trap"], "native_owner_ABI": "classic-six-C-arguments"},
        "producer": producer["producer"], "workspace": pin(represented), "facts": pin(captured.facts),
        "budgets": pin(captured.budgets_json), "position_record_schema": POSITION_RECORD_SCHEMA,
        "retained_byte_limit": MAX_RETAINED_BYTES, "representation_invocations_returned": len(rows),
        "modules": rows,
        "claims": {"explicit_native_representation_results_retained": True,
            "reference_JSON_transport_selected": True, "original_Word64_structural_gate_checked": True,
            "position_record_protocol_checked": True, "source_positions_checked_against_admitted_Core": False,
            "native_graph_resolution_performed": False, "whole_Core_admission_checked": False,
            "typed_consumer_requirements_checked": False, "return_loan_interfaces_supported": False,
            "machine_refinement_proved": False, "generated_target_executed": False,
            "execution_authority_granted": False, "native_process_custody_proved": False,
            "installed_MCP_profile_qualified": False, "default_selection_changed": False},
        "pending": ["original selected native graph and exact whole-Core admission",
                    "fresh Core-only verification receipt and native compilation",
                    "independent actual installed Word64 qualification"],
    }
    raw_manifest = wire(manifest)
    require(read("assembly-manifest.json", 8 << 20) == raw_manifest,
            "retained native representation manifest differs from all its original bytes")
    retained += len(represented) + len(captured.facts) + len(captured.budgets_json) + len(raw_manifest)
    require(retained <= MAX_RETAINED_BYTES, "complete representation exceeds its original byte bound")
    return represented, manifest


def native_initials(source):
    """The unchanged assembly frontend allocation and positions selector."""
    from .hia_assembly_core_native import MAX_SOURCE_BYTES as MODULE_LIMIT, MAX_OUTPUT_BYTES, WORKSPACE_BYTES
    require(type(source) is bytes and 0 < len(source) <= MODULE_LIMIT,
            "assembly native input exceeds the original module bound")
    workspace_size = WORKSPACE_BYTES + 128 * (len(source) + 1)
    require(workspace_size <= (64 << 20) + 64,
            "assembly native scratch cannot fit the existing guarded backing bound")
    workspace = bytearray(workspace_size)
    struct.pack_into("<Q", workspace, 136, 1)
    return bytes(MAX_OUTPUT_BYTES), bytes(workspace)


class OwnedAssemblyInvocation:
    """The same installed image, inside the existing live 20+3 native child."""
    def __init__(self, context, source, progress):
        from .hia_installed_word64_workspace_owner import _OwnedInvocationContext
        from .hia_assembly_core_native import installed_frontend, NativeAssemblyCoreFrontend
        from .hia_json_preflight_native import NativeHiaJsonImage
        require(type(context) is _OwnedInvocationContext and type(source) is AssemblyInput,
                "one real installed native child and captured source required")
        keys(progress, ("native_entries_started", "native_entries_returned",
                        "completed_native_calls", "observations"), "closed assembly progress required")
        require(all(type(progress[key]) is int and progress[key] == 0 for key in (
                    "native_entries_started", "native_entries_returned", "completed_native_calls"))
                and type(progress["observations"]) is list and not progress["observations"],
                "assembly progress must start empty in this actual child")
        self.progress = progress
        self.context, self.source = context, source
        self.view, self.folder = context.view, context.directory.path
        require(context.request.get("operation") == OPERATION,
                "assembly entry is outside this native child operation")
        context.check(self.view, self.folder)
        expected = request_extension(self.view._selection, source.raw, source.entry)
        require(same(expected, context.request["assembly"]), "assembly child input or installed producer differs")
        self.producer = expected["producer"]
        self.observations = progress["observations"]
        total = len(source.raw)
        for item in source.modules:
            output_size = 8 << 20
            workspace_size = 65536 + 128 * (len(item.source) + 1)
            total += len(item.source) + output_size + workspace_size + 64
        require(total <= MAX_RETAINED_BYTES,
                "complete assembly native backings cannot fit the unchanged original-capture bound")
        # No worker helper scope is entered or changed. This fixed path is read
        # from the original installed M3 component in the already-owned child.
        self.frontend = installed_frontend(str(self.view._selection.root / MANIFEST_MEMBER))
        require(type(self.frontend) is NativeAssemblyCoreFrontend
                and same(NativeHiaJsonImage._observation_identity(self.frontend), self.producer["producer"]),
                "actual loaded assembly image differs from its installed component")
        self.image = self.view._selection.snapshots[self.producer["image_member"]].raw
        self.address = self.frontend._image_address
        self.active = True
        self.check(self.frontend)

    def check(self, frontend):
        from .hia_assembly_core_native import NativeAssemblyCoreFrontend
        from .hia_json_preflight_native import NativeHiaJsonImage
        require(self.active is True and type(frontend) is NativeAssemblyCoreFrontend
                and frontend is self.frontend, "another frontend cannot enter this owned invocation")
        self.context.check(self.view, self.folder)
        require(same(NativeHiaJsonImage._observation_identity(frontend), self.producer["producer"])
                and self.context.request["assembly"]["producer"] == self.producer,
                "assembly image or original producer binding changed")

    def render_with_positions(self, frontend, source):
        import ctypes
        import time
        from .hia_word64_workspace_owned import OwnedRegion, disjoint, write_json
        from .hia_agent_assembly import HIAAssemblyRejected
        self.check(frontend)
        index = len(self.observations)
        require(index < len(self.source.modules) and source == self.source.modules[index].source,
                "assembly call is missing, repeated or outside the original module order")
        output_initial, workspace_initial = native_initials(source)
        stem = "assembly-%03d" % index
        output_name = "owned-workspace-%03d-output.bin" % (index + 1)
        workspace_name = "owned-workspace-%03d-workspace.bin" % (index + 1)
        original = ctypes.create_string_buffer(b"\x73" * 16 + source + b"\x37" * 16, len(source) + 32)
        before_source = original.raw
        self.context.directory.write(stem + ".source.bin", source, read_only=True)
        try:
            with OwnedRegion(self.folder, output_name, output_initial, len(output_initial)) as output:
                with OwnedRegion(self.folder, workspace_name, workspace_initial, len(workspace_initial)) as workspace:
                    disjoint([(ctypes.addressof(original), len(before_source), "assembly_source"),
                              (output.pointer - 16, output.size, "assembly_output"),
                              (workspace.pointer - 16, workspace.size, "assembly_workspace"),
                              (self.address, len(self.image), "assembly_RX")])
                    require(ctypes.string_at(self.address, len(self.image)) == self.image,
                            "actual assembly RX bytes differ before entry")
                    before = {
                        "schema": "hepta.audit.installed-word64-assembly-call.v1",
                        "sequence": index, "role": "assembly-core", "ABI": "classic-six-C-arguments",
                        "producer": self.producer["producer"],
                        "owner_binding_sha256": owner_binding_digest(self.context.binding),
                        "source_sha256": digest(source), "source_bytes": len(source),
                        "output_bytes": len(output_initial), "workspace_bytes": len(workspace_initial),
                        "output_initial_sha256": digest(output_initial),
                        "workspace_initial_sha256": digest(workspace_initial),
                        "output_storage": output_name, "workspace_storage": workspace_name,
                        "output_identity": output.identity, "workspace_identity": workspace.identity,
                        "actual_backings_disjoint": True,
                    }
                    write_json(self.folder / (stem + ".request.json"), before)
                    started = time.monotonic_ns()
                    self.progress["native_entries_started"] += 1
                    result = frontend._entry(ctypes.addressof(original) + 16, len(source),
                        output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
                    finished = time.monotonic_ns()
                    self.progress["native_entries_returned"] += 1
                    require(integer(result, maximum=0xffffffff),
                            "assembly frontend did not return full-width zero-extended u32")
                    out, work = output.bytes(), workspace.bytes()
                    require(original.raw == before_source
                            and ctypes.string_at(self.address, len(self.image)) == self.image,
                            "assembly frontend changed source or RX bytes")
                    require(out[:16] == work[:16] == b"\xa7" * 16
                            and out[-16:] == work[-16:] == b"\x7a" * 16,
                            "assembly frontend crossed its original guarded allocations")
                    output.flush()
                    workspace.flush()
                    row = {**before, "core_u32": result, "full_RAX_zero_extended_u32": True,
                        "source_unchanged": True, "guards_unchanged": True, "RX_bytes_unchanged": True,
                        "native_started_ns": started, "native_finished_ns": finished,
                        "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(work[16:-16])}
                    write_json(self.folder / (stem + ".observation.json"), row)
                    self.observations.append(row)
                    self.progress["completed_native_calls"] = len(self.observations)
                    body, scratch = out[16:-16], work[16:-16]
            # The original native frontend result and 128-byte positions ABI,
            # read from the actual guarded output and scratch above.
            line = struct.unpack_from("<Q", scratch, 112)[0] or None
            if result == 0xfffffffe:
                raise HIAAssemblyRejected("native assembly syntax/representation budget exceeded",
                                          "E_HIA_ASSEMBLY_LIMIT", line=line)
            if result == 0xffffffff:
                raise HIAAssemblyRejected("native assembly syntax refused", line=line)
            require(0 < result <= 8 << 20, "invalid native assembly returned extent")
            count = struct.unpack_from("<Q", scratch, 144)[0]
            require(count <= len(source) + 1, "native assembly position count exceeds its allocation")
            return body[:result], scratch[65536:65536 + count * 128]
        finally:
            self.check(frontend)

    def close(self):
        self.active = False


def represent_in_owner(raw, entry, view, folder, context, progress):
    """Return retained native representation; the existing graph gate follows."""
    from .hia_assembly_workspace_native import represent_assembly_workspace
    source = capture_input(raw, entry=entry, target="x86_64-unknown-linux-gnu")
    require(view is context.view and Path(folder) == context.directory.path,
            "assembly representation belongs to another child directory")
    context.check(view, folder)
    invocation = OwnedAssemblyInvocation(context, source, progress)
    directory = context.directory
    directory.write("assembly-producer.before.json", wire(invocation.producer), read_only=True)
    try:
        represented = represent_assembly_workspace(source.modules,
            entry_module=source.entry_module, entry=entry, target=source.target,
            frontend=invocation.frontend, expected_producer=wire(invocation.producer["producer"]),
            _owned=invocation)
        require(len(invocation.observations) == len(source.modules),
                "native assembly did not return once for every original module")
        for index, row in enumerate(represented.modules):
            stem = "assembly-%03d" % index
            for suffix, content in (
                (".imports.json", row.submitted.imports_json),
                (".exports.json", row.submitted.exports_json),
                (".core.json", row.core), (".positions.bin", row.positions),
                (".producer-before.json", row.producer_before),
                (".producer-after.json", row.producer_after),
            ):
                directory.write(stem + suffix, content, read_only=True)
        directory.write("represented-workspace.json", represented.workspace, read_only=True)
        directory.write("assembly-facts.bin", represented.facts, read_only=True)
        directory.write("assembly-budgets.json", represented.budgets_json, read_only=True)
        directory.write("assembly-manifest.json", represented.manifest_json, read_only=True)
        after = producer_binding(view._selection)
        require(same(after, invocation.producer), "installed assembly component changed during representation")
        directory.write("assembly-producer.after.json", wire(after), read_only=True)
        report = {"schema": REPORT_SCHEMA, "operation": OPERATION,
            "source": pin(raw), "workspace": pin(represented.workspace),
            "manifest": pin(represented.manifest_json), "producer": invocation.producer,
            "owner_binding_sha256": owner_binding_digest(context.binding),
            "completed_native_calls": len(invocation.observations),
            "observations": invocation.observations,
            "whole_Core_admission_checked": False, "target_executed": False,
            "machine_refinement_proved": False, "historical_owner_qualification_transferred": False}
        directory.write("assembly-report.json", wire(report), read_only=True)
        return represented.workspace, report
    finally:
        invocation.close()
        context.check(view, folder)


def wrap_native_result(compiler, assembly):
    """Keep each actual compiler report intact and count every new native entry."""
    from .hia_installed_word64_workspace_owner import NATIVE_SCHEMA as COMPILER_SCHEMA
    require(type(compiler) is dict and compiler.get("schema") == COMPILER_SCHEMA
            and compiler.get("status") == "RETURNED_AWAITING_PARENT_ADMISSION"
            and type(compiler.get("completed_native_calls")) is int
            and compiler["completed_native_calls"] == 1,
            "the original graph report is required after assembly representation")
    require(type(assembly) is dict and assembly.get("schema") == REPORT_SCHEMA
            and integer(assembly.get("completed_native_calls"), minimum=1, maximum=MAX_MODULES),
            "the actual bounded assembly report is required")
    return {"schema": NATIVE_SCHEMA, "status": "RETURNED_AWAITING_PARENT_ADMISSION",
        "request_sha256": compiler["request_sha256"],
        "process_binding_sha256": compiler["process_binding_sha256"],
        "selection": compiler["selection"], "source_unchanged": True,
        "target_executed": False, "ordinary_Worker_or_MCP_admission": False,
        "completed_native_calls": assembly["completed_native_calls"] + compiler["completed_native_calls"],
        "compiler": compiler, "assembly": assembly, "result": compiler["result"]}


def compiler_report(report, request):
    """An exact subrecord of the retained result, not a new owner receipt."""
    from .hia_installed_word64_workspace_owner import NATIVE_SCHEMA as COMPILER_SCHEMA
    keys(report, ("schema", "status", "request_sha256", "process_binding_sha256", "selection",
                  "source_unchanged", "target_executed", "ordinary_Worker_or_MCP_admission",
                  "completed_native_calls", "compiler", "assembly", "result"),
         "closed assembly/graph native result required")
    require(request.get("operation") == OPERATION and report["schema"] == NATIVE_SCHEMA
            and report["status"] == "RETURNED_AWAITING_PARENT_ADMISSION"
            and report["source_unchanged"] is True and report["target_executed"] is False
            and report["ordinary_Worker_or_MCP_admission"] is False,
            "assembly native result has another operation or outcome")
    compiler, assembly = report["compiler"], report["assembly"]
    require(type(compiler) is dict and compiler.get("schema") == COMPILER_SCHEMA
            and compiler.get("status") == report["status"]
            and type(compiler.get("completed_native_calls")) is int
            and compiler["completed_native_calls"] == 1
            and type(compiler.get("observations")) is list and len(compiler["observations"]) == 1
            and same(compiler.get("result"), report["result"])
            and all(same(compiler.get(key), report[key]) for key in (
                "request_sha256", "process_binding_sha256", "selection", "source_unchanged",
                "target_executed", "ordinary_Worker_or_MCP_admission")),
            "original graph subrecord differs from the actual combined native result")
    require(type(assembly) is dict and assembly.get("schema") == REPORT_SCHEMA
            and integer(assembly.get("completed_native_calls"), minimum=1, maximum=MAX_MODULES)
            and assembly["completed_native_calls"] == request["assembly"]["module_count"]
            and type(report["completed_native_calls"]) is int
            and report["completed_native_calls"] == assembly["completed_native_calls"] + 1
            and report["completed_native_calls"] <= 192,
            "combined native result omitted or duplicated an assembly/graph call")
    return compiler, assembly


def reconcile_representation(directory, request, native_report, binding, process, exit_ns, source_raw, *,
                             expected_producer, retained=False):
    """Check all returned assembly originals after the caller's real owner gate.

    retained=True labels historical physical witnesses. This routine never
    observes a new process or reloads a native frontend in either mode.
    """
    import stat
    require(type(retained) is bool and request.get("operation") == OPERATION,
            "explicit assembly original readback required")
    extension = validate_extension(request["assembly"])
    require(same(extension["producer"], expected_producer),
            "assembly request belongs to another installed frontend")
    source = capture_input(source_raw, entry=request["entry"], target="x86_64-unknown-linux-gnu")
    require(len(source.modules) == extension["module_count"]
            and same(request["workspace"], {"name": "workspace.json", **pin(source_raw)}),
            "assembly request did not bind the exact original envelope")
    compiler, report = compiler_report(native_report, request)
    require(compiler["request_sha256"] == native_report["request_sha256"]
            and same(compiler["selection"], request["selection"]),
            "assembly and graph summaries belong to different original requests")

    def read(name, maximum):
        require(name in output_names(len(source.modules)) or name == "workspace.json",
                "assembly original read escapes its closed output inventory")
        item = directory.capture_file(directory.path / name, maximum)
        require(type(item.raw) is bytes and len(item.raw) <= maximum, "bounded actual original bytes required")
        return item.raw

    require(read("workspace.json", 8 << 20) == source_raw, "original assembly envelope bytes changed")
    keys(report, ("schema", "operation", "source", "workspace", "manifest", "producer",
                  "owner_binding_sha256", "completed_native_calls", "observations",
                  "whole_Core_admission_checked", "target_executed", "machine_refinement_proved",
                  "historical_owner_qualification_transferred"), "closed actual assembly call report required")
    require(report["schema"] == REPORT_SCHEMA and report["operation"] == OPERATION
            and same(report["source"], pin(source_raw))
            and same(report["producer"], expected_producer)
            and report["owner_binding_sha256"] == owner_binding_digest(binding)
            and all(report[field] is False for field in (
                "whole_Core_admission_checked", "target_executed", "machine_refinement_proved",
                "historical_owner_qualification_transferred"))
            and read("assembly-report.json", 1 << 20) == wire(report),
            "retained assembly report does not bind the actual input, owner and frontend")
    rows = report["observations"]
    require(type(rows) is list and len(rows) == len(source.modules)
            and type(report["completed_native_calls"]) is int
            and report["completed_native_calls"] == len(rows),
            "actual assembly call inventory is incomplete")
    previous = process["started_ns"]
    require(integer(previous, minimum=1) and integer(exit_ns, minimum=1)
            and integer(compiler["result"].get("started_ns"), minimum=1)
            and previous <= compiler["result"]["started_ns"] <= exit_ns,
            "assembly and graph intervals have no exact owner ordering")
    before_fields = {
        "schema", "sequence", "role", "ABI", "producer", "owner_binding_sha256",
        "source_sha256", "source_bytes", "output_bytes", "workspace_bytes",
        "output_initial_sha256", "workspace_initial_sha256", "output_storage", "workspace_storage",
        "output_identity", "workspace_identity", "actual_backings_disjoint"}
    after_fields = before_fields | {
        "core_u32", "full_RAX_zero_extended_u32", "source_unchanged", "guards_unchanged",
        "RX_bytes_unchanged", "native_started_ns", "native_finished_ns",
        "output_sha256", "workspace_sha256"}
    for index, (item, row) in enumerate(zip(source.modules, rows, strict=True)):
        keys(row, after_fields, "closed original assembly observation required")
        stem = "assembly-%03d" % index
        before = decode(read(stem + ".request.json", 65536))
        keys(before, before_fields, "closed original assembly pre-entry request required")
        require(same(before, {key: row[key] for key in before_fields})
                and same(decode(read(stem + ".observation.json", 65536)), row),
                "assembly summary substituted its original call records")
        output_initial, workspace_initial = native_initials(item.source)
        require(row["schema"] == "hepta.audit.installed-word64-assembly-call.v1"
                and type(row["sequence"]) is int and row["sequence"] == index
                and row["role"] == "assembly-core" and row["ABI"] == "classic-six-C-arguments"
                and same(row["producer"], expected_producer["producer"])
                and row["owner_binding_sha256"] == owner_binding_digest(binding)
                and type(row["source_bytes"]) is int and row["source_bytes"] == len(item.source)
                and row["source_sha256"] == digest(item.source)
                and read(stem + ".source.bin", 1 << 20) == item.source
                and type(row["output_bytes"]) is int and row["output_bytes"] == len(output_initial)
                and type(row["workspace_bytes"]) is int and row["workspace_bytes"] == len(workspace_initial)
                and row["output_initial_sha256"] == digest(output_initial)
                and row["workspace_initial_sha256"] == digest(workspace_initial)
                and integer(row["core_u32"], minimum=1, maximum=8 << 20)
                and all(row[key] is True for key in (
                    "actual_backings_disjoint", "full_RAX_zero_extended_u32", "source_unchanged",
                    "guards_unchanged", "RX_bytes_unchanged"))
                and integer(row["native_started_ns"], minimum=1) and integer(row["native_finished_ns"], minimum=1)
                and previous <= row["native_started_ns"] <= row["native_finished_ns"]
                    <= compiler["result"]["started_ns"],
                "assembly role, input, original allocations, guards or owner interval differs")
        previous = row["native_finished_ns"]
        bodies = {}
        for role in ("output", "workspace"):
            name = "owned-workspace-%03d-%s.bin" % (index + 1, role)
            require(row[role + "_storage"] == name, "assembly storage name differs")
            captured = directory.capture_file(directory.path / name, (64 << 20) + 96)
            identity = captured.identity
            require(type(identity) is tuple and len(identity) == 9
                    and all(type(value) is int for value in identity),
                    "complete actual or retained original backing identity required")
            dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = identity
            actual = {"dev": dev, "ino": ino, "mode": mode, "uid": uid, "gid": gid,
                      "nlink": nlink, "size": size}
            keys(row[role + "_identity"], actual, "closed original assembly backing identity required")
            require(all(type(value) is int for value in row[role + "_identity"].values())
                    and stat.S_ISREG(mode) and stat.S_IMODE(mode) == 0o600 and nlink == 1
                    and same(actual, row[role + "_identity"])
                    and len(captured.raw) == size == row[role + "_bytes"] + 32
                    and captured.raw[:16] == b"\xa7" * 16 and captured.raw[-16:] == b"\x7a" * 16
                    and digest(captured.raw[16:-16]) == row[role + "_sha256"],
                    "assembly native original backing identity, guards or complete bytes changed")
            bodies[role] = captured.raw[16:-16]
        core = read(stem + ".core.json", 8 << 20)
        positions = read(stem + ".positions.bin", min(MAX_RETAINED_BYTES, 128 * (len(item.source) + 1)))
        count = struct.unpack_from("<Q", bodies["workspace"], 144)[0]
        require(len(core) == row["core_u32"] and bodies["output"][:len(core)] == core
                and count <= len(item.source) + 1 and len(positions) == count * 128
                and bodies["workspace"][65536:65536 + len(positions)] == positions,
                "represented Core or positions are not the actual original native output")
    workspace, manifest = readonly_representation(source, expected_producer, read)
    require(same(report["workspace"], pin(workspace))
            and same(report["manifest"], pin(read("assembly-manifest.json", 8 << 20))),
            "assembly report changed its derived workspace or manifest")
    return {"workspace": workspace, "manifest": manifest, "assembly_calls": len(rows),
            "compiler": compiler, "retained_originals_only": retained}
