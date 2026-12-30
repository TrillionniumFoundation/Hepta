# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA validator. This program neither imports nor invokes the register assembler."""
from hashlib import sha256
from pathlib import Path
import sys

BODY = r'''
def check(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 573 or n > 1675:
        return INVALID
    if load_word(s, 0) != 0x3130474552414948 or byte(s, 8) != 32 or byte(s, 10) != 32:
        return INVALID
    a = byte(s, 9)
    if a < 49 or a > 54:
        return INVALID
    arity = a - 48
    i = 11
    while i < 74 and byte(s, i) != 10:
        ch = byte(s, i)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 11 or (ch != 95 and (ch < 48 or ch > 57)):
                return INVALID
        i = i + 1
    if i == 11 or byte(s, i) != 10:
        return INVALID
    start = i + 1
    extent = n - start
    if extent < 560 or extent > 1600:
        return INVALID
    size = layout(s, start, extent, i - 11)
    if size == 0:
        return INVALID
    result = walk(s, start + 64, start + 64 + size, arity)
    if result == 0:
        return INVALID
    if length(o) < 64 + extent:
        return NO_SPACE
    store_word(o, 0, 0x3130524b4f414948)
    store_word(o, 8, arity)
    store_word(o, 16, i - 11)
    store_word(o, 24, extent)
    store_word(o, 32, size)
    store_word(o, 40, result >> 24)
    store_word(o, 48, result & 65535)
    store_word(o, 56, (result >> 16) & 255)
    k = 0
    while k < extent:
        store(o, 64 + k, byte(s, start + k))
        k = k + 1
    return 64 + extent

def zero(s:readbuf, pos:u64, stop:u64) -> u64:
    while pos < stop:
        if byte(s, pos) != 0:
            return 0
        pos = pos + 1
    return 1

def section(s:readbuf, pos:u64, tag:u64, flags:u64, offset:u64, extent:u64, link:u64, align:u64, stride:u64) -> u64:
    if load_word(s, pos) != tag or load_word(s, pos + 8) != flags:
        return 0
    if load_word(s, pos + 16) != 0 or load_word(s, pos + 24) != offset:
        return 0
    if load_word(s, pos + 32) != extent or load_word(s, pos + 40) != link:
        return 0
    if load_word(s, pos + 48) != align or load_word(s, pos + 56) != stride:
        return 0
    return 1

def layout(s:readbuf, base:u64, n:u64, public:u64) -> u64:
    # Derive positions from the admitted extent and text length. Never dereference a file-provided pointer.
    table = n - 384
    p = base + table
    code = load_word(s, p + 96)
    if code == 0 or code > 769:
        return 0
    syms = ((71 + code) >> 3) << 3
    strings = syms + 72
    labels = strings + public + 2
    final = labels + 49
    if ((final + 7) >> 3) != (table >> 3) or (table & 7) != 0:
        return 0
    if load_word(s, base) != 0x00010102464c457f or load_word(s, base + 8) != 0:
        return 0
    if load_word(s, base + 16) != 0x00000001003e0001 or load_word(s, base + 24) != 0:
        return 0
    if load_word(s, base + 32) != 0 or load_word(s, base + 40) != table:
        return 0
    if load_word(s, base + 48) != 0x0000004000000000 or load_word(s, base + 56) != 0x0004000600400000:
        return 0
    t = base + syms
    if zero(s, base + 64 + code, t + 24) == 0:
        return 0
    if load_word(s, t + 24) != 0x0001000300000000 or zero(s, t + 32, t + 48) == 0:
        return 0
    if load_word(s, t + 48) != 0x0001001200000001 or load_word(s, t + 56) != 0 or load_word(s, t + 64) != code:
        return 0
    if byte(s, base + strings) != 0 or byte(s, base + labels - 1) != 0:
        return 0
    j = 0
    while j < public:
        if byte(s, 11 + j) != byte(s, base + strings + 1 + j):
            return 0
        j = j + 1
    l = base + labels
    if load_word(s, l) != 0x2e00747865742e00 or load_word(s, l + 8) != 0x2e006261746d7973:
        return 0
    if load_word(s, l + 16) != 0x2e00626174727473 or load_word(s, l + 24) != 0x6261747274736873:
        return 0
    if load_word(s, l + 32) != 0x472e65746f6e2e00 or load_word(s, l + 40) != 0x6b636174732d554e:
        return 0
    if zero(s, l + 48, p + 64) == 0:
        return 0
    if section(s, p + 64, 0x100000001, 6, 64, code, 0, 16, 0) == 0:
        return 0
    if section(s, p + 128, 0x200000007, 0, syms, 72, 0x200000003, 8, 24) == 0:
        return 0
    if section(s, p + 192, 0x30000000f, 0, strings, public + 2, 0, 1, 0) == 0:
        return 0
    if section(s, p + 256, 0x300000017, 0, labels, 49, 0, 1, 0) == 0:
        return 0
    if section(s, p + 320, 0x100000021, 0, final, 0, 0, 1, 0) == 0:
        return 0
    return code

def initial(arity:u64) -> u64:
    # SysV: edi, esi, edx, ecx, r8d, r9d. Bit positions are *physical* register numbers.
    ready = 128
    if arity >= 2:
        ready = ready | 64
    if arity >= 3:
        ready = ready | 4
    if arity >= 4:
        ready = ready | 2
    if arity >= 5:
        ready = ready | 256
    if arity >= 6:
        ready = ready | 512
    return ready

def transition(state:u64, opcode:u64, rex:u64, operands:u64) -> u64:
    # Except for mov and lit, all register operands must already be readable.
    if operands < 192:
        return 0
    r = ((operands >> 3) & 7) | ((rex & 4) << 1)
    m = (operands & 7) | ((rex & 1) << 3)
    registers = state & 65535
    dst = 1 << m
    if opcode == 0xf7:
        if r != 2 or (registers & dst) == 0:
            return 0
        return state
    if (registers & (1 << r)) == 0:
        return 0
    if opcode == 0x89:
        if (0xfc7 & dst) == 0:
            return 0
        return state | dst
    if (registers & dst) == 0:
        return 0
    # Upper byte of the state records the admissible unsigned conditions.
    if opcode == 0x39 or opcode == 0x29:
        return registers | 0x20000
    if opcode == 1:
        return registers | 0x10000
    if opcode == 0x21 or opcode == 9 or opcode == 0x31 or opcode == 0x1af:
        return registers
    if opcode >= 0x142 and opcode <= 0x147:
        flags = state >> 16
        if flags == 2 or (flags == 1 and opcode <= 0x143):
            return state
    return 0

def walk(s:readbuf, pc:u64, end:u64, arity:u64) -> u64:
    state = initial(arity)
    count = 0
    while pc < end:
        op = byte(s, pc)
        pc = pc + 1
        if op == 0xc3:
            if pc != end or (state & 1) == 0:
                return 0
            return ((count + 1) << 24) | state
        if count == 128:
            return 0
        count = count + 1
        rex = 0
        if op == 0x41 or op == 0x44 or op == 0x45:
            if pc == end:
                return 0
            rex = op
            op = byte(s, pc)
            pc = pc + 1
        if op >= 0xb8 and op <= 0xbf:
            if (rex & 4) != 0 or pc + 4 > end:
                return 0
            target = (op & 7) | ((rex & 1) << 3)
            bit = 1 << target
            if (bit & 0xfc7) == 0:
                return 0
            state = state | bit
            pc = pc + 4
        else:
            if op == 15:
                if pc == end:
                    return 0
                op = 256 + byte(s, pc)
                pc = pc + 1
            if pc == end:
                return 0
            state = transition(state, op, rex, byte(s, pc))
            if state == 0:
                return 0
            pc = pc + 1
    return 0
'''


def generate(root):
    for name, pin in (("experiments/hia_a64_self/author.py","c87bb61c552615b968aa9bdf181ec220c373f24f7ccc0e9458cab9e85c745788"),
                      ("tools/generate_hia_selfhost.py","46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce")):
        if sha256((root/name).read_bytes()).hexdigest() != pin:
            raise ValueError("unexpected author helper")
    sys.path[:0] = [str(root/"experiments/hia_a64_self"),str(root)]
    from author import source
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    raw = source(text=BODY,module="selfhost_exec")
    if render_assembly(assemble_program(raw)).encode()!=raw:
        raise ValueError("Core round trip")
    return raw


if __name__=="__main__":
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("python3 -IB generate.py HEPTA_ROOT")
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
