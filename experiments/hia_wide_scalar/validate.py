"""Independent straight-line translation validation for the bounded SysV profile."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import struct
import subprocess

import z3


def need(condition, what):
    if not condition:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def reference_assembly(fn):
    """Independent GNU as text. Never used to produce an object for execution."""
    lines = [".intel_syntax noprefix", ".text", "sub rsp,4096", "mov BYTE PTR [rsp],0",
             "sub rsp,2048", "mov BYTE PTR [rsp],0"]
    emit = lines.append
    slots = {}
    def store(name):
        need(name not in slots and len(slots)<768, "bad SSA slot")
        slots[name]=8*len(slots)
        emit(f"{{disp32}} mov QWORD PTR [rsp+{slots[name]}],rax")
    def load(reg, name):
        emit(f"{{disp32}} mov {reg},QWORD PTR [rsp+{slots[name]}]")
    for i,v in enumerate(fn["params"]):
        if i<6:
            emit("mov eax,"+("edi","esi","edx","ecx","r8d","r9d")[i])
        else:
            emit(f"mov eax,DWORD PTR [rsp+{6144+8*(i-5)}]")
        store(v["name"])
    cc={"eq":"e","ne":"ne","lt":"b","le":"be","gt":"a","ge":"ae"}
    arith={"int.add.wrap":"add","int.sub.wrap":"sub","int.mul.wrap":"imul",
           "bool.and":"and","bool.or":"or","bit.and":"and","bit.or":"or","bit.xor":"xor"}
    block,=fn["blocks"]
    for inst in block["ops"]:
        for reg,k in zip(("rax","rcx","rdx"),inst["args"]):
            load(reg,k)
        op=inst["op"]
        if op=="const":
            emit(f'movabs rax,{inst["attrs"]["value"]}')
        elif op=="int.cast":
            need(inst["attrs"]=={"mode":"wrap"}, "cast mode")
        elif op.startswith("compare."):
            emit("cmp rax,rcx")
            emit(f"set{cc[op[8:]]} al")
            emit("movzx eax,al")
        elif op=="select":
            emit("test rax,rax")
            emit("cmovne rdx,rcx")
            emit("mov rax,rdx")
        elif op=="bool.not":
            emit("xor eax,1")
        elif op=="bit.not":
            emit("not rax")
        else:
            emit(arith[op]+" rax,rcx")
        out,=inst["out"]
        if out["type"]=="u32":
            emit("mov eax,eax")
        store(out["name"])
    load("rax",block["term"]["values"][0])
    lines.extend(["add rsp,6144","ret"])
    subprocess.run(["as","--64","-o","ref.o"],input=("\n".join(lines)+"\n").encode(),check=True,timeout=15)
    subprocess.run(["objcopy","-O","binary","-j",".text","ref.o","ref.bin"],check=True,timeout=15)
    return Path("ref.bin").read_bytes()


def u32(x):
    return z3.ZeroExt(32,z3.Extract(31,0,x))


def boolean(flag):
    return z3.If(flag,z3.BitVecVal(1,64),z3.BitVecVal(0,64))


def source_step(op, typ, args, lit):
    """Specification at declared integer widths and actual Boolean sorts."""
    if op=="const":
        return z3.BitVecVal(lit,64)
    x=args[0]
    y=args[1] if len(args)>1 else None
    if op=="int.cast":
        if typ=="u32":
            return z3.ZeroExt(32,z3.Extract(31,0,x))
        return z3.ZeroExt(64-x.size(),x)
    if op=="select":
        value=z3.If(x,y,args[2])
    elif op.startswith("compare."):
        value={"eq":lambda:x==y,"ne":lambda:x!=y,"lt":lambda:z3.ULT(x,y),
               "gt":lambda:z3.UGT(x,y),"le":lambda:z3.ULE(x,y),
               "ge":lambda:z3.UGE(x,y)}[op.split(".")[1]]()
    else:
        value={"int.add.wrap":lambda:x+y,"int.sub.wrap":lambda:x-y,
               "int.mul.wrap":lambda:x*y,"bool.not":lambda:z3.Not(x),
               "bool.and":lambda:z3.And(x,y),"bool.or":lambda:z3.Or(x,y),
               "bit.not":lambda:~x,"bit.and":lambda:x&y,"bit.or":lambda:x|y,
               "bit.xor":lambda:x^y}[op]()
    return boolean(value) if typ=="bool" else z3.ZeroExt(64-value.size(),value)


def machine_step(data, args):
    """Small decoder for actual arithmetic bytes, with register-width semantics."""
    a,b,c=(list(args)+[None]*3)[:3]
    if data.startswith(b"\x48\xb8"):
        a=z3.BitVecVal(struct.unpack_from("<Q",data,2)[0],64)
        data=data[10:]
    elif data.startswith(bytes.fromhex("48 39 c8 0f")):
        need(data[5:9]==bytes.fromhex("c0 0f b6 c0"),"SETcc AL / MOVZX EAX,AL")
        # CMP produces CF on subtraction borrow and ZF on a zero result.
        cf,zf=z3.ULT(a,b),a-b==0
        flag={0x92:cf,0x93:z3.Not(cf),0x94:zf,0x95:z3.Not(zf),
              0x96:z3.Or(cf,zf),0x97:z3.Not(z3.Or(cf,zf))}[data[4]]
        a=boolean(flag)
        data=data[9:]
    elif data.startswith(bytes.fromhex("48 85 c0 48 0f 45 d1 48 89 d0")):
        a=z3.If((a&a)!=0,b,c)
        data=data[10:]
    else:
        dec={"4801c8":lambda:a+b, "4829c8":lambda:a-b, "480fafc1":lambda:a*b,
             "4821c8":lambda:a&b, "4809c8":lambda:a|b, "4831c8":lambda:a^b,
             "48f7d0":lambda:~a, "83f001":lambda:u32(a^1)}
        for prefix,operation in dec.items():
            if data.startswith(bytes.fromhex(prefix)):
                a=operation()
                data=data[len(prefix)//2:]
                break
    if data==bytes.fromhex("89c0"):
        a=u32(a)
        data=b""
    need(not data and a is not None,"unknown x86 instruction")
    return a


@lru_cache(maxsize=4096)
def prove(op, typ, inputs, lit, data):
    # Independent arbitrary operands are stronger than a sample of reachable values.
    src=[z3.Bool(f"x{i}") if t=="bool" else z3.BitVec(f"x{i}",int(t[1:]))
         for i,t in enumerate(inputs)]
    regs=[boolean(x) if z3.is_bool(x) else z3.ZeroExt(64-x.size(),x) for x in src]
    lhs=source_step(op,typ,src,lit)
    rhs=machine_step(data,regs)
    solver=z3.Solver()
    solver.set(timeout=3000)
    solver.add(lhs!=rhs)
    need(solver.check()==z3.unsat,f"unproved {op} {inputs} {typ} {data.hex()}")


def validate_steps(fn, code):
    """Consume all bytes, follow stack slots by SSA name, prove each local transformation."""
    need(1<=len(fn["params"])<=128 and fn["returns"]==["u32"] and fn["effects"]==[], "signature")
    block,=fn["blocks"]
    need(fn["params"]==block["params"] and block["term"]["op"]=="ret","one entry block")
    cursor=0
    def take(signature):
        nonlocal cursor
        expected=bytes.fromhex(signature)
        need(code[cursor:cursor+len(expected)]==expected,f"bad encoding at {cursor}")
        cursor+=len(expected)
    def offset(expected):
        nonlocal cursor
        need(struct.unpack_from("<i",code,cursor)[0]==expected, f"bad offset at {cursor}")
        cursor+=4
    slots={}
    def save(dest):
        need(len(slots)<768 and dest["name"] not in slots,"duplicate or excessive definition")
        take("48 89 84 24")
        offset(8*len(slots))
        slots[dest["name"]]=(8*len(slots),dest["type"])
    take("48 81 ec 00 10 00 00 c6 04 24 00 48 81 ec 00 08 00 00 c6 04 24 00")
    for i,p in enumerate(fn["params"]):
        need(p["type"]=="u32","ABI argument type")
        if i<6:
            take(("89f8","89f0","89d0","89c8","4489c0","4489c8")[i])
        else:
            take("8b8424")
            offset(6144+8+8*(i-6))
        save(p)
    for inst in block["ops"]:
        ins=[]
        for i,arg in enumerate(inst["args"]):
            take(("488b8424","488b8c24","488b9424")[i])
            disp,typ=slots[arg]
            offset(disp)
            ins.append(typ)
        out,=inst["out"]
        need(out["type"] in ("u32","u64","bool"),"value width")
        # Each arithmetic sequence ends immediately before the next slot write.
        start=cursor
        if inst["op"]=="const":
            cursor+=10  # Skip the immediate, which can contain any byte string.
        cursor=code.index(bytes.fromhex("48898424"),cursor)
        lit=inst["attrs"].get("value")
        prove(inst["op"],out["type"],tuple(ins),lit,code[start:cursor])
        save(out)
    take("488b8424")
    result,=block["term"]["values"]
    disp,typ=slots[result]
    need(typ=="u32","ABI result type")
    offset(disp)
    take("48 81 c4 00 18 00 00 c3")
    need(cursor==len(code),"extra instructions")
    return {"slots":len(slots),"proved_steps":len(block["ops"]),"text_bytes":cursor,"text_sha256":digest(code)}


def validate_object(program, obj):
    from hepta.hia_safe_core_elf import _ELF
    elf=_ELF(obj,1)
    need(list(elf.by_name)==["",".text",".rela.text",".symtab",".strtab",".shstrtab",".note.GNU-stack"],
         "unexpected section inventory")
    need(elf.section(".text")["flags"]==6 and not elf.section(".rela.text")["size"]
         and not elf.section(".note.GNU-stack")["flags"],"ELF permissions or relocations")
    text=elf.section(".text")["data"]
    doc=program.as_dict()
    need(doc["exports"]==[fn["name"] for fn in doc["functions"]],"exports")
    symbols=elf.symbols(".symtab")
    need(symbols[0]==dict(name="",info=0,other=0,shndx=0,value=0,size=0),"null symbol")
    results=[]
    offset=0
    for sym,fn in zip(symbols[1:],doc["functions"],strict=True):
        ref=reference_assembly(fn)
        code=text[offset:offset+len(ref)]
        need(sym==dict(name=fn["name"],info=18,other=0,shndx=1,value=offset,size=len(ref)),"ELF symbol")
        need(code==ref,f"GNU as mismatch at {next((i for i,(x,y) in enumerate(zip(ref,code)) if x!=y),-1)}")
        results.append(validate_steps(fn,code))
        offset+=len(code)
    need(offset==len(text),"unaccounted code")
    return results
