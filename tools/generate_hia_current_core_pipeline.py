"""Author an explicit five-call current-Core native component CLI.

HIA emits its syscall-only carrier through the existing typed x86-64 encoder.
Three copied raw-flat images perform two frontend/object pairs and one link.
The linked compiler is retained, never executed. No default Worker is selected.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_current_core_pipeline_protocol as wire
from tools import generate_hia_scalar_workspace_pipeline as encoding
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PACKER = "examples/hia_bootstrap/current_core_pipeline_packer.hepta"
ROLES = wire.ROLE_NAMES
CALLS = ("frontend0", "object0", "frontend1", "object1", "linker")
CALL_IMAGE = (0, 1, 0, 1, 2)
LABELS = ("_start", "read_input", "build", "frontend0_hole", "object0_hole",
          "frontend1_hole", "object1_hole", "linker_hole", "segment", "write_output",
          "next_segment", "finish", "invalid", "space", "io", "usage", "exit")
BAD = 0xffffffff
ENCODER_FUNCTIONS = ("instruction", "rex", "memory", "signed32", "signed8",
                     "mark", "branch", "emit", "get", "uint", "write", "elf_header")
INPUT_BYTES = wire.WIRE_LIMIT + 4096
META = INPUT_BYTES
FRONT0 = META + 4096
FRONT1 = FRONT0 + wire.FRONTEND_OUTPUT_BYTES
OBJECT0 = FRONT1 + wire.FRONTEND_OUTPUT_BYTES
OBJECT1 = OBJECT0 + wire.IMAGE_LIMIT
LINK_FRAME = OBJECT1 + wire.IMAGE_LIMIT
FINAL = LINK_FRAME + wire.LINK_LIMIT
WORK = FINAL + wire.LINK_LIMIT
WORK_BYTES = (wire.FRONTEND_WORKSPACE_BYTES + 4095) & ~4095
MAPPING_BYTES = WORK + WORK_BYTES
RESULT = META + 512
CALL_ROWS = RESULT + 64
LENGTHS = RESULT + 384
SPANS = META + 1536

PACK = r"""
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > PACK_LIMIT:
        return BAD
    if uint(s, 0) != PACK_MAGIC or uint(s, 8) != 1 or uint(s, 16) != 3:
        return BAD
    if uint(s, 48) != 0 or uint(s, 56) != 0:
        return BAD
    total = 64
    i = 0
    while i < 3:
        size = uint(s, 24 + i * 8)
        if size == 0 or size > IMAGE_LIMIT:
            return BAD
        total = total + size
        i = i + 1
    if total != length(s):
        return BAD
    prefix = carrier(o, 2)
    if prefix == BAD:
        return BAD
    size = prefix + total - 64
    if size > PACK_LIMIT or length(o) < size:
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
    i = 0
    while i < 5:
        selected = 0
        if i == 1 or i == 3:
            selected = 1
        if i == 4:
            selected = 2
        offset = prefix
        j = 0
        while j < selected:
            offset = offset + uint(s, 24 + j * 8)
            j = j + 1
        hole = get(o, (3 + i) * 8)
        write(o, hole, offset - hole - 4, 4)
        i = i + 1
    elf_header(o, size)
    i = 64
    while i < length(s):
        store(o, prefix + i - 64, byte(s, i))
        i = i + 1
    return size

