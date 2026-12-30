"""Typed HIA authoring source. No assembler, linker or binary input at authoring time."""
import argparse
from pathlib import Path
import re
import sys


PACK = r'''
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 16 or load_word(s, 0) != REQUEST:
        return INVALID
    mode = load_word(s, 8)
    if mode > 9:
        return INVALID
    if mode == 0:
        if length(s) != 16:
            return INVALID
    else:
        if length(s) < 24 or load_word(s, 16) & 0xffffffff != 0xe5894855:
            return INVALID
    if length(o) < length(s) + 8192 or length(w) < 4096:
        return NO_SPACE
    fill_range(w, 0, 4096, 0)
    fill_range(o, 0, length(s) + 8192, 0)
    start = 64
    end = 0
    count = 0
    if mode == 0:
        count = 11
        at = entry(o, w, start)
        at = pipeline(o, w, at)
        end = output(o, w, at)
        if resolve(o, w, start, end) != 1:
            return INVALID
    else:
        count = 2
        i = 16
        while i + 8 <= length(s):
            store_word(o, start + i - 16, load_word(s, i))
            i = i + 8
        while i < length(s):
            store(o, start + i - 16, byte(s, i))
            i = i + 1
        end = start + length(s) - 16
    relocations = (end + 7) & 0xfffffffffffffff8
    rela_size = load_word(w, 0) * 24
    symbols = relocations + rela_size
    strings = symbols + count * 24
    names(o, strings)
    if mode == 0:
        sym(o, symbols, 1, MAIN, 1, end - start)
        sym(o, symbols, 2, PREFIX, 0, 0)
        sym(o, symbols, 3, NORMALIZE, 0, 0)
        sym(o, symbols, 4, BACKEND, 0, 0)
        sym(o, symbols, 5, FRONTEND, 0, 0)
        sym(o, symbols, 6, GATE, 0, 0)
        sym(o, symbols, 7, ADMIT, 0, 0)
        sym(o, symbols, 8, VERSION, 0, 0)
        sym(o, symbols, 9, RENDER, 0, 0)
        sym(o, symbols, 10, FLAT, 0, 0)
    else:
        if mode == 1:
            sym(o, symbols, 1, PREFIX, 1, end - start)
        if mode == 2:
            sym(o, symbols, 1, NORMALIZE, 1, end - start)
        if mode == 3:
            sym(o, symbols, 1, BACKEND, 1, end - start)
        if mode == 4:
            sym(o, symbols, 1, FRONTEND, 1, end - start)
        if mode == 5:
            sym(o, symbols, 1, GATE, 1, end - start)
        if mode == 6:
            sym(o, symbols, 1, ADMIT, 1, end - start)
        if mode == 7:
            sym(o, symbols, 1, VERSION, 1, end - start)
        if mode == 8:
            sym(o, symbols, 1, RENDER, 1, end - start)
        if mode == 9:
            sym(o, symbols, 1, FLAT, 1, end - start)
    k = 0
    while k < rela_size:
        store_word(o, relocations + k, load_word(w, 8 + k))
        k = k + 8
    table = (strings + STRING_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (62 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (6 << 32) | (4 << 48))
    section(o, table, 1, TEXT, 1, 6, start, end - start, 0, 16, 0)
    section(o, table, 2, RELA, 4, 64, relocations, rela_size, 3 | (1 << 32), 8, 24)
    section(o, table, 3, SYMTAB, 2, 0, symbols, count * 24, 4 | (1 << 32), 8, 24)
    section(o, table, 4, STRTAB, 3, 0, strings, STRING_SIZE, 0, 1, 0)
    section(o, table, 5, STACK, 1, 0, end, 0, 0, 1, 0)
    return table + 384

def sym(o:mutbuf, at:u64, index:u64, name:u64, section:u64, size:u64) -> u64:
    pos = at + index * 24
    store_word(o, pos, name | (18 << 32) | (section << 48))
    store_word(o, pos + 16, size)
    return 0

def section(o:mutbuf, at:u64, index:u64, name:u64, kind:u64, flags:u64, begin:u64, extent:u64, links:u64, align:u64, stride:u64) -> u64:
    pos = at + index * 64
    store_word(o, pos, name | (kind << 32))
    store_word(o, pos + 8, flags)
    store_word(o, pos + 24, begin)
    store_word(o, pos + 32, extent)
    store_word(o, pos + 40, links)
    store_word(o, pos + 48, align)
    store_word(o, pos + 56, stride)
    return 0

def emit(o:mutbuf, pc:u64, n:u64, value:u64) -> u64:
    i = 0
    while i < n:
        store(o, pc + i, (value >> (i * 8)) & 255)
        i = i + 1
    return pc + n

def immediate(o:mutbuf, pc:u64, reg:u64, value:u64) -> u64:
    at = pc
    if reg > 7:
        store(o, at, 65)
        at = at + 1
    store(o, at, 0xb8 | (reg & 7))
    return emit(o, at + 1, 4, value)

def address(o:mutbuf, pc:u64, reg:u64, mb:u64) -> u64:
    # lea reg, [r12 + mb * 1048576]
    store(o, pc, 0x49 | ((reg >> 3) << 2))
    store(o, pc + 1, 0x8d)
    store(o, pc + 2, 0x84 | ((reg & 7) << 3))
    store(o, pc + 3, 0x24)
    return emit(o, pc + 4, 4, mb * 1048576)

def invoke(o:mutbuf, w:mutbuf, pc:u64, symbol:u64) -> u64:
    store(o, pc, 0xe8)
    count = load_word(w, 0)
    at = 8 + 24 * count
    store_word(w, at, pc + 1 - 64)
    store_word(w, at + 8, 4 | (symbol << 32))
    store_word(w, at + 16, 0xfffffffffffffffc)
    store_word(w, 0, count + 1)
    return pc + 5

def label(w:mutbuf, key:u64, pos:u64) -> u64:
    store_word(w, 512 + key * 8, pos)
    return 0

def branch(o:mutbuf, w:mutbuf, pc:u64, condition:u64, key:u64) -> u64:
    at = pc
    if condition == 16:
        store(o, at, 0xe9)
        at = at + 1
    else:
        store(o, at, 15)
        store(o, at + 1, 128 | condition)
        at = at + 2
    count = load_word(w, 768)
    store_word(w, 776 + count * 16, at)
    store_word(w, 784 + count * 16, key)
    store_word(w, 768, count + 1)
    return at + 4

def resolve(o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    count = load_word(w, 768)
    if count > 200 or load_word(w, 0) != 12:
        return 0
    i = 0
    while i < count:
        offset = load_word(w, 776 + i * 16)
        key = load_word(w, 784 + i * 16)
        if key < 1 or key > 24 or offset < start or offset + 4 > end:
            return 0
        dest = load_word(w, 512 + key * 8)
        if dest < start or dest >= end:
            return 0
        emit(o, offset, 4, dest - offset - 4)
        i = i + 1
    return 1

def entry(o:mutbuf, w:mutbuf, start:u64) -> u64:
    # HIA linker startup aligns rsp and calls us. Save five SysV nonvolatiles.
    pc = emit(o, start, 1, 0x53)
    x86("41 54")
    x86("41 55")
    x86("41 56")
    x86("41 57")
    x86("48 83 7c 24 30 01") # original argc
    pc = branch(o, w, pc, 5, USAGE)
    # Retain the compiler CLI's nondumpable-process policy.
    pc = immediate(o, pc, 0, 157)
    pc = immediate(o, pc, 7, 4)
    x86("31 f6")
    x86("31 d2")
    x86("45 31 d2")
    x86("45 31 c0")
    x86("0f 05")
    x86("48 85 c0")
    pc = branch(o, w, pc, 5, IO)
    pc = immediate(o, pc, 0, 157)
    pc = immediate(o, pc, 7, 3)
    x86("0f 05")
    x86("48 85 c0")
    pc = branch(o, w, pc, 5, IO)
    # mmap(NULL, 35 MiB, PROT_READ|PROT_WRITE, PRIVATE|ANON, -1, 0).
    x86("31 ff")
    pc = immediate(o, pc, 6, 35 * MIB)
    pc = immediate(o, pc, 2, 3)
    pc = immediate(o, pc, 10, 34)
    x86("49 c7 c0 ff ff ff ff")
    x86("45 31 c9")
    pc = immediate(o, pc, 0, 9)
    x86("0f 05")
    x86("48 3d 01 f0 ff ff")
    pc = branch(o, w, pc, 3, IO)
    x86("49 89 c4") # r12 = base
    x86("45 31 ed") # r13 = bytes read
    label(w, READ, pc)
    x86("31 c0")
    x86("31 ff")
    x86("4b 8d 34 2c")
    pc = immediate(o, pc, 2, MIB + 1)
    x86("4c 29 ea")
    x86("0f 05")
    x86("48 83 f8 fc")
    pc = branch(o, w, pc, 4, READ)
    x86("48 85 c0")
    pc = branch(o, w, pc, 8, IO)
    pc = branch(o, w, pc, 4, PROCESS)
    x86("49 01 c5")
    x86("49 81 fd 00 00 10 00")
    pc = branch(o, w, pc, 7, SPACE)
    return branch(o, w, pc, 16, READ)

def validate(o:mutbuf, w:mutbuf, pos:u64) -> u64:
    pc = pos
    x86("83 f8 fe")
    pc = branch(o, w, pc, 4, SPACE)
    x86("3d 00 00 10 00")
    pc = branch(o, w, pc, 7, BAD)
    x86("85 c0")
    return branch(o, w, pc, 4, BAD)

def call_buffer(o:mutbuf, w:mutbuf, at:u64, symbol:u64, out:u64, temp:u64, capacity:u64, space:u64) -> u64:
    # r15 and r13 are current input pointer and byte length.
    pc = at
    x86("4c 89 ff")
    x86("4c 89 ee")
    pc = address(o, pc, 2, out)
    pc = immediate(o, pc, 1, capacity * MIB)
    pc = address(o, pc, 8, temp)
    pc = immediate(o, pc, 9, space * MIB)
    return invoke(o, w, pc, symbol)

def transform(o:mutbuf, w:mutbuf, at:u64, symbol:u64, out:u64, temp:u64, space:u64) -> u64:
    pc = call_buffer(o, w, at, symbol, out, temp, 1, space)
    pc = validate(o, w, pc)
    x86("41 89 c5")
    return address(o, pc, 15, out)

def admit(o:mutbuf, w:mutbuf, at:u64, out:u64, temp:u64, size:u64) -> u64:
    # Admission returns exactly zero on success, preserving r13 and r15.
    pc = call_buffer(o, w, at, 7, out, temp, size, size)
    if size == 4:
        x86("83 f8 fd")
        pc = branch(o, w, pc, 4, SPACE)
    x86("83 f8 fe")
    pc = branch(o, w, pc, 4, SPACE)
    x86("85 c0")
    return branch(o, w, pc, 5, BAD)

def strip(o:mutbuf, at:u64) -> u64:
    pc = at
    x86("49 83 c7 04")
    x86("49 83 ed 04")
    return pc

def pipeline(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = start
    label(w, PROCESS, pc)
    x86("49 83 fd 04")
    pc = branch(o, w, pc, 6, BAD)
    x86("4d 89 e7")  # r15 = input
    x86("31 db")     # ebx = 0 for text, 1 for primitive JSON, 2 for v6
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, V6_TAG)
    pc = branch(o, w, pc, 4, V6)
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, JSON_TAG)
    pc = branch(o, w, pc, 5, FRAME)
    label(w, JSON, pc)
    pc = strip(o, pc)
    pc = immediate(o, pc, 3, 1)
    label(w, FRAME, pc)
    pc = call_buffer(o, w, pc, 2, 1, 3, 1, 1)
    x86("41 89 c6")
    x86("4d 39 ee")
    pc = branch(o, w, pc, 3, BAD)
    x86("4d 01 f7")  # source skips validated header
    x86("4d 29 f5")
    x86("85 db")
    pc = branch(o, w, pc, 4, NORMAL)
    # HBJ1 only accepts plain JSON or an HBE1 export header followed by JSON.
    x86("49 83 fe 04")
    pc = branch(o, w, pc, 4, BAD)
    pc = admit(o, w, pc, 13, 17, 4)
    pc = transform(o, w, pc, 8, 9, 29, 3)
    pc = admit(o, w, pc, 21, 25, 4)
    x86("4d 85 f6")
    pc = branch(o, w, pc, 5, EXPORTED)
    pc = transform(o, w, pc, 9, 7, 8, 1)
    pc = branch(o, w, pc, 16, NORMAL)
    label(w, EXPORTED, pc)
    pc = transform(o, w, pc, 10, 7, 32, 3)
    pc = branch(o, w, pc, 16, NORMAL)
    # HBV1 must pass the v6 primitive subset gate and fresh v8 admission.
    label(w, V6, pc)
    pc = strip(o, pc)
    pc = immediate(o, pc, 3, 2)
    pc = transform(o, w, pc, 5, 9, 10, 1)
    pc = transform(o, w, pc, 6, 11, 12, 1)
    pc = admit(o, w, pc, 13, 17, 1)
    pc = transform(o, w, pc, 9, 1, 8, 1)
    x86("4d 89 ee")
    pc = branch(o, w, pc, 16, DIRECT)
    # Normalize text into [1 MiB, 2 MiB), after any HBE1 or HBR1 header.
    label(w, NORMAL, pc)
    x86("4c 89 ff")
    x86("4c 89 ee")
    pc = address(o, pc, 2, 1)
    x86("4c 01 f2")
    pc = immediate(o, pc, 1, MIB)
    x86("4c 29 f1")
    pc = address(o, pc, 8, 3)
    pc = immediate(o, pc, 9, MIB)
    pc = invoke(o, w, pc, 3)
    pc = validate(o, w, pc)
    x86("89 c0")
    x86("49 01 c6")
    x86("49 81 fe 00 00 10 00")
    pc = branch(o, w, pc, 7, SPACE)
    label(w, DIRECT, pc)
    pc = address(o, pc, 15, 1)
    x86("4d 89 f5")
    pc = transform(o, w, pc, 4, 2, 4, 3)
    x86("4d 89 ee")
    # JSON and v6 deliver x86-64 ET_REL only.
    x86("85 db")
    pc = branch(o, w, pc, 4, READY)
    x86("49 83 fe 14")
    pc = branch(o, w, pc, 2, BAD)
    x86("41 81 3f 7f 45 4c 46")
    pc = branch(o, w, pc, 5, BAD)
    x86("41 81 7f 04 02 01 01 00")
    pc = branch(o, w, pc, 5, BAD)
    x86("49 83 7f 08 00")
    pc = branch(o, w, pc, 5, BAD)
    x86("41 81 7f 10 01 00 3e 00")
    pc = branch(o, w, pc, 5, BAD)
    label(w, READY, pc)
    return pc

def output(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = start
    label(w, WRITE, pc)
    x86("4d 85 f6")
    pc = branch(o, w, pc, 4, SUCCESS)
    pc = immediate(o, pc, 0, 1)
    pc = immediate(o, pc, 7, 1)
    x86("4c 89 fe")
    x86("4c 89 f2")
    x86("0f 05")
    x86("48 83 f8 fc")
    pc = branch(o, w, pc, 4, WRITE)
    x86("48 85 c0")
    pc = branch(o, w, pc, 14, IO)
    x86("49 01 c7")
    x86("49 29 c6")
    pc = branch(o, w, pc, 16, WRITE)
    label(w, SUCCESS, pc)
    x86("31 c0")
    pc = branch(o, w, pc, 16, FINISH)
    label(w, BAD, pc)
    pc = immediate(o, pc, 0, 2)
    pc = branch(o, w, pc, 16, FINISH)
    label(w, SPACE, pc)
    pc = immediate(o, pc, 0, 3)
    pc = branch(o, w, pc, 16, FINISH)
    label(w, IO, pc)
    pc = immediate(o, pc, 0, 4)
    pc = branch(o, w, pc, 16, FINISH)
    label(w, USAGE, pc)
    pc = immediate(o, pc, 0, 64)
    label(w, FINISH, pc)
    x86("41 5f")
    x86("41 5e")
    x86("41 5d")
    x86("41 5c")
    x86("5b")
    x86("c3")
    return pc

def names(o:mutbuf, at:u64) -> u64:
'''


