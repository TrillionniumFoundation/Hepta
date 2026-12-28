"""Check every cutpoint of the actual scheduled cursor loop, including the numeric threshold."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import namedtuple
import json
from pathlib import Path
import sys
import z3 as z

sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import HERE,env,body,digest,require
from decode import decode
from obligations import obligation,arithmetic,Q,W,A,B,U,D,VALID,equal_ranges

CUT={174:"entry",191:"row",211:"digits",220:"success",232:"error",235:"prefix",243:"last",277:"return"}
R=z.BitVecs(" ".join("x"+str(i) for i in range(29)),64)
State=namedtuple("State","pc reg reach flags reads writes")


def execute(rows,cut,seen):
    start,=[pos for pos,label in CUT.items() if label==cut]
    stack=[(0,State(start,tuple(R),True,None,(),()))]
    while stack:
        tick,state=stack.pop()
        pc,r,path,flags,reads,writes=state
        if tick and pc in CUT:
            yield CUT[pc],state
            continue
        require(174<=pc<277 and tick<64,"control escapes region")
        seen.add(pc)
        op,args=rows[pc].split(" ",1)
        f=args.split(", ")
        def val(field):
            if field.startswith("#"):
                return W(int(field[1:]))
            require(field.startswith("x") and 0<=int(field[1:])<=28 and int(field[1:])!=18,"register")
            return r[int(field[1:])]
        def cond(kind):
            a,b=flags
            return {"hi":z.UGT(a,b),"lo":z.ULT(a,b),"ls":z.ULE(a,b),"eq":a==b,"ne":a!=b}[kind]
        reg=list(r)
        if op in ("b","cbz","cbnz") or op.startswith("b."):
            delta=int(f[-1][1:])
            require(delta%4==0,"branch misaligned")
            if op=="b":
                take=True
            elif op in ("cbz","cbnz"):
                take=val(f[0])==0 if op=="cbz" else val(f[0])!=0
            else:
                take=cond(op[2:])
            stack.append((tick+1,state._replace(pc=pc+delta//4,reach=z.And(path,take))))
            if op=="b":
                continue
            path=z.And(path,z.Not(take))
        elif op=="cmp":
            flags=tuple(map(val,f))
        elif op=="ldp":
            require(args=="w9, w8, [x17]","unexpected pair")
            reg[9],reg[8]=A,B
            reads+=((8,r[17]),)
        elif op=="ldrb":
            require(f[1]=="[x0" and f[0] in ("w8","w10","w11") and not any(n==1 for n,_ in reads),"byte")
            reads+=((1,r[0]+val(f[2][:-1])),)
            reg[int(f[0][1:])]=z.ZeroExt(56,U)
        elif op=="str":
            require(f[1]=="[x4" and f[0] in ("w9","x8"),"store")
            n=4 if f[0]=="w9" else 8
            value=z.Extract(31,0,r[9]) if n==4 else r[8]
            writes+=((n,r[4]+val(f[2][:-1]),value),)
        else:
            d=int(f[0][1:])
            require(f[0].startswith("x") and d<=17,"unexpected destination")
            if op=="cset":
                reg[d]=z.If(cond(f[1]),W(1),W(0))
            elif op=="movk":
                require(f[2].startswith("lsl #"),"movk shift")
                shift=int(f[2].split("#")[1])
                reg[d]=(r[d]&~W(65535<<shift))|(val(f[1])<<shift)
            elif op=="ubfx":
                require(f[2]=="#0" and f[3] in ("#8","#32"),"bit extraction")
                reg[d]=val(f[1])&((1<<int(f[3][1:]))-1)
            elif op=="mov":
                reg[d]=val(f[1])
            else:
                a,b=map(val,f[1:3])
                reg[d]={"add":lambda:a+b,"sub":lambda:a-b,"mul":lambda:a*b,
                        "madd":lambda:a*b+val(f[3]),"and":lambda:a&b,"orr":lambda:a|b,
                        "lsl":lambda:a<<b,"lsr":lambda:z.LShR(a,b)}[op]()
        stack.append((tick+1,State(pc+1,tuple(reg),path,flags,reads,writes)))


def premise(label):
    n,size,cap,ip,op,left,pos,value=R[1],R[3],R[5],R[6],R[7],R[8],R[9],R[10]
    base=z.And(z.ULE(n,env.LIMIT),z.ULE(size,env.LIMIT),z.ULE(cap,env.LIMIT),R[28]==10)
    if label=="entry":
        return base
    pre=z.And(base,size&7==0,z.ULT(ip,size),ip&7==0,z.ULE(op,env.LIMIT),op*2==ip*3,
              z.ULE(size*3,cap*2))
    if label in ("digits","prefix"):
        return z.And(pre,z.ULT(pos,n),z.UGE(left,1),z.ULE(left,18),
                     z.ULT(pos+left+int(label=="prefix"),n),z.ULT(value,10**18))
    if label=="last":
        return z.And(pre,z.ULT(pos,n),z.ULT(pos+1,n),z.ULT(value,10**19))
    return pre


def effect(label,end,state):
    p,n,sp,size,dst,cap,ip,op,left,pos,value=R[:11]
    r=state.reg
    same=lambda seq:z.And(*[r[i]==R[i] for i in seq])
    no_reads,no_writes=not state.reads,not state.writes
    if label=="entry":
        count=z.LShR(size,3)
        status=z.If((size&7)!=0,W(env.INVALID),z.If(z.UGT(count*12,cap),W(env.SHORT),W(0)))
        return z.And(no_reads,no_writes,z.Or(z.And(end=="return",z.Or(status!=0,count==0),r[0]==status),
                    z.And(end=="row",status==0,count!=0,same(range(6)),r[6]==0,r[7]==0)))
    if label=="row":
        admitted=z.And(z.ULT(A,B),z.ULE(B,n),z.ULE(B-A,20))
        ok=z.And(admitted,VALID(U),z.Or(U!=48,B-A==1))
        want={"error":z.Not(ok),"success":z.And(ok,B-A==1,r[8]==D),
              "digits":z.And(ok,z.UGT(B-A,1),z.ULT(B-A,20),r[8]==B-A-1,r[9]==A,r[10]==D),
              "prefix":z.And(ok,B-A==20,r[8]==18,r[9]==A,r[10]==D)}
        reads=((8,sp+ip),)
        match=z.If(admitted,equal_ranges(state.reads,reads+((1,p+A),)),equal_ranges(state.reads,reads))
        return z.And(no_writes,same(range(8)),want[end],match)
    if label in ("digits","prefix"):
        valid=VALID(U)
        new=value*10+D
        final="last" if label=="prefix" else "success"
        result=z.And(r[9]==pos+1,r[10]==new) if final=="last" else r[8]==new
        want={"error":z.Not(valid),final:z.And(valid,left==1,result),
              label:z.And(valid,z.UGT(left,1),r[8]==left-1,r[9]==pos+1,r[10]==new)}
        return z.And(no_writes,same(range(8)),want[end],equal_ranges(state.reads,((1,p+pos+1),)))
    if label=="last":
        ok=z.And(VALID(U),z.Or(z.ULT(value,Q),z.And(value==Q,z.ULE(D,5))))
        return z.And(no_writes,same(range(8)),equal_ranges(state.reads,((1,p+pos+1),)),
                     z.Or(z.And(end=="error",z.Not(ok)),z.And(end=="success",ok,r[8]==value*10+D)))
    good=label=="success"
    writes=((4,dst+op,int(good)),(8,dst+op+4,left if good else W(0)))
    return z.And(no_reads,equal_ranges(state.writes,writes),r[6]==ip+8,r[7]==op+12,
                 z.Or(z.And(end=="row",z.ULT(ip+8,size),same(range(6))),
                      z.And(end=="return",ip+8==size,r[0]==z.LShR(size,3))))


def check(rows,label,seen,witness=False):
    paths=list(execute(rows,label,seen))
    total=z.Or(*[state.reach for _,state in paths])
    rules=[z.Implies(s.reach,effect(label,end,s)) for end,s in paths]
    return dict(obligation(label,premise(label),total,*rules,witness=witness),paths=len(paths))


def audit(raw):
    receipt=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==receipt["objects_sha256"],"object drift")
    blobs={k:body(b64decode(v["elf"],validate=True),k) for k,v in json.loads(raw)["objects"].items()}
    text=blobs["hia_cursor"]
    require(text[:640]==blobs["hia_bound"][:640]==blobs["hia_stream"][:640],"different ABI code")
    rows=list(decode(text))
    require(rows[160:174]==[f"stp x{a}, x{a+1}, [sp, #-16]!" for a in range(19,29,2)]+
            ["mov x28, #10","mov x19, x1","mov x16, x0","ldr x0, [x16]"]+
            [f"ldr x{i}, [x16, #{8*i}]" for i in range(1,6)],"unexpected initial frame")
    require(rows[277:]==["str x0, [x19]"]+[f"ldp x{a}, x{a+1}, [sp], #16" for a in range(27,18,-2)]
            +["ret","brk #0"],"return protocol")
    seen=set()
    checks=[check(rows,k,seen) for k in CUT.values() if k!="return"]
    require(seen==set(range(174,277)),"untested body instruction")
    negative=[]
    for label,index,changed in (("entry",181,"mov x15, #11"),("row",197,"cmp x8, #20"),
            ("digits",215,"madd x10, x10, x3, x11"),("last",263,"cmp x8, #4"),
            ("success",221,"add x10, x7, #5")):
        fake=rows.copy()
        fake[index]=changed
        negative.append(dict(check(fake,label,set(),True),instruction=index,changed=changed))
    return dict(text_sha256=digest(text),wrapper_sha256=digest(text[:640]),solver=z.get_version_string(),
                transitions=checks,arithmetic=arithmetic(),negative=negative)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--objects",required=True,type=Path)
    print(json.dumps(audit(p.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
