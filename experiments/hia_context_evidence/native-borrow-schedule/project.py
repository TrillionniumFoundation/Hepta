"""Two independent projections of the fixed six-word predicate into QF_BV.

GNU operands are checked against the final ELF byte listing. This restricted
symbolic machine has no caller-memory operations. Stack-byte offsets are Python
integers. Machine scalar values are 64-bit SMT expressions.
"""
import re
import z3 as z
from profile_v5 import require

PARAMETERS = ("owner","capacity","a_start","a_descriptor","b_start","b_descriptor")
ARGUMENTS = ("rdi","rsi","rdx","rcx","r8","r9")
SAVED = ("rbp","rbx","r12","r13","r14","r15")


def core(program,words):
    fn, = program.as_dict()["functions"]
    block, = fn["blocks"]
    require(fn["name"]=="borrow_pair" and fn["returns"]==["u32"] and not fn["effects"] and
            block["params"]==fn["params"]==[dict(name=k,type="u64") for k in PARAMETERS] and
            fn["entry"]==block["id"] and block["term"]["op"]=="ret","fixed scalar interface")
    env = dict(zip(PARAMETERS,words,strict=True))
    ops = {"int.add.wrap":lambda a,b:a+b,"int.sub.wrap":lambda a,b:a-b,"int.mul.wrap":lambda a,b:a*b,
           "bit.and":lambda a,b:a&b,"compare.ne":lambda a,b:a!=b,"compare.eq":lambda a,b:a==b,
           "compare.le":z.ULE,"bool.and":z.And,"bool.or":z.Or,"select":z.If}
    for item in block["ops"]:
        target, = item["out"]
        key,typ,opcode = target["name"],target["type"],item["op"]
        require(typ in {"u32","u64","bool"} and key not in env,"scalar SSA")
        if opcode=="const":
            value = z.BitVecVal(item["attrs"]["value"],int(typ[1:]))
        else:
            require(opcode in ops and not item["attrs"],"closed operation subset")
            value = ops[opcode](*(env[k] for k in item["args"]))
        require(z.is_bool(value) if typ=="bool" else z.is_bv(value) and value.size()==int(typ[1:]),"result sort")
        env[key] = value
    result, = block["term"]["values"]
    return z.ZeroExt(32,env[result])


