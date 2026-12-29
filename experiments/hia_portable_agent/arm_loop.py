"""Explicit and frozen AAPCS64 loop products. No execution of the supplied object."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from struct import unpack
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loop_policy as advisor
from loop_policy import core_loop,loop
from check_loop import pin,fixed,need,base
from hepta.hia_arm64_object_format import _elf as read_elf

# The existing pure ELF layout reader is independent of any Android or Linux
# deployment. Its target wrapper is intentionally outside this experiment.
INDEX="b999511f218992b93243fc10d84c31de1bce77f3fb5c16224341d5ff90d8301c"
SOURCES=(
    ("arm_loop.hepta","fa451f06a7533894f115f10cbb53749868dc812c8c9b92035468ea9a882cd3ee","14ca164e4e245ce7d945162614fc082991c76a06b673ab1a373daa57e638ad47","2d9776f91181f19f8e91177ff412bdc3ae28c78b02383e91eeb60b8f89b9e448","807d104b045c8b228504f9ce5851329e8d6a2f9f95568777f55b383bf0a911f4",22602),
    ("frozen_arm_loop.hepta","8d84794a2523e14e7f6c9d626212d327904a4378394f296b0764b51aa7719034","3ba93c2605553f0b59951b5523b315e480a09caefba6851dc4d3d19f5daecac8","68e604be23866072a58eefb418f8ac1fe2789f953c8277812ebc6e3da6fcfa65","538a47b9ac80e76c77aa461957c4b8fd5555368484e2daf32078184d06048eed",27688),
)
GUARD=(0xf140205f,0x54000060,0x52800000,0xd65f03c0)
BANK=(0,3,4,5,6,7)


def build_programs(compiler,cwd):
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"compiler identity")
    tools=[]
    for name,src,identity,normal,elf,n in SOURCES:
        raw=fixed(HERE/name,src,65536)
        core=loop.assemble_program(raw)
        canonical=loop.render_assembly(core).encode()
        need(pin(canonical)==normal and core.sha256==identity and
             loop.assemble_program(canonical).canonical_bytes==core.canonical_bytes,"A64 emitter Core")
        program=loop.invoke(compiler,raw,cwd)
        need(len(program)==n and pin(program)==elf and program==loop.invoke(compiler,canonical,cwd),
             "A64 emitter identity")
        tools.append(program)
    return tuple(tools)


@lru_cache(maxsize=1)
def records():
    return tuple(tuple(row) for row in json.loads(fixed(HERE/"arm-loop-index.json",INDEX,1<<20)))


@lru_cache(maxsize=10)
def bounds(w,n):
    # Same guard count, decrement, 48-byte stride and 8*i reads as the
    # original mathematical obligation. The ARM encodings are checked here.
    return loop.bounds(w,n)["smt2_sha256"]


def decode(text,width,n,mode,strategy):
    need(type(text) is bytes and 0<len(text)<=128 and len(text)%4==0,"A64 text extent")
    words=unpack(f"<{len(text)//4}I",text)
    pc=0
    def take():
        nonlocal pc
        need(pc<len(words),"truncated A64 function")
        pc+=1
        return words[pc-1]
    def exact(*values):
        for value in values:
            need(take()==value,"A64 structural instruction")
    def arithmetic():
        w=take()
        need((64 if w>>31 else 32)==width,"A64 register width")
        kind={0x0b000000:"add",0x4b000000:"sub",0x4a000000:"xor",0x2a000000:"or"}.get(w&0x7fe0fc00)
        need(kind is not None,"unshifted A64 operation")
        return (kind,w&31,(w>>5)&31,(w>>16)&31)
    def merge(src):
        op,d,l,r=arithmetic()
        need(op in ("add","sub") and (d,l,r)==(0,0,src),"A64 final reduction")
        return op,d,l,r
    chain=mode=="chain"
    cols=not chain and strategy=="split"
    delta=chain and strategy=="split"
    exact(*GUARD)
    if chain:
        exact(0x528acf00,0x72a24680)
    else:
        exact(0x52800000)
        if cols:
            exact(*(0x52800000+r for r in BANK[1:]))
    start=pc
    body=[]
    for i in range(n):
        load=take()
        need((load&0xffc003ff)==(0xf9400029 if width==64 else 0xb9400029),
             "LDR into register 9 from register 1")
        off=((load>>10)&4095)*(width//8)
        need(off==8*i,"A64 load offset")
        op,d,l,r=arithmetic()
        need(r==9,"A64 operand from current load")
        if i==0:
            need((d,l)==(0,0) and op==("xor" if chain else "add"),"A64 first column")
        elif cols:
            need((d,l)==(BANK[i],BANK[i]) and op=="add","A64 column sum")
        elif delta and i==1:
            need((d,l)==(3,31) and op=="or","A64 initial delta from zero register")
        else:
            reg=3 if delta else 0
            need((d,l)==(reg,reg) and op in ("add","sub"),"A64 signed fold")
        body.append((off,op,d,l,r))
    last=merge(3) if delta else None
    exact(0x9100c021,0xf1000442)
    branch=pc
    word=take()
    relative=((word>>5)&0x7ffff)
    if relative&0x40000:
        relative-=0x80000
    need(word&0xff00001f==0x54000001 and relative<0 and branch+relative==start,
         "A64 one exact backward B.NE")
    tail=[merge(BANK[i]) for i in range(1,n)] if cols else []
    exact(0xd65f03c0)
    need(pc==len(words),"A64 trailing words")
    return body,last,tail,branch


def transition(plan,width,mode,strategy,text):
    n=(len(plan)+1)//2
    body,last,tail,branch=decode(text,width,n,mode,strategy)
    state=[z.BitVec("state"+str(i),64) for i in range(n)]
    row=[z.BitVec("item"+str(i),64) for i in range(n)]
    narrow=lambda v:z.Extract(width-1,0,v)
    regs={r:narrow(v) for r,v in zip(BANK,state)}
    regs[31]=z.BitVecVal(0,width)
    def project():
        value=regs[0]
        for op,d,l,r in tail:
            value=value+regs[r] if op=="add" else value-regs[r]
        return value
    def apply(op,d,l,r):
        x,y=regs[l],regs[r]
        if op=="add":regs[d]=x+y
        elif op=="sub":regs[d]=x-y
        elif op=="xor":regs[d]=x^y
        else:regs[d]=x|y
    before=project()
    expected=before^narrow(row[0]) if mode=="chain" else before+narrow(row[0])
    for i,sign in enumerate(plan[1::2],1):
        expected=expected+narrow(row[i]) if sign=="+" else expected-narrow(row[i])
    for off,op,d,l,r in body:
        regs[9]=narrow(row[off//8])
        apply(op,d,l,r)
    if last:
        apply(*last)
    proof=loop.proof.obligation("a64_loop_step",project()!=expected,state+row)
    return proof["smt2_sha256"],branch


def bind(core,width,plan,mode,strategy,obj,*,frozen=False):
    packet=core_loop.request(core,width,plan,mode,strategy)
    need(type(frozen) is bool,"explicit choice of policy")
    if frozen:
        # Only check the policy decision. No x86 product hash is reused for ARM.
        advisor.verify(core,width,plan,mode,packet)
    i=loop.proof.PLANS.index(plan)
    m=base.MODES.index(mode)
    s=loop.STRATEGIES.index(strategy)
    index=8*i+4*int(width==64)+2*m+s
    p,w,mm,ss,identity,body,n=records()[index]
    need((p,w,mm,ss)==(plan,width,m,s),"A64 record")
    need(type(obj) is bytes and 0<len(obj)<=1024 and pin(obj)==identity,"A64 whole object")
    text,layout=read_elf(obj,"fold_loop")
    need(len(text)==n and pin(text)==body and layout["text_file_offset"]==64,
         "closed A64 function and symbol")
    step,branch=transition(plan,width,mode,strategy,text)
    return dict(schema="hepta.hia.a64-loop-bind.v1",core_sha256=core.sha256,plan=plan,width=width,
                mode=mode,strategy=strategy,packet=packet.hex(),index=index,
                target="aarch64-linux-gnu",abi="AAPCS64",export="fold_loop",
                rows=32768,row_bytes=48,table_bytes=1572864,input_word_bytes=8,
                arithmetic="unsigned modulo 2^"+str(width),initial=0x12345678 if mode=="chain" else 0,
                prerequisites=["valid AAPCS64 call with normal return address",
                               "for count 32768 a stable readable 8-byte-aligned table and nonwrapping end"],
                other_count="zero without reading the table",
                policy_sha256=advisor.POLICY if frozen else None,training_target="x86_64-linux-gnu" if frozen else None,
                object_sha256=identity,text_sha256=body,text_bytes=n,branch_word=branch,
                step_unsat=step,reads_unsat=bounds(width,(len(plan)+1)//2),executed=False)


def build(program,core,width,plan,mode,cwd,*,strategy=None):
    """Omit strategy for the frozen HIA program. Never execute the output object."""
    frozen=strategy is None
    need(type(program) is bytes and pin(program)==SOURCES[int(frozen)][4],"ARM producer identity")
    request=advisor.query(core,width,plan,mode) if frozen else core_loop.request(core,width,plan,mode,strategy)
    obj=loop.invoke(program,request,cwd)
    if frozen:
        selected=[s for p,w,m,s,identity,body,n in records()
                  if (p,w,m)==(plan,width,base.MODES.index(mode)) and identity==pin(obj)]
        need(len(selected)==1,"unambiguous A64 strategy")
        strategy=loop.STRATEGIES[selected[0]]
    return bind(core,width,plan,mode,strategy,obj,frozen=frozen),obj
