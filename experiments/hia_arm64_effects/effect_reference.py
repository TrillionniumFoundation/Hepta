# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Comparison only. Render a typed Core into independent A64 mnemonic statements."""
from pathlib import Path
from struct import pack, unpack_from
import subprocess

NARROW = {"bool": 1, "u8": 8, "u32": 32}
DOUBLE = {"buffer", "readbuf", "mutbuf"}


def need(test, label):
    if not test:
        raise ValueError(label)


def statements(doc):
    code = []
    labels = {}
    functions = {fn["name"]: f".Lf{i}" for i, fn in enumerate(doc["functions"])}

    def label(name):
        need(name not in labels, "duplicate label")
        labels[name] = len(code)

    def op(*rows):
        code.extend(rows)

    def check(predicate):
        op(predicate + " .+8", "brk #0")

    def truncate(reg, kind):
        if kind in NARROW:
            op(f"ubfx x{reg}, x{reg}, #0, #{NARROW[kind]}")

    def stack(mnemonic, reg, address):
        op(f"{mnemonic} x{reg}, [sp, #{address}]")

    def io(names, dst, signature=False):
        reg = 0
        for name in names:
            pos, kind = bindings[name]
            if signature:
                truncate(reg, kind)
            for offset in ([0, 8] if kind in DOUBLE else [0]):
                need(reg < 8, "register profile")
                stack("str" if dst else "ldr", reg, pos + offset)
                reg += 1

    def allocate(optional, page):
        op("movz x2, #4096", "cmp x0, x2")
        if optional:
            op("cset x2, ls", "csel x1, x0, xzr, ls")
        else:
            check("b.ls")
            op("mov x1, x0")
        op(f"add x0, sp, #{page}, lsl #12", "mov x3, x1", "cbz x3, .+16",
           "sub x3, x3, #1", "strb wzr, [x0, x3]", "cbnz x3, .-8")

    def copy(move):
        if move:
            op("mov x6, x4", "mov x5, x3", "mov x4, x2", "mov x3, x1", "mov x2, x0")
        for pos, length in [(4, 1), (5, 3)]:
            op(f"cmp x{pos}, x{length}")
            check("b.ls")
            op(f"sub x7, x{length}, x{pos}", "cmp x6, x7")
            check("b.ls")
        op("add x0, x0, x4", "add x2, x2, x5", "cbz x6, .+48", "cmp x0, x2",
           "b.hi .+24", "ldrb w4, [x2], #1", "strb w4, [x0], #1", "subs x6, x6, #1",
           "b.ne .-12", "b .+20", "sub x6, x6, #1", "ldrb w4, [x2, x6]",
           "strb w4, [x0, x6]", "cbnz x6, .-12")

    def operation(ins):
        nonlocal page
        tag, dest, attrs = ins["op"], ins["out"], ins["attrs"]
        if tag in ("owner.drop", "loan.end"):
            return
        io(ins["args"], False)
        if tag == "call":
            op("bl " + functions[attrs["function"]])
        elif tag == "chain.empty":
            op("movz x0, #0")
        elif tag == "const":
            n = int(attrs["value"])
            op(f"movz x0, #{n & 65535}")
            for bit in (16, 32, 48):
                op(f"movk x0, #{(n >> bit) & 65535}, lsl #{bit}")
        elif tag in ("borrow.read", "borrow.mut", "owner.move"):
            pass
        elif tag in ("buffer.new", "buffer.try_new"):
            page += 1
            if "buffer" in fn["returns"]:
                need(ins["args"][0] in zero_lengths, "escaping storage")
                op("movz x0, #0", "movz x1, #0", "movz x2, #1")
            else:
                allocate(tag == "buffer.try_new", page)
        elif tag in ("buffer.copy_range", "buffer.move_within"):
            copy(tag == "buffer.move_within")
        elif tag in ("buffer.store", "buffer.load"):
            op("cmp x2, x1")
            check("b.lo")
            op("ldrb w0, [x0, x2]" if tag == "buffer.load" else "strb w3, [x0, x2]")
        elif tag == "buffer.len":
            op("mov x0, x1")
        else:
            kind = dest[0]["type"]
            if tag.startswith("compare."):
                cond = {"lt": "lo", "gt": "hi", "eq": "eq", "ne": "ne", "le": "ls", "ge": "hs"}
                op("cmp x0, x1", "cset x0, " + cond[tag.partition(".")[2]])
            elif tag == "select":
                op("cmp x0, #0", "csel x0, x1, x2, ne")
            elif tag == "int.mul.checked":
                op("umulh x2, x0, x1", "cbz x2, .+8", "brk #0", "mul x0, x0, x1")
            elif tag == "int.add.checked":
                op("adds x0, x0, x1")
                check("b.lo")
            elif tag == "int.sub.checked":
                op("subs x0, x0, x1")
                check("b.hs")
            elif tag == "int.div.checked":
                op("cbnz x1, .+8", "brk #0", "udiv x0, x0, x1")
            elif tag != "int.cast":
                mnemonic = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "mul",
                            "bool.and": "and", "bit.and": "and", "bit.xor": "eor"}[tag]
                op(mnemonic + " x0, x0, x1")
            if kind in NARROW and (tag in ("int.mul.checked", "int.add.checked") or attrs.get("mode") == "checked"):
                op(f"lsr x1, x0, #{NARROW[kind]}", "cbz x1, .+8", "brk #0")
            truncate(0, kind)
        io([v["name"] for v in dest], True)

    def transfer(edge):
        target = edge["target"]
        args = edge["args"]
        for phase in [0, 1]:
            for i, (name, param) in enumerate(zip(args, blocks[target]["params"], strict=True)):
                temp = 3072 + i*16
                a, kind = bindings[name]
                b = bindings[param["name"]][0]
                if phase == 0:
                    b = temp
                else:
                    a = temp
                for k in ([0, 8] if kind in DOUBLE else [0]):
                    stack("ldr", 0, a+k)
                    stack("str", 0, b+k)
        op("b " + jumps[target])

    symbols = []
    page = 0
    for f, fn in enumerate(doc["functions"]):
        args = fn["params"]
        blocks = {b["id"]: b for b in fn["blocks"]}
        need(fn["entry"] == next(iter(blocks)) and fn["blocks"][0]["params"] == args, "entry")
        jumps = {name: f".Lb{f}_{i}" for i, name in enumerate(blocks)}
        bindings = {}
        zero_lengths = set()
        pages = 1
        for block in blocks.values():
            seq = list(block["params"])
            for ins in block["ops"]:
                pages += ins["op"] in ("buffer.new", "buffer.try_new")
                seq += ins["out"]
                if ins["op"] == "const" and ins["attrs"]["value"] == 0:
                    zero_lengths.add(ins["out"][0]["name"])
            for entry in seq:
                need(entry["name"] not in bindings, "second binding")
                bindings[entry["name"]] = (16*(len(bindings)+1), entry["type"])
        need(len(bindings) <= 187 and pages <= 4, "stack profile")
        start = len(code)*4
        label(functions[fn["name"]])
        page = 0
        for _ in range(pages):
            op("sub sp, sp, #1, lsl #12", "str x30, [sp]")
        io([a["name"] for a in args], True, True)
        for block in blocks.values():
            label(jumps[block["id"]])
            for ins in block["ops"]:
                operation(ins)
            term = block["term"]
            if term["op"] == "branch":
                stack("ldr", 0, bindings[term["cond"]][0])
                alt = ".Lelse" + str(len(code))
                op("cbz x0, " + alt)
                transfer(term["then"])
                label(alt)
                transfer(term["else"])
            elif term["op"] == "ret":
                io(term["values"], False)
                op("ldr x30, [sp]", f"add sp, sp, #{pages}, lsl #12", "ret")
            elif term["op"] == "jump":
                transfer(term)
            else:
                need(term["op"] == "trap", "terminator")
                op("brk #0")
        name = fn["name"]
        symbols.append((name, name in doc.get("exports", []), start, len(code)*4-start))
    return code, labels, symbols


