# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate a direct HIAREG01 Win64 assembler. Not required for building the command."""
from hashlib import sha256
from pathlib import Path
import sys

# R0..R8 map to EAX, ECX, EDX, R8D, R9D, R10D, R11D, EDI, ESI.
# Only the operation lines are scanned. The full parser still validates every byte.
START=r'''    saved = 0
    scan = i
    while scan + 1 < n:
        if byte(s, scan) == 114:
            reg_ch = byte(s, scan + 1)
            if reg_ch == 55 or reg_ch == 56:
                saved = 1
        scan = scan + 1
    start = 64
    if saved != 0:
        start = 144
    pc = start
    if saved != 0:
        # push rdi, push rsi, sub rsp,8
        store_word(o, pc, 0x08ec83485657)
        pc = pc + 6
    # Skip the caller's return PC and 32-byte home area.
    if count >= 5:
        store_word(o, pc, 0x24548b44 | ((40 + saved * 24) << 32))
        pc = pc + 5
    if count == 6:
        store_word(o, pc, 0x245c8b44 | ((48 + saved * 24) << 32))
        pc = pc + 5'''

FINISH=r'''            if saved != 0:
                # add rsp,8, pop rsi, pop rdi
                store_word(o, pc, 0x5f5e08c48348)
                pc = pc + 6
            store(o, pc, 195)
            return coff(s, o, size, start, pc + 1, saved)'''

COFF=r'''
def coff(s:readbuf, o:mutbuf, size:u64, start:u64, end:u64, saved:u64) -> u32:
    # 128 six-byte instructions plus at most 16 entry and 7 exit bytes.
    if end <= start or end > start + 791:
        return BAD
    extent = end - start
    section(o, 20, 0x747865742e, start, extent, 0, 0, 0x60500020)
    symbols = (end + 3) & 0xfffffffffffffffc
    if saved != 0:
        xdata = symbols
        pdata = xdata + 12
        fix = pdata + 12
        symbols = fix + 30
        section(o, 60, 0x61746164782e, xdata, 12, 0, 0, 0x40300040)
        section(o, 100, 0x61746164702e, pdata, 12, fix, 3, 0x40300040)
        # UNWIND_INFO v1: prologue 6, 3 slots, no frame pointer.
        # End offsets 6,2,1 describe ALLOC_SMALL 8, PUSH_NONVOL RSI and RDI.
        store_word(o, xdata, 0x6002020600030601)
        store_word(o, xdata + 8, 0x7001)
        # Runtime function (fn, fn + extent, unwind). ADDR32NB relocations.
        store_word(o, pdata + 4, extent)
        relocate(o, fix, 0, 0)
        relocate(o, fix + 10, 4, 0)
        relocate(o, fix + 20, 8, 1)
    store_word(o, 0, 0x8664 | ((1 + saved * 2) << 16))
    store_word(o, 8, symbols | ((1 + saved) << 32))
    table = symbols + 18 * (1 + saved)
    target = symbols
    string_size = 4
    if size > 8:
        store_word(o, symbols, 4 << 32)
        target = table + 4
        string_size = size + 5
    store_word(o, table, string_size)
    i = 0
    while i < size:
        store(o, target + i, byte(s, 11 + i))
        i = i + 1
    # External function at offset 0 of section 1.
    store_word(o, symbols + 8, (1 << 32) | (32 << 48))
    store(o, symbols + 16, 2)
    if saved != 0:
        # Static local label at offset 0 of section 2.
        store_word(o, symbols + 18, 0x415441445755)
        store_word(o, symbols + 26, 2 << 32)
        store(o, symbols + 34, 3)
    return table + string_size

def section(o:mutbuf, at:u64, name:u64, offset:u64, size:u64, reloc:u64, count:u64, flags:u64) -> u64:
    store_word(o, at, name)
    store_word(o, at + 16, size | (offset << 32))
    store_word(o, at + 24, reloc)
    store_word(o, at + 32, count | (flags << 32))
    return 0

def relocate(o:mutbuf, at:u64, offset:u64, symbol:u64) -> u64:
    store_word(o, at, offset | (symbol << 32))
    store(o, at + 8, 3)
    return 0
'''


def generate(root):
    path=root/"experiments/hia_register_x64/generate.py"
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!="ded0f73cfbfc06816cc79c71fd62b991835d9f1eaaad8da654d2f2e3a5d77d0a":
        raise ValueError("unexpected HIAREG01 generator")
    text=raw.decode()
    # Retain the original parser, virtual liveness, flag checks, register
    # encoder and instruction lookup. Replace only ABI and object details.
    text=text[:text.index("CONTAINER =")] + text[text.index("def generate(root):"):]
    text=text[:text.index("    labels =")]+"    values = dict(HEADER=int.from_bytes(b'HIAREG01','little'),BAD=4294967295)\n"+text[text.index('    for name in (*enc,'):]
    text=text[:text.index("    for i in range(0,len(raw)")] + text[text.index("    text = re.sub"):]
    for old,new in (("    pc = 64",START),
                    ("            store(o, pc, 195)\n            return wrap(s, o, size, pc + 1)",FINISH),
                    ("0xba9812670","0x67ba98210"),
                    ("text=text+'    return 0\\n'","text=text")):
        if text.count(old)!=1:
            raise ValueError("HIAREG01 generator drift")
        text=text.replace(old,new)
    ns=dict(__name__="win64_registers",CONTAINER=COFF)
    exec(compile(text,str(path),"exec"),ns)
    return ns["generate"](root)


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
