"""Symbolic local obligations for the decoded instructions of the decimal leaf."""
from argparse import ArgumentParser
from base64 import b64decode
from dataclasses import dataclass,replace
from pathlib import Path
import json
import re
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from manifest import CORE,LIMIT,INVALID,SHORT,digest,require,body
from decode import decode

Q=((1<<64)-1)//10
R=z.BitVecs(" ".join("r"+str(i) for i in range(18)),64)
A,B=[z.ZeroExt(32,v) for v in z.BitVecs("begin end",32)]
U,V=z.BitVecs("current final",8)
D,E=z.ZeroExt(56,U)-48,z.ZeroExt(56,V)-48
VALID=lambda x:z.And(z.UGE(x,48),z.ULE(x,57))
W=lambda i:z.BitVecVal(i,64)
CUTS=("row","digits","prefix","good","bad","done")
KEEP=(0,1,2,4,6,7,12,13,14)
LIVENESS=(0,1,4,6,7,12,13,14)


def obligation(name,pre,*claims,logic="QF_BV",witness=False):
    solver=z.SolverFor(logic)
    solver.set(timeout=90000)
    solver.add(pre)
    require(solver.check()==z.sat,"vacuous: "+name)
    solver.add(z.Not(z.And(*claims)))
    query=solver.to_smt2()
    status=solver.check()
    if status!=(z.sat if witness else z.unsat):
        detail=solver.model() if status==z.sat else solver.reason_unknown()
        raise ValueError(f"{name}: {status} {detail}")
    return dict(name=name,premise="sat",disagreement=str(status),query_sha256=digest(query.encode()),logic=logic)


@dataclass(frozen=True)
class State:
    reg:tuple
    pc:int
    reach:object=True
    flags:object=None
    reads:tuple=()
    writes:tuple=()
    def val(self,field):
        if field.startswith("#"):
            return W(int(field[1:]))
        require(re.fullmatch(r"x(?:[0-9]|1[0-7])",field),"invalid register")
        return self.reg[int(field[1:])]
    def write(self,field,expr):
        self.val(field)
        i=int(field[1:])
        require(field.startswith("x") and expr.size()==64,"wrong register width")
        return replace(self,reg=(*self.reg[:i],expr,*self.reg[i+1:]))


