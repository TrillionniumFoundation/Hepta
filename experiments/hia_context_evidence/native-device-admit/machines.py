"""Compositional, finite symbolic model of one fixed four-function image.

Model each call with a fresh arbitrary u32 result, invalidated caller-saved
registers, and one write to the exact active result slot. Prove each callee
separately at the actual relative frame layout. No target is executed.
"""
import re
import z3 as z
from profile_v5 import require
import cvc5
from profile_v5 import digest


def dual(label,violation,want="unsat"):
    # Freeze the same single-assertion QF_BV file for two independent parsers.
    original=z.Solver(ctx=violation.ctx)
    original.add(violation)
    script="(set-logic QF_BV)\n"+original.sexpr()+"\n(check-sat)\n"
    fresh=z.Solver(ctx=z.Context())
    fresh.set(timeout=15000)
    fresh.from_string(script)
    require(len(fresh.assertions())==1 and str(fresh.check())==want,label+" Z3")
    s=cvc5.Solver()
    s.setOption("tlimit-per","15000")
    parser=cvc5.InputParser(s)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,label+".smt2")
    names = []
    while True:
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        name=cmd.getCommandName()
        require(name in ("set-logic","declare-fun","assert","check-sat"),"SMT vocabulary")
        answer=cmd.invoke(s,parser.getSymbolManager()).strip()
        require(answer==(want if name=="check-sat" else ""),label+" cvc5 "+answer)
        names.append(name)
    require(names==["set-logic",*(["declare-fun"]*(len(names)-3)),"assert","check-sat"]
            and len(s.getAssertions())==1,"complete solver replay")
    return dict(name=label,z3=want,cvc5=want,query_sha256=digest(script.encode()),smt2=script)


NAMES=("route","ticket","transition","device_admit")
ABI=("rdi","rsi","rdx","rcx","r8","r9")
SAVED=("rbp","rbx","r12","r13","r14","r15")


def bv(value,width=32):
    return z.BitVecVal(value,width)


def full(value):
    return z.ZeroExt(64-value.size(),value) if value.size()<64 else value


def abstract(fn,args,tokens):
    block,=fn["blocks"]
    require(block["params"]==fn["params"] and fn["entry"]==block["id"] and not fn["effects"]
            and fn["returns"]==["u32"] and block["term"]["op"]=="ret","scalar straight-line function")
    env={p["name"]:x for p,x in zip(fn["params"],args,strict=True)}
    calls=[]
    operations={"int.add.wrap":lambda a,b:a+b,"int.sub.wrap":lambda a,b:a-b,"int.mul.wrap":lambda a,b:a*b,
                "bit.and":lambda a,b:a&b,"bit.or":lambda a,b:a|b,"bit.xor":lambda a,b:a^b,
                "compare.eq":lambda a,b:a==b,"compare.ne":lambda a,b:a!=b,"compare.le":z.ULE,"compare.lt":z.ULT,
                "bool.and":z.And,"bool.or":z.Or,"select":z.If}
    for item in block["ops"]:
        out,=item["out"]
        op,typ,name=item["op"],out["type"],out["name"]
        values=[env[k] for k in item["args"]]
        if op=="const":
            value=bv(item["attrs"]["value"],int(typ[1:]))
        elif op=="call":
            value=tokens[len(calls)]
            calls.append((item["attrs"]["function"],[full(x) for x in values]))
        elif op=="int.cast":
            require(typ=="u32" and item["attrs"]=={"mode":"wrap"},"truncation")
            value=z.Extract(31,0,values[0])
        else:
            require(not item["attrs"] and op in operations,"closed scalar operations")
            value=operations[op](*values)
        require(z.is_bool(value) if typ=="bool" else z.is_bv(value) and value.size()==int(typ[1:]),"type")
        env[name]=value
    key,=block["term"]["values"]
    return env[key],calls


