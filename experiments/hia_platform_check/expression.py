"""Closed, register-only expression projection for the weighted cross-package check."""
from hashlib import sha256
from itertools import product
import struct

MASK = (1 << 64) - 1
NAMES = ("x", "gain", "bias", "charge")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def core(program):
    fn, = program["functions"]
    block, = fn["blocks"]
    require(fn["name"]=="weighted" and not fn["effects"] and fn["returns"]==["u64"]
            and fn["params"]==block["params"]==[dict(name=n,type="u64") for n in NAMES],
            "Core signature")
    env = dict(zip(NAMES,range(4)))
    for op in block["ops"]:
        out, = op["out"]
        require(out["type"]=="u64" and out["name"] not in env and not op["attrs"], "scalar SSA")
        tag = {"int.add.wrap":"+", "int.sub.wrap":"-", "int.mul.wrap":"*"}[op["op"]]
        a,b = op["args"]
        env[out["name"]] = (tag,env[a],env[b])
    name, = block["term"]["values"]
    require(block["term"]["op"]=="ret" and env[name]==("-",("+",("*",0,1),2),3),"Core result")
    return env[name]


def win64(obj):
    require(struct.unpack_from("<HHIIIHH",obj)==(0x8664,1,0,84,1,0,0)
            and struct.unpack_from("<8sIIIIIIHHI",obj,20)==
            (b".text\0\0\0",0,0,23,60,0,0,0,0,0x60500020)
            and obj[83:84]==b"\0" and struct.unpack_from("<8sIhHBBI",obj,84)==
            (b"weighted",0,1,32,2,0,4) and len(obj)==106, "AMD64 COFF")
    code = obj[60:83]
    require(code[-1]==0xc3,"AMD64 return")
    regs = {1:0,2:1,8:2,9:3}  # RCX, RDX, R8, R9
    at = 0
    while at < len(code)-1:
        rex,op = code[at:at+2]
        at += 2
        require(rex in (72,73,76,77) and op in (137,1,41,15),"AMD64 opcode")
        if op==15:
            require(code[at]==0xaf,"IMUL")
            at += 1
        field = code[at]
        at += 1
        require(field>=192,"register form")
        src,dst = ((field>>3)&7)+2*(rex&4), (field&7)+8*(rex&1)
        if op==15:
            dst,src = src,dst
        require(dst in (0,10,11) and src in regs and (op==137 or dst in regs),"AMD64 ABI")
        regs[dst] = regs[src] if op==137 else ({1:"+",41:"-",15:"*"}[op],regs[dst],regs[src])
    require(at==len(code)-1 and 0 in regs,"RAX")
    return regs[0]


def bridge(code, pc, target):
    # The input register numbers 0..3 below denote logical arguments, never JNI handles.
    require(len(code)==36,"JNI length")
    words = struct.unpack("<9I",code)
    require(words[:2]==(0xa9bf7bfd,0x910003fd) and words[-2:]==(0xa8c17bfd,0xd65f03c0),
            "JNI frame and return")
    regs = {2:0,3:1,4:2,5:3}
    for word in words[2:6]:
        d,s = word&31,(word>>16)&31
        require(word & 0xffe0ffe0 == 0xaa0003e0 and d<4 and s in regs, "JNI move")
        regs[d] = regs[s]
    call = words[6]
    delta = (call&0x3ffffff) - (0x4000000 if call&0x2000000 else 0)
    require(call>>26==37 and pc+24+4*delta==target,"JNI BL destination")
    require([regs[i] for i in range(4)]==[0,1,2,3],"JNI argument order")
    return regs


def arm64(code, incoming=None):
    require(len(code)==12,"AArch64 extent")
    mul,sub,ret = struct.unpack("<III",code)
    require(mul & 0xffe08000 == 0x9b000000 and sub & 0xffe0fc00 == 0xeb000000
            and ret==0xd65f03c0, "MADD, SUBS, RET")
    regs = dict(enumerate(range(4))) if incoming is None else dict(incoming)
    for item in (mul,sub):
        d,n,m = item&31,(item>>5)&31,(item>>16)&31
        require(d==0 and n in regs and m in regs,"ARM ABI")
        if item==mul:
            add = (item>>10)&31
            require(add in regs,"MADD addend")
            regs[d] = ("+",("*",regs[n],regs[m]),regs[add])
        else:
            regs[d] = ("-",regs[n],regs[m])
    return regs[0]


def evaluate(expr, args):
    if type(expr) is int:
        return args[expr]
    op,x,y = expr
    a,b = evaluate(x,args),evaluate(y,args)
    return (a+b if op=="+" else a-b if op=="-" else a*b)&MASK


def compare(forms, want, initial, historic):
    h = 1<<63
    rows = [tuple(r["arguments"]) for r in initial]
    rows.extend(product((0,1,2,h-1,h,h+1,MASK-1,MASK),repeat=4))
    require(len(rows)==4139 and len(set(rows))==4128,"desktop input sequence")
    results = {}
    for path, expr in forms.items():
        require(expr==want,"decoded operand or operation differs from Core")
        packed = sha256()
        for args in rows:
            x,g,b,c = args
            value = evaluate(expr,args)
            require(value==(x*g+b-c)&MASK,"u64 return")
            packed.update(struct.pack("<5Q",*args,value))
        require(packed.hexdigest()==historic["packed_sha256"],"desktop row digest")
        results[path] = dict(matched=len(rows),packed_sha256=packed.hexdigest())
    return results
