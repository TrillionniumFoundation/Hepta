"""Author the generic six-C-argument entry for an admitted V5 slot image.

The checked-in HIA program emits every bridge byte, patches the relative call
and copies the admitted position-independent ELF. Python authors a fixed
instruction template and independently checks results; it does not publish a
host-produced machine image.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_elf_linker import SOURCE as LINK_SOURCE

HERE = Path(__file__).resolve().parent
MAGIC = int.from_bytes(b"HIASLC01", "little")
PREFIX_BYTES = 384
STACK_BYTES = 136
MAX_IMAGE_BYTES = (1 << 20) - PREFIX_BYTES

def template():
    code, branches, labels = bytearray(), [], {}
    def emit(raw):
        code.extend(bytes.fromhex(raw))
    def branch(raw, name):
        emit(raw)
        branches.append((len(code), name))
        code.extend(bytes(4))
    emit("48 81 ec")
    code.extend(struct.pack("<I", STACK_BYTES))
    stores = ["48 89 3c 24", "48 89 74 24 08", "48 89 54 24 10",
              "48 89 4c 24 18", "4c 89 44 24 20", "4c 89 4c 24 28"]
    copies = ["48 89 7c 24 40", "48 89 74 24 48", "48 89 54 24 50",
              "48 89 4c 24 58", "4c 89 44 24 60", "4c 89 4c 24 68"]
    for value in stores + copies:
        emit(value)
    emit("48 b8")
    code.extend(b"\xa5" * 8)
    emit("48 89 44 24 30")
    emit("48 b8")
    code.extend(b"\x39" * 8)
    emit("48 89 44 24 38 48 89 44 24 70")
    emit("48 8d 3c 24 48 8d 74 24 30 e8")
    hole = len(code)
    code.extend(bytes(4))
    emit("48 85 c0")
    branch("0f 85", "trap")
    for offset in range(0, 48, 8):
        if offset == 0:
            emit("48 8b 0c 24")
        else:
            emit("48 8b 4c 24")
            code.append(offset)
        emit("48 3b 4c 24")
        code.append(64 + offset)
        branch("0f 85", "trap")
    emit("48 b9")
    code.extend(b"\x39" * 8)
    emit("48 39 4c 24 38")
    branch("0f 85", "trap")
    emit("48 39 4c 24 70")
    branch("0f 85", "trap")
    emit("48 8b 44 24 30 48 89 c2 48 c1 ea 20")
    branch("0f 85", "trap")
    emit("48 81 c4")
    code.extend(struct.pack("<I", STACK_BYTES))
    emit("c3")
    labels["trap"] = len(code)
    emit("0f 0b")
    for offset, label in branches:
        struct.pack_into("<i", code, offset, labels[label] - offset - 4)
    if len(code) > PREFIX_BYTES:
        raise ValueError("fixed bridge exceeds reserved prefix")
    code.extend(b"\x90" * (PREFIX_BYTES - len(code)))
    return bytes(code), hole

def source_program():
    prefix, hole = template()
    source = f"""def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 288 or length(s) > {MAX_IMAGE_BYTES + 32}:
        return 4294967295
    if uint(s, 0, 8) != {MAGIC} or uint(s, 8, 8) != 1:
        return 4294967295
    image = uint(s, 16, 8)
    entry = uint(s, 24, 8)
    if image < 256 or image > {MAX_IMAGE_BYTES} or image != length(s) - 32:
        return 4294967295
    if entry < 256 or entry > image - 13:
        return 4294967295
    if uint(s, 32, 4) != 1179403647 or uint(s, 36, 3) != 65794:
        return 4294967295
    if uint(s, 48, 2) != 2 or uint(s, 50, 2) != 62 or uint(s, 52, 4) != 1:
        return 4294967295
    size = {PREFIX_BYTES} + image
    if length(o) < size:
        return 4294967294
"""
    for offset in range(0, len(prefix), 8):
        chunk = prefix[offset:offset + 8]
        source += f"    write(o, {offset}, {int.from_bytes(chunk, 'little')}, {len(chunk)})\n"
    source += f"""    write(o, {hole}, {PREFIX_BYTES - hole - 4} + entry, 4)
    copy_bytes(s, o, 32, {PREFIX_BYTES}, image)
    return size
"""
    source += LINK_SOURCE[LINK_SOURCE.index("\ndef uint("):]
    return source

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    functions = []
    total = total_scalar_functions(nodes)
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    core = compact_authoring_cfg({"schema": "hepta.hia.program.v8",
        "module": "generic_six_C_to_V5_slot_packer", "functions": functions})
    checked = verify_program(core)
    raw = render_assembly(checked.as_dict()).encode("utf-8")
    prefix, hole = template()
    return raw, {"schema": "hepta.audit.generic-slot-bridge-source.v1",
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "prefix_bytes": PREFIX_BYTES, "stack_bytes": STACK_BYTES, "call_displacement_offset": hole,
        "unpatched_template_sha256": sha256(prefix).hexdigest(),
        "entry_input_ABI": "classic-six-C-arguments",
        "selected_target_ABI": "three-logical-16-byte-slots-and-result",
        "checks_full_C_status_zero": True, "checks_Core_result_zero_extended_u32": True,
        "checks_argument_slots_unchanged": True, "checks_local_stack_guards": True,
        "caller_buffer_ownership_established": False, "target_image_executed": False,
        "cold_qualification_passed": False}

def generate():
    raw, metadata = document()
    (HERE / "slot_bridge.hepta").write_bytes(raw)
    (HERE / "slot_bridge.json").write_text(json.dumps(metadata, sort_keys=True, indent=2) + "\n")
    return metadata

if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
