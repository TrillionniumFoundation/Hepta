"""Author the HIA-owned three-stage scalar leaf production caller.

The HIA packer emits its syscall/call carrier through the shared structured
x86-64 encoder, binds three actual native images, and produces one immutable
HIALBC01 subject bundle only after all three stages succeed. No generic filter
limit or existing five-role scalar workspace table is changed.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from hepta import hia_scalar_leaf_protocol as wire
from tools import generate_hia_scalar_leaf_input as inputs
from tools import generate_hia_scalar_leaf_shared as shared
from tools import generate_hia_scalar_workspace_pipeline as encoding
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PACKER = "examples/hia_bootstrap/scalar_leaf_pipeline_packer.hepta"
MAGIC = int.from_bytes(b"HIALPK01", "little")
RESULT_MAGIC = int.from_bytes(b"HIALBC01", "little")
ROLES = ("input", "producer", "shared")
PART_SOURCES = (inputs.SOURCE, "examples/hia_bootstrap/scalar_leaf_native.hepta",
                "examples/hia_bootstrap/scalar_leaf_shared.hepta")
IMAGE_LIMIT = 1 << 20
BUNDLE_LIMIT = 3 * IMAGE_LIMIT + 4096
WIRE_LIMIT = inputs.INPUT_BYTES
META = (WIRE_LIMIT + 4095) & ~4095
FRAME_OFFSET = META + 4096
OBJECT_OFFSET = FRAME_OFFSET + inputs.OUTPUT_BYTES
FINAL_OFFSET = OBJECT_OFFSET + wire.OUTPUT_BYTES
WORK_OFFSET = FINAL_OFFSET + shared.OUTPUT_BYTES
MAPPING_BYTES = WORK_OFFSET + inputs.WORKSPACE_BYTES
RESULT_LIMIT = 64 + WIRE_LIMIT + wire.MAX_FRAME + wire.OUTPUT_BYTES + shared.OUTPUT_BYTES
LABELS = ("_start", "read_input", "build", "input_hole", "producer_hole", "shared_hole",
          "segment", "write_output", "next_segment", "success", "invalid", "space",
          "io", "usage", "exit")
BAD = 0xffffffff
ENCODER_FUNCTIONS = ("instruction", "rex", "memory", "signed32", "signed8",
                     "mark", "branch", "emit", "get", "uint", "write", "elf_header")

PACK = r'''
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > BUNDLE_LIMIT:
        return BAD
    if uint(s, 0) != MAGIC or uint(s, 8) != 3:
        return BAD
    if uint(s, 40) != 0 or uint(s, 48) != 0 or uint(s, 56) != 0:
        return BAD
    total = 64
    i = 0
    while i < 3:
        size = uint(s, 16 + i * 8)
        if size == 0 or size > IMAGE_LIMIT:
            return BAD
        total = total + size
        i = i + 1
    if total != length(s):
        return BAD
    prefix = carrier(o, 2)
    if prefix == BAD:
        return BAD
    size = total - 64 + prefix
    if size > BUNDLE_LIMIT or length(o) < size:
        return 4294967294
    i = 0
    while i < 176:
        store(o, i, 0)
        i = i + 1
    if carrier(o, 0) != prefix:
        return BAD
    i = 0
    while i < LABEL_COUNT:
        label = get(o, i * 8)
        if label < 176 or label >= prefix:
            return BAD
        i = i + 1
    if carrier(o, 1) != prefix:
        return BAD
    offset = prefix
    i = 0
    while i < 3:
        hole = get(o, (3 + i) * 8)
        write(o, hole, offset - hole - 4, 4)
        offset = offset + uint(s, 16 + i * 8)
        i = i + 1
    elf_header(o, size)
    i = 64
    while i < length(s):
        store(o, prefix + i - 64, byte(s, i))
        i = i + 1
    return size

def external_call(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if at < 176 or at > 4091 or (label != 3 and label != 4 and label != 5):
        return BAD
    selected = mark(o, phase, at + 1, label)
    if selected == BAD:
        return BAD
    at = emit(o, phase, at, 232, 1)
    return emit(o, phase, at, 0, 4)
'''


def _carrier_source():
    """Declare typed runtime operations; every byte and label is owned by HIA."""
    lines = ["def carrier(o:mutbuf, phase:u64) -> u64:", "    at = 176"]
    def mark(name):
        lines.append(f"    at = mark(o, phase, at, {LABELS.index(name)})")
    def branch(condition, name):
        lines.append(f"    at = branch(o, phase, at, {condition}, {LABELS.index(name)})")
    def ins(command, width=64, r=0, base=0, index=16, displacement=0, value=0):
        row = (command, width, r, base, index, displacement & ((1 << 64) - 1),
               value & ((1 << 64) - 1))
        lines.append("    at = instruction(o, phase, at, " + ", ".join(map(str, row)) + ")")
    def imm(register, value, width=64):
        ins(2, width, register, value=value)
    def move(destination, source, width=64):
        ins(1, width, destination, source)
    def load(register, offset, base=12):
        ins(3, 64, register, base, displacement=offset)
    def save(register, offset, base=12):
        ins(4, 64, register, base, displacement=offset)
    def lea(register, offset=0, base=12, index=16):
        ins(5, 64, register, base, index, offset)
    def zero(register):
        ins(8, 32, register, register)
    def system():
        ins(15, 0)
    def compare(register, value, width=64):
        ins(18, width, register, value=value)
    def test(register, width=64):
        ins(10, width, register, register)
    def clear_workspace():
        lea(7, WORK_OFFSET); zero(0); imm(1, 4096, 32)
        ins(15, 0, value=1); ins(15, 0, value=2)
    def call(role, source_offset, source_length_offset, output_offset, capacity, workspace, ceiling):
        lea(7, source_offset); load(6, source_length_offset)
        lea(2, output_offset); imm(1, capacity, 32)
        lea(8, WORK_OFFSET); imm(9, workspace, 32)
        lines.append(f"    at = external_call(o, phase, at, {LABELS.index(role + '_hole')})")
        compare(0, 0xfffffffe, 32); branch(4, "space")
        compare(0, 64, 32); branch(2, "invalid")
        compare(0, ceiling, 32); branch(7, "invalid")
        move(0, 0, 32)  # The borrowed entry returns u32; discard irrelevant high bits.

    mark("_start")
    # One closed stdin request; argv rejection precedes mapping and reads.
    ins(11, 64, base=4, value=1); branch(5, "usage")
    zero(7); imm(6, MAPPING_BYTES, 32); imm(2, 3, 32)
    imm(10, 0x22, 32); imm(8, -1); zero(9); imm(0, 9, 32); system()
    compare(0, -4095); branch(3, "io")
    move(12, 0); zero(13)

    mark("read_input")
    zero(0); zero(7); lea(6, base=12, index=13)
    imm(2, WIRE_LIMIT + 1, 32); ins(7, 64, 2, 13); system()
    compare(0, -4); branch(4, "read_input")
    test(0); branch(8, "io"); branch(4, "build")
    ins(6, 64, 13, 0); compare(13, WIRE_LIMIT); branch(7, "space")
    branch(16, "read_input")

    mark("build")
    save(13, META)
    call("input", 0, META, FRAME_OFFSET, inputs.OUTPUT_BYTES,
         inputs.WORKSPACE_BYTES, wire.MAX_FRAME)
    save(0, META + 8)
    clear_workspace()
    call("producer", FRAME_OFFSET, META + 8, OBJECT_OFFSET, wire.OUTPUT_BYTES,
         wire.WORKSPACE_BYTES, wire.OUTPUT_BYTES)
    save(0, META + 16)
    clear_workspace()
    call("shared", OBJECT_OFFSET, META + 16, FINAL_OFFSET, shared.OUTPUT_BYTES,
         shared.WORKSPACE_BYTES, shared.OUTPUT_BYTES)
    save(0, META + 24)

    # HIALBC01 is an untrusted complete-subject transport, never a proof receipt.
    imm(0, RESULT_MAGIC); save(0, META + 64)
    ins(12, 64, base=12, displacement=META + 72, value=1)
    for source, destination in ((META, META + 80), (META + 8, META + 88),
                                (META + 16, META + 96), (META + 24, META + 104)):
        load(0, source); save(0, destination)
    ins(12, 64, base=12, displacement=META + 112, value=0)
    ins(12, 64, base=12, displacement=META + 120, value=0)

    # Five held spans use fixed pointer/length slots. None is published early.
    for index, (offset, length_offset) in enumerate(
            ((META + 64, None), (0, META), (FRAME_OFFSET, META + 8),
             (OBJECT_OFFSET, META + 16), (FINAL_OFFSET, META + 24))):
        lea(0, offset); save(0, META + 128 + index * 16)
        if length_offset is None:
            imm(0, 64, 32)
        else:
            load(0, length_offset)
        save(0, META + 136 + index * 16)
    lea(3, META + 128); imm(15, 5, 32)

    mark("segment")
    test(15); branch(4, "success")
    load(13, 0, 3); load(14, 8, 3)
    mark("write_output")
    test(14); branch(4, "next_segment")
    imm(0, 1, 32); imm(7, 1, 32); move(6, 13); move(2, 14); system()
    compare(0, -4); branch(4, "write_output")
    test(0); branch(14, "io")
    ins(6, 64, 13, 0); ins(7, 64, 14, 0); branch(16, "write_output")
    mark("next_segment")
    ins(16, 64, 3, value=16); ins(17, 64, 15, value=1); branch(16, "segment")

    mark("success"); zero(7); branch(16, "exit")
    for label, status in (("invalid", 2), ("space", 3), ("io", 4), ("usage", 64)):
        mark(label); imm(7, status, 32); branch(16, "exit")
    mark("exit"); imm(0, 60, 32); system(); ins(15, 0, value=4)
    lines.append("    return at")
    return "\n".join(lines)


def source_program():
    if not hasattr(encoding, "SOURCE"):
        raise ValueError("the structurally encoded HIA carrier predecessor is required")
    nodes = ast.parse(encoding.SOURCE).body
    helpers = [node for node in nodes if node.name in ENCODER_FUNCTIONS]
    if {node.name for node in helpers} != set(ENCODER_FUNCTIONS):
        raise ValueError("shared structured carrier helpers differ")
    constants = {"BAD": BAD, "MAGIC": MAGIC, "IMAGE_LIMIT": IMAGE_LIMIT,
                 "BUNDLE_LIMIT": BUNDLE_LIMIT, "LABEL_COUNT": len(LABELS)}
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    body = ast.parse(PACK).body + ast.parse(_carrier_source()).body + helpers
    if len(LABELS) * 8 > 176 or len(body) > 128 or len({n.name for n in body}) != len(body):
        raise ValueError("leaf carrier label/function inventory exceeds original bounds")
    if not (WIRE_LIMIT + 1 <= META and META + 512 <= FRAME_OFFSET
            and FRAME_OFFSET + inputs.OUTPUT_BYTES == OBJECT_OFFSET
            and OBJECT_OFFSET + wire.OUTPUT_BYTES == FINAL_OFFSET
            and FINAL_OFFSET + shared.OUTPUT_BYTES == WORK_OFFSET
            and MAPPING_BYTES < 1 << 31):
        raise ValueError("leaf caller private regions overlap or exceed the native immediate domain")
    tree = Expand().visit(ast.Module(body=body, type_ignores=[]))
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    result = compact_authoring_cfg({"schema": "hepta.hia.program.v8",
                                   "module": "scalar_leaf_pipeline_packer", "functions": functions})
    blocks = [block for fn in result["functions"] for block in fn["blocks"]]
    if len(blocks) > 1536 or sum(len(b["ops"]) for b in blocks) > 8192:
        raise ValueError("leaf packer exceeds the original compiler graph domain")
    for fn in result["functions"]:
        if len(fn["blocks"]) > 256:
            raise ValueError("leaf packer exceeds the original per-function block domain")
        values = [p["name"] for block in fn["blocks"] for p in block["params"]]
        values += [p["name"] for block in fn["blocks"] for op in block["ops"] for p in op["out"]]
        if max(int(name[1:]) for name in values) >= 2048:
            raise ValueError("leaf packer exceeds the original SSA domain")
    return result


def template(*, root=ROOT):
    """Interpret the physical HIA owner for independent release-byte custody."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    path = Path(root) / PACKER
    captured = path.read_bytes()
    if captured != render_assembly(document()).encode():
        raise ValueError("physical leaf carrier packer differs")
    checked = assemble_program(captured)
    names = {node.name: "f" + str(i) for i, node in enumerate(ast.parse(source_program()).body)}
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096)); view = _View(owner, True)
    def invoke(name, *arguments):
        return machine.invoke(functions[names[name]], [view, *arguments])[0]
    size = invoke("carrier", 2)
    if not 176 < size <= 4096 or invoke("carrier", 0) != size:
        raise ValueError("leaf carrier label layout differs")
    holes = {role: struct.unpack_from("<Q", owner.data, LABELS.index(role + "_hole") * 8)[0]
             for role in ROLES}
    if invoke("carrier", 1) != size:
        raise ValueError("leaf carrier changed between measurement and encoding")
    invoke("elf_header", 0)
    raw = bytes(owner.data[:size])
    if len(set(holes.values())) != 3 or any(raw[at - 1:at + 4] != b"\xe8" + bytes(4) for at in holes.values()):
        raise ValueError("leaf carrier does not retain its three exact call sites")
    if path.read_bytes() != captured:
        raise ValueError("leaf carrier source changed during interpretation")
    return raw, holes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / PACKER
    raw = render_assembly(document()).encode()
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit("scalar leaf pipeline packer source differs")
    else:
        target.write_bytes(raw); target.chmod(0o644)
    print(PACKER, len(raw))


if __name__ == "__main__":
    main()
