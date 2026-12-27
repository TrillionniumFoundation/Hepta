"""Static inspection of PT_DYNAMIC, JNI dispatch and HIA body identity."""

import struct
from common import NAMES, ARITY, sha, need as require
from class_contract import METHODS


def resolve(so, java, library, records):
    """Use PT_DYNAMIC and virtual addresses. No section table or nm output needed."""
    require(
        so[:7] == b"\x7fELF\2\1\1"
        and struct.unpack_from("<HH", so, 16) == (3, 183)
        and struct.unpack_from("<Q", so, 32) == (64,)
        and struct.unpack_from("<HH", so, 54) == (56, 7),
        "AArch64 ET_DYN",
    )
    ph = [struct.unpack_from("<II6Q", so, 64 + i * 56) for i in range(7)]
    require(
        [(p[0], p[1]) for p in ph]
        == [(6, 4), (1, 4), (1, 5), (1, 6), (2, 6), (0x6474E552, 4), (0x6474E551, 6)],
        "segment permissions",
    )
    loads = ph[1:4]
    ends = {}
    for _, _, file, va, _, size, mem, align in loads:
        require(
            align == 16384
            and 0 < size <= mem
            and file + size <= len(so)
            and (file - va) % align == 0,
            "load congruence",
        )
        for page in (4096, 16384):
            require(va & -page >= ends.get(page, 0), "overlapping load pages")
            ends[page] = (va + mem + page - 1) & -page
    require(ph[3][2:7] == ph[5][2:7], "incomplete RELRO")

    def read(va, n, flags=4):
        matches = [p for p in loads if p[1] == flags and p[3] <= va <= p[3] + p[5] - n]
        require(len(matches) == 1, "invalid dynamic address")
        at = va - matches[0][3] + matches[0][2]
        return so[at : at + n]

    def get(va, fmt):
        size = struct.calcsize("<" + fmt)
        return struct.unpack("<" + fmt, read(va, size))

    _, _, off, va, _, size, _, _ = ph[4]
    dynamic = read(va, size, 6)
    require(dynamic == so[off : off + size] and size == 160, "dynamic location")
    tags = list(struct.iter_unpack("<QQ", dynamic))
    d = dict(tags)
    require(
        tags[-1] == (0, 0)
        and len(d) == len(tags)
        and set(d) == {14, 30, 0x6FFFFFFB, 6, 11, 5, 10, 0x6FFFFEF5, 4, 0}
        and (d[30], d[0x6FFFFFFB], d[11]) == (8, 1, 24),
        "dynamic tags",
    )
    strings = read(d[5], d[10])

    def string(at):
        require(0 < at < len(strings) and 0 in strings[at:], "missing name")
        return strings[at : strings.index(0, at)].decode("ascii")

    require(string(d[14]) == library, "SONAME")

    buckets, symbols = get(d[4], "2I")
    nb, sym0, bloom_n, shift = get(d[0x6FFFFEF5], "4I")
    require(
        1 <= buckets <= 8
        and symbols == 6
        and 1 <= nb <= 8
        and sym0 == 1
        and bloom_n == 1,
        "symbol count",
    )
    sysb = get(d[4] + 8, str(buckets) + "I")
    sysc = get(d[4] + 8 + 4 * buckets, str(symbols) + "I")
    (bloom,) = get(d[0x6FFFFEF5] + 16, "Q")
    gnub = get(d[0x6FFFFEF5] + 24, str(nb) + "I")
    gnuc = get(d[0x6FFFFEF5] + 24 + 4 * nb, "5I")
    entries = {}
    for i in range(1, symbols):
        idx, typ, visibility, section, entry, n = get(d[6] + i * 24, "IBBHQQ")
        name = string(idx)
        require(
            (typ, visibility) == (18, 0) and section and name not in entries, "binding"
        )
        entries[name] = (i, entry, n)
    result = {}
    current = loads[1][3]
    destinations = []
    for i, (rule, method, argc) in enumerate(zip(NAMES, METHODS, ARITY, strict=True)):
        name = "Java_" + java["owner"].replace("/", "_") + "_" + method
        require(
            name in entries and java["signatures"][method] == "(" + "J" * argc + ")J",
            "JNI name or signature",
        )
        sid, entry, n = entries[name]
        g, s = 5381, 0
        for byte in name.encode("ascii"):
            g = (33 * g + byte) & 0xFFFFFFFF
            s = (s << 4) + byte
            high = s & 0xF0000000
            s = (s ^ (high >> 24)) & ~high
        sysv = sysb[s % buckets]
        for _ in range(symbols):
            if sysv in (0, sid):
                break
            sysv = sysc[sysv]
        require(sysv == sid, "SysV dispatch")
        require(
            bloom & (1 << (g % 64)) and bloom & (1 << ((g >> shift) % 64)), "GNU bloom"
        )
        index = gnub[g % nb]
        require(
            1 <= index <= sid
            and all(not gnuc[j - 1] & 1 for j in range(index, sid))
            and gnuc[sid - 1] | 1 == g | 1,
            "GNU dispatch",
        )
        require(n == (argc + 5) * 4 and entry == current, "JNI extent")
        words = list(struct.unpack("<%dI" % (n // 4), read(entry, n, 5)))
        require(
            words[:2] == [0xA9BF7BFD, 0x910003FD]
            and words[-2:] == [0xA8C17BFD, 0xD65F03C0],
            "saved frame",
        )
        regs = ["JNIEnv", "jclass", *[f"arg_{j}" for j in range(argc)]]
        for j, word in enumerate(words[2:-3]):
            src = (word >> 16) & 31
            dst = word & 31
            require(
                word == 0xAA0003E0 | (src << 16) | dst and dst == j and src < len(regs),
                "register move",
            )
            regs[dst] = regs[src]
        require(
            regs[:argc] == [f"arg_{j}" for j in range(argc)], "jlong argument order"
        )
        call = words[-3]
        require(call >> 26 == 0b100101, "BL encoding")
        delta = call & 0x3FFFFFF
        if delta & 0x2000000:
            delta -= 0x4000000
        target = entry + n - 12 + delta * 4
        code = read(target, records[rule]["text_bytes"], 5)
        require(sha(code) == records[rule]["text_sha256"], "linked HIA body")
        destinations.append((target, target + len(code)))
        current += n
        result[rule] = dict(
            export=name,
            dynamic_index=sid,
            bridge_va=entry,
            bridge_bytes=n,
            input_registers=["x" + str(j + 2) for j in range(argc)],
            body_va=target,
            text_sha256=sha(code),
        )
    for start, end in destinations:
        require(
            start == (current + 15) & -16
            and not any(read(current, start - current, 5)),
            "linked section layout",
        )
        current = end
    require(current == loads[1][3] + loads[1][5], "unexpected executable tail")
    return dict(
        soname=library,
        symbols=result,
        alignment=16384,
        load_flags=["R", "RX", "RW+RELRO"],
        runtime_dependencies=[],
        page_layout=[4096, 16384],
        runtime_mapping_checked=False,
    )
