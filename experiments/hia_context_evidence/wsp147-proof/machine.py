"""Restricted, cutpoint-based x86 semantics for this exact linked transaction.

Use the official closed decoder. Integers are private stack-relative offsets.
All public addresses and integer data are bit-vectors. No native invocation.
"""
from dataclasses import dataclass,replace
from itertools import combinations
import z3 as z
from logic import End,compare,u,abi_reason,require
from core import CUTS

# Offsets are taken from the pinned final .text, anchored at its section base.
BASE=0x1020
PUB=tuple(v-BASE for v in (0x215a,0x21a9,0x21e5,0x2221,0x225d,0x22af,0x2301))
LOOPS={"validate":0x1318-BASE,"write_loop":0x1d7c-BASE}
SLOTS={"validate":(0xa0,0x98,0xb0,0xa8,0xc0,0xb8,0xc8),
       "write_loop":(0x298,0x290,0x2a8,0x2a0,0x2b8,0x2b0,0x2c0)}
ARG=(7,6,2,1,8,9)
BP,SP=5,4
WRAP=-8
PRIVATE=-88
RESULT=-16
RETURN=-80
BOTTOM=-1240


def scalar(v):
    require(z.is_bv(v) and v.size()==64,"64-bit data required")
    return v


def address(v,disp=0):
    require(type(v) is int,"stack-relative operand")
    return v+disp


def cc(code,flags):
    require(flags is not None,"defined flags")
    carry,zero=flags
    return {2:carry,3:z.Not(carry),4:zero,6:z.Or(zero,carry),7:z.Not(z.Or(zero,carry))}[code]


@dataclass
class State:
    r:dict
    stack:dict
    pc:int
    path:object
    M:object
    events:list
    trace:tuple=()
    flags:object=None
    calls:int=0
    wrote_result:bool=False


