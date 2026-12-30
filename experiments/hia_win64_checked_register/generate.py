# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the Win64 checker, sharing the pinned x86 register transitions.
No producer, register plans or fixture bytes are used here.
"""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


COFF = r'''
def section(s:readbuf, pos:u64, tag:u64, length_field:u64, address:u64, fixups:u64, flags:u64) -> u64:
    if load_word(s, pos) != tag or load_word(s, pos + 8) != 0:
        return 0
    if load_word(s, pos + 16) != length_field or load_word(s, pos + 24) != address:
        return 0
    if load_word(s, pos + 32) != fixups | (flags << 32):
        return 0
    return 1

def frame_data(s:readbuf, at:u64, size:u64) -> u64:
    # Version 1, six-byte prologue, three unwind codes, no handler.
    if load_word(s, at) != 0x6002020600030601 or load_word(s, at + 8) != 0x7001:
        return 0
    # begin=0 (above), end=size, unwind addend=0
    if load_word(s, at + 16) != size:
        return 0
    # Three 10-byte IMAGE_REL_AMD64_ADDR32NB records.
    i = 0
    while i < 3:
        p = at + 24 + i * 10
        entry = i * 4
        if i == 2:
            entry = entry | (1 << 32)
        if load_word(s, p) != entry or byte(s, p + 8) != 3 or byte(s, p + 9) != 0:
            return 0
        i = i + 1
    return 1

def symbols(s:readbuf, pos:u64, public:u64, frame:u64, end:u64) -> u64:
    table = pos + 18 + frame * 18
    if load_word(s, pos + 8) != 0x0020000100000000 or byte(s, pos + 16) != 2 or byte(s, pos + 17) != 0:
        return 0
    if frame != 0:
        if load_word(s, pos + 18) != 0x415441445755 or load_word(s, pos + 26) != (2 << 32):
            return 0
        if byte(s, pos + 34) != 3 or byte(s, pos + 35) != 0:
            return 0
    text = pos
    if public > 8:
        if load_word(s, pos) != (4 << 32) or byte(s, end - 1) != 0:
            return 0
        text = table + 4
    else:
        if zero(s, pos + public, pos + 8) == 0:
            return 0
    if byte(s, table) != end - table or zero(s, table + 1, table + 4) == 0:
        return 0
    i = 0
    while i < public:
        if byte(s, text + i) != byte(s, 11 + i):
            return 0
        i = i + 1
    return 1

def layout(s:readbuf, base:u64, n:u64, public:u64) -> u64:
    # Only a separately bounded code length selects offsets within the object.
    header = load_word(s, base)
    frame = 0
    if header == 0x38664:
        frame = 1
    elif header != 0x18664:
        return 0
    code = load_word(s, base + 36) & 0xffffffff
    if code < 3 or code > 791:
        return 0
    head = 64 + frame * 80
    aligned = ((head + code + 3) >> 2) << 2
    table = aligned + frame * 54
    total = table + 22 + frame * 18
    if public > 8:
        total = total + public + 1
    if n != total:
        return 0
    if load_word(s, base + 8) != table | ((frame + 1) << 32):
        return 0
    if zero(s, base + 16, base + 20) == 0 or zero(s, base + head - 4, base + head) == 0:
        return 0
    if section(s, base + 20, 0x747865742e, code | (head << 32), 0, 0, 0x60500020) == 0:
        return 0
    if zero(s, base + head + code, base + aligned) == 0:
        return 0
    if frame != 0:
        if section(s, base + 60, 0x61746164782e, 12 | (aligned << 32), 0, 0, 0x40300040) == 0:
            return 0
        if section(s, base + 100, 0x61746164702e, 12 | ((aligned + 12) << 32), aligned + 24, 3, 0x40300040) == 0:
            return 0
        if frame_data(s, base + aligned, code) == 0:
            return 0
    if symbols(s, base + table, public, frame, base + n) == 0:
        return 0
    return code | (frame << 16)

def initial(arity:u64) -> u64:
    # ECX, EDX, R8D, R9D. Checked stack loads define R10D and R11D.
    ready = 2
    if arity >= 2:
        ready = ready | 4
    if arity >= 3:
        ready = ready | 256
    if arity >= 4:
        ready = ready | 512
    if arity >= 5:
        ready = ready | 1024
    if arity >= 6:
        ready = ready | 2048
    return ready

def function_body(s:readbuf, start:u64, size:u64, arity:u64, frame:u64) -> u64:
    stack = 0
    if arity > 4:
        stack = arity - 4
    if size < 3 + 12 * frame + 5 * stack:
        return 0
    pc = start
    end = start + size
    if frame != 0:
        if (load_word(s, pc) & 0xffffffffffff) != 0x08ec83485657:
            return 0
        if (load_word(s, end - 7) & 0xffffffffffffff) != 0xc35f5e08c48348:
            return 0
        pc = pc + 6
        end = end - 7
    else:
        if byte(s, end - 1) != 195:
            return 0
        end = end - 1
    index = 0
    while index < stack:
        disp = 40 + 24 * frame + 8 * index
        expected = 0x24548b44 + (index << 19) + (disp << 32)
        if (load_word(s, pc) & 0xffffffffff) != expected:
            return 0
        pc = pc + 5
        index = index + 1
    state = walk(s, pc, end, arity)
    if (state & 1) == 0:
        return 0
    # Neither EDI nor ESI is defined on entry. A first use must initialize
    # a register, and the ready mask never loses bits.
    if (state & 192) == 0:
        if frame != 0:
            return 0
    elif frame == 0:
        return 0
    return state + ((1 + stack + 6 * frame) << 24)
'''


def generate(root):
    path=root/"experiments/hia_checked_register/generate.py"
    if sha256(path.read_bytes()).hexdigest()!="0ca693ffb5d25e72fe266e6e2238f0fb305bec3f6d48afbc95915a6f1f12b8d3":
        raise ValueError("unexpected x86-64 checker")
    x64=runpy.run_path(str(path))
    body=x64["BODY"]
    outer=body[:body.index("\ndef section(")]
    outer=outer.replace("n < 573 or n > 1675","n < 103 or n > 1169")
    outer=outer.replace("extent < 560 or extent > 1600","extent < 90 or extent > 1094")
    outer=outer.replace("    result = walk(s, start + 64, start + 64 + size, arity)",
                        "    frame = size >> 16\n    size = size & 65535\n"
                        "    result = function_body(s, start + 64 + 80 * frame, size, arity, frame)")
    # Walk only the register-only interval. The wrapper validates the entire ABI
    # suffix and accounts for its instructions, including RET.
    tail=body[body.index("\ndef transition("):]
    tail=tail[:tail.index("        if op == 0xc3:")]+tail[tail.index("        if count == 128:"):]
    tail=tail[:tail.rindex("    return 0")]+"    return (count << 24) | state\n"
    build=x64["generate"]
    build.__globals__["BODY"]=outer+COFF+tail
    return build(root)


if __name__=="__main__":
    if len(sys.argv)!=2 or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("python -IB generate.py ROOT")
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
