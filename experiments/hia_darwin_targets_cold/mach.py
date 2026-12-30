# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Darwin format reference for the fixed HIA compiler. The OS handles ad hoc signing."""
from struct import pack

BASE = 0x100000000
PAGE = 0x4000
TEXT = PAGE
GOT = 0x340000
STUBS = GOT-64
DATA = GOT+PAGE
WORK = 81 << 20
SYMBOLS = (b"_read", b"_write")


def need(cond, why):
    if not cond:
        raise ValueError(why)


def align(data, n=8):
    return data+bytes(-len(data) % n)


def command(tag, payload):
    body = align(payload)
    return pack("<II", tag, 8+len(body))+body


def section(name, seg, address, size, filepos, power, flags, index=0, reserved=0):
    return pack("<16s16sQQ8I", name, seg, address, size, filepos, power, 0, 0, flags, index, reserved, 0)


def segment(name, offset, span, filepos, size, prot, attrs=0, sections=()):
    header = pack("<16s4Q4I", name, offset, span, filepos, size, prot, prot, len(sections), attrs)
    return command(25, header+b"".join(sections))


def leb(n):
    return (bytes([(n & 127) | 128])+leb(n >> 7)) if n > 127 else bytes([n])


def exports():
    # Export two standard symbols with image-relative addresses.
    root = b"\0\1_\0\5"
    first = b"_mh_execute_header\0"
    second = b"main\0"
    at = len(root)+2+len(first)+1+len(second)+1

    def leaf(n):
        terminal = b"\0"+leb(n)
        return leb(len(terminal))+terminal+b"\0"

    return align(root+b"\0\2"+first+leb(at)+second+leb(at+len(leaf(0)))+leaf(0)+leaf(TEXT))


def fixups():
    # Two non-lazy binds in one __DATA_CONST page.
    starts = pack("<6I", 5, 0, 0, 24, 0, 0)
    starts += pack("<IHHQIHH", 24, PAGE, 6, GOT, 0, 1, 0)
    names = b"\0"+b"\0".join(SYMBOLS)+b"\0"
    imports = b"".join(pack("<I", 1 | (names.index(name) << 9)) for name in SYMBOLS)
    header = pack("<8I", 0, 32, 32+len(starts), 32+len(starts)+len(imports), 2, 1, 0, 0)
    return align(header+starts+imports+names)


def symbols():
    names = b" \0__mh_execute_header\0_main\0_read\0_write\0"

    def named(label, info, sect, desc, value):
        return pack("<IBBHQ", names.index(label+b"\0"), info, sect, desc, value)

    defs = named(b"__mh_execute_header", 15, 1, 16, BASE)+named(b"_main", 15, 1, 0, BASE+TEXT)
    refs = b"".join(named(name, 1, 0, 0x100, 0) for name in SYMBOLS)
    return defs+refs, pack("<4I", 2, 3, 2, 3), align(names)


def layout(span):
    fix, trie = fixups(), exports()
    table, indirect, strings = symbols()
    payload = align(fix+trie+table+indirect+strings, 16)
    tok = DATA+len(fix)+len(trie)
    header = [
        segment(b"__PAGEZERO", 0, BASE, 0, 0, 0),
        segment(b"__TEXT", BASE, GOT, 0, GOT, 5, sections=(
            section(b"__text", b"__TEXT", BASE+TEXT, span, TEXT, 2, 0x80000400),
            section(b"__stubs", b"__TEXT", BASE+STUBS, 24, STUBS, 2, 0x80000408, 0, 12))),
        segment(b"__DATA_CONST", BASE+GOT, PAGE, GOT, PAGE, 3, 16, (
            section(b"__got", b"__DATA_CONST", BASE+GOT, 16, GOT, 3, 6, 2),)),
        segment(b"__DATA", BASE+DATA, WORK, 0, 0, 3, sections=(
            section(b"__bss", b"__DATA", BASE+DATA, WORK, 0, 14, 1),)),
        segment(b"__LINKEDIT", BASE+DATA+WORK, PAGE, DATA, len(payload), 1),
        command(0x80000034, pack("<II", DATA, len(fix))),
        command(0x80000033, pack("<II", DATA+len(fix), len(trie))),
        command(2, pack("<4I", tok, 4, tok+len(table)+len(indirect), len(strings))),
        command(11, pack("<18I", 0,0,0,2,2,2,0,0,0,0,0,0,tok+len(table),4,0,0,0,0)),
        command(14, pack("<I", 12)+b"/usr/lib/dyld\0"),
        command(27, bytes.fromhex("98330f418e604bb0993e5f3f7bbd7811")),
        command(50, pack("<4I", 1, 13 << 16, (27 << 16) | (3 << 8), 0)),
        command(42, pack("<Q", 0)),
        command(0x80000028, pack("<QQ", TEXT, 0)),
        command(12, pack("<4I", 24, 2, 0x054f2803, 65536)+b"/usr/lib/libSystem.B.dylib\0"),
    ]
    cmds = b"".join(header)
    mh = pack("<8I", 0xfeedfacf, 0x100000c, 0, 2, len(header), len(cmds), 0x200085, 0)
    # Two x16 stubs on the last __TEXT page, then the loader's read/write pointers.
    stubs = pack("<6I", 0xb0000010, 0xf9400210, 0xd61f0200, 0xb0000010, 0xf9400610, 0xd61f0200)
    got = pack("<QQ", (1 << 63) | (2 << 51), (1 << 63) | 1)
    return {0: mh+cmds, STUBS: stubs, GOT: got, DATA: payload}


def image(bridge, parts):
    pos = TEXT+4*len(bridge)
    starts = []
    for code in parts:
        starts.append(pos)
        pos += len(code)
    need(len(starts) == 11 and pos <= STUBS, "text capacity")
    prefix = bytearray()
    for word in bridge:
        if isinstance(word, str):
            offset = starts[int(word)]-(TEXT+len(prefix))
            need(0 < offset < 1 << 27 and offset % 4 == 0, "BL")
            word = 0x94000000 | offset//4
        prefix.extend(pack("<I", word))
    fields = layout(pos-TEXT)
    data = bytearray(DATA+len(fields[DATA]))
    for p, value in fields.items():
        data[p:p+len(value)] = value
    data[TEXT:pos] = prefix+b"".join(parts)
    return bytes(data)