class Machine:
    def __init__(self,x,bound,ops):
        self.x=x
        require(bound["text_vaddr"]==BASE and bound["entry"]==PUB[0] and
                bound["calls"]=={0x230f-BASE:0,0x2153-BASE:"abort"},"exact image and calls")
        self.ops=ops
        self.covered=set()
        self.data_sites={}
        self.depth=0
        self.public_return=z.BitVec("public_return",64)
        self.return_ip=z.BitVec("private_return",64)
        self.old_bp=z.BitVec("callee_saved_rbp",64)
        self.core_result=z.BitVec("abstract_result",32)
        self.counts={}

    def initial(self,segment):
        public=type(segment) is int
        s=State({}, {},PUB[segment] if public else LOOPS.get(segment,0),z.BoolVal(True),self.x.M,[])
        abi=self.x.abi("entry" if public else segment)
        words=[v for row in abi for v in row]
        if public and segment==0:
            s.r={BP:self.old_bp,SP:0,**dict(zip(ARG,words,strict=True))}
            s.stack[0]=self.public_return
            return s
        if public:
            s.r={BP:WRAP,SP:-72}
            s.stack={0:self.public_return,WRAP:self.old_bp}
        else:
            s.stack={RETURN:self.return_ip}
            if segment=="entry":
                s.r={BP:WRAP,SP:RETURN,7:-72,6:RESULT}
            else:
                # No previously spilled scratch value or volatile register
                # is available at a loop head. Only the live slots below.
                s.r={BP:PRIVATE,SP:BOTTOM}
                s.stack.update({PRIVATE:WRAP,PRIVATE-8:RESULT})
                for offset,value in zip(SLOTS[segment],(*words,self.x.k),strict=True):
                    s.stack[PRIVATE-offset]=value
                return s
        for i,v in enumerate(words):
            s.stack[-72+8*i]=v
        return s

    def intact(self,s):
        require(s.r[BP]==WRAP and s.r[SP]==-72 and z.eq(s.stack[0],self.public_return)
                and z.eq(s.stack[WRAP],self.old_bp),"wrapper frame intact")
        words=[v for row in self.x.abi("entry") for v in row]
        require(all(z.eq(s.stack[-72+8*i],v) for i,v in enumerate(words)),"six exact ABI words")

    def run(self,segment):
        public=type(segment) is int
        pending=[self.initial(segment)]
        out=[]
        took=[]
        while pending:
            s=pending.pop()
            r=s.r
            while True:
                pc=s.pc
                if s.trace:
                    if public and pc in PUB:
                        require(pc==PUB[segment+1] and not s.calls,"wrapper forward cut")
                        self.intact(s)
                        out.append(End(s.path,"next",u(0),s.M,s.events,True))
                        break
                    if not public and pc in LOOPS.values():
                        name,=[k for k,v in LOOPS.items() if v==pc]
                        require(r[BP]==PRIVATE and r[SP]==BOTTOM and s.stack[PRIVATE]==WRAP and
                                s.stack[PRIVATE-8]==RESULT and not s.wrote_result and
                                z.eq(s.stack[RETURN],self.return_ip),"loop frame preserved")
                        values=[scalar(s.stack[PRIVATE-off]) for off in SLOTS[name]]
                        # The destination cutpoint uses the exact three lengths.
                        words=[v for row in self.x.abi(name) for v in row]
                        check=z.And(*[a==b for a,b in zip(values[:-1],words,strict=True)])
                        out.append(End(s.path,name,values[-1],s.M,s.events,check))
                        break
                require(pc in self.ops and pc not in s.trace and len(s.trace)<768,"finite cutpoint segment")
                s.trace=s.trace+(pc,)
                self.covered.add(pc)
                ins=self.ops[pc]
                op,args=ins.op,ins.args
                s.pc+=ins.size

                def slot(reg,disp):
                    off=address(r[reg],disp)
                    require(off%8==0 and r[SP]<=off<=0,"active aligned stack")
                    return off

                if op=="push":
                    require(args==(BP,) and r[SP]==(0 if public else RETURN),"frame save")
                    r[SP]-=8
                    s.stack[r[SP]]=r[BP]
                elif op=="leave":
                    require(r[BP]==(WRAP if public else PRIVATE),"base frame")
                    r[SP]=r[BP]+8
                    r[BP]=s.stack[r[BP]]
                elif op=="ret":
                    if public:
                        require(r[SP]==0 and z.eq(s.stack[0],self.public_return)
                                and z.eq(r[BP],self.old_bp) and s.calls==int(segment==6),"wrapper return")
                        result=scalar(r[0])
                    else:
                        require(r[SP]==RETURN and r[BP]==WRAP and z.eq(s.stack[RETURN],self.return_ip)
                                and s.wrote_result,"private return and result slot")
                        result=scalar(s.stack[RESULT])
                    out.append(End(s.path,"return",result,s.M,s.events,True))
                    break
                elif op=="call":
                    require(r[SP]%16==8,"pre-call alignment from entry RSP mod 16 = 8")
                    if args==(-16,):
                        require(not public and pc==0x2153-BASE and self.ops[s.pc].op=="ud2","abort site")
                        out.append(End(s.path,"abort",u(0),s.M,s.events,False))
                        break
                    require(public and segment==6 and args==(0,) and r[7]==-72 and r[6]==RESULT
                            and s.calls==0 and r[SP]-8==RETURN,"exact private call")
                    self.intact(s)
                    s.calls+=1
                    s.stack[RESULT]=z.ZeroExt(32,self.core_result)
                    for reg in (*ARG,0,10,11):
                        r.pop(reg,None)
                    s.flags=None
                elif op=="jmp":
                    s.pc=args[0]
                elif op=="jcc":
                    cond=cc(args[0],s.flags)
                    pending.append(replace(s,pc=args[1],path=z.And(s.path,cond),r=r.copy(),
                                           stack=s.stack.copy(),events=s.events.copy()))
                    s.path=z.And(s.path,z.Not(cond))
                elif op=="setcc":
                    mode,reg=args
                    require(reg==0,"AL target")
                    r[0]=(scalar(r[0])&-256)|z.If(cc(mode,s.flags),u(1),u(0))
                elif op=="immediate_alu":
                    kind,reg,n=args
                    require((kind,reg,n)==("sub",SP,64 if public else 1152),"exact frame")
                    r[SP]-=n
                    s.flags=None
                elif op=="mov":
                    dst,src=args
                    require(dst in (0,1,2,5,6,7,8,9,10,11),"register copy")
                    r[dst]=r[src]
                elif op=="imm":
                    require(args[0] in (0,1,2),"immediate destination")
                    r[args[0]]=u(args[1])
                elif op in ("lea","load"):
                    dst,base,disp=args
                    require(dst in (0,1,2,6,7,10,11),"word load destination")
                    i=slot(base,disp)
                    if op=="lea":
                        r[dst]=i
                    elif i in s.stack:
                        r[dst]=s.stack[i]
                    else:
                        require(args==(11,SP,0) and i==r[SP],"only a fresh frame probe")
                        s.stack[i]=r[dst]=z.BitVec("probe_"+str(-i),64)
                elif op=="store":
                    base,disp,src=args
                    i=slot(base,disp)
                    if not public and i==RESULT:
                        require(not s.wrote_result and (base,disp)==(10,0),"single private result write")
                        s.wrote_result=True
                    else:
                        require(i<(WRAP if public else PRIVATE),"preserve return and caller slots")
                    s.stack[i]=r[src]
                elif op in ("load8","store8"):
                    require(not public and args==((0,0,0) if op=="load8" else (0,0,1)),"one-byte data access")
                    target=scalar(r[0])
                    self.data_sites[pc]=op
                    if op=="load8":
                        byte=z.Select(s.M,target)
                        s.events.append(("R",target,byte))
                        r[0]=z.ZeroExt(56,byte)
                    else:
                        byte=z.Extract(7,0,scalar(r[1]))
                        s.events.append(("W",target,byte))
                        s.M=z.Store(s.M,target,byte)
                elif op in ("cmp","test","and","or","add"):
                    dst,src=args
                    require(dst in (0,1,2),"ALU register")
                    a,b=scalar(r[dst]),scalar(r[src])
                    if op=="cmp":
                        s.flags=z.ULT(a,b),a==b
                    elif op=="test":
                        s.flags=z.BoolVal(False),(a&b)==0
                    elif op=="add":
                        r[dst]=a+b
                        s.flags=z.ULT(r[dst],a),r[dst]==0
                    else:
                        r[dst]=a&b if op=="and" else a|b
                        s.flags=z.BoolVal(False),r[dst]==0
                elif op in ("shl","shr"):
                    require(args in ((0,32),(0,56)),"normalization")
                    r[0]=scalar(r[0])<<args[1] if op=="shl" else z.LShR(scalar(r[0]),args[1])
                    s.flags=None
                else:
                    raise ValueError("unmodeled opcode "+op)
                self.depth=max(self.depth,-r[SP])
                require(BOTTOM<=r[SP]<=0,"stack budget")
            took.append(len(s.trace))
        self.counts[str(segment)]=dict(paths=len(took),max_steps=max(took))
        return out


