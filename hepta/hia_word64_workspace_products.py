"""Original parent-side mutable and product reconciliation, packaged.

These checks are read-only and must be called only after actual terminal
cleanup/ECHILD. They do not map or run the resulting ELF.
"""
from hashlib import sha256
import json
import struct

def require(value, message):
    if not value:
        raise ValueError(message)

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def digest(raw):
    return sha256(raw).hexdigest()

def reconcile_mutable_files(output, report, selection):
    rows = report["observations"]
    require(type(rows) is list and len(rows) == report["completed_native_calls"] and len(rows) <= 192,
            "bounded completed native call inventory differs")
    requests = sorted(path.name for path in output.glob("call-*.request.json"))
    require(requests == ["call-" + str(i).zfill(3) + ".request.json" for i in range(len(rows))],
            "an unaccounted native call request remains")
    for index, row in enumerate(rows):
        stem = "call-" + str(index).zfill(3)
        require(row["sequence"] == index and row["role"] in selection.ROLES
                and row["image_sha256"] == selection.ROLES[row["role"]][2]
                and type(row["core_u32"]) is int and 0 <= row["core_u32"] <= 0xffffffff
                and all(row[key] is True for key in ("full_RAX_zero_extended_u32",
                    "source_unchanged", "guards_unchanged", "RX_bytes_unchanged", "actual_backings_disjoint")),
                "completed native call binding differs")
        before = json.loads(selection.capture_file(output / (stem + ".request.json"), 65536).raw)
        require(canonical({key: row[key] for key in before}) == canonical(before),
                "completed call changed its retained pre-entry request")
        source = selection.capture_file(output / (stem + ".input.bin"), 8 << 20)
        require(len(source.raw) == row["source_bytes"] and digest(source.raw) == row["source_sha256"],
                "actual compiler source bytes differ")
        for role in ("output", "workspace"):
            filename = "owned-workspace-" + str(index).zfill(3) + "-" + role + ".bin"
            require(row[role + "_storage"] == filename, "closed mutable storage name differs")
            captured = selection.capture_file(output / filename, (64 << 20) + 96)
            dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = captured.identity
            actual_identity = {"dev": dev, "ino": ino, "mode": mode, "uid": uid,
                               "gid": gid, "nlink": nlink, "size": size}
            require(canonical(actual_identity) == canonical(row[role + "_identity"])
                    and len(captured.raw) == row[role + "_bytes"] + 32
                    and captured.raw[:16] == b"\xa7" * 16 and captured.raw[-16:] == b"\x7a" * 16
                    and digest(captured.raw[16:-16]) == row[role + "_sha256"],
                    "actual owned mutable bytes or original physical identity changed")
    return len(rows) * 2

def reconcile_compiled_result(output, observed, selection, transport, entry, workspace_raw):
    """Bind published bytes to completed calls, after original-owner cleanup.

    A matching child summary or an ABI-valid payload cannot substitute for the
    exact prefix retained in that call's original guarded output file. This is
    read-only admission; neither this function nor its checks load the target.
    The caller must first reconcile all mutable files and their custody.
    """
    from .hia_word64_workspace_protocol import (
        capture_workspace, bind_graph_result,
    )
    from .hia_word64_workspace_pipeline import expected_packet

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


