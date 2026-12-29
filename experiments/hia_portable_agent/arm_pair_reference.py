"""Independent AArch64 bytes for the two owner-using, standalone emitters.

Encoder derived from ../hia_a64_owner/owner_reference.py. The two fixed
sources need the nonoverlapping copy_range operation already present in
../hia_a64_unit/unit_reference.py and in the HIA assembler's unit backend.
The older six-input compiler-workspace admission is unchanged.
"""
from __future__ import annotations

from struct import pack,pack_into,unpack_from
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"hia_a64_owner")]
from owner_source import src,need
from unit_reference import rename,table,A64Code,number,CC,BITS
from qualify_arm import pin


SOURCES={
    "82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44":"582091f88464ee3c013640c5cc4b24ce9ce7a21e151ecf0bf9bdbda44bf2a5b4",
    "5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3":"aca6ebe71e8e0fa1487d1e48455004b32b5bd4326be830053fedb26082549c36",
}


def admission(raw):
    need(type(raw) is bytes and pin(raw) in SOURCES,"one reviewed standalone emitter required")
    program=src.asm.assemble_program(raw)
    need(program.sha256==SOURCES[pin(raw)],"emitter Core binding")
    doc=program.as_dict()
    fs=doc["functions"]
    need(len(fs)==20 and fs[0]["name"]=="standalone" and fs[1]["name"]=="pipeline","stage order")
    maps=[table([f["name"] for f in fs],"internal")]
    sites=[]
    for fn in fs:
        names=[]
        for b in fn["blocks"]:
            names.extend(p["name"] for p in b["params"])
            for ins in b["ops"]:
                names.extend(v["name"] for v in ins["out"])
                if ins["op"]=="buffer.try_new":
                    sites.append((fn["name"],b["id"],ins["args"]))
        maps.extend((table([b["id"] for b in fn["blocks"]],"b"),table(names,"v")))
    need(sites==[("pipeline","reserve",["length"])],"single selector packet allocation")
    normalized=rename(doc,maps)
    inverse=[{v:k for k,v in item.items()} for item in maps]
    restored=src.asm.verify_program(rename(normalized,inverse))
    need(restored.canonical_bytes==program.canonical_bytes,"slot renaming preserves complete Core")
    return normalized


def encode(doc):
    regions = iter(((0xa50000, 0xb00000, 3<<20),))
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

    def copy_range(args):
        # x9/10 are the two disjoint buffer bases. x11/12 are the
        # offsets and x13 the requested byte count.
        mem(True,14,n(args[0])+1)
        mem(True,17,n(args[1])+1)
        for offset,size in ((11,14),(12,17)):
            emit(0xeb00001f | size<<16 | offset<<5)
            c.flags="subtract"
            guard("be")
            emit(0xcb000000 | offset<<16 | size<<5 | size)
            emit(0xeb00001f | size<<16 | 13<<5)
            c.flags="subtract"
            guard("be")
        for pointer,delta in ((9,11),(10,12)):
            emit(0x8b000000 | delta<<16 | pointer<<5 | pointer)
        emit(0xb4000000 | 7<<5 | 13)
        emit(0x39400000 | 10<<5 | 14)
        emit(0x39000000 | 9<<5 | 14)
        for reg in (10,9):
            emit(0x91000000 | 1<<10 | reg<<5 | reg)
        emit(0xf1000000 | 1<<10 | 13<<5 | 13)
        emit(0x54000001 | ((-5 & 0x7ffff)<<5))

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
            if name == "buffer.copy_range":
                copy_range(args)
                return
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


def references():
    import unit_reference as unit
    srcs=(
        ("inspect_loop_pair.hepta","cac7d828c4db20b7f89c35149dc37a4954cf82c46cb317399895062b32cc5d35",unit.executable_oracle),
        ("recommend_loop.hepta","02fbbd88b8f710611ecd74f44503bea81a3201da163ade069a082842a15a57a9",unit.executable_oracle),
        ("standalone_x86_loop.hepta","82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44",executable_oracle),
        ("standalone_arm_loop.hepta","5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3",executable_oracle),
    )
    images={}
    for name,digest,oracle in srcs:
        source=(HERE/name).read_bytes()
        need(pin(source)==digest,"reviewed input "+name)
        target=oracle(source)
        need(target[:4]==b"\x7fELF" and target[16:20]==b"\x02\0\xb7\0","AArch64 ET_EXEC")
        images[name]=source,target
    return images


if __name__=="__main__":
    for label,(source,elf) in references().items():
        print(label,len(elf),pin(elf))
