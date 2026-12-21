#!/usr/bin/env python3
"""Author the original counted stdio ABI for the 19-member controller.

The five selected transports are byte-identical to their original modes in
tools/generate_hia_mcp_stdio_packer.py at Hepta commit
a0d6c384250da3d19dccc235c46e303cb98a553d. The original 19-member controller
uses these modes for its nine MCP filters and terminal-receipt filter. This
author does not replace the other transports in the complete stdio packer.
"""
from __future__ import annotations

import struct

SOURCE = 'examples/hia_bootstrap/controller_stdio_packer.hepta'
MAGIC = int.from_bytes(b'HIAMCPK1', 'little')
INPUT_MAX = 8 << 20
LIMIT = 1 << 20
ARENA_BYTES = 64 + 262144 * 72 + INPUT_MAX
SCHEMA_HEADER = 72
SCHEMA_ARENA_BYTES = 64 + 262144 * 56 + INPUT_MAX + 8192
DESCRIPTORS = (88, 0, 112, 24)
SCHEMA_MODE = 6
PACK_MODES = (0, 1, 2, 3, SCHEMA_MODE)
MODES = {'mcp-request': 0, 'mcp-reply': 1, 'mcp-terminal': 1,
         'mcp-catalog': 1, 'job-terminal-receipt': 1,
         'mcp-negotiation': 2, 'mcp-uri': 3,
         'mcp-input-schema': SCHEMA_MODE,
         'mcp-response-schema': SCHEMA_MODE,
         'mcp-proof-schema': SCHEMA_MODE}


def elf_prefix(code):
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
              + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0,
                            64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000,
                            0, 0, 4096)
              + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0,
                            0, 0, 16))
    return header + code


def template(mode):
    if type(mode) is not int or mode not in PACK_MODES:
        raise ValueError('not a controller stdio mode')
    schema = mode == SCHEMA_MODE
    descriptor = None if schema else DESCRIPTORS[mode]
    scratch = (4 << 20) if descriptor or schema else INPUT_MAX + 32
    workspace = SCHEMA_ARENA_BYTES if schema else ARENA_BYTES
    minimum = SCHEMA_HEADER + 2 if schema else 2
    maximum = INPUT_MAX + SCHEMA_HEADER if schema else INPUT_MAX
    code, labels, branches = bytearray(), {}, []

    def emit(value):
        code.extend(bytes.fromhex(value))

    def word(value):
        code.extend(struct.pack('<I', value))

    def branch(opcode, name):
        emit(opcode)
        branches.append((len(code), name))
        word(0)

    def label(name):
        labels[name] = len(code)

    emit('48 83 3c 24 01')
    branch('0f 85', 'bad_frame')
    emit('48 81 ec b0 00 00 00')
    emit('31 ff be 0a 04 00 00 b8 48 00 00 00 0f 05')
    emit('48 85 c0')
    branch('0f 88', 'bad_frame')
    emit('83 e0 0f 83 f8 0f')
    branch('0f 85', 'bad_frame')
    emit('31 ff 48 89 e6 b8 05 00 00 00 0f 05')
    emit('48 85 c0')
    branch('0f 85', 'io_error')
    emit('4c 8b 6c 24 30')
    emit(f'49 83 fd {minimum:02x}')
    branch('0f 82', 'bad_frame')
    emit('49 81 fd')
    word(maximum)
    branch('0f 87', 'bad_frame')
    # Admit the sealed input and preserve the original read-only mapping.
    emit('31 ff 4c 89 ee ba 01 00 00 00 41 ba 02 00 00 00 45 31 c0 45 31 c9')
    emit('b8 09 00 00 00 0f 05 48 3d 01 f0 ff ff')
    branch('0f 83', 'io_error')
    emit('49 89 c4 31 ff be')
    word(8 + scratch + workspace)
    emit('ba 03 00 00 00 41 ba 22 00 00 00 49 c7 c0 ff ff ff ff 45 31 c9')
    emit('b8 09 00 00 00 0f 05 48 3d 01 f0 ff ff')
    branch('0f 83', 'io_error')
    emit('49 89 c6')
    if schema:
        # Keep all nine original control words; the HIA schema validates them.
        emit('49 8d be')
        word(8 + scratch)
        emit('4c 89 e6 b9 09 00 00 00 f3 48 a5')
        emit('49 8d 7c 24 48 49 8d 75 b8')
    else:
        emit('4c 89 e7 4c 89 ee')
    emit('49 8d 56 08')
    emit('b9')
    word(scratch)
    emit('4d 8d 86')
    word(8 + scratch)
    emit('41 b9')
    word(workspace)
    emit('e8')
    call_offset = len(code)
    word(0)
    # Zero-extend the Core u32. Fixed modes append only the exact descriptor;
    # variable modes append a bounded body; schema mode returns the word alone.
    emit('89 c0 49 89 06 4c 89 f6 ba 08 00 00 00')
    if descriptor:
        emit(f'83 f8 {descriptor:02x}')
        branch('0f 85', 'write_result')
        emit(f'83 c2 {descriptor:02x}')
    elif not schema:
        emit('83 f8 02')
        branch('0f 82', 'write_result')
        emit('3d')
        word(scratch)
        branch('0f 87', 'write_result')
        emit('01 c2')
    label('write_result')
    emit('bf 01 00 00 00 b8 01 00 00 00 0f 05 48 83 f8 fc')
    branch('0f 84', 'write_result')
    emit('48 85 c0')
    branch('0f 8e', 'io_error')
    emit('48 01 c6 48 29 c2')
    branch('0f 85', 'write_result')
    emit('31 ff')
    branch('e9', 'exit')
    label('bad_frame')
    emit('bf 02 00 00 00')
    branch('e9', 'exit')
    label('io_error')
    emit('bf 04 00 00 00')
    label('exit')
    emit('b8 3c 00 00 00 0f 05 0f 0b')
    for offset, target in branches:
        struct.pack_into('<i', code, offset, labels[target] - offset - 4)
    return elf_prefix(code), 176 + call_offset