def body(role,span,code,target_map,args,layout,tokens):
    # Use two disjoint sorts: frame-relative pointer offsets are Python ints,
    # and integer data are bit-vectors. No address may be created from scalar data.
    entry,end=span
    public=role=="entry"
    saved={k:z.BitVec(role+"_old_"+k,64) for k in SAVED}
    r={**saved,"rsp":0}
    if public:
        r.update(zip(ABI,args[:6],strict=True))
        incoming={8*(i+1):x for i,x in enumerate(args[6:])}
        out=None
    else:
        start,out=layout
        incoming={start+8*i:full(x) for i,x in enumerate(args)}
        r.update(rdi=start,rsi=out)
        require(out not in incoming and min([out,*incoming])>=8,"private frame inputs")
    stack={0:"return",**incoming}
    visited,reads,writes,frames,calls=set(),[],[],[],[]
    depth=0
    pc=entry
    flags=None
    def addr(op):
        m=re.fullmatch(r"(?:QWORD PTR )?\[(rbp|rsp|rdi|r11)([+-]0x[0-9a-f]+)\]",op)
        require(m and type(r[m[1]]) is int,"reviewed base and displacement")
        return r[m[1]]+int(m[2],0)
    def access(off,value=None):
        require(type(off) is int and off%8==0 and -16384<=r["rsp"]<=off,"active aligned slot")
        if value is not None:
            require(off<0 or off==out,"protected caller frame")
            writes.append(off)
            stack[off]=value
        else:
            require(off<=0 or off in incoming,"only declared argument words")
            if off not in stack:
                require(off==r["rsp"] and operands==["r10","QWORD PTR [rsp+0x0]"],"fresh probe")
                stack[off]=z.BitVec(role+"_probe",64)
            reads.append(off)
            return stack[off]
    def word(x):
        require(z.is_bv(x) and x.size()==64,"scalar word")
        return x
    while True:
        require(entry<=pc<end and pc in code and pc not in visited,"single forward trace")
        visited.add(pc)
        following,op,operands=code[pc]
        if op=="push":
            require(operands==["rbp"],"prologue")
            r["rsp"]-=8
            access(r["rsp"],r["rbp"])
        elif op=="leave":
            r["rsp"]=r["rbp"]
            r["rbp"]=access(r["rsp"])
            r["rsp"]+=8
        elif op=="ret":
            require(r["rsp"]==0 and access(0)=="return" and all(z.eq(saved[k],r[k]) for k in SAVED),
                    "restore saved registers and caller continuation")
            break
        elif op=="call":
            target=int(operands[0])
            name,arity=target_map[target]
            require(r["rsp"]%16==8 and name!=role,"SysV alignment and acyclic calls")
            first,result=r["rdi"],r["rsi"]
            slots=[first+i*8 for i in range(arity)]
            require(all(r["rsp"]<=k<-8 and k%8==0 for k in (*slots,result)) and result not in slots,
                    "private input and output slots owned by the caller")
            calls.append((name,[word(access(k)) for k in slots]))
            base=r["rsp"]-8
            require(base>=-16384 and base%16==0,"private return address write")
            frames.append((name,first-base,result-base,base,pc))
            access(result,full(tokens[len(calls)-1]))
            for key in (*ABI,"rax","r10","r11"):
                r.pop(key,None)
            flags=None
        elif op=="jmp":
            require(int(operands[0])==following,"jump to body")
        elif op=="lea":
            require(operands[0] in ("rdi","rsi"),"ABI slots")
            r[operands[0]]=addr(operands[1])
        elif op in ("mov","movabs"):
            dst,src=operands
            value=bv(int(src,16),64) if src.startswith("0x") else (
                access(addr(src)) if src.startswith("QWORD PTR ") else r[src])
            if dst.startswith("QWORD PTR "):
                access(addr(dst),value)
            elif dst=="eax":
                r["rax"]=full(z.Extract(31,0,word(value)))
            else:
                require(dst in (*ABI,"rax","r10","r11","rbp"),"register move")
                r[dst]=value
        elif op=="sub" and operands[0]=="rsp":
            size=int(operands[1],16)
            require(0<size<16384 and size%16==0,"frame allocation")
            r["rsp"]-=size
            flags=None
        elif op in ("cmp","test"):
            require(operands==(["rax","rcx"] if op=="cmp" else ["rax","rax"]),"condition operands")
            a=word(r["rax"])
            flags=(a==r["rcx"],z.ULT(a,r["rcx"])) if op=="cmp" else (a==0,z.BoolVal(False))
        elif op in ("setb","sete","setbe","setne","cmovne"):
            require(flags is not None,"defined flags")
            zf,cf=flags
            test={"setb":cf,"sete":zf,"setbe":z.Or(zf,cf),"setne":z.Not(zf),"cmovne":z.Not(zf)}[op]
            if op=="cmovne":
                require(operands==["rax","rcx"],"cmov operands")
                r["rax"]=z.If(test,word(r["rcx"]),word(r["rax"]))
            else:
                require(operands==["al"],"single byte set")
                r["rax"]=(word(r["rax"])&-256)|z.If(test,bv(1,64),bv(0,64))
            flags=None
        elif op in ("shl","shr"):
            require(operands==["rax","0x20"],"u32 normalization")
            r["rax"]=word(r["rax"])<<32 if op=="shl" else z.LShR(word(r["rax"]),32)
            flags=None
        else:
            require(operands==["rax","rcx"] and op in ("add","sub","and","or","xor","imul"),"ALU")
            a,b=word(r["rax"]),word(r["rcx"])
            r["rax"]={"add":a+b,"sub":a-b,"and":a&b,"or":a|b,"xor":a^b,"imul":a*b}[op]
            flags=None
        depth=min(depth,r["rsp"])
        pc=following
    unused=sorted({pc for pc in code if entry<=pc<end}-visited)
    require(not unused if public else unused==[end-7,end-2] and
            code[end-7][1:]==("call",["-16"]) and code[end-2][1:]==("ud2",[]),"unreachable abort trailer")
    require(sorted(x for x in reads if x>0)==sorted(incoming) and
            [x for x in writes if x>=0]==([] if public else [out]),"exact private effects")
    answer=word(r["rax"] if public else stack[out])
    return answer,calls,dict(entry=entry,end=end,visited=len(visited),unused=unused,depth=-depth,
                              children=frames,caller_reads=sorted(incoming),caller_write=out)


