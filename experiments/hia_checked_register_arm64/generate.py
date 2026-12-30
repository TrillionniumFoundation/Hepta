# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA validator. This program neither imports nor invokes the register assembler."""
from hashlib import sha256
from pathlib import Path
import sys

BODY = r'''
def check(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 613 or n > 1771:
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
    if extent < 600 or extent > 1696:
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
    store_word(o, 40, size >> 2)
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
    if code < 12 or code > 1032 or (code & 3) != 0:
        return 0
    syms = ((71 + code) >> 3) << 3
    strings = syms + 96
    labels = strings + public + 5
    final = labels + 49
    if ((final + 7) >> 3) != (table >> 3) or (table & 7) != 0:
        return 0
    if load_word(s, base) != 0x00010102464c457f or load_word(s, base + 8) != 0:
        return 0
    if load_word(s, base + 16) != 0x0000000100b70001 or load_word(s, base + 24) != 0:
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
    if load_word(s, t + 48) != 0x0001000000000001 or zero(s, t + 56, t + 72) == 0:
        return 0
    if load_word(s, t + 72) != 0x0001001200000004 or load_word(s, t + 80) != 0 or load_word(s, t + 88) != code:
        return 0
    if (load_word(s, base + strings) & 0xffffffff) != 0x782400 or byte(s, base + labels - 1) != 0:
        return 0
    j = 0
    while j < public:
        if byte(s, 11 + j) != byte(s, base + strings + 4 + j):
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
    if section(s, p + 128, 0x200000007, 0, syms, 96, 0x300000003, 8, 24) == 0:
        return 0
    if section(s, p + 192, 0x30000000f, 0, strings, public + 5, 0, 1, 0) == 0:
        return 0
    if section(s, p + 256, 0x300000017, 0, labels, 49, 0, 1, 0) == 0:
        return 0
    if section(s, p + 320, 0x100000021, 0, final, 0, 0, 1, 0) == 0:
        return 0
    return code

def initial(arity:u64) -> u64:
    # AAPCS64 puts the explicit u32 arguments in W0 through W5.
    return (1 << arity) - 1

def transition(state:u64, inst:u64) -> u64:
    dst = 1 << (inst & 31)
    left = 1 << ((inst >> 5) & 31)
    right = 1 << ((inst >> 16) & 31)
    regs = state & 65535
    flags = state >> 16
    imm = inst & 0xffc00000
    if imm == 0x12800000 or imm == 0x52800000:
        if (dst & 0xe3f) == 0:
            return 0
        return state | dst
    if (regs & right) == 0:
        return 0
    op = inst & 0xffe0fc00
    if op == 0x2a000000 and left == 0x80000000:
        if (dst & 0xe3f) == 0:
            return 0
        return state | dst
    if op == 0x2a200000:
        if left == 0x80000000 and right == dst:
            return state
        return 0
    if (regs & left) == 0:
        return 0
    if (inst & 0xffe00c00) == 0x1a800000:
        if dst != right:
            return 0
        cond = (inst >> 12) & 15
        if flags == 1 and (cond == 2 or cond == 3):
            return state
        if flags == 2 and (cond <= 3 or cond == 8 or cond == 9):
            return state
        return 0
    if op == 0x6b000000 and dst == 0x80000000:
        return regs | 0x20000
    if left != dst:
        return 0
    if op == 0x6b000000:
        return regs | 0x20000
    if op == 0x2b000000:
        return regs | 0x10000
    if op == 0x0a000000 or op == 0x2a000000 or op == 0x4a000000 or op == 0x1b007c00:
        return regs
    return 0

def walk(s:readbuf, pc:u64, end:u64, arity:u64) -> u64:
    state = initial(arity)
    count = 0
    while pc < end:
        if pc + 8 > end:
            return 0
        pair = load_word(s, pc)
        if pc + 8 == end:
            # MOV W0,W9 followed by exactly RET X30.
            if pair != 0xd65f03c02a0903e0 or (state & 512) == 0:
                return 0
            return state
        if count == 128:
            return 0
        inst = pair & 0xffffffff
        state = transition(state, inst)
        if state == 0:
            return 0
        count = count + 1
        pc = pc + 4
        # MOVZ + MOVK of the same target encodes one logical constant.
        if (inst & 0xffe00000) == 0x52800000 and ((pair >> 32) & 0xffe0001f) == (0x72a00000 | (inst & 31)):
            pc = pc + 4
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
