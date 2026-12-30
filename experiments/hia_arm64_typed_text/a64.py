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


def wrapper(doc, fn):
    args = [p["type"] for p in fn["params"]]
    public = (len(fn["returns"]) == 1 and fn["returns"][0] not in DOUBLE | {"chain"}
              and not (set(args) & {"chain", "buffer"}) and len(args) + sum(x in DOUBLE for x in args) <= 8)
    if "exports" in doc:
        if fn["name"] not in doc["exports"]:
            return False
        need(public, "public interface")
    return public


def statements(doc):
    code = []
    labels = {}
    functions = {fn["name"]: f".Lf{i}" for i, fn in enumerate(doc["functions"])}

    def label(name):
        need(name not in labels, "duplicate label")
        labels[name] = len(code)

    def op(*rows):
        code.extend(rows)

    def check(predicate, reason):
        op(predicate + " .+8", f"brk #{reason}")

    def truncate(reg, kind):
        if kind == "i32":
            op(f"sxtw x{reg}, w{reg}")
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
                need(reg < 10, "register profile")
                stack("str" if dst else "ldr", reg, pos + offset)
                reg += 1

    def allocate(optional):
        op("sub x2, x11, x10", "movz x8, #4096", "cmp x2, x8", "csel x2, x2, x8, ls", "cmp x0, x2")
        if optional:
            op("cset x2, ls", "csel x1, x0, xzr, ls")
        else:
            check("b.ls", 3)
            op("mov x1, x0")
        op("mov x0, x10", "add x10, x10, x1", "mov x3, x1", "cbz x3, .+16",
           "sub x3, x3, #1", "strb wzr, [x0, x3]", "cbnz x3, .-8")

    def copy(move):
        if move:
            op("mov x6, x4", "mov x5, x3", "mov x4, x2", "mov x3, x1", "mov x2, x0")
        for pos, length in [(4, 1), (5, 3)]:
            op(f"cmp x{pos}, x{length}")
            check("b.ls", 2)
            op(f"sub x7, x{length}, x{pos}", "cmp x6, x7")
            check("b.ls", 2)
        op("add x0, x0, x4", "add x2, x2, x5", "cbz x6, .+48", "cmp x0, x2",
           "b.hi .+24", "ldrb w4, [x2], #1", "strb w4, [x0], #1", "subs x6, x6, #1",
           "b.ne .-12", "b .+20", "sub x6, x6, #1", "ldrb w4, [x2, x6]",
           "strb w4, [x0, x6]", "cbnz x6, .-12")

    def operation(ins):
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
            allocate(tag == "buffer.try_new")
        elif tag in {"buffer.fill_range", "buffer.fill"}:
            if tag == "buffer.fill":
                op("mov x4, x2", "mov x3, x1", "movz x2, #0")
            op("cmp x2, x1")
            check("b.ls", 2)
            op("sub x1, x1, x2", "cmp x3, x1")
            check("b.ls", 2)
            op("add x0, x0, x2", "cbz x3, .+16", "sub x3, x3, #1", "strb w4, [x0, x3]", "cbnz x3, .-8")
        elif tag == "chain.try_push":
            op("movz x3, #0", "add x9, x10, #7", "and x9, x9, #-8", "sub x8, x11, x9",
               "cmp x8, #24", "b.lo .+36", "str x0, [x9]", "str x1, [x9, #8]", "str x2, [x9, #16]",
               "add x10, x9, #24", "mov x0, x9", "movz x1, #0", "movz x2, #0", "movz x3, #1")
        elif tag == "chain.pop":
            op("movz x1, #0", "movz x2, #0", "movz x3, #0", "cbz x0, .+20",
               "ldr x1, [x0, #8]", "ldr x2, [x0, #16]", "ldr x0, [x0]", "movz x3, #1")
        elif tag == "chain.is_empty":
            op("cmp x0, #0", "cset x0, eq")
        elif tag in ("chain.head_read", "chain.head_mut"):
            op("cbnz x0, .+8", "brk #2", "ldr x1, [x0, #16]", "ldr x0, [x0, #8]")
        elif tag in ("buffer.copy", "buffer.copy_range", "buffer.move_within"):
            if tag == "buffer.copy":
                op("mov x6, x4", "movz x4, #0", "movz x5, #0")
            copy(tag == "buffer.move_within")
        elif tag in ("buffer.store.u64.le", "buffer.load.u64.le"):
            op("cmp x2, x1")
            check("b.ls", 2)
            op("sub x4, x1, x2", "cmp x4, #8")
            check("b.hs", 2)
            op("ldr x0, [x0, x2]" if tag == "buffer.load.u64.le" else "str x3, [x0, x2]")
        elif tag in ("buffer.store", "buffer.load"):
            op("cmp x2, x1")
            check("b.lo", 2)
            op("ldrb w0, [x0, x2]" if tag == "buffer.load" else "strb w3, [x0, x2]")
        elif tag == "buffer.len":
            op("mov x0, x1")
        else:
            kind = dest[0]["type"]
            if tag in {"int.div.checked", "int.rem.checked"}:
                op("cbnz x1, .+8", "brk #5")
                signed = kind in {"i32", "i64"}
                if signed:
                    op("cmn x1, #1")
                    if kind == "i32":
                        op("b.ne .+24", "movz x2, #32768, lsl #16", "sxtw x2, w2")
                    else:
                        op("b.ne .+20", "movz x2, #32768, lsl #48")
                    op("cmp x0, x2")
                    check("b.ne", 4)
                mnemonic = "sdiv " if signed else "udiv "
                if tag == "int.rem.checked":
                    op(mnemonic + "x2, x0, x1", "msub x0, x2, x1, x0")
                else:
                    op(mnemonic + "x0, x0, x1")
                if not signed:
                    truncate(0, kind)
            elif kind in {"i32", "i64"} and (tag in {"int.mul.checked", "int.neg.checked",
                    "int.add.checked", "int.sub.checked"} or (tag == "int.cast" and attrs["mode"] == "checked")):
                if tag == "int.mul.checked":
                    op("smulh x2, x0, x1", "mul x0, x0, x1", "cmp x2, x0, asr #63")
                    check("b.eq", 4)
                elif tag != "int.cast":
                    op({"int.sub.checked": ("sub" if kind == "i32" else "subs") + " x0, x0, x1",
                        "int.add.checked": "adds x0, x0, x1", "int.neg.checked": "negs x0, x0"}[tag])
                    if kind == "i64":
                        check("b.vc", 4)
                if kind == "i32":
                    op("sxtw x1, w0", "cmp x0, x1")
                    check("b.eq", 4)
            else:
                if tag.startswith("compare."):
                    cond = {"lt": "lo", "gt": "hi", "eq": "eq", "ne": "ne", "le": "ls", "ge": "hs"}
                    if bindings[ins["args"][0]][1] in ("i32", "i64"):
                        cond = {name: name for name in cond}
                    op("cmp x0, x1", "cset x0, " + cond[tag.partition(".")[2]])
                elif tag == "select":
                    op("cmp x0, #0", "csel x0, x1, x2, ne")
                elif tag == "int.mul.checked":
                    op("umulh x2, x0, x1", "cbz x2, .+8", "brk #4", "mul x0, x0, x1")
                elif tag == "int.add.checked":
                    op("adds x0, x0, x1")
                    check("b.lo", 4)
                elif tag in {"int.shr.checked", "int.shl.checked"}:
                    op(f"cmp x1, #{NARROW.get(kind, 64)}")
                    check("b.lo", 4)
                    op(("lsrv" if tag == "int.shr.checked" else "lslv") + " x0, x0, x1")
                elif tag == "int.sub.checked":
                    op("subs x0, x0, x1")
                    check("b.hs", 4)
                elif tag in {"bit.not", "bool.not"}:
                    op("mvn x0, x0")
                elif tag in {"bit.or", "bool.or"}:
                    op("orr x0, x0, x1")
                elif tag != "int.cast":
                    mnemonic = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "mul",
                                "bool.and": "and", "bit.and": "and", "bit.xor": "eor"}[tag]
                    op(mnemonic + " x0, x0, x1")
                if kind in NARROW and (tag in ("int.mul.checked", "int.add.checked") or attrs.get("mode") == "checked"):
                    op(f"lsr x1, x0, #{NARROW[kind]}", "cbz x1, .+8", "brk #4")
                truncate(0, kind)
        io([v["name"] for v in dest], True)

    def transfer(edge):
        target = edge["target"]
        args = edge["args"]
        for phase in [0, 1]:
            for i, (name, param) in enumerate(zip(args, blocks[target]["params"], strict=True)):
                temp = 16 + i*16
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
    for f, fn in enumerate(doc["functions"]):
        args = fn["params"]
        blocks = {b["id"]: b for b in fn["blocks"]}
        need(blocks[fn["entry"]]["params"] == args, "entry")
        jumps = {name: f".Lb{f}_{i}" for i, name in enumerate(blocks)}
        bindings = {}
        for block in blocks.values():
            seq = list(block["params"])
            for ins in block["ops"]:
                seq += ins["out"]
            for entry in seq:
                need(entry["name"] not in bindings, "second binding")
                bindings[entry["name"]] = (1024 + 16*len(bindings), entry["type"])
        pages = (1024 + 16*len(bindings) + 4095)//4096
        need(pages <= 6, "stack profile")
        start = len(code)*4
        if wrapper(doc, fn) and "alloc" in fn["effects"]:
            for _ in range(4):
                op("sub sp, sp, #1, lsl #12", "str x30, [sp]")
            op("add x10, sp, #16", "add x11, sp, #4, lsl #12", "bl .+16",
               "ldr x30, [sp]", "add sp, sp, #4, lsl #12", "ret")
        label(functions[fn["name"]])
        for _ in range(pages):
            op("sub sp, sp, #1, lsl #12", "str x30, [sp]")
        io([a["name"] for a in args], True, True)
        if next(iter(blocks)) != fn["entry"]:
            op("b " + jumps[fn["entry"]])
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
                need(term["code"] == "user", "explicit trap")
                op("brk #1")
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
