"""Author D's syscall transport and its two bounded native pack windows.

The three image capacities and original compiler workspace remain 1 MiB.
Only the independent container and its explicit public receipt are larger.
All program decisions and canonical bytes come from the embedded HIA roles.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_public_selfhost_frontend import (
    CAPACITY, WIRE_LIMIT, FRAME_OFFSET, FRAME_BYTES, CANONICAL_OFFSET,
    WIRE_OFFSET, FRAME_MAGIC, PROFILE_REFUSAL,
)

MAGIC = int.from_bytes(b'HIADCLI1', 'little')
ROLES = ('admission', 'frontend', 'compiler')
CONTAINER_CAPACITY = 2 << 20
STATE_OFFSET = WIRE_LIMIT + 4096
STATE_BYTES = 64 << 20
ARENA_OFFSET = STATE_OFFSET + STATE_BYTES
ARENA_BYTES = (64 << 20) + 4096
MAPPING_BYTES = ARENA_OFFSET + ARENA_BYTES
MESSAGE_LIMIT = WIRE_LIMIT + 262144 + 4096
SOURCE = 'examples/hia_bootstrap/core_public_json_cli_packer.hepta'
METADATA = 'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json'


def template():
    code, labels, branches, calls = bytearray(), {}, [], []

    def emit(value):
        code.extend(bytes.fromhex(value))

    def word(value):
        code.extend(struct.pack('<I', value))

    def quad(value):
        code.extend(struct.pack('<Q', value))

    def label(name):
        labels[name] = len(code)

    def branch(opcode, name):
        emit(opcode)
        branches.append((len(code), name))
        word(0)

    def call(role):
        emit('e8')
        calls.append({'role': role, 'offset': 176 + len(code)})
        word(0)

    def clear_state():
        emit('49 8d bc 24'); word(STATE_OFFSET)
        emit('31 c0 b9'); word(STATE_BYTES + ARENA_BYTES)
        emit('fc f3 aa')

    def arguments(mode=None):
        emit('4c 89 e7 4c 89 ee 49 8d 94 24'); word(STATE_OFFSET)
        emit('b9'); word(STATE_BYTES)
        emit('4d 8d 84 24'); word(ARENA_OFFSET)
        emit('41 b9'); word(ARENA_BYTES)
        if mode is not None:
            emit('49 c7 40 30'); word(262144)
            emit('49 c7 40 38'); word(128)
            emit('41 c7 40 28'); word(mode)

    def header_pointer():
        emit('4d 8d bc 24'); word(STATE_OFFSET + FRAME_OFFSET)

    def error_header(kind, phase):
        header_pointer()
        emit('4c 89 ff 31 c0 b9'); word(FRAME_BYTES)
        emit('fc f3 aa 48 b8'); quad(FRAME_MAGIC)
        emit('49 89 07 49 c7 47 08'); word(1)
        emit('49 c7 47 10'); word(2)
        emit('49 c7 47 18'); word(phase)
        emit('49 c7 47 48'); word(kind)
        emit('4d 89 77 50')  # Native u32 result, zero-extended in r14.

    # r12 owns the mapping; r13 retains the exact submitted byte extent.
    # Flat roles obey the original System V callee-saved convention.
    emit('48 83 3c 24 01'); branch('0f 85', 'usage')
    emit('31 ff be'); word(MAPPING_BYTES)
    emit('ba 03 00 00 00 41 ba 22 00 00 00 49 c7 c0 ff ff ff ff'
         ' 45 31 c9 b8 09 00 00 00 0f 05 48 3d 01 f0 ff ff')
    branch('0f 83', 'io')
    emit('49 89 c4 45 31 ed')
    label('read')
    emit('31 c0 31 ff 4b 8d 34 2c ba'); word(WIRE_LIMIT + 1)
    emit('4c 29 ea 0f 05 48 83 f8 fc'); branch('0f 84', 'read')
    emit('48 85 c0'); branch('0f 88', 'io'); branch('0f 84', 'classify')
    emit('49 01 c5 49 81 fd'); word(WIRE_LIMIT)
    branch('0f 87', 'space'); branch('e9', 'read')

    # Only four exact nominal namespaces and the historical v2 collision
    # may continue here. All primitive acceptance still belongs to admission.
    label('classify')
    arguments(0); call('frontend')
    emit('85 c0'); branch('0f 84', 'admission')
    emit('83 f8 01'); branch('0f 85', 'io')
    branch('e9', 'write_frame')

    label('admission')
    clear_state(); arguments(); call('admission')
    emit('85 c0'); branch('0f 85', 'admission_error')

    clear_state(); arguments(1); call('frontend')
    emit('3d'); word(PROFILE_REFUSAL); branch('0f 84', 'write_frame')
    emit('85 c0'); branch('0f 84', 'frontend_error')
    emit('3d'); word(CAPACITY); branch('0f 87', 'frontend_error')
    emit('89 c5')  # rbp retains assembly extent, preserving r13's input size.

    # The original B3 still sees 1 MiB input/output/workspace, unchanged.
    emit('49 8d bc 24'); word(ARENA_OFFSET)
    emit('31 c0 b9'); word(CAPACITY)
    emit('fc f3 aa')
    emit('49 8d bc 24'); word(STATE_OFFSET)
    emit('48 89 ee 49 8d 94 24'); word(STATE_OFFSET + CAPACITY)
    emit('b9'); word(CAPACITY)
    emit('4d 8d 84 24'); word(ARENA_OFFSET)
    emit('41 b9'); word(CAPACITY)
    call('compiler')
    emit('3d'); word(CAPACITY); branch('0f 87', 'compiler_error')
    emit('83 f8 40'); branch('0f 82', 'compiler_error')
    emit('41 81 bc 24'); word(STATE_OFFSET + CAPACITY); word(0x464c457f)
    branch('0f 85', 'compiler_error')
    emit('66 41 83 bc 24'); word(STATE_OFFSET + CAPACITY + 16); emit('01')
    branch('0f 85', 'compiler_error')
    emit('66 41 83 bc 24'); word(STATE_OFFSET + CAPACITY + 18); emit('3e')
    branch('0f 85', 'compiler_error')
    header_pointer(); emit('49 89 47 30'); branch('e9', 'write_frame')

    # The complete checker owns the diagnostic text. Validate its original
    # trailer and all capacity arithmetic before transporting a single byte.
    label('admission_error')
    emit('41 89 c6 49 8d 9c 24'); word(STATE_OFFSET + STATE_BYTES - 64)
    emit('4c 89 e8 48 ff c0 48 d1 e8 48 ff c0 b9'); word(262144)
    emit('48 39 c8 48 0f 47 c1 4a 8d 94 28'); word(4096)
    emit('48 39 53 18'); branch('0f 85', 'io')
    emit('b8'); word(STATE_BYTES - 64)
    emit('48 29 d0 48 39 43 08'); branch('0f 85', 'io')
    emit('48 2d'); word(8192)
    emit('48 39 03'); branch('0f 85', 'io')
    emit('4c 39 73 20'); branch('0f 85', 'io')
    emit('48 b8'); quad(0x3147414944484941)
    emit('48 39 43 28'); branch('0f 85', 'io')
    emit('48 83 7b 30 00'); branch('0f 85', 'io')
    emit('48 83 7b 38 00'); branch('0f 85', 'io')
    emit('4c 8b 4b 10 4d 85 c9'); branch('0f 84', 'io')
    emit('49 39 d1'); branch('0f 87', 'io')
    emit('4d 8d 84 24'); word(STATE_OFFSET)
    emit('4c 03 43 08')
    error_header(1, 1)
    emit('4d 89 4f 58 4c 89 fe ba'); word(FRAME_BYTES)
    branch('e8', 'write_exact')
    emit('4c 89 c6 4c 89 ca'); branch('e8', 'write_exact')
    branch('e9', 'invalid')

    label('frontend_error')
    emit('41 89 c6'); error_header(3, 2); branch('e9', 'write_frame')
    label('compiler_error')
    emit('41 89 c6'); error_header(3, 3); branch('e9', 'write_frame')

    label('write_frame')
    header_pointer()
    emit('48 b8'); quad(FRAME_MAGIC)
    emit('49 39 07'); branch('0f 85', 'io')
    emit('49 83 7f 08 01'); branch('0f 85', 'io')
    emit('49 83 7f 10 02'); branch('0f 87', 'io')
    for offset, maximum in ((32, WIRE_LIMIT), (40, WIRE_LIMIT), (48, CAPACITY), (88, MESSAGE_LIMIT)):
        emit('49 81 7f'); emit(bytes([offset]).hex()); word(maximum)
        branch('0f 87', 'io')
    emit('4c 89 fe ba'); word(FRAME_BYTES)
    branch('e8', 'write_exact')
    emit('49 83 7f 10 02'); branch('0f 84', 'write_refusal')
    emit('49 8d b4 24'); word(STATE_OFFSET + CANONICAL_OFFSET)
    emit('49 8b 57 20'); branch('e8', 'write_exact')
    emit('49 8d b4 24'); word(STATE_OFFSET + WIRE_OFFSET)
    emit('49 8b 57 28'); branch('e8', 'write_exact')
    emit('49 8d b4 24'); word(STATE_OFFSET + CAPACITY)
    emit('49 8b 57 30'); branch('e8', 'write_exact')
    branch('e9', 'success')
    label('write_refusal')
    emit('49 8d b4 24'); word(STATE_OFFSET + CANONICAL_OFFSET)
    emit('49 8b 57 58'); branch('e8', 'write_exact')
    branch('e9', 'invalid')

    label('write_exact')
    emit('48 85 d2'); branch('0f 84', 'written')
    emit('b8 01 00 00 00 bf 01 00 00 00 0f 05 48 83 f8 fc')
    branch('0f 84', 'write_exact')
    emit('48 85 c0'); branch('0f 8e', 'io')
    emit('48 01 c6 48 29 c2'); branch('e9', 'write_exact')
    label('written'); emit('c3')
    for name, status in (('success', 0), ('invalid', 2), ('space', 3), ('io', 4), ('usage', 64)):
        label(name); emit('bf'); word(status); branch('e9', 'exit')
    label('exit'); emit('b8 3c 00 00 00 0f 05 0f 0b')
    for at, target in branches:
        struct.pack_into('<i', code, at, labels[target] - at - 4)
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
        + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
        + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    return header + code, calls


def source_program():
    prefix, calls = template()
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
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at + 8]
        if len(chunk) == 8:
            source += f'    put_word(o, {at}, {int.from_bytes(chunk, "little")})\n'
        else:
            for offset, value in enumerate(chunk):
                source += f'    store(o, {at + offset}, {value})\n'
    source += '    put_word(o, 96, size)\n    put_word(o, 104, size)\n'
    for row in calls:
        extra = {'admission': '', 'frontend': ' + admission', 'compiler': ' + admission + frontend'}[row['role']]
        source += f'    put_four(o, {row["offset"]}, {len(prefix) - row["offset"] - 4}{extra})\n'
    source += f'''    i = 64
    while i < length(s):
        store(o, {len(prefix)} + i - 64, byte(s, i))
        i = i + 1
    return prefix_size

def read_word(s:readbuf, at:u64) -> u64:
    result = 0
    i = 0
    while i < 8:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, (value >> (i * 8)) & 255)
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
        'module': 'core_public_json_cli_packer', 'functions': functions})


def main():
    root = Path(__file__).resolve().parents[1]
    raw = render_assembly(document()).encode()
    (root / SOURCE).write_bytes(raw)
    prefix, calls = template()
    value = {'schema': 'hepta.hia.public-selfhost-container-author.v1',
        'roles': list(ROLES), 'calls': calls, 'prefix_hex': prefix.hex(),
        'component_image_limit': CAPACITY, 'container_limit': CONTAINER_CAPACITY,
        'native_pack_windows': 2, 'native_pack_window_limit': CAPACITY,
        'wire_limit': WIRE_LIMIT, 'compiler_workspace': CAPACITY,
        'compiler_function_limit': 128, 'compiler_block_limit': 1536,
        'compiler_operation_limit': 8192,
        'frame_magic': FRAME_MAGIC, 'frame_bytes': FRAME_BYTES,
        'frame_offset': FRAME_OFFSET, 'canonical_offset': CANONICAL_OFFSET,
        'compiler_wire_offset': WIRE_OFFSET, 'message_limit': MESSAGE_LIMIT,
        'native_execution_claimed': False, 'whole_cold_qualified': False,
        'packer_source_sha256': sha256(raw).hexdigest()}
    (root / METADATA).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    print(SOURCE, len(raw), 'prefix', len(prefix))


if __name__ == '__main__':
    main()
