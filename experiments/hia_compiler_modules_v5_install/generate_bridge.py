"""Author an explicit native slot-to-classic ABI bridge HIA packer.

Python authors the fixed instruction literals. The compiled HIA program checks
the bounded frame, copies the intact module image and patches its relative call.
It grants no ownership or correctness authority to arbitrary supplied bytes.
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
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

MAGIC = int.from_bytes(b'HIAV5AB1', 'little')
LIMIT = 1 << 20


def template():
    # All six incoming registers are saved before constructing either pointer.
    # At SysV entry RSP == 8 mod 16; subtracting 72 aligns the nested call.
    code = bytearray.fromhex(
        '48 83 ec 48 48 89 3c 24 48 89 74 24 08 48 89 54 24 10 '
        '48 89 4c 24 18 4c 89 44 24 20 4c 89 4c 24 28 '
        '48 b8 a5 a5 a5 a5 a5 a5 a5 a5 48 89 44 24 30 '
        '48 8d 3c 24 48 8d 74 24 30 e8')
    call = len(code)
    code.extend(bytes(4))
    code.extend(bytes.fromhex('48 85 c0 0f 85'))
    status_branch = len(code)
    code.extend(bytes(4))
    code.extend(bytes.fromhex('48 8b 44 24 30 49 89 c2 49 c1 ea 20 4d 85 d2 0f 85'))
    result_branch = len(code)
    code.extend(bytes(4))
    code.extend(bytes.fromhex('48 83 c4 48 c3'))
    trap = len(code)
    code.extend(bytes.fromhex('0f 0b'))
    for at in (status_branch, result_branch):
        struct.pack_into('<i', code, at, trap - at - 4)
    return bytes(code), {'call_displacement': call, 'trap': trap, 'stack_bytes': 72,
                         'slot_bytes': 48, 'result_offset': 48, 'result_bytes': 8}


def source_program():
    prefix, holes = template()
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > 1048576:
        return 4294967295
    if read_word(s, 0) != {MAGIC} or read_word(s, 24) != 0:
        return 4294967295
    size = read_word(s, 8)
    entry = read_word(s, 16)
    if size < 269 or size > 1048576 or length(s) != 32 + size:
        return 4294967295
    if entry < 256 or entry > size - 13:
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
            for i, value in enumerate(chunk):
                source += f'    store(o, {at + i}, {value})\n'
    source += f'''    put_four(o, {holes['call_displacement']}, {len(prefix) - holes['call_displacement'] - 4} + entry)
    i = 0
    while i < size:
        store(o, {len(prefix)} + i, byte(s, 32 + i))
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

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
    return source


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(v) for v in builder.params], 'returns': [builder.returns],
            'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'compiler_module_v5_bridge_packer', 'functions': functions})


if __name__ == '__main__':
    path = Path(__file__).with_name('bridge_packer.hepta')
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
