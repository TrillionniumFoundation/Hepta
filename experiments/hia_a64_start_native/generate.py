"""Author start.hepta with the same typed Builder as the HIA ARM64 compiler."""

import argparse
from pathlib import Path
import sys

# ABI and sentinel protocol from tools/android_arm64_scalar_observer.S.
# The encoder works from register operands, builds both sections in one
# pass, and records the relocation sites as it emits instructions.
SOURCE = r'''
def build(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 16 or load_word(s, 0) != REQUEST:
        return INVALID
    witness = load_word(s, 8)
    if witness != 0x2468 and witness != 0x2469:
        return INVALID
    if length(o) < 1416 or length(w) < 120:
        return NO_SPACE
    fill_range(o, 0, 1416, 0)
    fill_range(w, 0, 120, 0)
    start = 64
    leaf = entry(o, w, start)
    symbols = observer(o, w, leaf, witness)
    relocations = symbols + 7 * 24
    strings = relocations + 5 * 24
    table = (strings + STRING_SIZE + 7) & 0xfffffffffffffff8
    if table + 9 * 64 != 1416 or symbols & 7 != 0:
        return INVALID
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (183 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (9 << 32) | (1 << 48))
    names(o, strings)
    sym(o, symbols, 1, MAP, 0, 3, 0)
    sym(o, symbols, 2, MAP, 0, 5, 0)
    sym(o, symbols, 3, START, 18, 3, leaf - start)
    sym(o, symbols, 4, MAIN, 16, 0, 0)
    sym(o, symbols, 5, OBSERVE, 18, 5, symbols - leaf)
    sym(o, symbols, 6, CONTEXT, 16, 0, 0)
    i = 0
    while i < 120:
        store_word(o, relocations + i, load_word(w, i))
        i = i + 8
    section(o, table, 1, STRTAB, 3, 0, strings, STRING_SIZE, 0, 1, 0)
    section(o, table, 2, TEXT, 1, 6, start, 0, 0, 4, 0)
    section(o, table, 3, ENTRY_TEXT, 1, 6, start, leaf - start, 0, 16, 0)
    section(o, table, 4, ENTRY_RELA, 4, 64, relocations, 24, 8 | (3 << 32), 8, 24)
    section(o, table, 5, LEAF_TEXT, 1, 6, leaf, symbols - leaf, 0, 4, 0)
    section(o, table, 6, LEAF_RELA, 4, 64, relocations + 24, 96, 8 | (5 << 32), 8, 24)
    section(o, table, 7, STACK, 1, 0, symbols, 0, 0, 1, 0)
    section(o, table, 8, SYMTAB, 2, 0, symbols, 7 * 24, 1 | (3 << 32), 8, 24)
    return 1416

def entry(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = emit(o, start, move_reg(29, 31))
    pc = emit(o, pc, move_reg(30, 31))
    rela(w, 0, pc - start, 4, 283)
    pc = emit(o, pc, 0x94000000)
    pc = emit(o, pc, wide(0xd2800000, 8, 0, 94))
    pc = emit(o, pc, 0xd4000001)
    return emit(o, pc, 0xd4200000)

def observer(o:mutbuf, w:mutbuf, begin:u64, witness:u64) -> u64:
    pc = emit(o, begin, immediate(0xd1000000, 31, 31, 96))
    pc = pairs(o, pc, 0xa9000000, 31, 19, 0, 6)
    rela(w, 1, pc - begin, 6, 275)
    pc = emit(o, pc, 0x90000000 | 9)
    rela(w, 2, pc - begin, 6, 286)
    pc = emit(o, pc, memory(0xf9000000, 0, 9, 0))
    pc = emit(o, pc, immediate(0x91000000, 10, 31, 0))
    pc = emit(o, pc, memory(0xf9000000, 10, 0, 64))
    pc = emit(o, pc, memory(0xf9000000, 18, 0, 168))
    pc = emit(o, pc, move_reg(9, 0))
    reg = 19
    while reg < 30:
        pc = emit(o, pc, wide(0xd2800000, reg, 0, reg))
        pc = emit(o, pc, wide(0xf2800000, reg, 1, witness))
        pc = emit(o, pc, wide(0xf2800000, reg, 2, 0x9bdf))
        pc = emit(o, pc, wide(0xf2800000, reg, 3, 0x1357))
        reg = reg + 1
    pc = emit(o, pc, memory(0xf9400000, 16, 9, 0))
    pc = pairs(o, pc, 0xa9400000, 9, 0, 8, 3)
    pc = emit(o, pc, 0xd63f0000 | (16 << 5))
    rela(w, 3, pc - begin, 6, 275)
    pc = emit(o, pc, 0x90000000 | 9)
    rela(w, 4, pc - begin, 6, 286)
    pc = emit(o, pc, memory(0xf9400000, 9, 9, 0))
    pc = emit(o, pc, memory(0xf9000000, 0, 9, 56))
    pc = emit(o, pc, immediate(0x91000000, 10, 31, 0))
    pc = emit(o, pc, memory(0xf9000000, 10, 9, 72))
    pc = pairs(o, pc, 0xa9000000, 9, 19, 80, 5)
    pc = emit(o, pc, memory(0xf9000000, 29, 9, 160))
    pc = emit(o, pc, memory(0xf9000000, 18, 9, 176))
    pc = emit(o, pc, memory(0xf9400000, 10, 9, 64))
    pc = emit(o, pc, immediate(0x91000000, 31, 10, 0))
    pc = pairs(o, pc, 0xa9400000, 31, 19, 0, 6)
    pc = emit(o, pc, immediate(0x91000000, 31, 31, 96))
    return emit(o, pc, 0xd65f0000 | (30 << 5))

def emit(o:mutbuf, pc:u64, ins:u64) -> u64:
    store(o, pc, ins & 255)
    store(o, pc + 1, (ins >> 8) & 255)
    store(o, pc + 2, (ins >> 16) & 255)
    store(o, pc + 3, ins >> 24)
    return pc + 4

def immediate(base:u64, dest:u64, src:u64, value:u64) -> u64:
    return base | (value << 10) | (src << 5) | dest

def move_reg(dest:u64, src:u64) -> u64:
    return 0xaa000000 | (src << 16) | (31 << 5) | dest

def wide(base:u64, reg:u64, slot:u64, value:u64) -> u64:
    return base | (slot << 21) | (value << 5) | reg

def memory(base:u64, reg:u64, addr:u64, displacement:u64) -> u64:
    return immediate(base, reg, addr, displacement >> 3)

def pairs(o:mutbuf, pc:u64, base:u64, addr:u64, first:u64, displacement:u64, count:u64) -> u64:
    i = 0
    while i < count:
        reg = first + i * 2
        scale = (displacement >> 3) + i * 2
        pc = emit(o, pc, base | (scale << 15) | ((reg + 1) << 10) | (addr << 5) | reg)
        i = i + 1
    return pc

def rela(w:mutbuf, index:u64, offset:u64, symbol:u64, kind:u64) -> u64:
    store_word(w, index * 24, offset)
    store_word(w, index * 24 + 8, kind | (symbol << 32))
    return 0

def sym(o:mutbuf, at:u64, index:u64, name:u64, info:u64, section:u64, size:u64) -> u64:
    pos = at + index * 24
    store_word(o, pos, name | (info << 32) | (section << 48))
    store_word(o, pos + 16, size)
    return 0

def section(o:mutbuf, at:u64, index:u64, name:u64, kind:u64, flags:u64, begin:u64, extent:u64, links:u64, align:u64, stride:u64) -> u64:
    pos = at + index * 64
    store_word(o, pos, name | (kind << 32))
    store_word(o, pos + 8, flags)
    store_word(o, pos + 32, extent)
    store_word(o, pos + 24, begin)
    store_word(o, pos + 40, links)
    store_word(o, pos + 48, align)
    store_word(o, pos + 56, stride)
    return 0

def names(o:mutbuf, at:u64) -> u64:
'''


