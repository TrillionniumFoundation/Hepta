# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Separate Mach-O and instruction checks for the two frozen programs."""
import re
from struct import pack, pack_into, unpack_from

from merge import BRK, check, digest


def mach(code, symbol):
    check(symbol in ("_hia_entry", "_f0"), "symbol")
    n = len(code)
    sym = (320 + n + 7) & ~7
    strings = sym + 16
    names = (b"\0" + symbol.encode() + b"\0").ljust(8, b"\0")
    data = bytearray(strings + len(names))
    pack_into("<8I", data, 0, 0xfeedfacf, 0x100000c, 0, 1, 4, 280, 0, 0)
    pack_into("<II16s4Q4I", data, 32, 25, 152, b"", 0, n, 320, n, 7, 7, 1, 0)
    pack_into("<16s16sQQ8I", data, 104, b"__text", b"__TEXT", 0, n, 320, 4, sym, 0,
              0x80000400, 0, 0, 0)
    pack_into("<6I", data, 184, 50, 24, 1, 13 << 16, 0, 0)
    pack_into("<6I", data, 208, 2, 24, sym, 1, strings, len(names))
    pack_into("<8I", data, 232, 11, 80, 0, 0, 0, 1, 1, 0)
    data[320:320+n] = code
    pack_into("<IBBHQ", data, sym, 1, 15, 1, 0, 0)
    data[strings:] = names
    return bytes(data)


def no_svc(code):
    check(len(code) % 4 == 0, "word alignment")
    for offset in range(0, len(code), 4):
        check(unpack_from("<I", code, offset)[0] & 0xffe0001f != 0xd4000001, "Darwin SVC")


def guards(legacy, native):
    """Accept only identical A64 words or a complete fixed trap following B.cond +16."""
    check(len(legacy) == len(native) and len(native) % 4 == 0, "unchanged length")
    no_svc(native)
    changed = []
    i = 0
    while i < len(legacy):
        if legacy[i:i+4] == native[i:i+4]:
            i += 4
            continue
        check(i >= 4 and unpack_from("<I", legacy, i-4)[0] & 0xfffffff0 == 0x54000080, "guard")
        check(unpack_from("<III", legacy, i) == (0xd2800ac0, 0xd2800bc8, 0xd4000001), "exit_group")
        check(unpack_from("<III", native, i) == (BRK, BRK, BRK), "BRK #86")
        changed.append(i)
        i += 12
    check(changed, "no changed guards")
    return dict(count=len(changed), offsets=digest(b"".join(pack("<I", i) for i in changed)))


def emit(legacy, native, symbol):
    length, offset = unpack_from("<QI", native, 144)
    check(length == len(legacy) and offset == 320, "Mach-O text extent")
    code = native[offset:offset+length]
    stats = guards(legacy, code)
    check(native == mach(code, symbol), "single-symbol Mach-O")
    return dict(bytes=length, text=digest(code), object=digest(native), guards=stats)


def payload(obj):
    n, offset = unpack_from("<QI", obj, 144)
    check(offset == 320 and 0 < n < len(obj)-offset, "text extent")
    return obj[offset:offset+n]


def check_linked(exe, obj, name):
    """Locate the linked input symbol, compare bytes and check deployment metadata."""
    blob = exe.read_bytes()
    code = payload(obj)
    no_svc(code)
    check(unpack_from("<4I", blob) == (0xfeedfacf, 0x100000c, 0, 2), "A64 executable")
    pos = 32
    commands = {}
    for _ in range(unpack_from("<I", blob, 16)[0]):
        cmd, size = unpack_from("<II", blob, pos)
        commands[cmd] = pos
        if cmd == 25 and blob[pos+8:pos+15] == b"__TEXT\0":
            check(blob[pos+72:pos+79] == b"__text\0", "text")
            va, n, offset = unpack_from("<QQI", blob, pos+104)
        pos += size
    check(unpack_from("<II", blob, commands[50]+8) == (1, 13 << 16), "macOS 13")
    check(0x1b in commands and 0x1d in commands, "system link metadata")
    symbols, count, strings, _ = unpack_from("<4I", blob, commands[2]+8)
    matches = 0
    for i in range(count):
        key, kind, sec, _, loc = unpack_from("<IBBHQ", blob, symbols+16*i)
        if blob[strings+key:].split(b"\0", 1)[0] != name.encode():
            continue
        check((kind, sec) == (15, 1) and va <= loc <= va+n-len(code), "symbol extent")
        index = offset + loc - va
        check(blob[index:index+len(code)] == code, "linked code")
        matches += 1
    check(matches == 1, "one symbol")


def inspect_app(dis, code, count):
    """Read back the exact programs' ABI use from Apple's disassembler."""
    dis = dis.decode()
    rows = re.findall(r"^([0-9a-f]{16})\t(\S+)(?:\t(.*))?$", dis, re.M)
    check([int(row[0], 16) for row in rows] == list(range(0, len(code), 4)), "disassembly")
    regs = sorted({int(x) for x in re.findall(r"\b[xw](\d+)\b", dis)})
    check(regs == [0, 1, 2, 3, 9, 10, 11, 12, 16, 29, 30], "register footprint")
    check(all(mn not in ("bl", "blr", "br", "svc") for _, mn, _ in rows), "leaf")
    check(sum((mn, op) == ("brk", "#0x56") for _, mn, op in rows) == 3*count, "trap readback")
    check(unpack_from("<8I", code) == (0xa9bf7bfd, 0x910003fd, 0xd14023ff, 0xd2800ff0,
                                      0xf90203e0, 0xf90207e1, 0xf9020be2, 0xf9020fe3),
          "two descriptors and aligned stack")
    returns = [i for i, (_, mn, _) in enumerate(rows) if mn == "ret"]
    check(returns and all(unpack_from("<3I", code, i*4-8) == (0x910003bf, 0xa8c17bfd, 0xd65f03c0)
                          for i in returns), "each return restores frame and link")
    return dict(registers=regs, instructions=len(rows), returns=len(returns), svc=0)
