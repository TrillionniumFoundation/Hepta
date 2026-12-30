"""Maintain the typed source of a standalone, exact-family HIA emitter.

This authoring step uses the p1 source template. The resulting native.hepta
can be assembled by hia-all alone and reads each requested program on stdin.
"""
from pathlib import Path
import re
import runpy
import sys

PROGRAM = r'''
def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 12 or length(s) > 4096 or length(o) < 2048 or length(w) < 4096:
        return INVALID
    target = load_word(s, 0)
    if target != X86 and target != ARM and target != ANDROID and target != MAC and target != IOS:
        return INVALID
    pos = match_a(s, w, 8)
    cursor = pos
    needle = 0
    while cursor < length(s) and byte(s, cursor) >= 48 and byte(s, cursor) <= 57:
        needle = (needle * 10 + (byte(s, cursor) - 48)) & 255
        cursor = cursor + 1
    pos = decimal(s, pos, needle * 0x0101010101010101)
    pos = match_b(s, w, pos)
    pos = decimal(s, pos, needle)
    pos = match_c(s, w, pos)
    if pos != length(s):
        return INVALID
    fill_range(o, 0, 2048, 0)
    if target == X86:
        end = sse(o, 64, needle)
        return elf(o, end, 62)
    if target == MAC or target == IOS:
        end = neon(o, 320, needle)
        if target == MAC:
            return macho(o, end, 1, 13)
        return macho(o, end, 2, 16)
    end = neon(o, 64, needle)
    return elf(o, end, 183)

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

def emit(o:mutbuf, pc:u64, n:u64, value:u64) -> u64:
    i = 0
    while i < n:
        store(o, pc + i, (value >> (i * 8)) & 255)
        i = i + 1
    return pc + n

def jump(o:mutbuf, branch:u64, target:u64, opcode:u64) -> u64:
    delta = ((2097152 + target - branch) >> 2) & 524287
    return emit(o, branch, 4, opcode | (delta << 5))

def error(o:mutbuf, pc:u64, code:u64) -> u64:
    pc = emit(o, pc, 4, 0xd2c00000 | (code << 5))
    arm(0xd65f03c0)
    return pc

def neon(o:mutbuf, start:u64, needle:u64) -> u64:
    pc = start
    # Unsigned length, empty, null, wrapping end. No input is read before admission.
    arm(0xd29fffe3)
    arm(0xeb03003f)
    arm(0x54000069)
    pc = error(o, pc, 1)
    arm(0xb5000061)
    arm(0xd2800000)
    arm(0xd65f03c0)
    arm(0xb5000060)
    pc = error(o, pc, 2)
    arm(0xab010003)
    arm(0x54000063)
    pc = error(o, pc, 3)
    # w2 = packed count, w6 = byte also used by the tail.
    arm(0x52800002)
    pc = emit(o, pc, 4, 0x52800006 | (needle << 5))
    arm(0xf100403f)
    skip = pc
    pc = pc + 4
    arm(0x4e010cc1)
    arm(0x4f06e402)
    top = pc
    # LDR Q0 post-index, CMEQ, signed CMGE against -64, masks to bits.
    arm(0x3cc10400)
    arm(0x6e218c03)
    arm(0x4e223c04)
    arm(0x6f090463)
    arm(0x6f090484)
    # ADDV two byte counts, UMOV, packed scalar accumulation.
    arm(0x4e31b863)
    arm(0x4e31b884)
    arm(0x0e013c63)
    arm(0x0e013c84)
    arm(0x0b030042)
    arm(0x0b044042)
    arm(0xd1004021)
    arm(0xf100403f)
    pc = jump(o, pc, top, 0x54000002)
    jump(o, skip, pc, 0x54000003)
    empty = pc
    pc = pc + 4
    tail = pc
    # Load only the remaining 0..15 bytes, one at a time.
    arm(0x38401403)
    arm(0x6b06007f)
    arm(0x1a821442)
    arm(0x121a0463)
    arm(0x7102007f)
    arm(0x1a9f07e4)
    arm(0x0b044042)
    arm(0xf1000421)
    pc = jump(o, pc, tail, 0x54000001)
    jump(o, empty, pc, 0xb4000001)
    arm(0x2a0203e0)
    arm(0xd65f03c0)
    return pc

def fail(o:mutbuf, pc:u64, code:u64) -> u64:
    ins("b8")
    pc = emit(o, pc, 4, code)
    ins("48 c1 e0 20 c3")
    return pc

def sse(o:mutbuf, start:u64, needle:u64) -> u64:
    pc = start
    ins("48 81 fe ff ff 00 00")
    ins("76 0a")
    pc = fail(o, pc, 1)
    ins("31 c0 48 85 f6 75 01 c3")
    ins("48 85 ff 75 0a")
    pc = fail(o, pc, 2)
    ins("48 89 f9 48 01 f1 73 0a")
    pc = fail(o, pc, 3)
    ins("83 fe 10 72 00")
    skip = pc
    ins("66 0f ef c0")
    ins("ba")
    pc = emit(o, pc, 4, needle * 0x01010101)
    ins("66 0f 6e ca")
    ins("66 0f 70 c9 00")
    ins("ba bf bf bf bf")
    ins("66 0f 6e d2")
    ins("66 0f 70 d2 00")
    ins("66 0f ef db")
    ins("66 0f ef e4")
    top = pc
    # MOVDQU, PCMPEQB and signed PCMPGTB against -65.
    ins("f3 0f 6f 2f")
    ins("66 0f 6f f5")
    ins("66 0f 74 e9")
    ins("66 0f 64 f2")
    # PSUBB turns masks into 0/1. PSADBW reduces each half.
    ins("66 0f 6f f8")
    ins("66 0f f8 fd")
    ins("66 0f f6 f8")
    ins("66 0f d4 df")
    ins("66 0f 6f f8")
    ins("66 0f f8 fe")
    ins("66 0f f6 f8")
    ins("66 0f d4 e7")
    ins("48 83 c7 10")
    ins("83 ee 10 83 fe 10 73")
    pc = emit(o, pc, 1, 256 + top - pc - 1)
    ins("66 0f 73 f4 10")
    ins("66 0f eb dc")
    ins("66 0f 6f eb")
    ins("66 0f 73 dd 08")
    ins("66 0f d4 dd")
    ins("66 0f 7e d8")
    store(o, skip - 1, pc - skip)
    ins("85 f6 74 00")
    tail = pc
    ins("0f b6 0f 31 d2 80 f9")
    pc = emit(o, pc, 1, needle)
    ins("0f 94 c2 01 d0")
    ins("81 e1 c0 00 00 00")
    ins("81 f9 80 00 00 00")
    ins("0f 95 c2 c1 e2 10 01 d0")
    ins("48 ff c7 ff ce 75")
    pc = emit(o, pc, 1, 256 + tail - pc - 1)
    store(o, tail - 1, pc - tail)
    ins("c3")
    return pc

def elf(o:mutbuf, end:u64, machine:u64) -> u32:
    size = end - 64
    symbols = (end + 7) & 0xfffffffffffffff8
    strings = symbols + 96
    names = strings + 9
    sections(o, names)
    table = (names + NAMES_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (machine << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (7 << 32) | (5 << 48))
    store_word(o, symbols + 24, (3 << 32) | (1 << 48))
    store_word(o, symbols + 48, 1 | (1 << 48))
    store_word(o, symbols + 72, 4 | (18 << 32) | (1 << 48))
    store_word(o, symbols + 88, size)
    if machine == 183:
        store_word(o, strings, ARM_NAMES)
    else:
        store_word(o, strings, X86_NAMES)
    section(o, table, 1, TEXT, 1, 6, 64, size, 0, 16, 0)
    section(o, table, 2, RELA, 4, 0, symbols, 0, 3 | (1 << 32), 8, 24)
    section(o, table, 3, SYMTAB, 2, 0, symbols, 96, 4 | (3 << 32), 8, 24)
    section(o, table, 4, STRTAB, 3, 0, strings, 9, 0, 1, 0)
    section(o, table, 5, SHSTRTAB, 3, 0, names, NAMES_SIZE, 0, 1, 0)
    section(o, table, 6, STACK, 1, 0, names + NAMES_SIZE, 0, 0, 1, 0)
    return table + 448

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

def macho(o:mutbuf, end:u64, platform:u64, minimum:u64) -> u32:
    size = end - 320
    symbols = (end + 7) & 0xfffffffffffffff8
    strings = symbols + 16
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, size)
    store_word(o, 72, 320)
    store_word(o, 80, size)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, APPLE_TEXT)
    store_word(o, 120, APPLE_SEG)
    store_word(o, 144, size)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 160, symbols)
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    store_word(o, 192, platform | (minimum << 48))
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 216, symbols | (1 << 32))
    store_word(o, 224, strings | (7 << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 248, 1 << 32)
    store_word(o, 256, 1)
    store_word(o, symbols, 1 | (15 << 32) | (1 << 40))
    store_word(o, strings, APPLE_NAMES)
    return strings + 7
'''


