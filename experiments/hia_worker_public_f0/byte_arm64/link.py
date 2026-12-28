"""Freestanding Linux AArch64 link for the verified u8 test entry."""
from struct import pack, unpack_from
from hashlib import sha256

BASE, OFFSET = 0x400000, 176
# x19 counts inputs, x20 points to the next output. Both are callee-saved.
STUB = (
    0xd10403ff,  # sub sp,sp,#256
    0xd2800013,  # mov x19,#0
    0x910003f4,  # mov x20,sp
    0xaa1303e0,  # mov x0,x19
    0x94000000,  # bl transform
    0x38001680,  # strb w0,[x20],#1
    0x91000673,  # add x19,x19,#1
    0xf104027f,  # cmp x19,#256
    0x54ffff61,  # b.ne 3
    0xd2800020,  # mov x0,#1
    0x910003e1,  # mov x1,sp
    0xd2802002,  # mov x2,#256
    0xd2800808,  # mov x8,#64
    0xd4000001,  # svc write
    0xf104001f,  # cmp x0,#256
    0x9a9f07e0,  # cset x0,ne
    0xd2800ba8,  # mov x8,#93
    0xd4000001,  # svc exit
    0xd2800040,  # abort target, mov x0,#2
    0x17fffffd,  # b 16
)
CODE = OFFSET + 4 * len(STUB)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def header(size):
    ident = b"\x7fELF\x02\x01\x01" + bytes(9)
    elf = pack("<16sHHIQQQIHHHHHH", ident, 2, 183, 1, BASE+OFFSET, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    rx = pack("<IIQQQQQQ", 1, 5, 0, BASE, BASE, size, size, 65536)
    stack = pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    return elf + rx + stack


def relocate(obj, text, count, call_sites):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    need(1 <= count <= 4 and 0 <= call_sites <= 12, "graph bounds")
    need(512 < len(obj) <= 65536 and len(text) % 4 == 0, "size")
    shoff, = unpack_from("<Q", obj, 40)
    need(64 <= shoff == len(obj) - 7 * 64, "section table")

    def section(index):
        at, n = unpack_from("<QQ", obj, shoff + 64*index + 24)
        need(64 <= at < shoff and 0 < n <= shoff-at, "section size")
        return obj[at:at+n]

    machine, rel, sym, strings = map(section, (1, 2, 3, 4))
    need(text == machine and len(sym) == 24 * (count + 5), "text or symbols")
    symbols, names, offsets = [], {}, {}
    expected = ["__hia_aarch64_fn_" + str(j) for j in range(count)] + ["transform", "abort"]
    for i, name in enumerate(expected, 3):
        key, info, visibility, section_id, off, n = unpack_from("<IBBHQQ", sym, i*24)
        need(0 < key < len(strings) and strings[key:].startswith(name.encode()+b"\0"), "symbol name")
        names[i] = name
        if name == "abort":
            need((info, visibility, section_id, off, n) == (16,0,0,0,0), "unexpected import")
            offsets[i] = OFFSET + 18*4
        else:
            public = name == "transform"
            need((info, visibility, section_id) == ((18,0,1) if public else (2,2,1)), "symbol binding")
            need(off % 4 == n % 4 == 0 and 0 < n <= len(text) - off, "body")
            offsets[i] = CODE + off
            symbols.append({"name":name, "offset":off, "size":n, "global":public})
    need(len(rel) == 24 * (count + 1 + call_sites), "call count")
    records = []
    calls = {OFFSET+16:offsets[count+3]}
    for i in range(0, len(rel), 24):
        loc, flags, addend = unpack_from("<QQq", rel, i)
        target = flags >> 32
        need(target in names and flags & 0xffffffff == 283 and addend == 0, "relocation")
        need(loc % 4 == 0 and loc < len(machine) and CODE+loc not in calls, "call location")
        records.append({"offset":loc, "symbol":names[target], "type":283, "addend":0})
        calls[CODE+loc] = offsets[target]
    need(write_elf_object(text, symbols, records) == obj, "noncanonical object")
    result = bytearray(header(CODE + len(text)) + pack("<20I", *STUB) + text)
    for site, dest in calls.items():
        disp = dest - site
        need(result[site:site+4] == bytes.fromhex("00000094") and
             -(1 << 27) <= disp < (1 << 27) and disp % 4 == 0, "branch range")
        result[site:site+4] = pack("<I", 0x94000000 | ((disp >> 2) & 0x3ffffff))
    return bytes(result), calls