def external_call(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if at < 176 or at > 4091 or label < 3 or label > 7:
        return BAD
    if mark(o, phase, at + 1, label) == BAD:
        return BAD
    at = emit(o, phase, at, 232, 1)
    return emit(o, phase, at, 0, 4)
"""

def _carrier_source():
    lines = ["def carrier(o:mutbuf, phase:u64) -> u64:", "    at = 176"]
    def mark(name):
        lines.append("    at = mark(o, phase, at, " + str(LABELS.index(name)) + ")")
    def branch(condition, name):
        lines.append("    at = branch(o, phase, at, " + str(condition) + ", " + str(LABELS.index(name)) + ")")
    def ins(command, width=64, r=0, base=0, index=16, displacement=0, value=0):
        values = (command, width, r, base, index, displacement & ((1 << 64) - 1), value & ((1 << 64) - 1))
        lines.append("    at = instruction(o, phase, at, " + ", ".join(map(str, values)) + ")")
    def imm(r, value, width=64):
        ins(2, width, r, value=value)
    def move(r, source):
        ins(1, 64, r, source)
    def load(r, offset, base=12):
        ins(3, 64, r, base, displacement=offset)
    def save(r, offset, base=12):
        ins(4, 64, r, base, displacement=offset)
    def lea(r, offset=0, base=12, index=16):
        ins(5, 64, r, base, index, offset)
    def zero(r):
        ins(8, 32, r, r)
    def test(r):
        ins(10, 64, r, r)
    def cmp(r, value):
        if -(1 << 31) <= value < (1 << 31):
            ins(18, 64, r, value=value)
        else:
            imm(10, value); ins(9, 64, r, 10)
    def memory_cmp(offset, value, base=12):
        imm(0, value); ins(20, 64, 0, base, displacement=offset)
    def set_word(offset, value, base=12):
        imm(0, value); save(0, offset, base)
    def syscall():
        ins(15, 0)
    def fill(offset, amount, value=0):
        lea(7, offset); imm(0, value, 32); imm(1, amount, 32)
        ins(15, 0, value=1); ins(15, 0, value=2)
    def readonly(offset, amount):
        lea(7, offset); imm(6, amount, 32); imm(2, 1, 32); imm(0, 10, 32); syscall()
        test(0); branch(5, "io")
    def tail_guard(offset, extent_offset, capacity):
        load(0, extent_offset); lea(7, offset, index=0)
        imm(1, capacity, 32); ins(7, 64, 1, 0)
        imm(0, 0xa5, 32); ins(15, 0, value=1)
        # REPE SCASB is the single extra fixed carrier operation. MOV/LEA/CLD
        # preserve SUB's ZF when RCX==0; otherwise SCAS sets it.
        lines.append("    at = emit(o, phase, at, 44787, 2)")
        branch(5, "invalid")
    def begin_call(index, source_offset, length_offset, output_offset, capacity, workspace):
        row = CALL_ROWS + index * 64
        set_word(row + 16, 1)
        ins(14, 64, base=12, displacement=RESULT + 24)
        if source_offset is None:
            load(10, 24); lea(7, 64, index=10)
        else:
            lea(7, source_offset)
        load(6, length_offset); save(6, row + 32)
        lea(2, output_offset); imm(1, capacity, 32)
        lea(8, WORK); imm(9, workspace, 32)
        lines.append("    at = external_call(o, phase, at, " + str(3 + index) + ")")
        save(0, row + 40)
        imm(1, 1, 32); save(1, row + 24)
        ins(14, 64, base=12, displacement=RESULT + 32)
        cmp(0, 0xfffffffe); branch(4, "space")
        minimum = 4096 + 256 if index == 4 else 64
        ceiling = wire.LINK_LIMIT if index == 4 else wire.IMAGE_LIMIT
        cmp(0, minimum); branch(2, "invalid")
        cmp(0, ceiling); branch(7, "invalid")
        save(0, row + 48)
        output_number = (1, 2, 3, 4, 6)[index]
        save(0, LENGTHS + output_number * 8)

    mark("_start")
    ins(11, 64, base=4, value=1); branch(5, "usage")
    zero(7); imm(6, MAPPING_BYTES, 32); imm(2, 3, 32)
    imm(10, 0x22, 32); imm(8, -1); zero(9); imm(0, 9, 32); syscall()
    cmp(0, -4095); branch(3, "io"); move(12, 0); zero(13)
    for index, value in enumerate((wire.RESULT_MAGIC, 1, 0, 0, 0, 7, 5, 0)):
        set_word(RESULT + index * 8, value)
    for index, role in enumerate(wire.CALL_ROLES):
        set_word(CALL_ROWS + index * 64, index + 1)
        set_word(CALL_ROWS + index * 64 + 8, role)

    mark("read_input")
    zero(0); zero(7); lea(6, index=13); imm(2, wire.WIRE_LIMIT + 1, 32)
    ins(7, 64, 2, 13); syscall()
    cmp(0, -4); branch(4, "read_input")
    test(0); branch(8, "io"); branch(4, "build")
    ins(6, 64, 13, 0); cmp(13, wire.WIRE_LIMIT); branch(7, "space")
    branch(16, "read_input")

    mark("build")
    save(13, LENGTHS)
    cmp(13, 66); branch(2, "invalid")
    for offset, value in ((0, wire.INPUT_MAGIC), (8, 1), (16, 2), (40, 0), (48, 0), (56, 0)):
        memory_cmp(offset, value); branch(5, "invalid")
    load(0, 24); test(0); branch(4, "invalid")
    cmp(0, wire.WIRE_LIMIT); branch(7, "space")
    load(1, 32); test(1); branch(4, "invalid")
    cmp(1, wire.WIRE_LIMIT); branch(7, "space")
    ins(6, 64, 0, 1); ins(16, 64, 0, value=64)
    ins(9, 64, 0, 13); branch(5, "invalid")
    readonly(0, INPUT_BYTES)

    for index, (front, obj, length_offset) in enumerate(((FRONT0, OBJECT0, 24), (FRONT1, OBJECT1, 32))):
        fill(WORK, wire.FRONTEND_WORKSPACE_BYTES)
        set_word(WORK + 40, 1 if index == 0 else 0)
        set_word(WORK + 48, 1 << 20); set_word(WORK + 56, 128)
        begin_call(index * 2, 64 if index == 0 else None, length_offset,
                   front, wire.FRONTEND_OUTPUT_BYTES, wire.FRONTEND_WORKSPACE_BYTES)
        readonly(front, wire.FRONTEND_OUTPUT_BYTES)
        fill(WORK, wire.IMAGE_LIMIT); fill(obj, wire.IMAGE_LIMIT, 0xa5)
        begin_call(index * 2 + 1, front, LENGTHS + (1 + index * 2) * 8,
                   obj, wire.IMAGE_LIMIT, wire.IMAGE_LIMIT)
        tail_guard(obj, LENGTHS + (2 + index * 2) * 8, wire.IMAGE_LIMIT)
        readonly(obj, wire.IMAGE_LIMIT)

    for offset, value in ((0, wire.LINK_MAGIC), (8, 2), (16, len(wire.ENTRY)), (24, 3)):
        set_word(LINK_FRAME + offset, value)
    for offset in range(0, len(wire.ENTRY), 8):
        set_word(LINK_FRAME + 32 + offset, int.from_bytes(wire.ENTRY[offset:offset + 8], "little"))
    lea(7, LINK_FRAME + 32 + len(wire.ENTRY))
    for obj, length_offset in ((OBJECT0, LENGTHS + 16), (OBJECT1, LENGTHS + 32)):
        load(0, length_offset); save(0, 0, 7); ins(16, 64, 7, value=8)
        lea(6, obj); move(1, 0); ins(15, 0, value=1); ins(15, 0, value=3)
    move(0, 7); ins(7, 64, 0, 12); ins(17, 64, 0, value=LINK_FRAME)
    save(0, LENGTHS + 40)
    cmp(0, wire.LINK_LIMIT); branch(7, "space")
    readonly(LINK_FRAME, wire.LINK_LIMIT)
    fill(WORK, wire.LINK_WORKSPACE_BYTES); fill(FINAL, wire.LINK_LIMIT, 0xa5)
    begin_call(4, LINK_FRAME, LENGTHS + 40, FINAL, wire.LINK_LIMIT, wire.LINK_WORKSPACE_BYTES)
    tail_guard(FINAL, LENGTHS + 48, wire.LINK_LIMIT)
    load(10, LENGTHS + 48); lea(11, FINAL - 256, index=10)
    memory_cmp(0, wire.ABI_MAGIC, 11); branch(5, "invalid")
    memory_cmp(8, 1, 11); branch(5, "invalid")
    branch(16, "finish")

    mark("invalid"); set_word(RESULT + 16, 2); branch(16, "finish")
    mark("space"); set_word(RESULT + 16, 3); branch(16, "finish")
    mark("finish")
    for index, offset in enumerate((RESULT, 0, FRONT0, OBJECT0, FRONT1, OBJECT1, LINK_FRAME, FINAL)):
        lea(0, offset); save(0, SPANS + index * 16)
        if index == 0:
            imm(0, wire.RESULT_HEADER_BYTES, 32)
        else:
            load(0, LENGTHS + (index - 1) * 8)
        save(0, SPANS + index * 16 + 8)
    lea(3, SPANS); imm(15, 8, 32)
    mark("segment")
    test(15); branch(4, "exit")
    load(13, 0, 3); load(14, 8, 3)
    mark("write_output")
    test(14); branch(4, "next_segment")
    imm(0, 1, 32); imm(7, 1, 32); move(6, 13); move(2, 14); syscall()
    cmp(0, -4); branch(4, "write_output")
    test(0); branch(14, "io")
    ins(6, 64, 13, 0); ins(7, 64, 14, 0); branch(16, "write_output")
    mark("next_segment")
    ins(16, 64, 3, value=16); ins(17, 64, 15, value=1); branch(16, "segment")
    mark("usage"); imm(7, 64, 32); imm(0, 60, 32); syscall(); ins(15, 0, value=4)
    mark("io"); imm(7, 4, 32); imm(0, 60, 32); syscall(); ins(15, 0, value=4)
    mark("exit"); load(7, RESULT + 16); imm(0, 60, 32); syscall(); ins(15, 0, value=4)
    lines.append("    return at")
    return "\n".join(lines)


def source_program():
    helpers = [node for node in ast.parse(encoding.SOURCE).body if node.name in ENCODER_FUNCTIONS]
    if {node.name for node in helpers} != set(ENCODER_FUNCTIONS):
        raise ValueError("complete original structured encoder helpers required")
    constants = {"BAD": BAD, "PACK_MAGIC": wire.PACK_MAGIC, "PACK_LIMIT": wire.PACK_LIMIT,
                 "IMAGE_LIMIT": wire.IMAGE_LIMIT, "LABEL_COUNT": len(LABELS)}
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    body = ast.parse(PACK).body + ast.parse(_carrier_source()).body + helpers
    if (len(LABELS) * 8 > 176 or len(body) > 128
            or len({node.name for node in body}) != len(body)
            or not (wire.WIRE_LIMIT + 1 <= INPUT_BYTES and SPANS + 128 < FRONT0)
            or any(value % 4096 for value in (INPUT_BYTES, META, FRONT0, FRONT1, OBJECT0, OBJECT1, LINK_FRAME, FINAL, WORK))
            or MAPPING_BYTES >= 1 << 31):
        raise ValueError("fixed label/function/buffer/immediate bounds differ")
    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.Module(body=body, type_ignores=[])))) + "\n"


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
                                   "module": "current_core_pipeline_packer", "functions": functions})
    blocks = [block for fn in result["functions"] for block in fn["blocks"]]
    if len(blocks) > 1536 or sum(len(b["ops"]) for b in blocks) > 8192:
        raise ValueError("pipeline packer exceeds original 1536-block/8192-op profile")
    for fn in result["functions"]:
        values = [p["name"] for block in fn["blocks"] for p in block["params"]]
        values += [p["name"] for block in fn["blocks"] for op in block["ops"] for p in op["out"]]
        if len(fn["blocks"]) > 256 or max(int(name[1:]) for name in values) >= 2048:
            raise ValueError("pipeline packer exceeds original function/SSA profile")
    return result


def template(*, root=ROOT):
    """Interpret actual emitted HIA for data readback; no x86 execution."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    path = Path(root) / PACKER
    captured = path.read_bytes()
    if captured != render_assembly(document()).encode():
        raise ValueError("physical pipeline HIA differs from its complete normal author")
    checked = assemble_program(captured)
    names = {node.name: "f" + str(i) for i, node in enumerate(ast.parse(source_program()).body)}
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096)); view = _View(owner, True)
    def invoke(name, *arguments):
        return machine.invoke(functions[names[name]], [view, *arguments])[0]
    size = invoke("carrier", 2)
    if not 176 < size <= 4096 or invoke("carrier", 0) != size:
        raise ValueError("native carrier exceeded unchanged 4096-byte template bound")
    holes = {role: struct.unpack_from("<Q", owner.data, LABELS.index(role + "_hole") * 8)[0] for role in CALLS}
    if invoke("carrier", 1) != size:
        raise ValueError("HIA carrier measure/label/emit passes disagree")
    invoke("elf_header", 0)
    raw = bytes(owner.data[:size])
    if len(set(holes.values())) != 5 or any(raw[at - 1:at + 4] != b"\xe8" + bytes(4) for at in holes.values()):
        raise ValueError("five actual rel32 component call sites required")
    if path.read_bytes() != captured:
        raise ValueError("pipeline source changed during data interpretation")
    return raw, holes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / PACKER
    raw = render_assembly(document()).encode()
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("current Core pipeline packer is stale")
    else:
        path.write_bytes(raw); path.chmod(0o644)
    print(PACKER, len(raw))


if __name__ == "__main__":
    main()