def machine(meta,code,words):
    saved = {k:z.BitVec("entry_"+k,64) for k in SAVED}
    r = {**dict(zip(ARGUMENTS,words,strict=True)),**saved,"rsp":0}
    stack,returns,used = {0:"caller"},[0],set()
    flags = None
    low = 0
    pc = meta["entry"]
    probes,accesses = [],[]
    def addr(operand):
        match = re.fullmatch(r"(?:QWORD PTR )?\[(rbp|rsp|rdi|r11)([+-]0x[0-9a-f]+)\]",operand)
        require(match and type(r[match[1]]) is int,"stack addressing only")
        return r[match[1]]+int(match[2],0)
    def access(off,data=None):
        require(-16384<=r["rsp"]<=off<=0 and off%8==0,"active aligned stack")
        accesses.append((pc,off,"R" if data is None else "W"))
        if data is not None:
            require(off not in returns,"preserve live continuation")
            stack[off]=data
        else:
            if off not in stack:
                require(off==r["rsp"] and op=="mov" and args==["r10","QWORD PTR [rsp+0x0]"],"frame probe")
                probes.append(off)
                stack[off] = z.BitVec("probe_"+str(-off),64)
            return stack[off]
    def scalar(v):
        require(z.is_bv(v) and v.size()==64,"word value")
        return v
    while True:
        require(pc in code and pc not in used,"single acyclic trace")
        used.add(pc)
        nxt,op,args = code[pc]
        if op=="push":
            require(args==["rbp"],"push")
            r["rsp"]-=8
            access(r["rsp"],r["rbp"])
        elif op=="leave":
            r["rsp"]=r["rbp"]
            r["rbp"]=access(r["rsp"])
            r["rsp"]+=8
        elif op=="call":
            require(len(returns)==1 and args==["0"] and r["rsp"]%16==8 and
                    (r["rdi"],r["rsi"])==(-72,-16),"aligned wrapper call")
            require(all(z.eq(stack[-72+8*i],v) for i,v in enumerate(words)),"exact ABI slots")
            r["rsp"]-=8
            access(r["rsp"],("resume",nxt))
            returns.append(r["rsp"])
            nxt=0
        elif op=="ret":
            require(r["rsp"]==returns.pop(),"matched local stack")
            back=access(r["rsp"])
            r["rsp"]+=8
            if not returns:
                require(back=="caller" and r["rsp"]==8 and all(z.eq(saved[k],r[k]) for k in SAVED),
                        "restore caller")
                break
            require(type(back) is tuple and back[0]=="resume" and r["rbp"]==-8,"private continuation")
            nxt=back[1]
        elif op=="jmp":
            require(int(args[0])==nxt,"forward to next block")
        elif op=="lea":
            require(args[0] in ("rdi","rsi"),"ABI operands")
            r[args[0]]=addr(args[1])
        elif op in ("mov","movabs"):
            dst,src=args
            if src.startswith("0x"):
                v=z.BitVecVal(int(src,16),64)
            elif src.startswith("QWORD PTR "):
                v=access(addr(src))
            else:
                v=r[src]
            if dst.startswith("QWORD PTR "):
                access(addr(dst),v)
            elif dst=="eax":
                r["rax"]=z.ZeroExt(32,z.Extract(31,0,scalar(v)))
            else:
                require(dst in (*ARGUMENTS,"rax","r10","r11","rbp"),"word move")
                r[dst]=v
        elif op=="sub" and args[0]=="rsp":
            size=int(args[1],16)
            require(0<size<=16384 and size%16==0,"aligned allocation")
            r["rsp"]-=size
            flags=None
        elif op in ("cmp","test"):
            require(args==["rax","rcx"] if op=="cmp" else args==["rax","rax"],"operand pair")
            a=scalar(r["rax"])
            flags=(a==r["rcx"],z.ULT(a,r["rcx"])) if op=="cmp" else (a==0,z.BoolVal(False))
        elif op in ("sete","setne","setbe","cmovne"):
            require(flags is not None,"defined flags")
            zero,carry=flags
            condition={"sete":zero,"setne":z.Not(zero),"setbe":z.Or(carry,zero),"cmovne":z.Not(zero)}[op]
            if op=="cmovne":
                require(args==["rax","rcx"],"conditional move")
                r["rax"]=z.If(condition,scalar(r["rcx"]),scalar(r["rax"]))
            else:
                require(args==["al"],"low byte flags")
                r["rax"]=(scalar(r["rax"])&-256)|z.If(condition,z.BitVecVal(1,64),z.BitVecVal(0,64))
            flags=None
        elif op in ("shl","shr"):
            require(args==["rax","0x20"],"u32 normalization")
            r["rax"]=r["rax"]<<32 if op=="shl" else z.LShR(r["rax"],32)
            flags=None
        else:
            require(args==["rax","rcx"] and op in ("add","sub","and","or","imul"),"reviewed ALU")
            a,b=scalar(r["rax"]),scalar(r["rcx"])
            r["rax"]={"add":a+b,"sub":a-b,"and":a&b,"or":a|b,"imul":a*b}[op]
            flags=None
        low=min(low,r["rsp"])
        pc=nxt
    unused=sorted(set(code)-used)
    require(unused==[meta["private_size"]-7,meta["private_size"]-2] and
            code[unused[0]][1:]==("call",["-16"]) and code[unused[1]][1:] == ("ud2",[]),
            "only nonreturning abort trailer is unused")
    value=z.simplify(scalar(r["rax"]))
    require({str(v) for v in z.z3util.get_vars(value)}==set(PARAMETERS),"no external dependencies")
    return value,dict(visited=len(used),unused=unused,stack_bytes=-low,frame_probe_offsets=probes,
                      stack_word_accesses=len(accesses),foreign_accesses=0)
