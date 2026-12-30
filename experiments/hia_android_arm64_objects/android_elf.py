# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read fixed ARM64 ELF functions, segment alignment and the Android ABI note."""
import re
from struct import unpack_from
from tempfile import TemporaryDirectory
from pathlib import Path

from inspect_three import need, digest

FLAGS = "-Wl,--no-gc-sections,-z,max-page-size=16384,-z,now,-z,relro,-z,noexecstack,-soname,libhia.so"


def checked_image(data, objects, shared=True):
    def fields(fmt, at):
        return unpack_from("<"+fmt, data, at)

    def section(row):
        pos, size = row[4:6]
        need(pos+size <= len(data), "section data")
        return data[pos:pos+size]

    def string(names, key):
        return names[key:names.index(0, key)].decode("ascii")

    need(data[:7] == b"\x7fELF\x02\x01\x01" and fields("HH", 16) == (3 if shared else 2, 183), "ELF64")
    phoff, shoff = fields("QQ", 32)
    psize, pcnt, ssize, scnt, strid = fields("5H", 54)
    need(psize == 56 and ssize == 64, "headers")
    rows = [fields("IIQQQQIIQQ", shoff+ssize*i) for i in range(scnt)]
    labels = section(rows[strid])
    index = {string(labels, row[0]): i for i, row in enumerate(rows)}
    tid = index[".text"]
    text = section(rows[tid])
    base = rows[tid][3]
    need(rows[tid][2] & 7 == 6, "AX text")
    loads, stack, relro = [], 0, 0
    for i in range(pcnt):
        kind, flags, off, addr, _, filesz, memsz, align = fields("II6Q", phoff+i*psize)
        if kind == 1:
            need(align == 16384 and off % align == addr % align and flags & 3 != 3 and
                 off+filesz <= len(data) and filesz <= memsz, "16 KiB PT_LOAD")
            loads.append(align)
        elif kind == 0x6474e551:
            need(not flags & 1, "GNU stack")
            stack += 1
        elif kind == 0x6474e552:
            relro += 1
        elif not shared:
            need(kind not in (2, 3), "static runtime")
    need(len(loads) > 1 and stack == relro == 1, "loadable segments")
    note = rows[index[".note.android.ident"]]
    n, d, category = fields("III", note[4])
    need(n == 8 and d >= 132 and category == 1 and section(note)[12:20] == b"Android\0", "Android ident")
    need(fields("I", note[4]+20)[0] == 24, "API 24")
    version = section(note)[24:88].split(b"\0")[0].decode()
    if shared:
        row = rows[index[".dynamic"]]
        strings = section(rows[row[6]])
        entries = [fields("QQ", row[4]+16*i) for i in range(row[5]//16)]
        libs = [string(strings, v) for tag, v in entries if tag == 1]
        need("libc.so" in libs and [string(strings, v) for tag, v in entries if tag == 14] == ["libhia.so"],
             "bionic dependency and SONAME")
        need(any(k == 30 and v & 8 for k, v in entries) and
             not any(k == 22 or (k == 30 and v & 4) for k, v in entries), "eager binding, no TEXTREL")

    def symbols(table):
        result = []
        row = rows[index[table]]
        strings = section(rows[row[6]])
        need(row[9] == 24 and not row[5] % 24, "symbol records")
        for i in range(row[5]//24):
            key, kind, visibility, sec, value, size = fields("IBBHQQ", row[4]+24*i)
            if sec == tid and kind & 15 == 2:
                result.append((string(strings, key), kind, visibility, value-base, size))
        return result

    full = symbols(".symtab")
    exports = {n for _, entries in objects for n, public, _, _ in entries if public}
    if shared:
        dynamic = symbols(".dynsym")
        need({n for n, *_ in dynamic} == exports, "public symbols")
    else:
        need({"main", "__libc_init", "puts"} <= {n for n, *_ in full}, "bionic static harness")
    for body, entries in objects:
        at = text.index(body)
        need(text.find(body, at+1) == -1, "unique linked code")
        for name, public, offset, size in entries:
            expect = (name, 18 if public else 2, 0, at+offset, size)
            need(full.count(expect) == 1, ("linked symbol", name))
            if shared and public:
                need(dynamic.count(expect) == 1, ("dynamic symbol", name))
    return dict(loads=len(loads), alignment=16384, ndk=version, api=24)


def assembly(dis):
    # llvm-objdump prints an unpadded hexadecimal address before each instruction.
    return re.sub(rb"^ *([0-9a-f]+):[ \t]+", lambda m: m[1].rjust(16, b"0")+b"\t", dis, flags=re.M)


def link(mac, bins, out, obj, body, labels):
    with TemporaryDirectory(dir=out) as folder:
        path = Path(folder)/"input.o"
        path.write_bytes(obj)
        listing = mac.call([bins/"llvm-objdump", "-d", "--no-show-raw-insn", path])
        result = Path(folder)/"libhia.so"
        mac.call([bins/"aarch64-linux-android24-clang", "-shared", FLAGS, path, "-o", result])
        image = result.read_bytes()
        meta = checked_image(image, [(body, labels)])
        return assembly(listing), meta, digest(image), len(image)