def reconcile_graph_result(output, observed, selection, entry, workspace_raw):
    """Read the one completed graph call after its real terminal and mutable gate."""
    from .hia_word64_workspace_protocol import capture_workspace, bind_graph_result
    calls, result = observed["observations"], observed["result"]
    require(type(calls) is list and len(calls) == 1
            and type(observed["completed_native_calls"]) is int and observed["completed_native_calls"] == 1
            and type(result) is dict and result.get("schema") == "hepta.audit.explicit-workspace-graph-result.v1"
            and result.get("status") == "NATIVE_GRAPH_CORE_ADMITTED_UNEXECUTED"
            and type(result.get("graph_sequence")) is int and result["graph_sequence"] == 0
            and result.get("workspace_sha256") == digest(workspace_raw)
            and result.get("frontend_object_linker_called") is False
            and result.get("target_image_loaded") is False and result.get("target_image_executed") is False
            and result.get("all_input_machine_refinement_proved") is False,
            "independent graph admission result differs")
    captured = capture_workspace(workspace_raw, entry=entry)
    facts = selection.capture_file(output / "graph.facts.bin", 8 << 20).raw
    graph = selection.capture_file(output / "graph.result.bin", 1 << 20).raw
    row = calls[0]
    require(facts == captured.facts and row["role"] == "graph"
            and type(row["sequence"]) is int and row["sequence"] == 0
            and type(row["core_u32"]) is int and row["core_u32"] == len(graph)
            and row["source_bytes"] == len(facts) and row["source_sha256"] == digest(facts)
            and selection.capture_file(output / "call-000.input.bin", 8 << 20).raw == facts
            and row["output_storage"] == "owned-workspace-000-output.bin",
            "graph input, return extent or original output binding differs")
    backing = selection.capture_file(output / row["output_storage"], (64 << 20) + 96).raw
    require(backing[:16] == b"\xa7" * 16 and backing[-16:] == b"\x7a" * 16
            and len(backing) == row["output_bytes"] + 32
            and digest(backing[16:-16]) == row["output_sha256"]
            and backing[16:-16] == graph,
            "graph product is not the complete actual guarded output")
    plan = bind_graph_result(captured, graph)
    require(type(result.get("module_count")) is int and result["module_count"] == len(plan.modules)
            and selection.capture_file(output / "complete-core.json", 8 << 20).raw == plan.canonical_core
            and selection.capture_file(output / "workspace-binding.json", 1 << 20).raw == plan.binding_json
            and result["canonical_core_sha256"] == digest(plan.canonical_core)
            and canonical(result["graph"]) == canonical(json.loads(plan.binding_json)),
            "graph result does not bind the original complete canonical Core")
    return 1


def reconcile_retained_mutable_records(output, report, selection):
    """Check retained original records only; no live inode custody is re-established."""
    rows = report["observations"]
    require(type(rows) is list and len(rows) == report["completed_native_calls"] and len(rows) <= 192,
            "bounded completed native call inventory differs")
    requests = sorted(name for name in selection.recorded_names
                      if name.startswith("call-") and name.endswith(".request.json"))
    require(requests == ["call-" + str(i).zfill(3) + ".request.json" for i in range(len(rows))],
            "an unaccounted native call request remains")
    for index, row in enumerate(rows):
        stem = "call-" + str(index).zfill(3)
        require(row["sequence"] == index and row["role"] in selection.ROLES
                and row["image_sha256"] == selection.ROLES[row["role"]][2]
                and type(row["core_u32"]) is int and 0 <= row["core_u32"] <= 0xffffffff
                and all(row[key] is True for key in ("full_RAX_zero_extended_u32",
                    "source_unchanged", "guards_unchanged", "RX_bytes_unchanged", "actual_backings_disjoint")),
                "completed native call binding differs")
        before = json.loads(selection.capture_file(output / (stem + ".request.json"), 65536).raw)
        require(canonical({key: row[key] for key in before}) == canonical(before),
                "completed call changed its retained pre-entry request")
        source = selection.capture_file(output / (stem + ".input.bin"), 8 << 20)
        require(len(source.raw) == row["source_bytes"] and digest(source.raw) == row["source_sha256"],
                "actual compiler source bytes differ")
        for role in ("output", "workspace"):
            filename = "owned-workspace-" + str(index).zfill(3) + "-" + role + ".bin"
            require(row[role + "_storage"] == filename, "closed mutable storage name differs")
            captured = selection.capture_file(output / filename, (64 << 20) + 96)
            dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = captured.identity
            actual_identity = {"dev": dev, "ino": ino, "mode": mode, "uid": uid,
                               "gid": gid, "nlink": nlink, "size": size}
            require(canonical(actual_identity) == canonical(row[role + "_identity"])
                    and len(captured.raw) == row[role + "_bytes"] + 32
                    and captured.raw[:16] == b"\xa7" * 16 and captured.raw[-16:] == b"\x7a" * 16
                    and digest(captured.raw[16:-16]) == row[role + "_sha256"],
                    "actual owned mutable bytes or original physical identity changed")
    return len(rows) * 2
