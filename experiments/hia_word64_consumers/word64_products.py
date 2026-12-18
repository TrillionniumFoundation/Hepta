# Derived by generate_word64_workspace.py; complete original checks retained.
# Derived by generate_bool_workspace.py; original V5 source remains unchanged.
"""Exact native product reconciliation for the explicit bool protocol."""
import json
import struct
from experiments.hia_compiler_modules_v5_workspace.compile_workspace import require, digest, canonical

def reconcile_compiled_result(output, observed, selection, transport, entry, workspace_raw):
    """Bind published bytes to completed calls, after original-owner cleanup.

    A matching child summary or an ABI-valid payload cannot substitute for the
    exact prefix retained in that call's original guarded output file. This is
    read-only admission; neither this function nor its checks load the target.
    The caller must first reconcile all mutable files and their custody.
    """
    from .word64_workspace_protocol import (
        capture_workspace, bind_graph_result,
    )
    from .word64_pipeline import expected_packet

    calls, result = observed["observations"], observed["result"]
    modules = result["modules"]
    require(type(modules) is list and 1 <= len(modules) <= 64
            and len(calls) == observed["completed_native_calls"] == 2 * len(modules) + 2
            and type(result["graph_sequence"]) is int and result["graph_sequence"] == 0
            and type(result["linker_sequence"]) is int and result["linker_sequence"] == len(calls) - 1
            and result["workspace_sha256"] == digest(workspace_raw)
            and result["status"] == "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
            and result["target_image_loaded"] is False and result["target_image_executed"] is False,
            "completed workspace product inventory differs")

    def read(name, limit):
        return selection.capture_file(output / name, limit).raw

    def bind_call(index, role, source_raw, product):
        row = calls[index]
        require(type(row["sequence"]) is int and row["sequence"] == index and row["role"] == role
                and type(row["core_u32"]) is int and row["core_u32"] == len(product)
                and row["source_bytes"] == len(source_raw) and row["source_sha256"] == digest(source_raw),
                "native product call extent, role or input differs")
        stem = "call-" + str(index).zfill(3)
        require(read(stem + ".input.bin", 8 << 20) == source_raw,
                "native product input differs from the preceding phase")
        filename = "owned-workspace-" + str(index).zfill(3) + "-output.bin"
        require(row["output_storage"] == filename, "native product output name differs")
        actual = selection.capture_file(output / filename, (64 << 20) + 96)
        dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = actual.identity
        require(canonical({"dev": dev, "ino": ino, "mode": mode, "uid": uid,
                           "gid": gid, "nlink": nlink, "size": size}) == canonical(row["output_identity"])
                and len(actual.raw) == row["output_bytes"] + 32
                and actual.raw[:16] == b"\xa7" * 16 and actual.raw[-16:] == b"\x7a" * 16
                and digest(actual.raw[16:-16]) == row["output_sha256"],
                "native product original output backing differs")
        body = actual.raw[16:-16]
        require(0 < len(product) <= len(body) and body[:len(product)] == product,
                "retained product differs from actual native output bytes")
        if role in ("object", "linker"):
            require(body[len(product):] == b"\xa5" * (len(body) - len(product)),
                    "native product untouched output tail differs")

    captured = capture_workspace(workspace_raw, entry=entry)
    facts = read("graph.facts.bin", 8 << 20)
    graph_result = read("graph.result.bin", 1 << 20)
    require(facts == captured.facts, "native graph facts differ from captured workspace")
    bind_call(0, "graph", facts, graph_result)
    plan = bind_graph_result(captured, graph_result)
    require(len(plan.modules) == len(modules)
            and read("complete-core.json", 64 << 20) == plan.canonical_core
            and read("workspace-binding.json", 1 << 20) == plan.binding_json
            and canonical(result["graph"]) == canonical(json.loads(plan.binding_json)),
            "published workspace plan differs from actual graph output")
    objects = []
    for ordinal, (module, row) in enumerate(zip(plan.modules, modules, strict=True)):
        stem = "module-" + str(ordinal).zfill(3)
        module_wire = read(stem + ".wire.json", 8 << 20)
        packet = read(stem + ".packet", 1 << 20)
        obj = read(stem + ".o", 1 << 20)
        frontend_sequence, object_sequence = 2 * ordinal + 1, 2 * ordinal + 2
        require(type(row["frontend_sequence"]) is int and row["frontend_sequence"] == frontend_sequence
                and type(row["object_sequence"]) is int and row["object_sequence"] == object_sequence
                and row["source_index"] == module.source_index and row["module"] == module.module
                and row["public"] is module.public
                and canonical(row["declared_budget"]) == canonical(json.loads(module.budget_json))
                and module_wire == module.wire
                and row["wire_bytes"] == len(module_wire) and row["wire_sha256"] == digest(module_wire)
                and row["packet_bytes"] == len(packet) and row["packet_sha256"] == digest(packet)
                and row["object_bytes"] == len(obj) and row["object_sha256"] == digest(obj)
                and row["frontend_equals_independent_frame"] is True
                and packet == expected_packet(module.wire, transport.MAGIC),
                "retained module differs from admitted workspace plan")
        bind_call(frontend_sequence, "frontend", module_wire, packet)
        bind_call(object_sequence, "object", packet, obj)
        objects.append(obj)
    objects = tuple(objects)
    symbol = transport.public_entry_symbol(entry)
    frame = (struct.pack("<4Q", transport.LINK_MAGIC, len(objects), len(symbol), 3) + symbol
             + b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects))
    require(read("linker.input.bin", 8 << 20) == frame,
            "retained linker input differs from actual native objects")
    payload = read("compiled.linked", 8 << 20)
    bind_call(len(calls) - 1, "linker", frame, payload)
    image = read("compiled.elf", 8 << 20)
    descriptor = read("compiled.abi", 256)
    actual_image, actual_descriptor, abi = transport.unpack_linked(payload, objects, symbol)
    require(image == actual_image and descriptor == actual_descriptor
            and canonical(abi) == canonical(result["entry"])
            and len(payload) == result["linked_payload_bytes"] and digest(payload) == result["linked_payload_sha256"]
            and len(image) == result["linked_image_bytes"] and digest(image) == result["linked_image_sha256"]
            and digest(descriptor) == result["descriptor_sha256"],
            "retained compiled target differs from its exact native output/object/descriptor binding")
    return len(calls)
