# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Two-way comparison of the fixed Linux HIA input and Windows ARM64 object."""
from collections import Counter
from hashlib import sha256
import re
from struct import pack, unpack_from


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(raw):
    return sha256(raw).hexdigest()


def u32(blob, offset):
    return unpack_from("<I", blob, offset)[0]


def u64(blob, offset):
    return unpack_from("<Q", blob, offset)[0]


def words(*items):
    return pack("<%dI" % len(items), *items)


ENTRY = words(0xa9bf7bfd, 0x910003fd)
FINISH = words(0x910003bf, 0xa8c17bfd, 0xd65f03c0)
PROBE = words(0xd14007ff, 0xf90003ff)
TYPED = words(0xd14007ff, 0xf90003fe)
GUARD = words(0xd2800ac0, 0xd2800bc8, 0xd4000001)
STOP = words(*[0xd4200ac0]*3)


def parse_elf(raw, a64):
    table = u64(raw, 40)
    text = raw[64:64+u64(raw, table+96)]
    strings = u64(raw, table+216)
    names = []
    for at in range(u64(raw, table+152)+24, strings, 24):
        idx, kind, other, sec, pos, n = unpack_from("<IBBHQQ", raw, at)
        need((kind, other, sec) in ((2, 0, 1), (18, 0, 1)), "ELF symbol")
        name = raw[strings+idx:].split(b"\0", 1)[0].decode("ascii")
        need(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", name), "symbol spelling")
        names.append((name, kind == 18, pos, n))
    need(a64.expected(text, sorted(names, key=lambda r: r[2])) == raw, "all ELF bytes")
    return text, names


def old_frames(code, syms, three):
    locations = set(p for _, _, p, _ in syms)
    marker = ENTRY if three else TYPED
    pcs = set(m.start() for m in re.finditer(re.escape(marker), code) if m.start() % 4 == 0)
    if not three:
        pcs = {p for p in pcs if p-8 not in pcs}
    need(0 in pcs and locations <= pcs, "function starts")
    if three:
        need(locations == pcs and not any(s[1] for s in syms), "three-buffer names")
    pcs = sorted(pcs)
    for start, end in zip(pcs, pcs[1:]+[len(code)]):
        if three:
            pages = u32(code, start+8) >> 10 & 4095
            head = ENTRY+words(0xd14003ff | (pages << 10))
            tail = FINISH
        else:
            pages = 1
            while code.startswith(TYPED, start+8*pages):
                pages += 1
            head = TYPED*pages
            tail = words(0xf94003fe, 0x914003ff | (pages << 10), 0xd65f03c0)
        need(code.startswith(head, start) and 1 <= pages <= 16, "original SP")
        yield start, end, pages, head, tail


def rebuild(code, syms, three):
    frames = list(old_frames(code, syms, three))
    mapping, calls, info, data = {}, {}, [], bytearray()
    for start, end, pages, head, tail in frames:
        mapping[start] = first = len(data)
        data += ENTRY+PROBE*pages
        body = code[start+len(head):end]
        adjusted = body.replace(tail, FINISH).replace(GUARD, STOP)
        scopes = [len(data)+m.start()-first for m in re.finditer(re.escape(FINISH), adjusted)]
        for i in range(0, len(body), 4):
            word = u32(body, i)
            if word >> 26 == 37:
                dest = start+len(head)+i+4*(((word & 0x3ffffff) ^ (1 << 25))-(1 << 25))
                calls[len(data)+i] = dest
        data += adjusted
        info.append((first, len(data), pages, scopes))
    for site, target in calls.items():
        data[site:site+4] = words(0x94000000 | (((mapping[target]-site)//4) & 0x3ffffff))
    return bytes(data), info, [(n, pub, mapping[v]) for n, pub, v, _ in syms]


def encoded_frame(span, pages, scopes):
    # .seh_nop / .seh_stackalloc 4096 and the shared set_fp/save_fplr_x/end suffix.
    code = b"\xe3\xc1\x00"*pages + b"\xe1\x81\xe4"
    code += b"\xe3"*(-len(code) % 4)
    header = span//4
    if len(scopes) >= 32:
        data = words(header, len(scopes) | (len(code)//4 << 16))
    else:
        data = words(header | (len(scopes) << 22) | (len(code)//4 << 27))
    return data + b"".join(words(r//4 | (pages*3 << 22)) for r in scopes) + code


def coff(text, frames, names):
    pdata, xdata, reloc = bytearray(), bytearray(), bytearray()
    for start, end, pages, scopes in frames:
        for section in [0, 1]:
            reloc += pack("<IIH", len(pdata)+4*section, section, 2)
        pdata += words(start, len(xdata))
        xdata += encoded_frame(end-start, pages, scopes)
    sections = [(b".text", text, 0x60500020), (b".xdata", xdata, 0x40300040),
                (b".pdata", pdata, 0x40300040)]
    rptr = 140+len(text)+len(xdata)+len(pdata)
    out = pack("<HHIIIHH", 0xaa64, 3, 0, rptr+len(reloc), 2+len(names), 0, 0)
    pos = 140
    for name, data, flags in sections:
        applies = (name == b".pdata")
        out += pack("<8sIIIIIIHHI", name, 0, 0, len(data), pos, rptr*applies, 0,
                    len(reloc)//10*applies, 0, flags)
        pos += len(data)
    out += text+xdata+pdata+reloc
    for i, (name, _, _) in enumerate(sections[:2]):
        out += pack("<8sIhHBB", name, 0, i+1, 0, 3, 0)
    strings = bytearray()
    for name, public, value in names:
        raw = name.encode("ascii")
        if len(raw) > 8:
            label = words(0, 4+len(strings))
            strings += raw+b"\0"
        else:
            label = raw
        out += pack("<8sIhHBB", label, value, 1, 32, 2 if public else 3, 0)
    return bytes(out+words(len(strings)+4)+strings)


def reverse(obj, three):
    # Reconstruct the old section using only actual .text, .pdata and .xdata.
    text = obj[140:140+u32(obj, 36)]
    xstart = u32(obj, 80)
    pstart = u32(obj, 120)
    recovered, mapping, calls = bytearray(), {}, {}
    for i in range(0, u32(obj, 116), 8):
        first, offset = unpack_from("<II", obj, pstart+i)
        at = xstart+offset
        header = u32(obj, at)
        need(header & 0x3c0000 == 0, "unpacked record, no handler")
        span, n = (header & 0x3ffff)*4, (header >> 22) & 31
        codewords = header >> 27
        at += 4
        if not codewords:
            n, codewords = unpack_from("<HH", obj, at)
            at += 4
        scopes = [u32(obj, at+4*k) for k in range(n)]
        at += 4*n
        codes = obj[at:at+4*codewords]
        pages = 0
        while codes.startswith(b"\xe3\xc1\x00", 3*pages):
            pages += 1
        need(1 <= pages <= 16 and codes[3*pages:].rstrip(b"\xe3") == b"\xe1\x81\xe4",
             "unwind FP chain")
        need(text.startswith(ENTRY+PROBE*pages, first), "SP and probe")
        mapping[first] = len(recovered)
        recovered += ENTRY+words(0xd14003ff | (pages << 10)) if three else TYPED*pages
        post = first+8*(pages+1)
        tail = FINISH if three else words(0xf94003fe, 0x914003ff | pages << 10, 0xd65f03c0)
        body = bytearray(text[post:first+span])
        for scope in scopes:
            pos = first+4*(scope & 0x3ffff)-post
            need(scope >> 22 == 3*pages and pos >= 0 and body[pos:pos+12] == FINISH,
                 "epilogue descriptor")
            body[pos:pos+12] = tail
        for j in range(0, len(body), 4):
            w = u32(body, j)
            if w >> 26 == 37:
                target = post+j+(w % (1 << 26))*4
                if w & 0x2000000:
                    target -= 1 << 28
                calls[len(recovered)+j] = target
        recovered += body.replace(STOP, GUARD) if three else body
    for off, addr in calls.items():
        recovered[off:off+4] = words(0x94000000 | ((mapping[addr]-off) % (1 << 28)) >> 2)
    return bytes(recovered)


def inspect_pe(pe, obj, names):
    nt = u32(pe, 60)
    need(pe[:2] == b"MZ" and pe[nt:nt+6] == b"PE\0\0\x64\xaa", "ARM64 PE")
    num, = unpack_from("<H", pe, nt+6)
    opt = nt+24
    header = opt+unpack_from("<H", pe, nt+20)[0]
    need(pe[opt:opt+2] == b"\x0b\x02" and u32(pe, opt+16) == 0, "PE32+ no entry point")
    need(u64(pe, opt+120) == 0, "no imported functions")
    sections = {}
    for i in range(num):
        key, size, rva, total, offset = unpack_from("<8sIIII", pe, header+40*i)
        need(size <= total and offset+total <= len(pe), "backed section")
        sections[key.rstrip(b"\0")] = rva, pe[offset:offset+size]

    def at(addr, size):
        for start, data in sections.values():
            if start <= addr and addr+size <= start+len(data):
                return data[addr-start:addr-start+size]
        raise ValueError(("missing RVA", addr, size))

    base, body = sections[b".text"]
    need(body == obj[140:140+u32(obj, 36)], "DLL exact instructions")
    xp, pp = u32(obj, 80), u32(obj, 120)
    address, length = unpack_from("<II", pe, opt+136)
    need(length == u32(obj, 116) and length >= 8, "exception table")
    runtime = at(address, length)
    xbase = u32(runtime, 4)
    need(at(xbase, pp-xp) == obj[xp:pp], "DLL all unwind bytes")
    for n in range(0, length, 8):
        need(runtime[n:n+8] == words(base+u32(obj, pp+n), xbase+u32(obj, pp+n+4)), "relocations")
    exports = {n: base+v for n, b, v in names if b}
    actual = {}
    if u32(pe, opt+112):
        table = at(u32(pe, opt+112), 40)
        count, n, pointers, strings, ordinals = unpack_from("<IIIII", table, 20)
        need(count == n == len(exports), "export count")
        for i in range(n):
            rva = u32(at(strings+4*i, 4), 0)
            index, = unpack_from("<H", at(ordinals+2*i, 2))
            name = bytearray()
            while at(rva+len(name), 1) != b"\0":
                name.extend(at(rva+len(name), 1))
            actual[name.decode("ascii")] = u32(at(pointers+4*index, 4), 0)
    need(actual == exports, "DLL exact public names and addresses")
    return body


def check_disassembly(dis, code, frames):
    need(not re.search(rb"\b[wx](?:1[89]|2[0-8])\b|<unknown>|\t(?:svc|br|blr|udf|hvc|smc|\.\w+)\b", dis),
         "x18, nonvolatile data register or nonlocal transfer")
    starts = set(r[0] for r in frames)
    index = 0
    count = Counter()
    prologue = {p for start, _, pages, _ in frames for p in range(start, start+8*(pages+1), 4)}
    epilogue = {p for start, _, _, scopes in frames for off in scopes
                for p in range(start+off, start+off+12, 4)}
    listing = re.compile(rb"^\s*([a-f0-9]+):\s+([a-z.0-9]+)(?:\s+(.*?))?$")
    for line in dis.splitlines():
        m = listing.match(line)
        if not m:
            continue
        pos, op = int(m[1], 16), m[2]
        need(pos == count["instructions"]*4, "decoded instruction offset")
        count["instructions"] += 1
        if pos >= frames[index][1]:
            index += 1
        start, end, pages, scopes = frames[index]
        if pos in prologue or pos in epilogue:
            continue
        need(op != b"ret" and not re.search(rb"\b(?:[wx](?:29|30)|fp|lr)\b", m[3] or b"") and
             not re.match(rb"sp,|\[sp\][!,]", m[3] or b""), "unexpected FP, LR or SP write")
        if op == b"brk":
            count["traps"] += 1
        if op not in (b"b", b"bl", b"cbz", b"cbnz") and not op.startswith(b"b."):
            need(op not in (b"tbz", b"tbnz", b"adr", b"adrp"), "other relative reference")
            continue
        word = u32(code, pos)
        bits, shift = (26, 0) if op in (b"bl", b"b") else (19, 5)
        half = 1 << (bits-1)
        disp = (word >> shift) % (2*half)
        to = pos+4*((disp ^ half)-half)
        if op == b"bl":
            need(to in starts, "BL to distinct frame")
            count["calls"] += 1
        else:
            need(start+8*(pages+1) <= to < end, ("local branch", op, start, end, pos, to))
            count["branches"] += 1
    need(count["instructions"]*4 == len(code), "all instructions decoded")
    return count
