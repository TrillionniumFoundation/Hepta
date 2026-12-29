"""Independent ARM64 compiler-workspace encoder. Reuses the reviewed unit reference conventions."""
from __future__ import annotations

from struct import pack, pack_into, unpack_from
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from owner_source import src, need
from unit_reference import rename, table, A64Code, number, CC, BITS
from qualify_arm import pin

SOURCES = {
    "large":    "fbf1cfffdc0f6705c520ff206db5bd32c23acb9f08913f742cc419c929785ed7",
    "fused":    "4afe529da08a0d67917c34cf05bba6afaec257c2a20f55ca3e37687565de2e01",
    "wide":     "8f5109b9d053b201ac62a9d44ee0096564b242d9d1cf4801a2ae054741fb760c",
    "legacy":   "4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986",
    "tuples":   "49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c",
    "borrowed": "1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715",
}


def admission(raw):
    """Only these complete sources have one-shot, disjoint compiler allocations."""
    need(pin(raw) in SOURCES.values(), "reviewed compiler source")
    program = src.asm.assemble_program(raw)
    doc = program.as_dict()
    need(doc["schema"] == "hepta.hia.program.v9" and doc["module"] == "selfhost_exec",
         "v9 executable profile")
    fs = doc["functions"]
    maps = [table([f["name"] for f in fs], "internal")]
    sites = []
    for fn in fs:
        blocks = fn["blocks"]
        names = []
        for b in blocks:
            names.extend(p["name"] for p in b["params"])
            for ins in b["ops"]:
                names.extend(v["name"] for v in ins["out"])
                if ins["op"] == "buffer.try_new":
                    sites.append(fn["name"])
        maps.extend((table([b["id"] for b in blocks], "b"), table(names, "v")))
    need(sites == (["capacity"] if pin(raw) == SOURCES["large"] else ["capacity", "frontend"]),
         "workspace order")
    normalized = rename(doc, maps)
    inverse = [{v:k for k,v in item.items()} for item in maps]
    restored = src.asm.verify_program(rename(normalized,inverse))
    need(restored.canonical_bytes == program.canonical_bytes, "reversible slot mapping")
    return normalized


