# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate the checked-in HIA source of the explicit register schedule assembler."""
from pathlib import Path
import re
import sys

BODY = r'''
def assemble(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 17 or n > 4096 or length(o) < 4096:
        return BAD
    if load_word(s, 0) != HEADER or byte(s, 8) != 32 or byte(s, 10) != 32:
        return BAD
    arity = byte(s, 9)
    if arity < 49 or arity > 54:
        return BAD
    count = arity - 48
    defined = (1 << (count + 1)) - 2
    i = 11
    while i < n and byte(s, i) != 10:
        ch = byte(s, i)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 11 or (ch != 95 and (ch < 48 or ch > 57)):
                return BAD
        i = i + 1
    if i == 11 or i > 74 or i >= n:
        return BAD
    size = i - 11
    i = i + 1
    zero = 0
    while zero < 4096:
        store_word(o, zero, 0)
        zero = zero + 8
    flags = 0
    pc = 64
    steps = 0
    while i + 4 <= n:
        token = byte(s, i) | (byte(s, i + 1) << 8) | (byte(s, i + 2) << 16)
        if token == RET:
            if byte(s, i + 3) != 10 or i + 4 != n or (defined & 1) == 0:
                return BAD
            store(o, pc, 195)
            return wrap(s, o, size, pc + 1)
        if steps >= 128 or i + 7 > n or byte(s, i + 3) != 32 or byte(s, i + 4) != 114:
            return BAD
        steps = steps + 1
        d = byte(s, i + 5)
        if d < 48 or d > 56:
            return BAD
        dst = register(d - 48)
        mask = 1 << (d - 48)
        if token != MOV and token != LIT and (defined & mask) == 0:
            return BAD
        if token == INV:
            if byte(s, i + 6) != 10:
                return BAD
            pc = prefix(o, pc, 0, dst)
            store(o, pc, 247)
            store(o, pc + 1, 208 | (dst & 7))
            pc = pc + 2
            i = i + 7
        elif token == LIT:
            if i + 16 > n or byte(s, i + 6) != 32 or byte(s, i + 15) != 10:
                return BAD
            value = 0
            j = i + 7
            while j < i + 15:
                x = byte(s, j)
                if x >= 48 and x <= 57:
                    digit = x - 48
                elif x >= 97 and x <= 102:
                    digit = x - 87
                else:
                    return BAD
                value = (value << 4) | digit
                j = j + 1
            pc = prefix(o, pc, 0, dst)
            store(o, pc, 184 | (dst & 7))
            store_word(o, pc + 1, value)
            pc = pc + 5
            i = i + 16
        else:
            if i + 10 > n or byte(s, i + 6) != 32 or byte(s, i + 7) != 114 or byte(s, i + 9) != 10:
                return BAD
            a = byte(s, i + 8)
            if a < 48 or a > 56:
                return BAD
            if (defined & (1 << (a - 48))) == 0:
                return BAD
            src = register(a - 48)
            opcode = binary(token)
            if opcode == 0:
                return BAD
            if opcode >= 66 and opcode <= 71:
                if flags == 0 or (flags == 1 and opcode != 66 and opcode != 67):
                    return BAD
            elif token == CMP or token == SUB:
                flags = 2
            elif token == ADD:
                flags = 1
            elif token != MOV:
                flags = 0
            if token == MUL or (opcode >= 66 and opcode <= 71):
                pc = prefix(o, pc, dst, src)
                store(o, pc, 15)
                store(o, pc + 1, opcode)
                store(o, pc + 2, modrm(dst, src))
                pc = pc + 3
            else:
                pc = prefix(o, pc, src, dst)
                store(o, pc, opcode)
                store(o, pc + 1, modrm(src, dst))
                pc = pc + 2
            i = i + 10
        defined = defined | mask
    return BAD

def register(index:u64) -> u64:
    return (0xba9812670 >> (4 * index)) & 15

def prefix(o:mutbuf, at:u64, reg:u64, rm:u64) -> u64:
    rex = ((reg >> 3) << 2) | (rm >> 3)
    if rex != 0:
        store(o, at, 64 | rex)
        return at + 1
    return at

def modrm(reg:u64, rm:u64) -> u64:
    return 192 | ((reg & 7) << 3) | (rm & 7)

def binary(token:u64) -> u64:
'''
CONTAINER = r'''
def wrap(s:readbuf, o:mutbuf, size:u64, end:u64) -> u32:
    symbols = (end + 7) & 0xfffffffffffffff8
    names = symbols + 72
    labels = names + size + 2
    section_names(o, labels)
    table = (labels + LABEL_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (62 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (6 << 32) | (4 << 48))
    store_word(o, symbols + 24, (3 << 32) | (1 << 48))
    store_word(o, symbols + 48, 1 | (18 << 32) | (1 << 48))
    store_word(o, symbols + 64, end - 64)
    i = 0
    while i < size:
        store(o, names + 1 + i, byte(s, 11 + i))
        i = i + 1
    section(o, table, 1, TEXT, 1, 6, 64, end - 64, 0, 16, 0)
    section(o, table, 2, SYMTAB, 2, 0, symbols, 72, 3 | (2 << 32), 8, 24)
    section(o, table, 3, STRTAB, 3, 0, names, size + 2, 0, 1, 0)
    section(o, table, 4, SHSTRTAB, 3, 0, labels, LABEL_SIZE, 0, 1, 0)
    section(o, table, 5, STACK, 1, 0, labels + LABEL_SIZE, 0, 0, 1, 0)
    return table + 384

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

def section_names(o:mutbuf, at:u64) -> u64:
'''


def generate(root):
    sys.path[:0] = [str(root / 'experiments/hia_a64_self'), str(root)]
    from author import source
    enc = dict(mov=0x89, add=1, sub=0x29, mul=0xaf, xor=0x31, cmp=0x39,
               clt=0x42, cge=0x43, ceq=0x44, cne=0x45, cle=0x46, cgt=0x47)
    enc.update({"and":0x21,"ior":0x09})
    text = BODY
    for name, opcode in enc.items():
        text += f'    if token == {name.upper()}:\n        return {opcode}\n'
    text += '    return 0\n'+CONTAINER
    labels = dict(TEXT=".text", SYMTAB=".symtab", STRTAB=".strtab",
                  SHSTRTAB=".shstrtab", STACK=".note.GNU-stack")
    raw = ('\0'+'\0'.join(labels.values())+'\0').encode()
    values = {k:raw.index(v.encode()+b'\0') for k,v in labels.items()}
    values.update(HEADER=int.from_bytes(b'HIAREG01','little'),BAD=4294967295,LABEL_SIZE=len(raw))
    for name in (*enc,"lit","inv","ret"):
        values[name.upper()] = int.from_bytes(name.encode(),'little')
    for i in range(0,len(raw),8):
        text += f'    store_word(o, at + {i}, {int.from_bytes(raw[i:i+8],"little")})\n'
    text = re.sub(r'\b[A-Z_]+\b', lambda m:str(values.get(m[0],m[0])), text)
    return source(text=text+'    return 0\n',module='selfhost_exec')


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