def generate(root):
    sys.path[:0] = [str(root / 'experiments/hia_a64_self'), str(root)]
    from author import source

    names = dict(MAIN='hia_probe', PREFIX='hia_prefix', NORMALIZE='hia_normalize',
                 BACKEND='hia_emit', FRONTEND='hia_frontend', GATE='hia_gate',
                 ADMIT='hia_admit', VERSION='hia_version', RENDER='hia_render', FLAT='hia_render_flat',
                 SYMTAB='.symtab', STRTAB='.strtab', RELA='.rela.text',
                 STACK='.note.GNU-stack', TEXT='.text')
    strings = ('\0' + '\0'.join(names.values()) + '\0').encode()
    values = {k: strings.index(v.encode() + b'\0') for k, v in names.items()}
    values.update(REQUEST=int.from_bytes(b'HIAXKL02', 'little'), STRING_SIZE=len(strings),
                  SUCCESS=1, BAD=2, SPACE=3, IO=4, USAGE=5, READ=6, PROCESS=7, WRITE=8, FINISH=9,
                  MIB=1 << 20, JSON=10, V6=11, FRAME=12, NORMAL=13, DIRECT=14, READY=15,
                  EXPORTED=16, JSON_TAG=int.from_bytes(b'HBJ1', 'little'),
                  V6_TAG=int.from_bytes(b'HBV1', 'little'))

    def encode(match):
        opcode = bytes.fromhex(match[1])
        if not 1 <= len(opcode) <= 8:
            raise ValueError('unsupported fixed instruction')
        return f"pc = emit(o, pc, {len(opcode)}, {int.from_bytes(opcode, 'little')})"

    text = re.sub(r'x86\("([0-9a-f ]+)"\)', encode, PACK)
    text = re.sub(r'\b[A-Z0-9_]+\b', lambda m: str(values.get(m[0], m[0])), text)
    for offset in range(0, len(strings), 8):
        word = int.from_bytes(strings[offset:offset+8], 'little')
        text += f'    store_word(o, at + {offset}, {word})\n'
    return source(text=text + '    return 0\n', module='selfhost_exec')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    opts = parser.parse_args()
    sys.stdout.buffer.write(generate(opts.root.resolve(strict=True)))