def store(blob, dest, at):
    return "".join(f"    store_word({dest}, {at} + {i}, {int.from_bytes(blob[i:i+8], 'little')})\n"
                   for i in range(0, len(blob), 8))


def generate(root, scan):
    sys.path[:0] = [str(root / "experiments/hia_a64_self"), str(root)]
    from author import source
    candidate = runpy.run_path(str(scan / "propose.py"))["candidate"]
    a, rest = candidate(1).split("723401728380766730")
    b, c = rest.split("newline:u8 = const 10")
    text = PROGRAM
    for name, part in zip("abc", [a, b+"newline:u8 = const ", c]):
        data = part.encode("ascii")
        if not 1 <= len(data) <= 4088:
            raise ValueError("template extent")
        text += f"\ndef match_{name}(s:readbuf, w:mutbuf, pos:u64) -> u64:\n"
        text += store(data, "w", "0") + f"    return matches(s, w, pos, {len(data)})\n"
    labels = dict(TEXT=".text", RELA=".rela.text", SYMTAB=".symtab", STRTAB=".strtab",
                  SHSTRTAB=".shstrtab", STACK=".note.GNU-stack")
    names = ("\0" + "\0".join(labels.values()) + "\0").encode()
    text += "\ndef sections(o:mutbuf, at:u64) -> u64:\n" + store(names, "o", "at") + "    return 0\n"
    values = {k: names.index(v.encode()+b"\0") for k, v in labels.items()}
    values["NAMES_SIZE"] = len(names)
    strings = dict(X86=b"x86_64g\n", ARM=b"linux64\n", ANDROID=b"android\n", MAC=b"macos13\n",
                   IOS=b"ios16.0\n", ARM_NAMES=b"\0$x\0both", X86_NAMES=b"\0.L\0both",
                   APPLE_NAMES=b"\0_both\0", APPLE_TEXT=b"__text", APPLE_SEG=b"__TEXT")
    values.update({k: int.from_bytes(v, "little") for k, v in strings.items()})

    def x64(m):
        op = bytes.fromhex(m[1])
        if not 1 <= len(op) <= 8:
            raise ValueError("opcode")
        return f"pc = emit(o, pc, {len(op)}, {int.from_bytes(op, 'little')})"

    text = re.sub(r'ins\("([0-9a-f ]+)"\)', x64, text)
    text = re.sub(r'arm\((0x[0-9a-f]{8})\)', r'pc = emit(o, pc, 4, \1)', text)
    text = re.sub(r'\b[A-Z][A-Z0-9_]*\b', lambda m: str(values.get(m[0], m[0])), text)
    return source(text=text, module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
