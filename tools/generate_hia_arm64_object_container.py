"""Author a finite HIA owner of ELF64/A64 and macOS arm64 object containers.

This is a new candidate, not recovered source from an unavailable earlier
worktree. The executable component runs on Linux x86-64; its output is a
single-function A64 relocatable object, not an ARM-hosted compiler.
All container layout, fields, padding and symbol spelling are computed in
HIA. Python authoring only renders this program, and runtime Python supplies
a typed command, an ordinary name and unwrapped instruction bytes.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

MAGIC = int.from_bytes(b"HIAA64O1", "little")
ABI = 0xfffffffd
SOURCE = r'''
def arm64_object_container(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > 2720 or length(o) != 4104 or length(w) != 8:
        return ABI
    if word(s, 0) != MAGIC:
        return ABI
    command = word(s, 8)
    name_size = word(s, 16)
    text_size = word(s, 24)
    if command != 1 and command != 2:
        return ABI
    if name_size < 1 or name_size > 192 or text_size < 4 or text_size > 2464 or (text_size & 3) != 0:
        return ABI
    if word(s, 32) != 0 or word(s, 40) != 0 or word(s, 48) != 0 or word(s, 56) != 0:
        return ABI
    if length(s) != 64 + name_size + text_size:
        return ABI
    if valid_name(s, name_size) == 0:
        return ABI
    size = 0
    if command == 1:
        size = elf_size(name_size, text_size)
    else:
        size = macho_size(name_size, text_size)
    if size > 4096:
        return ABI
    at = 0
    while at < size:
        store(o, 8 + at, 0)
        at = at + 1
    if command == 1:
        elf(s, o, name_size, text_size)
    else:
        macho(s, o, name_size, text_size)
    put(o, 0, size, 8)
    put(w, 0, 8 + size, 8)
    return 0

def valid_name(s:readbuf, size:u64) -> u64:
    at = 0
    while at < size:
        char = byte(s, 64 + at)
        if char == 95 or (char >= 65 and char <= 90) or (char >= 97 and char <= 122):
            at = at + 1
        elif at != 0 and char >= 48 and char <= 57:
            at = at + 1
        else:
            return 0
    return 1

def elf_size(name_size:u64, text_size:u64) -> u64:
    symbol_at = (64 + text_size + 7) & 18446744073709551608
    headers_at = (symbol_at + 96 + name_size + 5 + 60 + 7) & 18446744073709551608
    return headers_at + 448

def macho_size(name_size:u64, text_size:u64) -> u64:
    symbol_at = (320 + text_size + 7) & 18446744073709551608
    return symbol_at + 16 + name_size + 3

def elf(s:readbuf, o:mutbuf, name_size:u64, text_size:u64) -> u64:
    symbol_at = (64 + text_size + 7) & 18446744073709551608
    strings_at = symbol_at + 96
    section_names_at = strings_at + name_size + 5
    note_at = section_names_at + 60
    headers_at = (note_at + 7) & 18446744073709551608
    field(o, 0, 0x00010102464c457f, 8)
    field(o, 16, 1, 2)
    field(o, 18, 183, 2)
    field(o, 20, 1, 4)
    field(o, 40, headers_at, 8)
    field(o, 52, 64, 2)
    field(o, 58, 64, 2)
    field(o, 60, 7, 2)
    field(o, 62, 5, 2)
    copy(s, o, 64 + name_size, 64, text_size)
    field(o, symbol_at + 28, 3, 1)
    field(o, symbol_at + 30, 1, 2)
    field(o, symbol_at + 48, 1, 4)
    field(o, symbol_at + 54, 1, 2)
    field(o, symbol_at + 72, 4, 4)
    field(o, symbol_at + 76, 18, 1)
    field(o, symbol_at + 78, 1, 2)
    field(o, symbol_at + 88, text_size, 8)
    field(o, strings_at + 1, 0x7824, 2)
    copy(s, o, 64, strings_at + 4, name_size)
    section_names(o, section_names_at)
    section(o, headers_at + 64, 1, 1, 6, 64, text_size, 0, 0, 16, 0)
    section(o, headers_at + 128, 7, 4, 0, symbol_at, 0, 3, 1, 8, 24)
    section(o, headers_at + 192, 18, 2, 0, symbol_at, 96, 4, 3, 8, 24)
    section(o, headers_at + 256, 26, 3, 0, strings_at, name_size + 5, 0, 0, 1, 0)
    section(o, headers_at + 320, 34, 3, 0, section_names_at, 60, 0, 0, 1, 0)
    section(o, headers_at + 384, 44, 1, 0, note_at, 0, 0, 0, 1, 0)
    return 0

def macho(s:readbuf, o:mutbuf, name_size:u64, text_size:u64) -> u64:
    symbol_at = (320 + text_size + 7) & 18446744073709551608
    strings_at = symbol_at + 16
    field(o, 0, 0xfeedfacf, 4)
    field(o, 4, 0x0100000c, 4)
    field(o, 12, 1, 4)
    field(o, 16, 4, 4)
    field(o, 20, 280, 4)
    field(o, 32, 0x19, 4)
    field(o, 36, 152, 4)
    field(o, 64, text_size, 8)
    field(o, 72, 320, 8)
    field(o, 80, text_size, 8)
    field(o, 88, 7, 4)
    field(o, 92, 7, 4)
    field(o, 96, 1, 4)
    field(o, 104, 0x747865745f5f, 6)
    field(o, 120, 0x545845545f5f, 6)
    field(o, 144, text_size, 8)
    field(o, 152, 320, 4)
    field(o, 156, 4, 4)
    field(o, 160, symbol_at, 4)
    field(o, 168, 0x80000400, 4)
    field(o, 184, 0x32, 4)
    field(o, 188, 24, 4)
    field(o, 192, 1, 4)
    field(o, 196, 851968, 4)
    field(o, 208, 2, 4)
    field(o, 212, 24, 4)
    field(o, 216, symbol_at, 4)
    field(o, 220, 1, 4)
    field(o, 224, strings_at, 4)
    field(o, 228, name_size + 3, 4)
    field(o, 232, 11, 4)
    field(o, 236, 80, 4)
    field(o, 252, 1, 4)
    field(o, 256, 1, 4)
    copy(s, o, 64 + name_size, 320, text_size)
    field(o, symbol_at, 1, 4)
    field(o, symbol_at + 4, 15, 1)
    field(o, symbol_at + 5, 1, 1)
    field(o, strings_at + 1, 95, 1)
    copy(s, o, 64, strings_at + 2, name_size)
    return 0

def section(o:mutbuf, at:u64, name:u64, kind:u64, flags:u64, offset:u64, size:u64, link:u64, info:u64, alignment:u64, entry_size:u64) -> u64:
    field(o, at, name, 4)
    field(o, at + 4, kind, 4)
    field(o, at + 8, flags, 8)
    field(o, at + 24, offset, 8)
    field(o, at + 32, size, 8)
    field(o, at + 40, link, 4)
    field(o, at + 44, info, 4)
    field(o, at + 48, alignment, 8)
    field(o, at + 56, entry_size, 8)
    return 0

def section_names(o:mutbuf, at:u64) -> u64:
    field(o, at + 0, 0x2e00747865742e00, 8)
    field(o, at + 8, 0x7865742e616c6572, 8)
    field(o, at + 16, 0x61746d79732e0074, 8)
    field(o, at + 24, 0x61747274732e0062, 8)
    field(o, at + 32, 0x72747368732e0062, 8)
    field(o, at + 40, 0x746f6e2e00626174, 8)
    field(o, at + 48, 0x74732d554e472e65, 8)
    field(o, at + 56, 0x6b6361, 4)
    return 0

def copy(s:readbuf, o:mutbuf, source:u64, destination:u64, size:u64) -> u64:
    at = 0
    while at < size:
        store(o, 8 + destination + at, byte(s, source + at))
        at = at + 1
    return 0

def field(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    put(o, 8 + at, value, size)
    return 0

def put(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    index = 0
    while index < size:
        store(o, at + index, (value >> (index * 8)) & 255)
        index = index + 1
    return 0

def word(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (index * 8))
        index = index + 1
    return value
'''


def source_program():
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            constants = {"ABI": ABI, "MAGIC": MAGIC}
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE)))) + "\n"


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
        "module": "arm64_object_container", "functions": functions})


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples/hia_bootstrap/arm64_object_container.hepta"
    output.write_text(render_assembly(document()))
    print(output.name, output.stat().st_size)
