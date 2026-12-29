"""Independent comparison encoder extended from hia_a64_copy/reference_copy.py.

These historical modules keep their original opcodes and behavior. The private
tags appended here are consumed by this separate experiment only.
"""
import re
from struct import pack, pack_into, unpack_from
from hepta.hia_machine_aarch64_direct import A64Code

from hepta.hia_agent_assembly import assemble_program
from author import MAGIC
from packet import Unit, WIDTH, need
from compose import TAGS as ORIGINAL_TAGS, PACKET, FIXUPS

TAGS = (*ORIGINAL_TAGS, "buffer.copy_range", "borrow.read", "loan.end", "buffer.load.u64.be",
        "buffer.store.u64.be", "buffer.fill", "buffer.swap", "buffer.move_within")


def check_loans(ops):
    # Only a single local read loan of a mutable view, zero or three casts,
    # exactly one disjoint checked copy, and an immediate loan end.
    end = None
    for i, ins in enumerate(ops):
        if ins["op"] == "borrow.read":
            need(end is None, "nested loan")
            child = ins["out"][0]["name"]
            j = i+1
            while j < len(ops) and ops[j]["op"] == "int.cast":
                need(ops[j]["out"][0]["type"] == "usize", "cast inside loan")
                j += 1
            need(j-i in (1,4) and j+1 < len(ops), "local loan shape")
            use, close = ops[j:j+2]
            need(use["op"] == "buffer.copy_range" and use["args"][1] == child and
                 use["args"][0] != ins["args"][0], "loan copy")
            need(close["op"] == "loan.end" and close["args"] == [child], "local close")
            end = j+1
        elif ins["op"] == "loan.end":
            need(i == end, "unbound close")
            end = None
    need(end is None, "open loan")


def number(s):
    need(re.fullmatch(r"v(?:0|[1-9][0-9]{0,3})", s) and int(s[1:]) < 2240, "SSA identifier")
    return int(s[1:])


