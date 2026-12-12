"""Author a bounded HIA-owned scalar leaf admission and ELF producer.

The compiled HIA source owns frame validation, SSA/reference/liveness policy,
all instruction bytes and the single-function zero-relocation ELF object.
Python only authors the source; it never encodes a payload in this generator.
"""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
from hepta import hia_scalar_leaf_protocol as wire
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_machine_encoding import source_program as encoding_source
from tools.hia_scalar_leaf_native_policy import ENTRY_POLICY, RECORD_POLICY

SOURCE_PATH = ROOT / "examples/hia_bootstrap/scalar_leaf_native.hepta"
SHSTRINGS = b"\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"

EMISSION = r'''
def move(o:mutbuf, w:mutbuf, destination:u64, source:u64) -> u64:
    rr(o, w, 137, 0, source, destination)
    return 0

def immediate(o:mutbuf, w:mutbuf, destination:u64, group:u64, literal:u64) -> u64:
    emit(o, w, 72 | (destination >> 3))
    emit(o, w, 129)
    emit(o, w, 192 | (group << 3) | (destination & 7))
    little(o, w, literal, 4)
    return 0

def instruction(s:readbuf, o:mutbuf, w:mutbuf, index:u64) -> u64:
    at = 64 + (index - 1) * 64
    opcode = word(s, at)
    destination = word(s, at + 8)
    lhs = word(s, at + 16)
    rhs = word(s, at + 24)
    literal = word(s, at + 32)
    if opcode == 1:
        emit(o, w, 72 | (destination >> 3))
        emit(o, w, 184 + (destination & 7))
        little(o, w, literal, 8)
        return 0
    move(o, w, destination, get(w, 64 + lhs * 32))
    if opcode == 8:
        emit(o, w, 72 | (destination >> 3))
        emit(o, w, 247)
        emit(o, w, 208 | (destination & 7))
        return 0
    operand = get(w, 64 + rhs * 32)
    if opcode == 4:
        rr(o, w, 15, 175, destination, operand)
        return 0
    operation = 1
    if opcode == 3:
        operation = 41
    elif opcode == 5:
        operation = 33
    elif opcode == 6:
        operation = 9
    elif opcode == 7:
        operation = 49
    rr(o, w, operation, 0, operand, destination)
    return 0

def zero(o:mutbuf, first:u64, last:u64) -> u64:
    while first < last:
        store(o, first, 0)
        first = first + 1
    return 0

def out_n(o:mutbuf, at:u64, value:u64, count:u64) -> u64:
    index = 0
    while index < count:
        store(o, at + index, (value >> (index * 8)) & 255)
        index = index + 1
    return 0

def section(o:mutbuf, at:u64, name:u64, kind:u64, flags:u64, offset:u64, size:u64, link:u64, info:u64, align:u64, entsize:u64) -> u64:
    out_n(o, at, name, 4)
    out_n(o, at + 4, kind, 4)
    out_word(o, at + 8, flags)
    out_word(o, at + 24, offset)
    out_word(o, at + 32, size)
    out_n(o, at + 40, link, 4)
    out_n(o, at + 44, info, 4)
    out_word(o, at + 48, align)
    out_word(o, at + 56, entsize)
    return 0
'''


def source_program():
    fragments = [ENTRY_POLICY, RECORD_POLICY, EMISSION, OBJECT]
    reserved = ["def reserved_name(s:readbuf, at:u64, size:u64) -> u64:"]
    for name in sorted(_RESERVED_EXPORTS):
        values = name.encode("ascii")
        predicates = ["size == " + str(len(values))]
        whole = len(values) // 8 * 8
        for i in range(0, whole, 8):
            predicates.append(f"word(s, at + {i}) == {int.from_bytes(values[i:i + 8], 'little')}")
        predicates.extend(f"byte(s, at + {i}) == {values[i]}" for i in range(whole, len(values)))
        predicate = " and ".join(predicates)
        reserved.extend(["    if " + predicate + ":", "        return 1"])
    reserved.append("    return 0")
    fragments.append("\n".join(reserved))
    lines = ["def section_names(o:mutbuf, at:u64) -> u64:"]
    for i in range(0, len(SHSTRINGS), 8):
        chunk = SHSTRINGS[i:i + 8]
        lines.append(f"    out_n(o, at + {i}, {int.from_bytes(chunk, 'little')}, {len(chunk)})")
    lines.append("    return 0")
    fragments.append("\n".join(lines))
    selected = {"rr", "emit", "little", "out_word", "word", "put", "get"}
    helpers = [node for node in ast.parse(encoding_source()).body if node.name in selected]
    assert {node.name for node in helpers} == selected
    fragments.extend(ast.unparse(node) for node in helpers)
    names = ("MAGIC", "BAD", "ABI", "MAX_OPS", "MAX_NAME", "MAX_FRAME",
             "OUTPUT_BYTES", "WORKSPACE_BYTES", "FRAME_VERSION")
    constants = {name: getattr(wire, name) for name in names}
    constants.update({"SHSTRINGS_SIZE": len(SHSTRINGS),
                      "ELF_IDENT": int.from_bytes(b"\x7fELF\x02\x01\x01\0", "little")})
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse("\n\n".join(fragments))))) + "\n"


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
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8", "module": "scalar_leaf_native",
                                  "functions": functions})


OBJECT = r'''
def object_file(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    end = get(w, 0)
    codesize = end - 64
    symbols = (end + 7) & 18446744073709551608
    strings = symbols + 72
    namesize = word(s, 32)
    sectionstrings = strings + namesize + 2
    stack = sectionstrings + SHSTRINGS_SIZE
    sections = (stack + 7) & 18446744073709551608
    total = sections + 448
    zero(o, end, total)
    out_word(o, 0, ELF_IDENT)
    out_n(o, 16, 1, 2)
    out_n(o, 18, 62, 2)
    out_n(o, 20, 1, 4)
    out_word(o, 40, sections)
    out_n(o, 52, 64, 2)
    out_n(o, 58, 64, 2)
    out_n(o, 60, 7, 2)
    out_n(o, 62, 5, 2)
    out_n(o, symbols + 28, 3, 1)
    out_n(o, symbols + 30, 1, 2)
    out_n(o, symbols + 48, 1, 4)
    out_n(o, symbols + 52, 18, 1)
    out_n(o, symbols + 54, 1, 2)
    out_word(o, symbols + 64, codesize)
    nameat = 64 + word(s, 16) * 64
    index = 0
    while index < namesize:
        store(o, strings + 1 + index, byte(s, nameat + index))
        index = index + 1
    section_names(o, sectionstrings)
    section(o, sections + 64, 1, 1, 6, 64, codesize, 0, 0, 16, 0)
    section(o, sections + 128, 7, 4, 0, symbols, 0, 3, 1, 8, 24)
    section(o, sections + 192, 18, 2, 0, symbols, 72, 4, 2, 8, 24)
    section(o, sections + 256, 26, 3, 0, strings, namesize + 2, 0, 0, 1, 0)
    section(o, sections + 320, 34, 3, 0, sectionstrings, SHSTRINGS_SIZE, 0, 0, 1, 0)
    section(o, sections + 384, 44, 1, 0, stack, 0, 0, 0, 1, 0)
    return total
'''


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE_PATH
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