def clang_text(code, labels):
    lines = [".text"]
    sites = {}
    for key, i in labels.items():
        sites.setdefault(i, []).append(key)
    for i, ins in enumerate(code):
        lines.extend(label + ":" for label in sites.get(i, ()))
        lines.append(ins)
    result = subprocess.run(["clang-21", "-target", "aarch64-linux-gnu", "-c", "-x", "assembler",
                             "-o", "-", "-"], input=("\n".join(lines)+"\n").encode(),
                            check=True, capture_output=True, timeout=10)
    raw = result.stdout
    table, = unpack_from("<Q", raw, 40)
    size, count, names = unpack_from("<HHH", raw, 58)
    pool, = unpack_from("<Q", raw, table + names*size + 24)
    chunks = []
    for i in range(count):
        p = table + size*i
        index, kind = unpack_from("<II", raw, p)
        need(kind not in (4, 9), "unexpected relocation")
        if raw[pool+index:pool+index+6] == b".text\0":
            offset, length = unpack_from("<QQ", raw, p+24)
            chunks.append(raw[offset:offset+length])
    need(len(chunks) == 1 and len(chunks[0]) == 4*len(code), "reference .text")
    return chunks[0]


def expected(text, symbols):
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    strings = bytearray(b"\0")
    table = bytearray(24)
    local = 1
    for name, exported, offset, size in sorted(symbols, key=lambda item: item[1]):
        local += not exported
        table += pack("<IBBHQQ", len(strings), 0x12 if exported else 2, 0, 1, offset, size)
        strings += name.encode() + b"\0"
    records = bytearray(64)
    data = bytearray()

    def section(name, typ, flags, blob, alignment, link=0, info=0, entry=0):
        data.extend(bytes(-len(data) % alignment))
        records.extend(pack("<IIQQQQIIQQ", names.index(name.encode()+b"\0"), typ, flags, 0,
                            64+len(data), len(blob), link, info, alignment, entry))
        data.extend(blob)

    section(".text", 1, 6, text, 4)
    section(".symtab", 2, 0, table, 8, 3, local, 24)
    section(".strtab", 3, 0, strings, 1)
    section(".shstrtab", 3, 0, names, 1)
    data.extend(bytes(-len(data) % 8))
    header = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 183, 1, 0, 0,
                  64+len(data), 0, 64, 0, 0, 64, 5, 4)
    return header + data + records