def admit(raw):
    program = assemble_program(raw)
    doc = program.as_dict()
    fs = doc["functions"]
    need(doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9") and
         set(doc) == {"schema", "module", "functions"} and 1 <= len(fs) <= 192, "verified Core profile")
    need([v["type"] for v in fs[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"]
         and fs[0]["returns"] == ["u32"], "private three-buffer entry")
    rows = []

    def row(op, d=0, imm=0, width=0, args=()):
        need(op in TAGS[1:], "unsupported operation "+op)
        rows.append(pack("<"+str(5+len(args))+"Q", TAGS.index(op), d, imm, width, len(args),
                         *(number(v) for v in args)))

    fns = {f["name"]: i for i, f in enumerate(fs)}
    extent = 0
    fixups = 0
    for i, f in enumerate(fs):
        blocks = f["blocks"]
        need(f["name"] == "f"+str(i) and f["entry"] == "b0" and 1 <= len(blocks) <= 256 and
             len(f["params"]) <= 64 and len(f["returns"]) == 1 and f["returns"][0] in WIDTH and
             blocks[0]["params"] == f["params"] and
             all(v["name"] == "v"+str(j) for j, v in enumerate(f["params"])), "function "+f["name"])
        row("function", i, len(f["params"]), WIDTH[f["returns"][0]])
        need(all(re.fullmatch(r"b(?:0|[1-9][0-9]{0,2})", b["id"]) and int(b["id"][1:]) < 256
                 for b in blocks), "block identifier")
        labels = {b["id"]: int(b["id"][1:]) for b in blocks}
        extent += max(labels.values())+2
        fixups += sum((2 if b["term"]["op"] == "branch" else int(b["term"]["op"] == "jump"))
                      + sum(op["op"] == "call" for op in b["ops"]) for b in blocks)
        need(extent <= 6200 and fixups <= FIXUPS, "label and fixup capacity")
        for j, b in enumerate(blocks):
            need(len(b["params"]) <= 64 and
                 all(v["type"] in WIDTH or v["type"] in ("readbuf", "mutbuf") for v in b["params"]),
                 "block "+b["id"])
            row("block", labels[b["id"]], args=[v["name"] for v in b["params"]])
            check_loans(b["ops"])
            kinds = {v["name"]:v["type"] for v in b["params"]}
            for ins in b["ops"]:
                op, args, out, attrs = (ins[k] for k in ("op", "args", "out", "attrs"))
                if op == "borrow.read":
                    need(kinds.get(args[0]) == "mutbuf", "borrowed parent type")
                if out:
                    kinds[out[0]["name"]] = out[0]["type"]
                need(op in TAGS[6:] and len(out) <= 1 and len(args) <= 64 and
                     (not out or out[0]["type"] in WIDTH or op == "borrow.read"),
                     "operation "+op)
                imm = 0
                if op == "const":
                    imm = int(attrs["value"])
                elif op == "call":
                    imm = fns[attrs["function"]]
                    need(imm != 0, "no calls to entry")
                elif op == "int.cast":
                    need(attrs == {"mode": "wrap"}, "cast mode")
                else:
                    need(not attrs, "unsupported attributes")
                row(op, number(out[0]["name"]) if out else 0, imm, (128 if op == "borrow.read" else WIDTH[out[0]["type"]]) if out else 0, args)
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
    # Cycles are permitted only in the guarded native profile. All
    # non-tail calls use its explicit 127-call stack budget.
    body = b"".join(rows)
    need(len(rows) <= 16000 and len(body)+40 <= PACKET, "SSA capacity")
    payload = pack("<5Q", MAGIC, len(body)+40, len(rows), len(fs), 1)+body
    return Unit(raw, program.sha256, doc, payload, len(rows))


CC = {"eq": "e", "ne": "ne", "lt": "b", "le": "be", "gt": "a", "ge": "ae"}
BITS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64, "bool": 1}


def reference(unit, *, edited=False):
    c = A64Code()
    emit = c._word
    def mem(read, reg, nth, base=31):
        need(0 <= nth < 4608, "slot")
        if nth >= 4096:
            need(base == 31, "high local slot")
            emit(0x91400000 | 8 << 10 | 31 << 5 | 15)
            base = 15
            nth -= 4096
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
        word = op.endswith((".u64.le", ".u64.be"))
        reverse = op.endswith(".u64.be")
        write = op.startswith("buffer.store")
        if reverse and write:
            emit(0xdac00c00 | 11 << 5 | 11)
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
        if reverse and not write:
            emit(0xdac00c00 | 9 << 5 | 9)

    def fill(args, loaded=False):
        if not loaded:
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

    def swap(args):
        mem(True, 12, n(args[0])+1)
        for slot in (10, 11):
            c.cmp("x"+str(slot), "x12")
            guard("b")
        for index in (10, 11):
            emit(0x8b000000 | index << 16 | 9 << 5 | (index+3))
        for reg in (10, 11):
            emit(0x39400000 | (reg+3) << 5 | reg)
        for reg in (10, 11):
            emit(0x39000000 | (reg+3) << 5 | (21-reg))

    def copy_range(args, overlap=False):
        mem(True, 14, n(args[0])+1)
        mem(True, 17, n(args[0 if overlap else 1])+1)
        for offset, size in ((11, 14), (12, 17)):
            emit(0xeb00001f | size << 16 | offset << 5)
            c.flags = "subtract"
            guard("be")
            emit(0xcb000000 | offset << 16 | size << 5 | size)
            emit(0xeb00001f | size << 16 | 13 << 5)
            c.flags = "subtract"
            guard("be")
        for pointer, delta in ((9, 11), (10, 12)):
            emit(0x8b000000 | delta << 16 | pointer << 5 | pointer)
        jump = c.offset()
        emit(0)
        if overlap:
            c.cmp("x11", "x12")
            direction = c.offset()
            emit(0)
            for pointer in (9,10):
                emit(0x8b000000 | 13 << 16 | pointer << 5 | pointer)
            reverse = c.offset()
            for reg in (10,9):
                emit(0xd1000000 | 1 << 10 | reg << 5 | reg)
            emit(0x39400000 | 10 << 5 | 14)
            emit(0x39000000 | 9 << 5 | 14)
            emit(0xf1000000 | 1 << 10 | 13 << 5 | 13)
            back = ((reverse-c.offset()) // 4) & 0x7ffff
            emit(0x54000001 | back << 5)
            done = c.offset()
            emit(0)
            pack_into("<I", c.data, direction, 0x54000009 | ((c.offset()-direction)//4 << 5))
        loop = c.offset()
        emit(0x39400000 | 10 << 5 | 14)
        emit(0x39000000 | 9 << 5 | 14)
        for reg in (10, 9):
            emit(0x91000000 | 1 << 10 | reg << 5 | reg)
        emit(0xf1000000 | 1 << 10 | 13 << 5 | 13)
        back = ((loop-c.offset()) // 4) & 0x7ffff
        emit(0x54000001 | back << 5)
        if overlap:
            pack_into("<I", c.data, done, 0x14000000 | ((c.offset()-done)//4))
        forward = (c.offset()-jump) // 4
        pack_into("<I", c.data, jump, 0xb4000000 | forward << 5 | 13)

    def op(ins):
        name = ins["op"]
        args, attrs = ins["args"], ins["attrs"]
        out = ins["out"]
        ty = out[0]["type"] if out else None
        if name == "borrow.read":
            copy(n(args[0]), n(out[0]["name"]))
            return
        if name == "loan.end":
            for delta in (0, 1):
                mem(False, 31, n(args[0])+delta)
            return
        if name == "buffer.move_within":
            for j, value in enumerate([args[0], *args]):
                mem(True, 9+j, n(value))
            copy_range(args, overlap=True)
            return
        if name == "buffer.fill":
            mem(True, 9, n(args[0]))
            mem(True, 12, n(args[1]))
            mem(True, 11, n(args[0])+1)
            mem(True, 13, n(args[0])+1)
            emit(0xaa000000 | 31 << 16 | 31 << 5 | 10)
            fill(args, loaded=True)
            return
        if name == "const":
            c.mov_imm("x9", int(attrs["value"]))
        elif name == "call":
            symbol = attrs["function"]
            if (symbol == fn["name"] and ins is block["ops"][-1] and
                    block["term"] == {"op":"ret", "values":[out[0]["name"]]}):
                edge(fn["entry"], args)
                return
            arguments(args)
            c.mov_rr("x0", "sp")
            emit(0xf1000000 | 1 << 10 | 16 << 5 | 16)
            c.flags = "subtract"
            guard("ae")
            c.call(symbol)
            if edited:
                pack_into("<I", c.data, c.offset()-4, 0x91000000 | 9)
            emit(0x91000000 | 1 << 10 | 16 << 5 | 16)
        elif name == "buffer.len":
            mem(True, 9, n(args[0])+1)
        else:
            for j, v in enumerate(args):
                mem(True, j+9, n(v))
            if name == "buffer.swap":
                swap(args)
                return
            if name == "buffer.copy_range":
                copy_range(args)
                return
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
            elif name in ("int.div.checked", "int.rem.checked"):
                compare_imm(10, 0)
                guard("ne")
                emit(0x9ac00800 | 10 << 16 | 9 << 5 | 12)
                if name == "int.div.checked":
                    emit(0xaa0003e0 | 12 << 16 | 9)
                else:
                    emit(0x9b008000 | 10 << 16 | 9 << 10 | 12 << 5 | 9)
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
        variables = [x for b in fn["blocks"] for x in b["params"]]
        variables.extend(v for b in fn["blocks"] for op_ in b["ops"] for v in op_["out"])
        pages = 9 if any(n(v["name"]) >= 4096 for v in variables) else 8
        emit(0xd14003ff | pages << 10)
        if entry:
            emit(0xd2800000 | 127 << 5 | 16)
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
    need(len(text) <= 786432, "code capacity "+str(len(text)))
    return bytes(text)