def wrapper(env,x,m):
    # Acyclic public wrapper is decomposed at descriptor boundaries and
    # alias gates. No scratch register is carried across any such cut.
    for stage in range(7):
        paths=m.run(stage)
        require(all(not row.accesses and z.eq(row.memory,x.M) for row in paths),"wrapper only touches stack")
        guards=[row.path for row in paths]
        env.ask("abi_partition_"+str(stage),z.Or(z.Not(z.Or(*guards)),
                *[z.And(a,b) for a,b in combinations(guards,2)]))
        if stage==6:
            require(len(paths)==1 and paths[0].target=="return","normal ABI path")
            env.ask("abi_returns_exact_low_word",paths[0].value!=z.ZeroExt(32,m.core_result))
            continue
        reason=abi_reason(x.abi("entry"),stage)
        env.ask("abi_guard_"+str(stage),z.Or(*[
            z.And(row.path,reason!=0 if row.target=="next" else
                  z.Or(reason==0,row.value!=reason<<32)) for row in paths]))


def prove(env,x,bound,ops):
    m=Machine(x,bound,ops)
    wrapper(env,x,m)
    result={}
    for start in CUTS:
        result[start]=compare(env,x,"x64_"+start,start,m.run(start))
    unseen=set(ops)-m.covered
    require(unseen=={0x2158-BASE} and m.depth==1240,"only unreachable UD2")
    return dict(segments=result,loops=LOOPS,wrapper_cuts=PUB,paths=m.counts,stack_bytes=m.depth,
                decoded=len(ops),unreachable_after_abort=sorted(unseen),sites=sorted(m.data_sites.items()))
