# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare with independently encoded Apple assembly and nlist64 records."""
import re
from struct import pack, pack_into, unpack_from


def check(ok, label):
    if not ok:
        raise ValueError(label)


def listing(a64, doc):
    """Adapt the separately maintained mnemonic model, retaining the slot plan."""
    code, labels, symbols = a64.statements(doc)
    instructions, address = [], {}
    for i, ins in enumerate(code):
        address[i] = len(instructions)
        if ins == "str x30, [sp]":
            instructions.append("stp x29, x30, [sp]")
            if code[i+1] != "sub sp, sp, #1, lsl #12":
                instructions.append("mov x29, sp")
        elif ins == "ldr x30, [sp]":
            instructions.append("ldp x29, x30, [sp]")
        else:
            instructions.append(ins)
    address[len(code)] = len(instructions)
    entry = [(name, public, 4*address[pos//4]) for name, public, pos, _ in symbols]
    return instructions, {key: address[i] for key, i in labels.items()}, entry


def assembly(instructions, labels, index):
    # Apple temporary labels start with L. Replace relative dot expressions
    # with explicit local labels so the assembler resolves all fixups.
    prefix = f"Lu{index}_"
    names = {i: prefix+str(i) for i in labels.values()}
    lines = []
    for i, ins in enumerate(instructions):
        if ".L" in ins:
            ins = re.sub(r"\.L\w+", lambda m: names[labels[m[0]]], ins)
        if ".+" in ins or ".-" in ins:
            def relative(m):
                pos = i + int(m[1])//4
                check(0 <= pos < len(instructions), "relative branch")
                return names.setdefault(pos, prefix+str(pos))
            ins = re.sub(r"\.([+-]\d+)", relative, ins)
        lines.append(ins)
    return [f"{names[i]}: {ins}" if i in names else ins for i, ins in enumerate(lines)]


def native_body(mac, rows, directory):
    lines = [".text"]
    for i, (code, labels, _) in enumerate(rows):
        lines.extend(assembly(code, labels, i))
    data = ("\n".join(lines)+"\n").encode()
    path = directory/"checked.o"
    mac.call(["xcrun", "--sdk", "macosx", "clang", "-target", "arm64-apple-macos13",
              "-c", "-x", "assembler", "-o", path, "-"], data)
    obj = path.read_bytes()
    check(unpack_from("<4I", obj) == (0xfeedfacf, 0x100000c, 0, 1), "Apple object")
    check(obj[104:111] == b"__text\0" and unpack_from("<I", obj, 164)[0] == 0, "no text relocations")
    size, start = unpack_from("<QI", obj, 144)
    check(size == 4*sum(len(item[0]) for item in rows), "assembly length")
    return obj[start:start+size]


def object_file(code, symbols, platform):
    n = len(symbols)
    locals_count = sum(1 for _, public, _ in symbols if not public)
    start = 320 + len(code)
    table = (start+7) & ~7
    strings = table+16*n
    names = bytearray(b"\0")
    entries = bytearray()
    for name, public, offset in sorted(symbols, key=lambda item: item[1]):
        entries.extend(pack("<IBBHQ", len(names), 15 if public else 14, 1, 0, offset))
        names.extend(b"_"+name.encode()+b"\0")
    names.extend(bytes((-len(names)) % 8))
    meta = bytearray(320)
    pack_into("<8I", meta, 0, 0xfeedfacf, 0x100000c, 0, 1, 4, 280, 0, 0)
    pack_into("<II16s4Q4I", meta, 32, 25, 152, b"", 0, len(code), 320, len(code), 7, 7, 1, 0)
    pack_into("<16s16sQQ8I", meta, 104, b"__text", b"__TEXT", 0, len(code), 320, 4, table, 0,
              0x80000400, 0, 0, 0)
    os_id, version = {"macos": (1, 13), "ios": (2, 16)}[platform]
    pack_into("<6I", meta, 184, 50, 24, os_id, version << 16, 0, 0)
    pack_into("<6I", meta, 208, 2, 24, table, n, strings, len(names))
    pack_into("<8I", meta, 232, 11, 80, 0, locals_count, locals_count, n-locals_count, n, 0)
    return bytes(meta + code + bytes(table-start) + entries + names)


def zip_checked(*items, strict=False):
    if strict:
        items = tuple(list(values) for values in items)
        if len({len(v) for v in items}) > 1:
            raise ValueError("zip length")
    return zip(*items)
