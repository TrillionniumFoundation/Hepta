"""Author the separate three-role primitive selfhost ELF container.

The generated HIA packer owns the delivered ELF bytes and call relocations.
Literal syscall transport is source material; it does not parse programs.
Admission always sees the original wire before any representation conversion.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

MAGIC = int.from_bytes(b'HIAPCLI1', 'little')
DIAGNOSTIC = int.from_bytes(b'HIAPERR1', 'little')
ROLES = ('admission', 'frontend', 'compiler')
CAPACITY = 1 << 20
CONTAINER_CAPACITY = 2 << 20
WIRE_LIMIT = 8 << 20
STATE_OFFSET = WIRE_LIMIT + 4096
STATE_BYTES = 64 << 20
ARENA_OFFSET = STATE_OFFSET + STATE_BYTES
ARENA_BYTES = (64 << 20) + 4096
MAPPING_BYTES = ARENA_OFFSET + ARENA_BYTES
SOURCE = 'examples/hia_bootstrap/core_primitive_json_cli_packer.hepta'
METADATA = 'docs/HIA_PRIMITIVE_SELFHOST_CONTAINER.json'


def template():
    code, labels, branches, holes = bytearray(), {}, [], {}

    def emit(hexadecimal):
        code.extend(bytes.fromhex(hexadecimal))

    def word(value):
        code.extend(struct.pack('<I', value))

    def label(name):
        labels[name] = len(code)

    def branch(op, target):
        emit(op)
        branches.append((len(code), target))
        word(0)

    def call(role):
        emit('e8')
        holes[role] = 176 + len(code)
        word(0)

    # Fixed syscall transport. r12 owns the mapping and r13 the original
    # immutable input extent; all three flat-image calls preserve both.
    emit('48 83 3c 24 01')
    branch('0f 85', 'usage')
    emit('31 ff be'); word(MAPPING_BYTES)
    emit('ba 03 00 00 00 41 ba 22 00 00 00 49 c7 c0 ff ff ff ff'
         ' 45 31 c9 b8 09 00 00 00 0f 05 48 3d 01 f0 ff ff')
    branch('0f 83', 'io')
    emit('49 89 c4 45 31 ed')
    label('read')
    emit('31 c0 31 ff 4b 8d 34 2c ba'); word(WIRE_LIMIT + 1)
    emit('4c 29 ea 0f 05 48 83 f8 fc')
    branch('0f 84', 'read')
    emit('48 85 c0')
    branch('0f 88', 'io')
    branch('0f 84', 'admission')
    emit('49 01 c5 49 81 fd'); word(WIRE_LIMIT)
    branch('0f 87', 'space')
    branch('e9', 'read')
    label('admission')
    emit('41 be 01 00 00 00')
    emit('4c 89 e7 4c 89 ee 49 8d 94 24'); word(STATE_OFFSET)
    emit('b9'); word(STATE_BYTES)
    emit('4d 8d 84 24'); word(ARENA_OFFSET)
    emit('41 b9'); word(ARENA_BYTES)
    call('admission')
    emit('85 c0'); branch('0f 85', 'native_error')
    # The checker and frontend have distinct scratch ABIs. Start the second
    # image with fresh private state instead of inheriting checker decisions.
    emit('49 8d bc 24'); word(STATE_OFFSET)
    emit('31 c0 b9'); word(STATE_BYTES + ARENA_BYTES)
    emit('fc f3 aa')
    emit('41 be 02 00 00 00')
    emit('4c 89 e7 4c 89 ee 49 8d 94 24'); word(STATE_OFFSET)
    emit('b9'); word(STATE_BYTES)
    emit('4d 8d 84 24'); word(ARENA_OFFSET)
    emit('41 b9'); word(ARENA_BYTES)
    emit('49 c7 40 30'); word(1 << 20)
    emit('49 c7 40 38'); word(128)
    emit('41 c7 40 28'); word(1)
    call('frontend')
    emit('85 c0'); branch('0f 84', 'native_error')
    emit('3d'); word(CAPACITY); branch('0f 87', 'native_error')
    emit('41 89 c5')
    # The original compiler keeps its original 1 MiB scratch/input/output
    # capacities. Only the separate container accommodates three images.
    emit('49 8d bc 24'); word(ARENA_OFFSET)
    emit('31 c0 b9'); word(CAPACITY)
    emit('fc f3 aa')
    emit('41 be 03 00 00 00')
    emit('49 8d bc 24'); word(STATE_OFFSET)
    emit('4c 89 ee 4c 89 e2 b9'); word(CAPACITY)
    emit('4d 8d 84 24'); word(ARENA_OFFSET)
    emit('41 b9'); word(CAPACITY)
    call('compiler')
    emit('3d'); word(CAPACITY); branch('0f 87', 'native_error')
    emit('83 f8 40'); branch('0f 82', 'native_error')
    emit('41 81 3c 24 7f 45 4c 46'); branch('0f 85', 'native_error')
    emit('66 41 83 7c 24 10 01'); branch('0f 85', 'native_error')
    emit('66 41 83 7c 24 12 3e'); branch('0f 85', 'native_error')
    emit('41 89 c6 4d 89 e7')
    label('write')
    emit('4d 85 f6'); branch('0f 84', 'success')
    emit('b8 01 00 00 00 bf 01 00 00 00 4c 89 fe 4c 89 f2'
         ' 0f 05 48 83 f8 fc')
    branch('0f 84', 'write')
    emit('48 85 c0'); branch('0f 8e', 'io')
    emit('49 01 c7 49 29 c6'); branch('e9', 'write')
    label('native_error')
    emit('48 83 ec 18 48 89 44 24 10 4c 89 74 24 08 48 b8')
    code.extend(struct.pack('<Q', DIAGNOSTIC))
    emit('48 89 04 24 49 89 e7 41 be 18 00 00 00')
    label('error_write')
    emit('4d 85 f6'); branch('0f 84', 'invalid')
    emit('b8 01 00 00 00 bf 02 00 00 00 4c 89 fe 4c 89 f2'
         ' 0f 05 48 83 f8 fc')
    branch('0f 84', 'error_write')
    emit('48 85 c0'); branch('0f 8e', 'io')
    emit('49 01 c7 49 29 c6'); branch('e9', 'error_write')
    for name, status in (('success', 0), ('invalid', 2), ('space', 3), ('io', 4), ('usage', 64)):
        label(name); emit('bf'); word(status); branch('e9', 'exit')
    label('exit'); emit('b8 3c 00 00 00 0f 05 0f 0b')
    for offset, target in branches:
        struct.pack_into('<i', code, offset, labels[target] - offset - 4)
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
        + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
        + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    return header + code, holes


def source_program():
    prefix, holes = template()
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > {CAPACITY}:
        return 4294967295
    if read_word(s, 0) != {MAGIC} or read_word(s, 8) != 1 or read_word(s, 16) != 3:
        return 4294967295
    window = read_word(s, 24)
    if window > 1 or read_word(s, 56) != 0:
        return 4294967295
    admission = read_word(s, 32)
    frontend = read_word(s, 40)
    compiler = read_word(s, 48)
    if admission == 0 or frontend == 0 or compiler == 0:
        return 4294967295
    if admission > {CAPACITY} or frontend > {CAPACITY} or compiler > {CAPACITY}:
        return 4294967295
    size = {len(prefix)} + admission + frontend + compiler
    if size > {CONTAINER_CAPACITY}:
        return 4294967294
    if window == 1:
        if length(s) != 64 + compiler:
            return 4294967295
        if length(o) < compiler:
            return 4294967294
        i = 0
        while i < compiler:
            store(o, i, byte(s, 64 + i))
            i = i + 1
        return compiler
    if length(s) != 64 + admission + frontend:
        return 4294967295
    prefix_size = {len(prefix)} + admission + frontend
    if prefix_size > {CAPACITY} or length(o) < prefix_size:
        return 4294967294
'''
    for offset in range(0, len(prefix), 8):
        chunk = prefix[offset:offset + 8]
        if len(chunk) == 8:
            source += f'    put_word(o, {offset}, {int.from_bytes(chunk, "little")})\n'
        else:
            for index, value in enumerate(chunk):
                source += f'    store(o, {offset + index}, {value})\n'
    source += f'''    put_word(o, 96, size)
    put_word(o, 104, size)
    put_four(o, {holes['admission']}, {len(prefix) - holes['admission'] - 4})
    put_four(o, {holes['frontend']}, {len(prefix) - holes['frontend'] - 4} + admission)
    put_four(o, {holes['compiler']}, {len(prefix) - holes['compiler'] - 4} + admission + frontend)
    i = 64
    while i < length(s):
        store(o, {len(prefix)} + i - 64, byte(s, i))
        i = i + 1
    return prefix_size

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
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'core_primitive_json_cli_packer', 'functions': functions})


def main():
    root = Path(__file__).resolve().parents[1]
    raw = render_assembly(document()).encode()
    (root / SOURCE).write_bytes(raw)
    prefix, holes = template()
    metadata = {'schema': 'hepta.hia.primitive-selfhost-container-author.v1',
        'roles': list(ROLES), 'prefix_hex': prefix.hex(), 'holes': holes,
        'component_image_limit': CAPACITY, 'container_limit': CONTAINER_CAPACITY,
        'native_pack_windows': 2, 'native_pack_window_limit': CAPACITY,
        'wire_limit': WIRE_LIMIT, 'compiler_workspace': CAPACITY,
        'packer_source_sha256': sha256(raw).hexdigest(),
        'native_execution_claimed': False, 'whole_cold_qualified': False}
    (root / METADATA).write_text(json.dumps(metadata, sort_keys=True, indent=2) + '\n')
    print(SOURCE, len(raw), 'transport', len(prefix))


if __name__ == '__main__':
    main()