def generate(root):
    import re

    sys.path[:0] = [str(root / "experiments/hia_a64_self"), str(root)]
    from author import source

    names = {
        "MAP": "$x", "CONTEXT": "observer_context", "TEXT": ".text", "START": "_start",
        "ENTRY_RELA": ".rela.text.start", "MAIN": "observer_main", "STACK": ".note.GNU-stack",
        "LEAF_RELA": ".rela.text.observe_leaf", "STRTAB": ".strtab", "SYMTAB": ".symtab",
    }
    strings = ("\0" + "\0".join(names.values()) + "\0").encode()
    names.update(ENTRY_TEXT=".text.start", LEAF_TEXT=".text.observe_leaf", OBSERVE="observe_leaf")
    values = {k: strings.index(v.encode() + b"\0") for k, v in names.items()}
    values.update(REQUEST=int.from_bytes(b"HIA64ST1", "little"), STRING_SIZE=len(strings))
    program = re.sub(r"\b[A-Z_]+\b", lambda m: str(values.get(m[0], m[0])), SOURCE)
    for i in range(0, len(strings), 8):
        value = int.from_bytes(strings[i:i+8], "little")
        if value:
            program += f"    store_word(o, at + {i}, {value})\n"
    return source(text=program + "    return 0\n", module="native64_start")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    args = cli.parse_args()
    raw = generate(args.root.resolve(strict=True))
    sys.stdout.buffer.write(raw)