def prove(program,spans,ops):
    fns={f["name"]:f for f in program.as_dict()["functions"]}
    require(tuple(fns)==NAMES and program.as_dict()["exports"]==["device_admit"],"private function inventory")
    target={spans[name][0]:(name,len(fns[name]["params"])) for name in NAMES}
    frames,results,queries={},[],[]
    absolute={"entry":0}
    for role in ("entry","device_admit","route","ticket","transition"):
        top=role=="entry"
        params=fns["device_admit" if top else role]["params"]
        args=[z.BitVec(role+"_"+p["name"],int(p["type"][1:])) for p in params]
        tokens=[z.BitVec(role+"_result_"+str(i),32) for i in range(1 if top else 3 if role=="device_admit" else 0)]
        expected,events=(tokens[0],[("device_admit",args)]) if top else abstract(fns[role],args,tokens)
        ret,calls,trace=body(role,spans[role],ops,target,args,frames.get(role),tokens)
        require(len(events)==len(calls)==len(tokens),"call count")
        bad=[ret!=full(expected)]
        for (name,xs),(child,ys),frame in zip(events,calls,trace["children"],strict=True):
            require(name==child==frame[0] and len(xs)==len(ys),"exact call sequence")
            bad.extend(x!=y for x,y in zip(xs,ys,strict=True))
            layout=frame[1:3]
            require(frames.setdefault(name,layout)==layout,"all actual relative layouts agree")
            base=absolute[role]+frame[3]
            require(absolute.setdefault(name,base)==base,"all actual depths agree")
        queries.append(dual(role+"_actual_machine_refines_core",z.Or(*bad)))
        trace.update(name=role,absolute_depth=trace["depth"]-absolute[role])
        results.append(trace)
    require(max(x["absolute_depth"] for x in results)<=16384 and
            sum(x["visited"]+len(x["unused"]) for x in results)==len(ops),"stack and complete decoder coverage")
    return queries,results
