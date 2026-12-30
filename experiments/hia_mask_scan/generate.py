"""Typed HIA source for an explicit x86-64 counting specialization."""
from pathlib import Path
import re
import sys
import runpy

PROGRAM = r'''
def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 12 or length(s) > 4096 or length(o) < 2048 or length(w) < 4096:
        return INVALID
    if load_word(s, 0) != REQUEST:
        return INVALID
    n = byte(s, 8)
    if n != 1 and n != 2 and n != 4:
        return INVALID
    needle = byte(s, 9)
    pos = match_a(s, w, 10)
    pos = decimal(s, pos, needle * 0x0101010101010101)
    pos = match_b(s, w, pos)
    pos = decimal(s, pos, needle)
    pos = match_c(s, w, pos)
    if pos != length(s):
        return INVALID
    fill_range(o, 0, 2048, 0)
    pc = body(o, 64, n, needle)
    return elf(o, pc)

def decimal(s:readbuf, pos:u64, expected:u64) -> u64:
    if pos >= length(s):
        return INVALID
    cursor = pos
    value = 0
    while cursor < length(s):
        b = byte(s, cursor)
        if b < 48 or b > 57:
            if cursor == pos or expected != value:
                return INVALID
            return cursor
        if cursor > pos and value == 0:
            return INVALID
        if value > 1844674407370955161 or (value == 1844674407370955161 and b > 53):
            return INVALID
        value = value * 10 + (b - 48)
        cursor = cursor + 1
    return INVALID

def matches(s:readbuf, w:mutbuf, pos:u64, size:u64) -> u64:
    if pos > length(s) or size > length(s) - pos:
        return INVALID
    i = 0
    while i < size:
        if byte(s, pos + i) != byte(w, i):
            return INVALID
        i = i + 1
    return pos + size

def body(o:mutbuf, start:u64, n:u64, needle:u64) -> u64:
    pc = start
    # Validate the packed result ABI. No pointers are dereferenced here.
    ins("48 81 fe ff ff 00 00")
    ins("76 0a")
    pc = status(o, pc, 1)
    ins("31 c0 85 f6 75 01 c3")
    ins("48 85 ff 75 0a")
    pc = status(o, pc, 2)
    ins("48 89 f9 48 01 f1 73 0a")
    pc = status(o, pc, 3)
    # Broadcast needle and signed threshold -64.
    ins("ba")
    pc = emit(o, pc, 4, needle)
    ins("62 f2 7d 48 7a ca")
    ins("ba c0 00 00 00")
    ins("62 f2 7d 48 7a d2")
    ins("31 d2")
    if n > 1:
        step = n << 6
        ins("81 fe")
        pc = emit(o, pc, 4, step)
        if n == 2:
            ins("72 00")
        else:
            ins("0f 82 00 00 00 00")
        top = pc
        j = 0
        while j < n:
            pc = count(o, pc, j, 0)
            j = j + 1
        ins("48 81 c7")
        pc = emit(o, pc, 4, step)
        ins("81 ee")
        pc = emit(o, pc, 4, step)
        ins("81 fe")
        pc = emit(o, pc, 4, step)
        if n == 2:
            ins("73")
            pc = emit(o, pc, 1, 256 + top - pc - 1)
            store(o, top - 1, pc - top)
        else:
            ins("0f 83")
            pc = emit(o, pc, 4, 4294967296 + top - pc - 4)
            emit(o, top - 4, 4, pc - top)
    ins("83 fe 40 72 00")
    again = pc
    pc = count(o, pc, 0, 0)
    ins("48 83 c7 40")
    ins("83 ee 40 83 fe 40 73")
    pc = emit(o, pc, 1, 256 + again - pc - 1)
    store(o, again - 1, pc - again)
    # k3 masks the load and both predicates on lengths 1..63.
    ins("85 f6 74 00")
    tail = pc
    ins("89 f1 41 ba 01 00 00 00")
    ins("49 d3 e2 49 ff ca")
    ins("c4 c1 fb 92 da")
    pc = count(o, pc, 0, 1)
    store(o, tail - 1, pc - tail)
    ins("c1 e2 10 09 d0")
    ins("c5 f8 77 c3")
    return pc

def status(o:mutbuf, pc:u64, code:u64) -> u64:
    ins("b8")
    pc = emit(o, pc, 4, code)
    ins("48 c1 e0 20 c3")
    return pc

def count(o:mutbuf, pc:u64, j:u64, masked:u64) -> u64:
    if masked == 1:
        ins("62 f1 7f cb 6f 07")
        ins("62 f1 7d 4b 74 c9")
        ins("62 f3 7d 4b 3f d2 05")
    else:
        if j == 0:
            ins("62 f1 7f 48 6f 07")
        else:
            ins("62 f1 7f 48 6f 47")
            pc = emit(o, pc, 1, j)
        ins("62 f1 7d 48 74 c9")
        ins("62 f3 7d 48 3f d2 05")
    ins("c4 61 fb 93 c1")
    ins("c4 61 fb 93 ca")
    ins("f3 4d 0f b8 c0")
    ins("f3 4d 0f b8 c9")
    ins("44 01 c0 44 01 ca")
    return pc

def elf(o:mutbuf, end:u64) -> u32:
    symbols = (end + 7) & 0xfffffffffffffff8
    strings = symbols + 48
    names(o, strings)
    table = (strings + STRING_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (62 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (5 << 32) | (3 << 48))
    sym(o, symbols, 1, BOTH, 1, end - 64)
    section(o, table, 1, TEXT, 1, 6, 64, end - 64, 0, 64, 0)
    section(o, table, 2, SYMTAB, 2, 0, symbols, 48, 3 | (1 << 32), 8, 24)
    section(o, table, 3, STRTAB, 3, 0, strings, STRING_SIZE, 0, 1, 0)
    section(o, table, 4, STACK, 1, 0, end, 0, 0, 1, 0)
    return table + 320
'''


