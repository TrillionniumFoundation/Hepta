"""Independent A64 reference for checked signed v6 leaves with internal branches."""
from __future__ import annotations

from pathlib import Path
from struct import pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from unit_source import src, need
from hepta.hia_arm64_scalar import _RESERVED_EXPORTS
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_machine_aarch64_elf import write_elf_object


def admit(raw):
    doc = src.asm.assemble_program(raw).as_dict()
    need(doc["schema"]=="hepta.hia.program.v6" and len(doc["functions"])==1,"single primitive v6 function")
    f, = doc["functions"]
    name=f["name"]
    need(doc.get("exports")==[name] and len(name)<=128 and name not in _RESERVED_EXPORTS
         and not name.startswith("__"),"single ordinary export")
    need(f["returns"]==["i32"] and [p["type"] for p in f["params"]]==["i32","i32"]
         and f["effects"]==["trap"],"signed trapping i32 pair ABI")
    need(1<=len(f["blocks"])<=256 and f["entry"]==f["blocks"][0]["id"]
         and f["params"]==f["blocks"][0]["params"],"block layout")
    slots,types={},{}
    for block in f["blocks"]:
        need(len(block["params"])<=64 and len(block["id"])<=128,"block bounds")
        items=list(block["params"])
        for op in block["ops"]:
            need(len(op["out"])==1,"one result per operation")
            items.extend(op["out"])
        for value in items:
            k=value["name"]
            need(k not in slots and len(k)<=128 and value["type"] in {"i32","i64","bool"},
                 "distinct signed or bool SSA value")
            slots[k]=len(slots)+64
            types[k]=value["type"]
    need(len(slots)<=1984,"single-page-indexed spill area")
    return f,slots,types


def reference(raw):
    fn,slots,types=admit(raw)
    code=A64Code()
    emit=code._word
    labels={b["id"]:b for b in fn["blocks"]}

    def mem(read,reg,slot,half=0):
        need(0<=slot<2048,"slot index")
        emit((0xf9400000 if read else 0xf9000000) | ((2*slot+half)<<10) | 31<<5 | reg)

    def save(k):
        mem(False,9,slots[k])
        mem(False,31,slots[k],1)

    def copy(left,right):
        mem(True,9,left)
        mem(True,10,left,1)
        mem(False,9,right)
        mem(False,10,right,1)

    def edge(e):
        params=labels[e["target"]]["params"]
        need(len(params)==len(e["args"]),"block arity")
        for i,arg in enumerate(e["args"]):
            copy(slots[arg],i)
        for i,p in enumerate(params):
            copy(i,slots[p["name"]])
        code.jmp(e["target"])

    def guard(condition):
        # The operation is admitted only when the branch skips the three
        # direct Linux exit_group instructions.
        emit(0x54000000 | (4<<5) | condition)
        code.mov_imm("x0",86)
        code.mov_imm("x8",94)
        emit(0xd4000001)

    def signextend(dest,source):
        emit(0x93400000 | 31<<10 | source<<5 | dest)

    def operation(op):
        key=op["op"]
        args=op["args"]
        dest=op["out"][0]["name"]
        ty=types[dest]
        for i,arg in enumerate(args):
            mem(True,9+i,slots[arg])
        if key=="const":
            need(ty=="i64","signed 64-bit constants only")
            code.mov_imm("x9",op["attrs"]["value"]%(1<<64))
        elif key=="int.cast":
            mode=op["attrs"]["mode"]
            need(mode in ("wrap","checked") and {types[args[0]],ty}=={"i32","i64"},"signed cast")
            if ty=="i32":
                if mode=="wrap":
                    signextend(9,9)
                else:
                    signextend(11,9)
                    code.cmp("x9","x11")
                    guard(0)
        elif key in ("int.add.checked","int.sub.checked","int.neg.checked"):
            if key=="int.neg.checked":
                need(ty=="i32","signed i32 negate only")
                emit(0x6b000000 | 9<<16 | 31<<5 | 9)
            else:
                add=key=="int.add.checked"
                emit((0x2b000000 if add else 0x6b000000) | ((ty=="i64")<<31) | 10<<16 | 9<<5 | 9)
            guard(7)
            if ty=="i32":
                signextend(9,9)
        elif key in ("int.div.checked","int.rem.checked"):
            emit(0xf100001f | 10<<5)  # cmp x10,#0
            guard(1)
            emit(0xb100001f | 1<<10 | 10<<5)  # cmn x10,#1
            emit(0x54000001 | 6<<5)  # skip MIN test if divisor != -1
            emit((0x6b000000 if ty=="i32" else 0xeb000000) | 9<<16 | 31<<5 | 11)
            guard(7)
            emit(0x9ac00c00 | 10<<16 | 9<<5 | 12)  # SDIV
            if key=="int.div.checked":
                emit(0xaa0003e0 | 12<<16 | 9)
            else:
                emit(0x9b008000 | 10<<16 | 9<<10 | 12<<5 | 9)  # MSUB
        elif key in ("bool.or","bool.and"):
            emit((0xaa000000 if key=="bool.or" else 0xea000000) | 10<<16 | 9<<5 | 9)
        elif key=="select":
            emit(0xf100001f | 9<<5)
            emit(0x9a800000 | 11<<16 | 1<<12 | 10<<5 | 9)
        else:
            need(key.startswith("compare.") and types[args[0]] in ("i32","i64"),"signed relation")
            cond={"eq":"e","ne":"ne","lt":"l","le":"le","gt":"g","ge":"ge"}
            code.cmp("x9","x10")
            code.setcc(cond[key.split(".")[1]],"x9")
        save(dest)

    code.push("x29")
    code.mov_rr("x29","sp")
    emit(0xd14003ff | 8<<10)
    for idx,p in enumerate(fn["params"]):
        signextend(9,idx)
        save(p["name"])
    for label,block in labels.items():
        code.label(label)
        for op in block["ops"]:
            operation(op)
        term=block["term"]
        if term["op"]=="ret":
            mem(True,0,slots[term["values"][0]])
            code.leave()
            code.ret()
        elif term["op"]=="jump":
            edge(term)
        else:
            need(term["op"]=="branch","branch terminator")
            mem(True,9,slots[term["cond"]])
            emit(0xf100001f | 9<<5)
            fix=code.offset()
            emit(0)
            edge(term["then"])
            displacement=(code.offset()-fix)//4
            need(0<displacement<1<<18,"local branch range")
            pack_into("<I",code.data,fix,0x54000000 | displacement<<5)
            edge(term["else"])
    text,relocations=code.finalize()
    need(not relocations and len(text)<=786432,"bounded local control flow")
    return bytes(text),fn["name"]


def oracle(raw):
    text,name=reference(raw)
    return write_elf_object(text,[{"name":name,"offset":0,"size":len(text),"global":True}],[])
