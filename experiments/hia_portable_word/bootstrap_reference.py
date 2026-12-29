# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent references for the private 32-tag word bootstrap.

Adapted from experiments/hia_a64_self/packet.py and oracle.py. Retain
the old packet format and restrictions. Only verified u64 division is
added. Neither the serialized SSA nor these machine bytes go to a linker.
"""
from dataclasses import dataclass
import re
from struct import pack, pack_into, unpack_from

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_aarch64_direct import A64Code

MAGIC = int.from_bytes(b"HIA64SSA", "little")

LIMIT = 1 << 20
TAGS = ("", "function", "block", "ret", "jump", "branch", "const", "int.cast", "buffer.len",
        "buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le", "call", "select",
        "bool.and", "bool.or", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or",
        "bit.xor", "int.shl.checked", "int.shr.checked", "compare.eq", "compare.ne", "compare.lt",
        "compare.le", "compare.gt", "compare.ge", "buffer.fill_range", "int.div.checked")
WIDTH = {"bool": 1, "u8": 8, "u32": 32, "u64": 64, "usize": 64}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def number(s):
    need(re.fullmatch(r"v(?:0|[1-9][0-9]{0,3})", s) and int(s[1:]) < 1984, "SSA identifier")
    return int(s[1:])


@dataclass(frozen=True)
class Unit:
    raw: bytes
    core: str
    doc: dict
    packet: bytes
    rows: int


def admit(raw):
    program = assemble_program(raw)
    doc = program.as_dict()
    fs = doc["functions"]
    need(doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9") and
         set(doc) == {"schema", "module", "functions"} and 1 <= len(fs) <= 128, "verified Core profile")
    need([v["type"] for v in fs[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"]
         and fs[0]["returns"] == ["u32"], "private three-buffer entry")
    rows = []

    def row(op, d=0, imm=0, width=0, args=()):
        need(op in TAGS[1:], "unsupported operation "+op)
        rows.append(pack("<"+str(5+len(args))+"Q", TAGS.index(op), d, imm, width, len(args),
                         *(number(v) for v in args)))

    fns = {f["name"]: i for i, f in enumerate(fs)}
    edges = {i: set() for i in range(len(fs))}
    for i, f in enumerate(fs):
        blocks = f["blocks"]
        need(f["name"] == "f"+str(i) and f["entry"] == "b0" and 1 <= len(blocks) <= 128 and
             len(f["params"]) <= 64 and len(f["returns"]) == 1 and f["returns"][0] in WIDTH and
             blocks[0]["params"] == f["params"] and
             all(v["name"] == "v"+str(j) for j, v in enumerate(f["params"])), "function "+f["name"])
        row("function", i, len(f["params"]), WIDTH[f["returns"][0]])
        need(all(re.fullmatch(r"b(?:0|[1-9][0-9]{0,2})", b["id"]) and int(b["id"][1:]) < 128
                 for b in blocks), "block identifier")
        labels = {b["id"]: int(b["id"][1:]) for b in blocks}
        for j, b in enumerate(blocks):
            need(len(b["params"]) <= 64 and
                 all(v["type"] in WIDTH or v["type"] in ("readbuf", "mutbuf") for v in b["params"]),
                 "block "+b["id"])
            row("block", labels[b["id"]], args=[v["name"] for v in b["params"]])
            for ins in b["ops"]:
                op, args, out, attrs = (ins[k] for k in ("op", "args", "out", "attrs"))
                need(op in TAGS[6:] and len(out) <= 1 and len(args) <= 64 and (not out or out[0]["type"] in WIDTH),
                     "operation "+op)
                imm = 0
                if op == "int.div.checked":
                    need(out and out[0]["type"] == "u64" and len(args) == 2, "u64 checked division")
                if op == "const":
                    imm = int(attrs["value"])
                elif op == "call":
                    imm = fns[attrs["function"]]
                    need(imm != 0, "no calls to entry")
                    if imm == i:
                        need(ins is b["ops"][-1] and b["term"] == {"op": "ret", "values": [out[0]["name"]]},
                             "non-tail recursion")
                    else:
                        edges[i].add(imm)
                elif op == "int.cast":
                    need(attrs == {"mode": "wrap"}, "cast mode")
                else:
                    need(not attrs, "unsupported attributes")
                row(op, number(out[0]["name"]) if out else 0, imm, WIDTH[out[0]["type"]] if out else 0, args)
            t = b["term"]
            if t["op"] == "ret":
                row("ret", args=t["values"])
            elif t["op"] == "jump":
                row("jump", labels[t["target"]], args=t["args"])
            else:
                need(t["op"] == "branch", "terminator")
                yes, no = t["then"], t["else"]
                row("branch", labels[yes["target"]], labels[no["target"]], len(yes["args"]),
                    [t["cond"], *yes["args"], *no["args"]])
    complete = set()

    def check(i, stack):
        need(i not in stack, "recursion")
        if i not in complete:
            for dest in edges[i]:
                check(dest, stack | {i})
            complete.add(i)

    for i in edges:
        check(i, set())
    body = b"".join(rows)
    need(len(rows) <= 16000 and len(body)+40 <= LIMIT, "SSA capacity")
    payload = pack("<5Q", MAGIC, len(body)+40, len(rows), len(fs), 1)+body
    return Unit(raw, program.sha256, doc, payload, len(rows))


CC = {"eq": "e", "ne": "ne", "lt": "b", "le": "be", "gt": "a", "ge": "ae"}
BITS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64, "bool": 1}


def reference(unit):
    c = A64Code()
    emit = c._word
    def mem(read, reg, nth, base=31):
        need(0 <= nth < 4096, "slot")
        emit((0xf9400000 if read else 0xf9000000) | (nth << 10) | (base << 5) | reg)

    def n(v):
        return (64 + number(v))*2

    def copy(source, dest):
        mem(True, 9, source)
        mem(True, 10, source+1)
        mem(False, 9, dest)
        mem(False, 10, dest+1)

    def arguments(args):
        for i, a in enumerate(args):
            copy(n(a), 2*i)

    def edge(dest, args):
        arguments(args)
        params = blocks[dest]["params"]
        need(len(args) == len(params), "edge arity")
        for j, v in enumerate(params):
            copy(j*2, n(v["name"]))
        c.jmp(fn["name"]+"_"+dest)

    def guard(condition):
        emit(0x54000000 | 4 << 5 | c._condition(condition))
        c.mov_imm("x0", 86)
        c.mov_imm("x8", 94)
        emit(0xd4000001)

    def compare_imm(reg, value):
        emit(0xf100001f | reg << 5 | value << 10)
        c.flags = "subtract"

    def memory(op, args):
        word = op.endswith(".u64.le")
        write = op.startswith("buffer.store")
        mem(True, 12, n(args[0])+1)
        c.cmp("x10", "x12")
        guard("b")
        if word:
            emit(0xcb000000 | 10 << 16 | 12 << 5 | 12)
            compare_imm(12, 8)
            guard("ae")
        c.add("x9", "x10")
        memop = {False: 0x39400000, True: 0xf9400000}[word]
        emit((memop ^ (0x400000 if write else 0)) | 9 << 5 | (11 if write else 9))

    def fill(args):
        mem(True, 13, n(args[0])+1)
        c.cmp("x10", "x13")
        guard("be")
        emit(0xcb000000 | 10 << 16 | 13 << 5 | 13)
        c.cmp("x11", "x13")
        guard("be")
        c.add("x9", "x10")
        emit(0xb4000000 | 5 << 5 | 11)
        emit(0x39000000 | 9 << 5 | 12)
        emit(0x91000000 | 1 << 10 | 9 << 5 | 9)
        emit(0xf1000000 | 1 << 10 | 11 << 5 | 11)
        emit(0x54000001 | ((-3 & 0x7ffff) << 5))

    def op(ins):
        name = ins["op"]
        args, attrs = ins["args"], ins["attrs"]
        out = ins["out"]
        ty = out[0]["type"] if out else None
        if name == "const":
            c.mov_imm("x9", int(attrs["value"]))
        elif name == "call":
            symbol = attrs["function"]
            if symbol == fn["name"]:
                edge(fn["entry"], args)
                return
            arguments(args)
            c.mov_rr("x0", "sp")
            c.call(symbol)
        elif name == "buffer.len":
            mem(True, 9, n(args[0])+1)
        else:
            for j, v in enumerate(args):
                mem(True, j+9, n(v))
            if name == "buffer.fill_range":
                fill(args)
                return
            if name.startswith("buffer."):
                memory(name, args)
                if not out:
                    return
            elif name == "select":
                compare_imm(9, 0)
                emit(0x9a800000 | 11 << 16 | 1 << 12 | 10 << 5 | 9)
            elif name == "int.cast":
                pass
            elif name in ("bit.and", "bool.and"):
                c.and_("x9", "x10")
            elif name in ("bit.or", "bool.or", "bit.xor"):
                emit((0xca000000 if name == "bit.xor" else 0xaa000000) | 10 << 16 | 9 << 5 | 9)
            elif name == "int.add.wrap":
                c.add("x9", "x10")
            elif name == "int.sub.wrap":
                c.sub("x9", "x10")
            elif name == "int.mul.wrap":
                emit(0x9b007c00 | 10 << 16 | 9 << 5 | 9)
            elif name == "int.div.checked":
                need(ty == "u64", "division type")
                compare_imm(10, 0)
                guard("ne")
                emit(0x9ac00800 | 10 << 16 | 9 << 5 | 9)
            elif name in ("int.shl.checked", "int.shr.checked"):
                compare_imm(10, BITS[ty])
                guard("b")
                c.shift_cl(name.split(".")[1], "x9")
            else:
                need(name.startswith("compare."), "unhandled "+name)
                c.cmp("x9", "x10")
                c.setcc(CC[name.split(".")[1]], "x9")
        if ty == "u8":
            emit(0x53000000 | 7 << 10 | 9 << 5 | 9)
        elif ty == "u32":
            emit(0x2a0003e0 | 9 << 16 | 9)
        slot = n(out[0]["name"])
        mem(False, 9, slot)
        mem(False, 31, slot+1)

    for fn in unit.doc["functions"]:
        entry = fn["name"] == "f0"
        c.label(fn["name"])
        c.push("x29")
        c.mov_rr("x29", "sp")
        emit(0xd14003ff | 8 << 10)
        for j, arg in enumerate(fn["params"]):
            dest = n(arg["name"])
            if entry:
                mem(False, 2*j, dest)
                mem(False, 2*j+1, dest+1)
            else:
                mem(True, 9, 2*j, base=0)
                mem(True, 10, 2*j+1, base=0)
                mem(False, 9, dest)
                mem(False, 10, dest+1)
        blocks = {b["id"]: b for b in fn["blocks"]}
        for label, block in blocks.items():
            c.label(fn["name"]+"_"+label)
            for ins in block["ops"]:
                op(ins)
            t = block["term"]
            if t["op"] == "ret":
                mem(True, 0, n(t["values"][0]))
                c.leave()
                c.ret()
            elif t["op"] == "jump":
                edge(t["target"], t["args"])
            else:
                mem(True, 9, n(t["cond"]))
                compare_imm(9, 0)
                fix = c.offset()
                emit(0)
                edge(t["then"]["target"], t["then"]["args"])
                distance = (c.offset() - fix)//4
                need(0 < distance < 1 << 18, "local branch")
                pack_into("<I", c.data, fix, 0x54000000 | (distance << 5))
                edge(t["else"]["target"], t["else"]["args"])
    raw, relocations = c.finalize()
    text = bytearray(raw)
    for r in relocations:
        off = r["offset"]
        delta = c.labels[r["symbol"]]-off
        need(r["type"] == 283 and r["addend"] == 0 and delta % 4 == 0 and -(1 << 27) <= delta < 1 << 27 and
             unpack_from("<I", raw, off)[0] == 0x94000000, "internal call")
        pack_into("<I", text, off, 0x94000000 | ((delta >> 2) & 0x3ffffff))
    need(len(text) <= LIMIT, "code capacity "+str(len(text)))
    return bytes(text)
