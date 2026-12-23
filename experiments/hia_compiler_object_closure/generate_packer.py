"""Author the fixed test-only complete-object to classic-ABI HIA packer.

This is not a public object loader. The observer separately admits one complete
compiler object, its original producer receipt, source closure and exact body.
HIA copies its entire text, including all eight scalar wrappers. The 78-byte
entry is the existing selfhost classic wrapper; no user address is accepted.
"""
from __future__ import annotations

import ast
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly

LIMIT = 1 << 20
CLASSIC_PREFIX = bytes.fromhex(
    "554889e54883ec404889bdc0ffffff4889b5c8ffffff488995d0ffffff"
    "48898dd8ffffff4c8985e0ffffff4c898de8ffffff488dbdc0ffffff"
    "488db5f8ffffffe809000000488b85f8ffffffc9c3")


def source_program():
    prefix = CLASSIC_PREFIX
    assert len(prefix) == 78
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 512 or length(s) > 1048576:
        return 4294967295
    if read_word(s, 0) != {int.from_bytes(b"\x7fELF\x02\x01\x01\0", "little")}:
        return 4294967295
    if read_word(s, 8) != 0 or read_word(s, 16) != {int.from_bytes(struct.pack("<HHI", 1, 62, 1), "little")}:
        return 4294967295
    if read_word(s, 24) != 0 or read_word(s, 32) != 0:
        return 4294967295
    if read_word(s, 48) != {64 << 32} or read_word(s, 56) != {int.from_bytes(struct.pack("<4H", 0, 64, 7, 4), "little")}:
        return 4294967295
    table = read_word(s, 40)
    if table < 64 or table > length(s) - 448 or (table & 7) != 0:
        return 4294967295
    if table + 448 != length(s):
        return 4294967295
    text = table + 64
    if read_word(s, text) != {1 | (1 << 32)} or read_word(s, text + 8) != 6:
        return 4294967295
    if read_word(s, text + 16) != 0 or read_word(s, text + 24) != 64:
        return 4294967295
    size = read_word(s, text + 32)
    if size < 393 or size > table - 64:
        return 4294967295
    if read_word(s, text + 40) != 0 or read_word(s, text + 48) != 16 or read_word(s, text + 56) != 0:
        return 4294967295
    reloc = table + 384
    if read_word(s, reloc) >> 32 != 4 or read_word(s, reloc + 8) != 0:
        return 4294967295
    if read_word(s, reloc + 16) != 0 or read_word(s, reloc + 32) != 0:
        return 4294967295
    if read_word(s, reloc + 40) != {2 | (1 << 32)} or read_word(s, reloc + 48) != 8 or read_word(s, reloc + 56) != 24:
        return 4294967295
    total = {len(prefix)} + size
    if total > 1048576 or length(o) < total:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at + 8]
        if len(chunk) == 8:
            source += f'    put_word(o, {at}, {int.from_bytes(chunk, "little")})\n'
        else:
            for index, value in enumerate(chunk):
                source += f'    store(o, {at + index}, {value})\n'
    source += f'''    i = 0
    while i < size:
        store(o, {len(prefix)} + i, byte(s, 64 + i))
        i = i + 1
    return total

def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
    return source


def document():
    from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
            "params": [builder.param(value) for value in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
        "module": "complete_compiler_object_packer", "functions": functions})


if __name__ == "__main__":
    path = Path(__file__).with_name("object_packer.hepta")
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
