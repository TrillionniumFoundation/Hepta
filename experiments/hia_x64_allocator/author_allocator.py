"""Reproduce the emitter using Hepta's typed Builder. Offline source authoring only."""
import argparse
from pathlib import Path
import re
import sys


SOURCE = r'''
def build(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 16 or load_word(s, 0) != REQUEST:
        return INVALID
    mode = load_word(s, 8)
    if valid_request(s, mode) != 1:
        return INVALID
    if length(w) < 256 or length(o) < 2048:
        return NO_SPACE
    fill_range(o, 0, 2048, 0)
    fill_range(w, 0, 256, 0)
    start = 64
    next = 0
    end = 0
    count = 0
    if mode == 1:
        count = 5
        next = calloc_entry(o, w, start)
        end = free_entry(o, w, next)
    else:
        if mode == 2:
            count = 3
            end = probe(s, o, w, start)
        else:
            count = 4
            end = exercise(s, o, w, start)
    relocations = (end + 7) & 0xfffffffffffffff8
    rela_size = load_word(w, 0) * 24
    symbols = relocations + rela_size
    strings = symbols + count * 24
    names(o, strings)
    size = STRING_SIZE
    if mode == 1:
        sym(o, symbols, 1, CALLOC, 1, 0, next - start)
        sym(o, symbols, 2, FREE, 1, next - start, end - next)
        sym(o, symbols, 3, SIZE, 0, 0, 0)
        sym(o, symbols, 4, CHECK, 0, 0, 0)
    else:
        sym(o, symbols, 1, RUN, 1, 0, end - start)
        if mode == 2:
            i = 80
            while i < length(s):
                store(o, strings + size, byte(s, i))
                size = size + 1
                i = i + 1
            size = size + 1
            sym(o, symbols, 2, STRING_SIZE, 0, 0, 0)
        else:
            sym(o, symbols, 2, CALLOC, 0, 0, 0)
            sym(o, symbols, 3, FREE, 0, 0, 0)
    k = 0
    while k < rela_size:
        store_word(o, relocations + k, load_word(w, 8 + k))
        k = k + 8
    table = (strings + size + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (62 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (6 << 32) | (4 << 48))
    section(o, table, 1, TEXT, 1, 6, start, end - start, 0, 16, 0)
    section(o, table, 2, RELA, 4, 64, relocations, rela_size, 3 | (1 << 32), 8, 24)
    section(o, table, 3, SYMTAB, 2, 0, symbols, count * 24, 4 | (1 << 32), 8, 24)
    section(o, table, 4, STRTAB, 3, 0, strings, size, 0, 1, 0)
    section(o, table, 5, STACK, 1, 0, end, 0, 0, 1, 0)
    return table + 384

def valid_request(s:readbuf, mode:u64) -> u64:
    if mode == 1:
        if length(s) == 16:
            return 1
        return 0
    if mode != 2 and mode != 3:
        return 0
    if length(s) < 40 or load_word(s, 16) == 0 or load_word(s, 16) > 512:
        return 0
    if mode == 3:
        if length(s) == 40:
            return 1
        return 0
    if length(s) < 81 or length(s) > 208 or load_word(s, 32) != length(s) - 80:
        return 0
    i = 80
    while i < length(s):
        c = byte(s, i)
        if c != 95 and (c < 65 or c > 90) and (c < 97 or c > 122):
            if i == 80 or c < 48 or c > 57:
                return 0
        i = i + 1
    return 1

def emit(o:mutbuf, pc:u64, n:u64, bits:u64) -> u64:
    i = 0
    while i < n:
        store(o, pc + i, (bits >> (i * 8)) & 255)
        i = i + 1
    return pc + n

def imm(o:mutbuf, pc:u64, reg:u64, value:u64) -> u64:
    store(o, pc, 0x48 | (reg >> 3))
    store(o, pc + 1, 0xb8 | (reg & 7))
    store_word(o, pc + 2, value)
    return pc + 10

def invoke(o:mutbuf, w:mutbuf, pc:u64, symbol:u64) -> u64:
    store(o, pc, 0xe8)
    count = load_word(w, 0)
    at = 8 + 24 * count
    store_word(w, at, pc + 1 - 64)
    store_word(w, at + 8, 4 | (symbol << 32))
    store_word(w, at + 16, 0xfffffffffffffffc)
    store_word(w, 0, count + 1)
    return pc + 5

def branch(o:mutbuf, pc:u64, code:u64) -> u64:
    store(o, pc, 15)
    store(o, pc + 1, 128 | code)
    return pc + 6

def fix(o:mutbuf, following:u64, destination:u64) -> u64:
    emit(o, following - 4, 4, destination - following)
    return 0

def calloc_entry(o:mutbuf, w:mutbuf, start:u64) -> u64:
    # Align the stack, ask HIA for a checked mapping length and reject zero.
    pc = emit(o, start, 4, 0x08ec8348)
    pc = invoke(o, w, pc, 3)
    pc = emit(o, pc, 4, 0x08c48348)
    pc = emit(o, pc, 3, 0xc08548)
    refused = branch(o, pc, 4)
    # Linux mmap(NULL, length, READ|WRITE, PRIVATE|ANON, -1, 0).
    pc = emit(o, refused, 3, 0xc68948)
    pc = emit(o, pc, 2, 0xff31)
    pc = imm(o, pc, 2, 3)
    pc = imm(o, pc, 10, 34)
    pc = imm(o, pc, 8, 0xffffffffffffffff)
    pc = emit(o, pc, 3, 0xc93145)
    pc = imm(o, pc, 0, 9)
    pc = emit(o, pc, 2, 0x050f)
    pc = emit(o, pc, 6, 0xfffff0013d48)
    failed = branch(o, pc, 3)
    # Save mapping length and inverse before the 16-byte aligned payload.
    pc = emit(o, failed, 3, 0x308948)
    pc = emit(o, pc, 3, 0xd6f748)
    pc = emit(o, pc, 4, 0x08708948)
    pc = emit(o, pc, 4, 0x10c08348)
    pc = emit(o, pc, 1, 0xc3)
    fix(o, refused, pc)
    fix(o, failed, pc)
    pc = emit(o, pc, 2, 0xc031)
    return emit(o, pc, 1, 0xc3)

def free_entry(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = emit(o, start, 3, 0xff8548)
    null = branch(o, pc, 4)
    # Preserve rbx and use it to hold the mapping base across hia_alloc_check.
    pc = emit(o, null, 1, 0x53)
    pc = emit(o, pc, 4, 0xf05f8d48)
    pc = emit(o, pc, 6, 0x00000fffc3f7)
    unaligned = branch(o, pc, 5)
    pc = emit(o, unaligned, 3, 0x3b8b48)
    pc = emit(o, pc, 4, 0x08738b48)
    pc = invoke(o, w, pc, 4)
    pc = emit(o, pc, 3, 0xc08548)
    corrupt = branch(o, pc, 4)
    pc = emit(o, corrupt, 3, 0xdf8948)
    pc = emit(o, pc, 3, 0xc68948)
    pc = emit(o, pc, 1, 0x5b)
    pc = imm(o, pc, 0, 11)
    pc = emit(o, pc, 2, 0x050f)
    pc = emit(o, pc, 2, 0xc085)
    failed = branch(o, pc, 5)
    fix(o, null, failed)
    pc = emit(o, failed, 1, 0xc3)
    fix(o, unaligned, pc)
    fix(o, corrupt, pc)
    fix(o, failed, pc)
    return emit(o, pc, 2, 0x0b0f)

def probe(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    # A zero-argument entry checks a full scalar result, not an exit byte.
    pc = emit(o, start, 1, 0x53)
    loop = imm(o, pc, 3, load_word(s, 16))
    pc = imm(o, loop, 7, load_word(s, 40))
    pc = imm(o, pc, 6, load_word(s, 48))
    pc = imm(o, pc, 2, load_word(s, 56))
    pc = imm(o, pc, 1, load_word(s, 64))
    pc = imm(o, pc, 8, load_word(s, 72))
    pc = invoke(o, w, pc, 2)
    pc = imm(o, pc, 2, load_word(s, 24))
    pc = emit(o, pc, 3, 0xd03948)
    unequal = branch(o, pc, 5)
    pc = emit(o, unequal, 3, 0xcbff48)
    pc = branch(o, pc, 5)
    fix(o, pc, loop)
    pc = emit(o, pc, 2, 0xc031)
    pc = emit(o, pc, 1, 0x5b)
    pc = emit(o, pc, 1, 0xc3)
    fix(o, unequal, pc)
    pc = imm(o, pc, 0, 1)
    pc = emit(o, pc, 1, 0x5b)
    return emit(o, pc, 1, 0xc3)

def exercise(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    # Exercise the allocator ABI directly. Check initial zeroes, overwrite all
    # bytes and free. A second iteration must not expose the previous writes.
    count = load_word(s, 24)
    width = load_word(s, 32)
    if count > 16777216 or width > 16777216 or count * width > 16777216:
        count = 0
    expected = count * width
    pc = emit(o, start, 1, 0x53)
    pc = emit(o, pc, 2, 0xff31)
    pc = invoke(o, w, pc, 3)
    loop = imm(o, pc, 3, load_word(s, 16))
    pc = imm(o, loop, 7, load_word(s, 24))
    pc = imm(o, pc, 6, width)
    pc = invoke(o, w, pc, 2)
    pc = emit(o, pc, 3, 0xc08548)
    wrong = 0
    alignment = 0
    dirty = 0
    if expected == 0:
        wrong = branch(o, pc, 5)
        pc = wrong
    else:
        wrong = branch(o, pc, 4)
        pc = emit(o, wrong, 2, 0x0fa8)
        alignment = branch(o, pc, 5)
        # rdx retains the original payload address while scasb/stosb advance rdi.
        pc = emit(o, alignment, 3, 0xc28948)
        pc = emit(o, pc, 3, 0xd78948)
        pc = imm(o, pc, 1, expected)
        pc = emit(o, pc, 2, 0xc031)
        pc = emit(o, pc, 2, 0xaef3)
        dirty = branch(o, pc, 5)
        pc = emit(o, dirty, 3, 0xd78948)
        pc = imm(o, pc, 1, expected)
        pc = emit(o, pc, 2, 0xa5b0)
        pc = emit(o, pc, 2, 0xaaf3)
        pc = emit(o, pc, 3, 0xd78948)
        pc = invoke(o, w, pc, 3)
    pc = emit(o, pc, 3, 0xcbff48)
    pc = branch(o, pc, 5)
    fix(o, pc, loop)
    pc = emit(o, pc, 2, 0xc031)
    pc = emit(o, pc, 1, 0x5b)
    pc = emit(o, pc, 1, 0xc3)
    fix(o, wrong, pc)
    if expected != 0:
        fix(o, alignment, pc)
        fix(o, dirty, pc)
    pc = imm(o, pc, 0, 2)
    pc = emit(o, pc, 1, 0x5b)
    return emit(o, pc, 1, 0xc3)

def sym(o:mutbuf, at:u64, index:u64, name:u64, section:u64, address:u64, size:u64) -> u64:
    pos = at + index * 24
    store_word(o, pos, name | (18 << 32) | (section << 48))
    store_word(o, pos + 8, address)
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

def names(o:mutbuf, at:u64) -> u64:
'''


def emit(root):
    sys.path[:0] = [str(root / 'experiments/hia_a64_self'), str(root)]
    from author import source

    names = dict(CALLOC='calloc', FREE='free', SIZE='hia_alloc_size', CHECK='hia_alloc_check',
                 RUN='hia_probe', SYMTAB='.symtab', STRTAB='.strtab', RELA='.rela.text',
                 STACK='.note.GNU-stack', TEXT='.text')
    strings = ('\0' + '\0'.join(names.values()) + '\0').encode()
    values = {k: strings.index(v.encode() + b'\0') for k, v in names.items()}
    values.update(REQUEST=int.from_bytes(b'HIAALC01', 'little'), STRING_SIZE=len(strings))
    text = re.sub(r'\b[A-Z_]+\b', lambda m: str(values.get(m[0], m[0])), SOURCE)
    for i in range(0, len(strings), 8):
        word = int.from_bytes(strings[i:i+8], 'little')
        text += f'    store_word(o, at + {i}, {word})\n'
    return source(text=text + '    return 0\n', module='selfhost_exec')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    sys.stdout.buffer.write(emit(parser.parse_args().root.resolve(strict=True)))
