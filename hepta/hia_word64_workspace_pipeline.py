# Derived by generate_word64_workspace.py; complete original checks retained.
# Derived by generate_bool_workspace.py; original V5 source remains unchanged.
"""Package composition of the existing graph/frontend/object/linker pipeline.

This private composition requires a separately admitted four-owner factory.
It retains the original workspace capture, native graph, whole-Core admission,
independent frontend frame, object, linker and byte checks in their original
order. It selects no owner, starts no process, and never runs its linked target.
The legacy experiment keeps its original pinned constructor and entry point.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import time

from hepta.hia_agent_assembly import _render_assembly_document
from hepta.hia_core_module_graph_image import ERRORS
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import MAX_NODES, MAX_DEPTH
from hepta.hia_program import HIAProgramRejected
from .hia_word64_workspace_protocol import capture_workspace, bind_graph_result, digest, wire, WorkspaceRejected

LIMIT = 1 << 20
LINK_LIMIT = 8 << 20
LINK_WORKSPACE = 16 << 20
TYPES = {"u64": 1, "usize": 2, "u32": 3, "u8": 4, "bool": 5, "readbuf": 6, "mutbuf": 7}
EFFECTS = {"read": 2, "write": 4, "trap": 8}


class CompilationRefused(ValueError):
    def __init__(self, phase, message, status=None):
        super().__init__(message)
        self.phase, self.status = phase, status


def save(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def expected_packet(module_wire, magic):
    """Independent host rendering check; it does not emit machine code."""
    document = json.loads(module_wire)
    core, imports, exports = document["core"], document["imports"], document["exports"]
    name = core["module"].encode("ascii")
    assembly = _render_assembly_document(core).encode("utf-8")
    frame = bytearray(struct.pack("<8Q", magic, 5, len(name), len(imports), len(exports),
                                  len(assembly), 0, 0) + name)
    for item in imports:
        alias, owner, symbol = (item[key].encode("ascii") for key in ("alias", "module", "symbol"))
        params = [TYPES[value] for value in item["params"]]
        effect = sum(EFFECTS[value] for value in item["effects"])
        frame.extend(struct.pack("<22Q", len(alias), len(owner), len(symbol), len(params),
                                 TYPES[item["returns"][0]], *params, *([0] * (16 - len(params))), effect))
        frame.extend(alias + owner + symbol)
    for item in exports:
        local, symbol = item["local"].encode("ascii"), item["symbol"].encode("ascii")
        frame.extend(struct.pack("<2Q", len(local), len(symbol)) + local + symbol)
    frame.extend(assembly)
    return bytes(frame)


def _admit_graph_with_owner_factory(raw, entry, folder, observations, events, owner_factory):
    """Run only the original graph phase and whole-Core admission, without object or linker."""
    started = time.monotonic_ns()
    try:
        captured = capture_workspace(raw, entry=entry)
    except (ValueError, HIAProgramRejected) as error:
        raise CompilationRefused("workspace_admission", str(error)) from error
    events.append({"phase": "workspace_captured", "monotonic_ns": time.monotonic_ns(),
                   "workspace_sha256": digest(raw), "next_native_sequence": len(observations)})
    native = owner_factory()
    if set(native) != {"graph"}:
        raise ValueError("the independently selected graph owner is required")
    save(folder / "graph.facts.bin", captured.facts)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", captured.facts)
    result_size = 64 + 8 * (nm + ni + nc + nx)
    state_size = result_size + 8 * (nf + nm)
    graph_sequence = len(observations)
    status, graph_result, _scratch = native["graph"].invoke(
        captured.facts, bytes(result_size), bytes(state_size),
        output_limit=result_size, workspace_limit=state_size)
    if status in ERRORS:
        raise CompilationRefused("native_graph", ERRORS[status], status)
    if status != result_size:
        raise RuntimeError("native graph returned a different full-width extent")
    save(folder / "graph.result.bin", graph_result)
    events.append({"phase": "native_graph_admitted", "monotonic_ns": time.monotonic_ns(),
                   "native_sequence": graph_sequence, "result_sha256": digest(graph_result)})
    try:
        plan = bind_graph_result(captured, graph_result)
    except HIAProgramRejected as error:
        raise CompilationRefused("whole_core", str(error), getattr(error, "code", None)) from error
    except (WorkspaceRejected, ValueError) as error:
        raise CompilationRefused("graph_result_binding", str(error)) from error
    events.append({"phase": "whole_core_admitted", "monotonic_ns": time.monotonic_ns(),
                   "canonical_core_sha256": digest(plan.canonical_core),
                   "next_native_sequence": len(observations)})
    save(folder / "complete-core.json", plan.canonical_core)
    save(folder / "workspace-binding.json", plan.binding_json)
    return {"schema": "hepta.audit.explicit-workspace-graph-result.v1",
        "status": "NATIVE_GRAPH_CORE_ADMITTED_UNEXECUTED",
        "workspace_sha256": digest(raw), "graph_sequence": graph_sequence,
        "graph": json.loads(plan.binding_json), "canonical_core_sha256": digest(plan.canonical_core),
        "module_count": len(plan.modules), "started_ns": started, "completed_ns": time.monotonic_ns(),
        "frontend_object_linker_called": False, "target_image_loaded": False,
        "target_image_executed": False, "all_input_machine_refinement_proved": False}


def _compile_with_owner_factory(raw, entry, folder, transport, observations, events, owner_factory, *, expected_canonical_core=None):
    """Private composition for an independently admitted fixed owner lineage.

    The caller must bind the four selected source/image roles and their original
    records before supplying this factory, and reconcile each owned process and
    its original mutable outputs before accepting a successful result. This
    helper itself grants no installation, process or target-execution authority.
    """
    started = time.monotonic_ns()
    try:
        captured = capture_workspace(raw, entry=entry)
    except (ValueError, HIAProgramRejected) as error:
        raise CompilationRefused("workspace_admission", str(error)) from error
    events.append({"phase": "workspace_captured", "monotonic_ns": time.monotonic_ns(),
                   "workspace_sha256": digest(raw), "next_native_sequence": len(observations)})
    native = owner_factory()
    if set(native) != {"graph", "frontend", "object", "linker"}:
        raise ValueError("four distinct selected owners required")
    save(folder / "graph.facts.bin", captured.facts)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", captured.facts)
    result_size = 64 + 8 * (nm + ni + nc + nx)
    state_size = result_size + 8 * (nf + nm)
    graph_sequence = len(observations)
    status, graph_result, _scratch = native["graph"].invoke(
        captured.facts, bytes(result_size), bytes(state_size),
        output_limit=result_size, workspace_limit=state_size)
    if status in ERRORS:
        raise CompilationRefused("native_graph", ERRORS[status], status)
    if status != result_size:
        raise RuntimeError("native graph returned a different full-width extent")
    save(folder / "graph.result.bin", graph_result)
    events.append({"phase": "native_graph_admitted", "monotonic_ns": time.monotonic_ns(),
                   "native_sequence": graph_sequence, "result_sha256": digest(graph_result)})
    try:
        plan = bind_graph_result(captured, graph_result)
    except HIAProgramRejected as error:
        raise CompilationRefused("whole_core", str(error), getattr(error, "code", None)) from error
    except (WorkspaceRejected, ValueError) as error:
        raise CompilationRefused("graph_result_binding", str(error)) from error
    events.append({"phase": "whole_core_admitted", "monotonic_ns": time.monotonic_ns(),
                   "canonical_core_sha256": digest(plan.canonical_core),
                   "next_native_sequence": len(observations)})
    save(folder / "complete-core.json", plan.canonical_core)
    save(folder / "workspace-binding.json", plan.binding_json)
    if expected_canonical_core is not None:
        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:
            raise CompilationRefused("issued_core_binding", "fresh graph Core differs from the issued exact Core")
    objects, rows = [], []
    for ordinal, module in enumerate(plan.modules):
        stem = "module-" + str(ordinal).zfill(3)
        save(folder / (stem + ".wire.json"), module.wire)
        workspace_size, key_bytes = arena_sizes(len(module.wire), MAX_NODES, MAX_DEPTH)
        output_size = max(LIMIT, key_bytes)
        initial = bytearray(workspace_size)
        struct.pack_into("<3Q", initial, 40, int(module.public), MAX_NODES, MAX_DEPTH)
        frontend_sequence = len(observations)
        status, out, _scratch = native["frontend"].invoke(
            module.wire, bytes(output_size), bytes(initial),
            output_limit=output_size, workspace_limit=workspace_size)
        if status in (0xfffffffe, 0xfffffffa):
            raise CompilationRefused("native_frontend", "original frontend node/depth/packet capacity", status)
        if status in (0xffffffff, 0xfffffffc, 0xfffffffb):
            raise CompilationRefused("native_frontend", "JSON or v5 module representation refused", status)
        if status == 0xfffffffd:
            raise RuntimeError("native frontend rejected the original scratch profile")
        if not 64 <= status <= LIMIT:
            raise RuntimeError("native frontend returned a different full-width frame extent")
        frame = out[:status]
        transport.packet_assembly(frame)
        expected = expected_packet(module.wire, transport.MAGIC)
        if frame != expected:
            raise RuntimeError("actual HIA frontend changed the independent exact module frame")
        save(folder / (stem + ".packet"), frame)
        object_sequence = len(observations)
        status, out, _scratch = native["object"].invoke(
            frame, b"\xa5" * LIMIT, bytes(LIMIT), output_limit=LIMIT, workspace_limit=LIMIT)
        if status in (0xffffffff, 0xfffffffe):
            if out != b"\xa5" * LIMIT:
                raise RuntimeError("object producer refusal changed its output")
            raise CompilationRefused("native_object", "unchanged v5 signature/resource/operation/capacity admission refused",
                                     status)
        if not 64 <= status <= LIMIT or out[status:] != b"\xa5" * (LIMIT - status):
            raise RuntimeError("object result extent or untouched output tail differs")
        obj = out[:status]
        if (obj[:7] != b"\x7fELF\x02\x01\x01"
                or struct.unpack_from("<HHI", obj, 16) != (1, 62, 1)
                or struct.unpack_from("<I", obj, 48)[0] != transport.ELF_FLAGS):
            raise RuntimeError("actual v5 object profile differs")
        save(folder / (stem + ".o"), obj)
        objects.append(obj)
        rows.append({
            "source_index": module.source_index, "module": module.module, "public": module.public,
            "declared_budget": json.loads(module.budget_json), "wire_bytes": len(module.wire),
            "wire_sha256": digest(module.wire), "frontend_sequence": frontend_sequence,
            "packet_bytes": len(frame), "packet_sha256": digest(frame),
            "frontend_equals_independent_frame": True, "object_sequence": object_sequence,
            "object_bytes": len(obj), "object_sha256": digest(obj)})
    objects = tuple(objects)
    symbol = transport.public_entry_symbol(entry)
    frame = (struct.pack("<4Q", transport.LINK_MAGIC, len(objects), len(symbol), 3) + symbol
             + b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects))
    if len(frame) > LINK_LIMIT:
        raise CompilationRefused("linker_input", "original 8 MiB link input capacity exceeded")
    save(folder / "linker.input.bin", frame)
    link_sequence = len(observations)
    status, out, _scratch = native["linker"].invoke(
        frame, b"\xa5" * LINK_LIMIT, bytes(LINK_WORKSPACE),
        output_limit=LINK_LIMIT, workspace_limit=LINK_WORKSPACE)
    if status in (0xffffffff, 0xfffffffe):
        if out != b"\xa5" * LINK_LIMIT:
            raise RuntimeError("native linker refusal changed its output")
        raise CompilationRefused("native_linker", "v5 object interface, relocation or original capacity refused", status)
    if not 4096 + transport.ABI_BYTES <= status <= LINK_LIMIT or out[status:] != b"\xa5" * (LINK_LIMIT - status):
        raise RuntimeError("native linker extent or untouched tail differs")
    payload = out[:status]
    image, descriptor, abi = transport.unpack_linked(payload, objects, symbol)
    save(folder / "compiled.linked", payload)
    save(folder / "compiled.elf", image)
    save(folder / "compiled.abi", descriptor)
    events.append({"phase": "native_link_complete_unexecuted", "monotonic_ns": time.monotonic_ns(),
                   "native_sequence": link_sequence, "payload_sha256": digest(payload)})
    return {
        "schema": "hepta.audit.explicit-workspace-compile-result.v1",
        "status": "NATIVE_WORKSPACE_COMPILED_UNEXECUTED", "workspace_sha256": digest(raw),
        "graph_sequence": graph_sequence, "graph": json.loads(plan.binding_json),
        "modules": rows, "linker_sequence": link_sequence, "entry": abi,
        "linked_payload_bytes": len(payload), "linked_payload_sha256": digest(payload),
        "linked_image_bytes": len(image), "linked_image_sha256": digest(image),
        "descriptor_sha256": digest(descriptor), "started_ns": started,
        "completed_ns": time.monotonic_ns(), "target_image_loaded": False,
        "target_image_executed": False, "automatic_SCC_partitioning": False,
        "original_function_bodies_renamed_or_rewritten": False,
        "ordinary_MCP_workspace_entry_changed": False, "full_cold_qualification_passed": False,
        "all_input_machine_refinement_proved": False}