def store(blob, dest, offset):
    return "".join(f"    store_word({dest}, {offset} + {i}, {int.from_bytes(blob[i:i+8], 'little')})\n"
                   for i in range(0, len(blob), 8))


def generate(root, pair, pipeline):
    sys.path[:0] = [str(root/'experiments/hia_a64_self'), str(root)]
    from author import source
    candidate = runpy.run_path(str(pair/'propose.py'))['candidate']
    pack = runpy.run_path(str(pipeline/'author.py'))['PACK']
    text = PROGRAM + '\n' + pack[pack.index('def sym('):pack.index('def immediate(')]
    table = dict(BOTH='both', SYMTAB='.symtab', STRTAB='.strtab', STACK='.note.GNU-stack', TEXT='.text')
    strings = ('\0' + '\0'.join(table.values()) + '\0').encode()
    values = {k: strings.index(v.encode() + b'\0') for k, v in table.items()}
    values.update(REQUEST=int.from_bytes(b'HIAVEC01','little'), STRING_SIZE=len(strings))
    text += '\ndef names(o:mutbuf, at:u64) -> u64:\n' + store(strings, 'o', 'at') + '    return 0\n'
    a, rest = candidate(1).split('723401728380766730')
    b, c = rest.split('newline:u8 = const 10')
    for name, blob in zip('abc', [a, b+'newline:u8 = const ', c]):
        raw = blob.encode('ascii')
        if not 0 < len(raw) < 4088:
            raise ValueError('template size')
        text += f'\ndef match_{name}(s:readbuf, w:mutbuf, pos:u64) -> u64:\n'
        text += store(raw, 'w', '0')
        text += f'    return matches(s, w, pos, {len(raw)})\n'

    def encode(m):
        op = bytes.fromhex(m[1])
        if not 1 <= len(op) <= 8:
            raise ValueError('instruction width')
        return f"pc = emit(o, pc, {len(op)}, {int.from_bytes(op, 'little')})"

    text = re.sub(r'ins\("([0-9a-f ]+)"\)', encode, text)
    text = re.sub(r'\b[A-Z_]+\b', lambda m: str(values.get(m[0], m[0])), text)
    return source(text=text, module='selfhost_exec')


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(*(Path(k).resolve(strict=True) for k in sys.argv[1:])))
