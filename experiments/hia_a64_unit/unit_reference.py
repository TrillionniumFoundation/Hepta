"""Separate multi-result A64 reference derived from hia_a64_local_object/local_reference.py."""
from __future__ import annotations

from struct import pack, pack_into, unpack_from
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from unit_source import src, need, local
from local_source import bulk, EXTRA
from numbered import table
from bulk_reference import A64Code, check_loans, number, CC, BITS
from hepta.hia_machine_aarch64_elf import write_elf_object


def rename(document, maps):
    doc = deepcopy(document)
    for i, f in enumerate(doc["functions"]):
        labels, ids = maps[1 + 2*i:3 + 2*i]
        f["name"] = maps[0][f["name"]]
        f["entry"] = labels[f["entry"]]

        def params(values):
            for v in values:
                v["name"] = ids[v["name"]]

        def edge(branch):
            branch["target"] = labels[branch["target"]]
            branch["args"] = [ids[x] for x in branch["args"]]

        params(f["params"])
        for block in f["blocks"]:
            block["id"] = labels[block["id"]]
            params(block["params"])
            for ins in block["ops"]:
                ins["args"] = [ids[x] for x in ins["args"]]
                params(ins["out"])
                if ins["op"] == "call":
                    ins["attrs"]["function"] = maps[0][ins["attrs"]["function"]]
            term = block["term"]
            if term["op"] == "trap":
                continue
            if term["op"] == "ret":
                term["values"] = [ids[x] for x in term["values"]]
            elif term["op"] == "jump":
                edge(term)
            else:
                need(term["op"] == "branch", "terminator")
                term["cond"] = ids[term["cond"]]
                edge(term["then"])
                edge(term["else"])
    return doc


def admission(raw, *, executable=False):
    program = src.asm.assemble_program(raw)
    doc = program.as_dict()
    need(doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9")
         and (doc["module"]=="selfhost_exec")==executable and set(doc)=={"module","schema","functions"},
         "primitive v8/v9 without exports and matching intent")
    fs = doc["functions"]
    need(1 <= len(fs) <= 192, "function count")
    if executable:
        need([p["type"] for p in fs[0]["params"]]==["readbuf","mutbuf","mutbuf"]
             and fs[0]["returns"]==["u32"],"executable entry")
    maps = [table([f["name"] for f in fs],"internal")]
    allowed = set(BITS)|{"i64","readbuf","mutbuf"}
    rows, budget, extent, sites = 0, 40, 0, 0
    for fn in fs:
        blocks = fn["blocks"]
        returns = tuple(fn["returns"])
        need(len(fn["name"]) <= 128 and ((len(returns)==1 and returns[0] in set(BITS)|{"i64"})
             or returns in {("bool","u64"),("u32","usize","usize"),("usize","usize"),("u64","usize"),()}),
             "bounded results")
        if executable and not returns:
            need(fn is fs[-1] and not fn["params"] and not fn["effects"] and len(blocks)==1
                 and len(blocks[0]["ops"])<=64 and all(op["op"]=="const" and op["out"][0]["type"]=="u64"
                    for op in blocks[0]["ops"]),"constant-only executable binding")
        need("return_loans" not in fn and 1 <= len(blocks) <= 256 and fn["entry"] == blocks[0]["id"]
             and fn["params"] == blocks[0]["params"],"named block layout")
        rows += 1
        budget += 40
        extent += 1+len(blocks)
        labels = table([b["id"] for b in blocks],"b")
        values = []
        for b in blocks:
            terms = b["term"]
            if terms["op"]=="branch":
                count = 1+len(terms["then"]["args"])+len(terms["else"]["args"])
                sites += 2
            elif terms["op"]=="jump":
                count = len(terms["args"])
                sites += 1
            elif terms["op"]=="trap":
                need(terms["code"]=="user","user trap")
                count = 0
            else:
                need(terms["op"]=="ret" and len(terms["values"])==len(returns),"declared return count")
                count = len(returns)
            rows += 2+len(b["ops"])
            budget += 80+8*(len(b["params"])+count)
            types = {p["name"]:p["type"] for p in b["params"]}
            need(len(types)<=64 and set(types.values())<=allowed,"block parameters")
            values.extend(types)
            check_loans(b["ops"])
            for ins in b["ops"]:
                op = ins["op"]
                args = [types[a] for a in ins["args"]]
                outs = ins["out"]
                need(op in bulk.ref.TAGS[6:] or op in EXTRA.values() or op=="bool.not","local opcode " + op)
                need(len(args)<=64 and len(outs)<=(3 if op=="call" else 1) and all(v["type"] in allowed for v in outs),"operation shape")
                if op=="int.cast":
                    need(ins["attrs"]=={"mode":"wrap"} or
                         (ins["attrs"]=={"mode":"checked"} and args==["usize"] and outs[0]["type"]=="u32"),
                         "unsigned checked narrowing")
                if op=="call":
                    if executable:
                        need(ins["attrs"]["function"]!=fs[0]["name"] and outs,"executable interior calls")
                    sites += 1
                if "i64" in args or any(v["type"]=="i64" for v in outs):
                    need(op in {"const","select","int.cast","call","int.add.checked","int.sub.checked",
                                "int.mul.checked"} or op.startswith("compare."),"signed operation")
                budget += 40+8*len(args)
                for out in outs:
                    values.append(out["name"])
                    types[out["name"]] = out["type"]
        need(len(values) <=2240 and all(len(k)<=128 for k in [*values,*labels]),"identifier capacity")
        maps.extend((labels,table(values,"v")))
    need(rows <=16000 and budget <=(858112 if executable else 786432) and extent<=6200 and sites<=5000,"local packet limits")
    normalized = rename(doc,maps)
    inverse = [{v:k for k,v in item.items()} for item in maps]
    restored = src.asm.verify_program(rename(normalized,inverse))
    need(restored.canonical_bytes==program.canonical_bytes,"reversible host name mapping")
    return normalized,[f["name"] for f in fs]

def encode(doc, *, executable=False):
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
        entry = executable and fn is doc["functions"][0]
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


def oracle(raw):
    doc,names = admission(raw)
    code,offsets = encode(doc)
    boundaries = offsets[1:]+[len(code)]
    symbols = [{"name":name,"offset":start,"size":end-start,"global":False}
               for name,start,end in zip(names,offsets,boundaries,strict=True)]
    return write_elf_object(code,symbols,[])


def executable_oracle(raw):
    doc,_ = admission(raw,executable=True)
    code,_ = encode(doc,executable=True)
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
    return image[:240]+bytes(startup).ljust(8192-240,b"\0")+image[8192:]