def encode(doc):
    regions = iter(((0xa50000, 0xb00000, 3<<20), (0xa60000, 0xe00000, 1<<20)))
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

    def op(ins):
        name = ins["op"]
        args, attrs = ins["args"], ins["attrs"]
        out = ins["out"]
        ty = out[0]["type"] if out else None
        if name == "buffer.try_new":
            marker, base, cap = next(regions)
            mem(True, 9, n(args[0]))
            def address(reg, value):
                need(value & 65535 == 0, "aligned region")
                emit(src.layout.statement("movz", reg, 1, value >> 16, 0, {}))
            address(13, marker)
            mem(True, 14, 0, 13)
            compare_imm(14, 0)
            guard("e")
            address(10, cap)
            c.cmp("x9", "x10")
            c.setcc("be", "x11")
            address(12, base)
            for reg in (12, 9):
                emit(0x9a800000 | 31<<16 | 9<<12 | reg<<5 | reg)
            mem(False, 11, 0, 13)
            for pos, regs in enumerate(((12,9), (11,31))):
                for delta, reg in enumerate(regs):
                    mem(False, reg, n(out[pos]["name"])+delta)
            return
        if name == "buffer.copy":
            for idx, reg in enumerate((9,10,13)):
                mem(True, reg, n(args[idx]))
            for idx, reg in enumerate((14,17)):
                mem(True, reg, n(args[idx])+1)
            for reg in (14, 17):
                emit(src.layout.statement("cmp", 13, reg, 0, 0, {}))
                c.flags = "subtract"
                guard("be")
            emit(0xb4000000 | 7<<5 | 13)
            for opname, dest, source, delta in (("ldrb",14,10,0), ("strb",14,9,0),
                                              ("add_i",10,10,1), ("add_i",9,9,1),
                                              ("subs_i",13,13,1)):
                emit(src.layout.statement(opname, dest, source, delta, 0, {}))
            emit(0x54000001 | (-5 & 0x7ffff)<<5)
            return
        if name in ("borrow.read", "borrow.mut"):
            copy(n(args[0]), n(out[0]["name"]))
            return
        if name in ("loan.end", "owner.drop"):
            for delta in (0, 1):
                mem(False, 31, n(args[0])+delta)
            return
        if name == "const":
            c.mov_imm("x9", int(attrs["value"]) % (1<<64))
        elif name == "call":
            symbol = attrs["function"]
            if (len(out)==1 and symbol == fn["name"] and ins is block["ops"][-1] and
                    block["term"] == {"op":"ret", "values":[out[0]["name"]]}):
                edge(fn["entry"], args)
                return
            arguments(args)
            c.mov_rr("x0", "sp")
            emit(0xf1000000 | 1 << 10 | 16 << 5 | 16)
            c.flags = "subtract"
            guard("ae")
            c.call(symbol)
            for position,value in enumerate(out[1:],1):
                slot = n(value["name"])
                mem(False,position,slot)
                mem(False,31,slot+1)
            emit(0x91000000 | 1 << 10 | 16 << 5 | 16)
            if not out:
                return
            if len(out)>1:
                ty=None
        elif name == "buffer.len":
            mem(True, 9, n(args[0])+1)
        else:
            for j, v in enumerate(args):
                mem(True, j+9, n(v))
            if name == "buffer.fill_range":
                fill(args)
                return
            if name in ("buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le"):
                memory(name, args)
                if not out:
                    return
            elif name == "select":
                compare_imm(9, 0)
                emit(0x9a800000 | 11 << 16 | 1 << 12 | 10 << 5 | 9)
            elif name == "int.cast":
                if attrs["mode"]=="checked":
                    emit(0xd3400000 | 32<<16 | 63<<10 | 9<<5 | 11)
                    compare_imm(11,0)
                    guard("e")
            elif name == "bool.not":
                c.test("x9","x9")
                c.setcc("e","x9")
            elif name in ("bit.and", "bool.and"):
                c.and_("x9", "x10")
            elif name in ("bit.or", "bool.or", "bit.xor"):
                emit((0xca000000 if name == "bit.xor" else 0xaa000000) | 10 << 16 | 9 << 5 | 9)
            elif name == "bit.not":
                emit(0xaa2003e0 | 9 << 16 | 9)
            elif name in ("int.add.checked","int.sub.checked","int.mul.checked"):
                bits = 64 if ty == "i64" else BITS[ty]
                if name == "int.mul.checked":
                    if bits == 64:
                        high = 0x9b407c00 if ty=="i64" else 0x9bc07c00
                        emit(high | 10<<16 | 9<<5 | 11)
                    emit(0x9b007c00 | 10<<16 | 9<<5 | 9)
                elif name == "int.add.checked":
                    c.add("x9","x10")
                else:
                    c.sub("x9","x10")
                if ty=="i64" and name != "int.mul.checked":
                    emit(0x54000000 | 4<<5 | 7)  # VC
                    c.mov_imm("x0",86)
                    c.mov_imm("x8",94)
                    emit(0xd4000001)
                elif ty=="i64":
                    emit(0x93400000 | 63<<16 | 63<<10 | 9<<5 | 12)
                    c.cmp("x11","x12")
                    guard("e")
                elif name == "int.sub.checked":
                    guard("ae")
                elif bits==64 and name == "int.add.checked":
                    guard("ae")  # A64Code maps no-carry for ADDS
                else:
                    if bits != 64:
                        emit(0xd3400000 | bits<<16 | 63<<10 | 9<<5 | 11)
                    compare_imm(11,0)
                    guard("e")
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
                rel = name.split(".")[1]
                signed = {"eq":"e","ne":"ne","lt":"l","le":"le","gt":"g","ge":"ge"}
                c.setcc((signed if types[args[0]]=="i64" else CC)[rel], "x9")
        if ty == "u8":
            emit(0x53000000 | 7 << 10 | 9 << 5 | 9)
        elif ty == "u32":
            emit(0x2a0003e0 | 9 << 16 | 9)
        slot = n(out[0]["name"])
        mem(False, 9, slot)
        mem(False, 31, slot+1)

    for fn in doc["functions"]:
        c.label(fn["name"])
        c.push("x29")
        c.mov_rr("x29", "sp")
        variables = [x for b in fn["blocks"] for x in b["params"]]
        variables.extend(v for b in fn["blocks"] for op_ in b["ops"] for v in op_["out"])
        pages = 9 if any(n(v["name"]) >= 4096 for v in variables) else 8
        emit(0xd14003ff | pages << 10)
        entry = fn is doc["functions"][0]
        if entry:
            emit(0xd2800000 | 127<<5 | 16)
        for j, arg in enumerate(fn["params"]):
            dest = n(arg["name"])
            if entry:
                mem(False,2*j,dest)
                mem(False,2*j+1,dest+1)
            else:
                mem(True, 9, 2*j, base=0)
                mem(True, 10, 2*j+1, base=0)
                mem(False, 9, dest)
                mem(False, 10, dest+1)
        blocks = {b["id"]: b for b in fn["blocks"]}
        for label, block in blocks.items():
            c.label(fn["name"]+"_"+label)
            types = {v["name"]:v["type"] for v in block["params"]}
            for ins in block["ops"]:
                op(ins)
                types.update({v["name"]:v["type"] for v in ins["out"]})
            t = block["term"]
            if t["op"] == "ret":
                for j in reversed(range(len(t["values"]))):
                    mem(True,j,n(t["values"][j]))
                c.leave()
                c.ret()
            elif t["op"] == "trap":
                c.mov_imm("x0",86)
                c.mov_imm("x8",94)
                emit(0xd4000001)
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
    offsets = [c.labels[fn["name"]] for fn in doc["functions"]]
    return bytes(text), offsets


def executable_oracle(raw):
    doc = admission(raw)
    code,_ = encode(doc)
    rows = src.statements()
    labels = {}
    pc = 240
    for op,d,_,_ in rows:
        if op=="label":
            need(d not in labels,"unique startup label")
            labels[d]=pc
        else:
            pc += 4
    need(pc<=8192,"bounded startup")
    startup=bytearray()
    for op,d,a,b in rows:
        if op!="label":
            startup.extend(pack("<I",src.layout.statement(op,d,a,b,240+len(startup),labels)))
    image,_=src.layout.expected(code)
    image = bytearray(image)
    pack_into("<Q", image, 160, 0xf00000-0x500000)
    return bytes(image[:240])+bytes(startup).ljust(8192-240,b"\0")+image[8192:]