def writes(payload, *, offset=0):
    text = ''
    for i in range(0, len(payload), 8):
        at = offset + i
        chunk = payload[i:i + 8]
        if len(chunk) == 8:
            text += f'    put_word(o, {at}, {int.from_bytes(chunk, "little")})\n'
        else:
            for j, byte in enumerate(chunk):
                text += f'    store(o, {at+j}, {byte})\n'
    return text


def source_program():
    from tools.generate_hia_core_json_cli import source_program as core_packer_source

    header = elf_prefix(b'')
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    count = length(s)
    if count < 16 or count > {16 + LIMIT} or read_word(s, 0) != {MAGIC}:
        return 4294967295
    mode = read_word(s, 8)
    if count == 16:
        return 4294967295
'''
    for mode in PACK_MODES:
        source += f'    if mode == {mode}:\n        return pack_{mode}(s, o)\n'
    source += '    return 4294967295\n'
    for mode in PACK_MODES:
        prefix, call = template(mode)
        source += f'''
def pack_{mode}(s:readbuf, o:mutbuf) -> u32:
    size = {len(prefix)} + length(s) - 16
    if length(o) < size:
        return 4294967294
'''
        if prefix[:len(header)] != header:
            raise ValueError('controller stdio ELF header differs')
        source += '    pack_elf_header(o)\n' + writes(prefix[len(header):], offset=len(header))
        source += f'''    put_word(o, 96, size)
    put_word(o, 104, size)
    put_four(o, {call}, {len(prefix) - call - 4})
    i = 16
    while i < length(s):
        store(o, {len(prefix)} + i - 16, byte(s, i))
        i = i + 1
    return size
'''
    source += '\ndef pack_elf_header(o:mutbuf) -> u64:\n' + writes(header) + '    return 0\n'
    helpers = core_packer_source()
    return source + helpers[helpers.index('\ndef read_word('):]


def render():
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_agent_stdio import document

    return render_assembly(document(source_program(), 'controller_stdio_packer'))


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    (root / SOURCE).write_text(render(), encoding='utf-8')
