"""Author the closed HIA owner of A64 scalar instruction bytes.

The host native image is Linux x86-64. Its output is A64 little-endian
instruction bytes, not a target executable or a complete native backend.
Python retains Core admission, SSA traversal, object writing and file effects.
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

MAGIC = int.from_bytes(b"HIAA6401", "little")
ABI = 0xfffffffd
SOURCE = r'''
def arm64_encoding(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 64 or length(o) != 40 or length(w) != 8:
        return ABI
    if word(s, 0) != MAGIC:
        return ABI
    command = word(s, 8)
    destination = word(s, 16)
    left = word(s, 24)
    right = word(s, 32)
    value = word(s, 40)
    width = word(s, 48)
    if word(s, 56) != 0:
        return ABI
    if valid(command, destination, left, right, value, width) == 0:
        return ABI
    put(w, 0, 8)
    if command == 1:
        emit_word(o, w, 2847898621)
        emit_word(o, w, 2432697341)
        if value != 0:
            emit_word(o, w, 3506439167 | (value << 10))
    elif command == 2:
        emit_word(o, w, 2852127712 | (left << 16) | destination)
    elif command == 3:
        constant(o, w, destination, value)
    elif command == 4:
        normalize(o, w, destination, width)
    elif command == 5:
        address(o, w, value)
        emit_word(o, w, 4181721088 | (16 << 5) | destination)
    elif command == 6:
        address(o, w, value)
        emit_word(o, w, 4177526784 | (16 << 5) | left)
    elif command == 7:
        emit_word(o, w, 2868903936 | (right << 16) | (left << 5) | destination)
    elif command == 8:
        emit_word(o, w, 3942645760 | (right << 16) | (left << 5) | destination)
    elif command == 9:
        emit_word(o, w, 2600500224 | (right << 16) | (left << 5) | destination)
    else:
        emit_word(o, w, 2432697279)
        emit_word(o, w, 2831252477)
        emit_word(o, w, 3596551104)
    out_word(o, 0, get(w, 0) - 8)
    return 0

def register(value:u64) -> u64:
    return choose(value <= 5 or value == 9 or value == 10 or value == 16 or value == 29, 1, 0)

def slot(value:u64) -> u64:
    return choose(value >= 8 and value <= 560 and (value & 7) == 0, 1, 0)

def valid(command:u64, destination:u64, left:u64, right:u64, value:u64, width:u64) -> u64:
    if command == 1:
        return choose(destination == 0 and left == 0 and right == 0 and width == 0 and value <= 560 and (value & 15) == 0, 1, 0)
    if command == 2:
        return choose(register(destination) != 0 and register(left) != 0 and right == 0 and value == 0 and width == 0, 1, 0)
    if command == 3:
        return choose(register(destination) != 0 and left == 0 and right == 0 and width == 0, 1, 0)
    if command == 4:
        return choose(register(destination) != 0 and left == 0 and right == 0 and value == 0 and (width == 8 or width == 32 or width == 64), 1, 0)
    if command == 5:
        return choose(register(destination) != 0 and left == 0 and right == 0 and width == 0 and slot(value) != 0, 1, 0)
    if command == 6:
        return choose(destination == 0 and register(left) != 0 and left != 16 and right == 0 and width == 0 and slot(value) != 0, 1, 0)
    if command >= 7 and command <= 9:
        return choose(register(destination) != 0 and register(left) != 0 and register(right) != 0 and value == 0 and width == 0, 1, 0)
    if command == 10:
        return choose(destination == 0 and left == 0 and right == 0 and value == 0 and width == 0, 1, 0)
    return 0

def constant(o:mutbuf, w:mutbuf, destination:u64, value:u64) -> u64:
    emit_word(o, w, 3531603968 | ((value & 65535) << 5) | destination)
    half = 1
    while half < 4:
        part = (value >> (half * 16)) & 65535
        if part != 0:
            emit_word(o, w, 4068474880 | (half << 21) | (part << 5) | destination)
        half = half + 1
    return 0

def normalize(o:mutbuf, w:mutbuf, destination:u64, width:u64) -> u64:
    if width < 64:
        emit_word(o, w, 3544186880 | (width << 16) | ((width - 1) << 10) | (destination << 5) | destination)
        emit_word(o, w, 3544186880 | ((64 - width) << 16) | (63 << 10) | (destination << 5) | destination)
    return 0

def address(o:mutbuf, w:mutbuf, value:u64) -> u64:
    emit_word(o, w, 3506438144 | (value << 10) | (29 << 5) | 16)
    return 0

def emit_word(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = get(w, 0)
    i = 0
    while i < 4:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    put(w, 0, at + 4)
    return 0

def word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def out_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def put(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def get(w:mutbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(w, at + i) << (i * 8))
        i = i + 1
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
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"], "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8", "module": "arm64_encoding", "functions": functions})


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples/hia_bootstrap/arm64_encoding.hepta"
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