def decoded(rows,labels,start,seen):
    """Interpret straight-line paths up to the next cutpoint or RET."""
    cuts={labels[key]//4:key for key in CUTS}
    todo=[(0,State(tuple(R),0 if start=="entry" else labels[start]//4))]
    while todo:
        ticks,state=todo.pop()
        pc=state.pc
        if ticks and pc in cuts:
            yield cuts[pc],state
            continue
        require(ticks<80 and 0<=pc<len(rows),"unexpected control flow")
        seen.add(pc)
        op,_,args=rows[pc].partition(" ")
        f=args.split(", ")
        nxt=replace(state,pc=pc+1)
        val=state.val
        if op=="ret":
            require(not args,"alternate return")
            yield "ret",state
            continue
        if op in ("b","cbz","cbnz") or op.startswith("b."):
            disp=int(f[-1][1:])
            require(disp%4==0,"unaligned branch")
            if op in ("cbz","cbnz"):
                cond=val(f[0])==0 if op=="cbz" else val(f[0])!=0
            elif op=="b":
                cond=True
            else:
                eq,carry=state.flags
                cond={"b.eq":eq,"b.hs":carry,"b.lo":z.Not(carry),
                      "b.hi":z.And(carry,z.Not(eq)),"b.ls":z.Or(z.Not(carry),eq)}[op]
            todo.append((ticks+1,replace(nxt,pc=pc+disp//4,reach=z.And(state.reach,cond))))
            if op=="b":
                continue
            nxt=replace(nxt,reach=z.And(state.reach,z.Not(cond)))
        elif op=="cmp":
            left,right=map(val,f[:2])
            if len(f)>2:
                require(f[2:]==["lsl #12"],"unexpected shift")
                right=right<<12
            nxt=replace(nxt,flags=(left==right,z.UGE(left,right)))
        elif op=="adds":
            a,b=map(val,f[1:])
            nxt=replace(nxt.write(f[0],a+b),flags=(a+b==0,z.ULT(a+b,a)))
        elif op in ("mov","movk","add","sub","mul","ubfx","lsr","madd"):
            dst=f[0]
            a=val(f[1])
            if op=="mov":
                value=a
            elif op=="movk":
                shift=int(f[2].split("#")[1])
                require(f[2].startswith("lsl ") and shift in (16,32,48),"bad imm")
                value=(val(dst)&~W(65535<<shift))|(a<<shift)
            elif op=="ubfx":
                require(f[2:]==["#0","#3"],"bad bitfield")
                value=a&7
            else:
                b=val(f[2])
                value={"add":lambda:a+b,"sub":lambda:a-b,"mul":lambda:a*b,"lsr":lambda:z.LShR(a,b),
                       "madd":lambda:a*b+val(f[3])}[op]()
            nxt=nxt.write(dst,value)
        elif op=="ldp":
            require(args=="w8, w9, [x2], #8" and not state.reads,"bad pair load")
            nxt=replace(nxt.write("x8",A).write("x9",B).write("x2",val("x2")+8),reads=((8,val("x2")),))
        elif op=="ldrb":
            require(f[1:]==["[x0","x8]"] and f[0] in ("w10","w11"),"bad byte load")
            index=sum(size==1 for size,_ in state.reads)
            value=z.ZeroExt(56,(U,V)[index])
            nxt=replace(nxt.write("x"+f[0][1:],value),reads=state.reads+((1,val("x0")+val("x8")),))
        elif op=="str":
            require(f[1:]==["[x4]"] and f[0] in ("w13","wzr"),"bad flag store")
            v=W(0) if f[0]=="wzr" else val("x13")
            nxt=replace(nxt,writes=state.writes+((4,val("x4"),z.Extract(31,0,v)),))
        elif op=="stur":
            require(args=="x10, [x4, #4]","bad value store")
            nxt=replace(nxt,writes=state.writes+((8,val("x4")+4,val("x10")),))
        else:
            require(op=="nop" and not args,"unknown instruction")
        todo.append((ticks+1,nxt))


def formula(start):
    p,n,s,size,d,cap=R[:6]
    base=z.And(z.ULE(n,LIMIT),R[12]==10,R[13]==1,R[14]==Q)
    if start=="entry":
        return True
    if start=="row":
        return z.And(base,z.UGE(R[7],8),z.ULE(s,R[7]-8))
    if start in ("digits","prefix"):
        pos,left=R[8],R[15]
        return z.And(base,z.ULT(pos,n),z.UGE(left,1),z.ULE(left,18),
                     z.ULT(pos+left+(start=="prefix"),n),z.ULT(R[10],10**18))
    if start in ("good","bad"):
        return z.And(base,z.ULE(s,R[7]),z.ULE(d,~W(12)))
    require(start=="done","unknown cut")
    return True


def equal_ranges(actual,want):
    if len(actual)!=len(want):
        return False
    return z.And(*[p==q for a,b in zip(actual,want,strict=True) for p,q in zip(a,b,strict=True)])


def specification(start,end,state):
    r=state.reg
    p,n,s,size,d,cap=R[:6]
    no_write=not state.writes
    no_load=not state.reads
    same=lambda indices:z.And(*[r[k]==R[k] for k in indices])
    def checked(addr,length):
        return z.If(z.UGT(length,LIMIT),W(1),z.If(length==0,W(0),z.If(addr==0,W(2),
                    z.If(z.UGT(addr,~length),W(3),W(0)))))
    def alias(a,b):
        return z.And(b!=0,cap!=0,z.Or(z.And(z.ULE(a,d),z.ULT(d-a,b)),z.And(z.ULT(d,a),z.ULT(a-d,cap))))
    if start=="entry":
        a,b,c=checked(p,n),checked(s,size),checked(d,cap)
        status=z.If(a!=0,a,z.If(b!=0,b,z.If(c!=0,c,z.If(z.Or(alias(p,n),alias(s,size)),W(4),W(0)))))
        count=z.LShR(size,3)
        fail=z.If(status!=0,status<<32,z.If((size&7)!=0,W(INVALID),z.If(z.UGT(count*12,cap),W(SHORT),W(0))))
        if end=="ret":
            return z.And(no_load,no_write,fail!=0,r[0]==fail)
        if end=="done":
            return z.And(no_load,no_write,fail==0,count==0,r[6]==count)
        return z.And(no_load,no_write,end=="row",fail==0,count!=0,same((0,1,2,4)),
                     r[7]==s+size,r[6]==count,r[12]==10,r[13]==1,r[14]==Q)
    if start=="row":
        ok=z.And(z.ULT(A,B),z.ULE(B,n),z.ULE(B-A,20))
        digit=z.And(VALID(U),z.Or(B-A==1,U!=48))
        target={"bad":z.Not(z.And(ok,digit)),"good":z.And(ok,digit,B-A==1,r[10]==D),
                "digits":z.And(ok,digit,z.UGT(B-A,1),z.ULT(B-A,20),r[8]==A,r[10]==D,r[15]==B-A-1),
                "prefix":z.And(ok,digit,B-A==20,r[8]==A,r[10]==D,r[15]==18)}
        pair=((8,s),)
        reads=z.If(ok,equal_ranges(state.reads,pair+((1,p+A),)),equal_ranges(state.reads,pair))
        return z.And(no_write,reads,same(LIVENESS),r[2]==s+8,target[end])
    if start in ("digits","prefix"):
        pos,value,k=R[8],R[10],R[15]
        val=value*10+D
        final=z.And(VALID(V),z.Or(z.ULT(val,Q),z.And(val==Q,z.ULE(E,5))))
        last=start=="prefix"
        ok=z.And(VALID(U),z.Or(k!=1,not last,final))
        target={"bad":z.Not(ok),"good":z.And(ok,k==1,r[10]==(val*10+E if last else val)),
                start:z.And(ok,z.UGT(k,1),r[10]==val,r[15]==k-1,r[8]==pos+1)}
        first=((1,p+pos+1),)
        reads=z.If(z.And(last,VALID(U),k==1),
                   equal_ranges(state.reads,first+((1,p+pos+2),)),equal_ranges(state.reads,first))
        return z.And(no_write,reads,same(KEEP),target[end])
    if start in ("good","bad"):
        writes=((4,d,int(start=="good")),(8,d+4,R[10] if start=="good" else W(0)))
        return z.And(no_load,equal_ranges(state.writes,writes),same((0,1,2,6,7,12,13,14)),r[4]==d+12,
                     z.Or(z.And(end=="done",s==R[7]),z.And(end=="row",z.ULT(s,R[7]))))
    return z.And(start=="done",end=="ret",no_load,no_write,r[0]==R[6])


def local(rows,labels,start,seen,witness=False):
    paths=list(decoded(rows,labels,start,seen))
    total=z.Or(*[state.reach for _,state in paths])
    rules=[z.Implies(state.reach,specification(start,end,state)) for end,state in paths]
    result=obligation(start,formula(start),total,*rules,witness=witness)
    return dict(result,paths=len(paths))


def arithmetic():
    n,i,x,k=z.Ints("length index value digit")
    legal=z.And(x>=0,x<1<<64,k>=0,k<10)
    checks=[obligation("overflow threshold",legal,(10*x+k<1<<64)==z.Or(x<Q,z.And(x==Q,k<=5)),logic="QF_LIA")]
    pre=z.And(i>=1,i<=19,k>=0,k<=9)
    power=lambda i,offset:z.Sum(*[z.If(i==j,10**(j+offset),0) for j in range(1,20)])
    checks.append(obligation("decimal prefix induction",z.And(pre,x>=power(i,-1),x<power(i,0)),
        x*10+k>=power(i,0),x*10+k<power(i,1),
        z.Implies(i<=18,z.And(x<10**18,x*10+k<1<<64)),logic="QF_LIA"))
    checks.append(obligation("digit 21 impossible after any valid 20-digit prefix",
        z.And(legal,x>=10**19),10*x+k>=1<<64,logic="QF_LIA"))
    total,width,s,d,cap=z.Ints("rows size indices target capacity")
    checks.append(obligation("paired index loads and disjoint row stores",
        z.And(0<=width,width<=LIMIT,width==8*total,0<=cap,cap<=LIMIT,12*total<=cap,i>=0,i<total,
              s>=1,s+width<1<<64,d>=1,d+cap<1<<64),
        total<SHORT,8*i+8<=width,12*i+12<=cap,s+8*i+8<1<<64,d+12*i+12<1<<64,
        (s+8*i+8==s+width)==(i+1==total),logic="QF_LIA"))
    checks.append(obligation("the two digit loops stay within a validated span",
        z.And(n>0,n<=LIMIT,i>=0,i<n,k>=0,k<=1,x>=1,x<=18,i+x+k<n),
        i+1<n,z.Implies(z.And(k==1,x==1),i+2<n),
        z.Implies(x>1,z.And(i+1+(x-1)+k<n,x-1>=1,x-1<x)),logic="QF_LIA"))
    offset=z.BitVec("offset",32)
    b=[z.ZeroExt(56,z.Extract(8*j+7,8*j,offset)) for j in range(4)]
    checks.append(obligation("little-endian read_offset",True,
        z.ZeroExt(32,offset)==b[0]+256*(b[1]+256*(b[2]+256*b[3]))))
    return checks


def audit(raw):
    ref=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==ref["objects_sha256"] and json.loads(raw)["core_sha256"]==CORE,"wrong fixture")
    item=json.loads(raw)["objects"]["hia_decimal"]
    blob=body(b64decode(item["elf"],validate=True),"hia_decimal")
    require(digest(blob)==ref["code"]["hia_decimal"]["sha256"],"wrong machine text")
    labels=item["plan"]["labels"]
    rows=list(decode(blob))
    seen=set()
    checks=[local(rows,labels,start,seen) for start in ("entry",*CUTS)]
    require(seen==set(range(len(rows))),"unchecked instruction")
    mutations=[]
    for key,offset,pattern,change in (("entry",128,"#12","#11"),("row",212,"#19","#20"),
                 ("digits",272,"x12","x13"),("prefix",392,"#5","#6"),("good",292,"#12","#11")):
        fake=rows.copy()
        require(pattern in fake[offset//4],"stale mutation")
        fake[offset//4]=fake[offset//4].replace(pattern,change)
        mutations.append(dict(local(fake,labels,key,set(),True),offset=offset,substitution=fake[offset//4]))
    return dict(core=CORE,text_sha256=digest(blob),instructions=len(rows),solver=z.get_version_string(),
                transitions=checks,arithmetic=arithmetic(),negative=mutations)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--objects",required=True,type=Path)
    print(json.dumps(audit(p.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
