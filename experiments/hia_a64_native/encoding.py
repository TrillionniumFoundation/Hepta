"""Direct Core reference extending the independent predecessor's A64 oracle."""
from struct import pack_into, unpack_from

from hepta.hia_machine_aarch64_direct import A64Code
from wide import need, number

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
