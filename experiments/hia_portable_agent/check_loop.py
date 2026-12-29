"""Experimental explicit HIA whole loops on the pre-existing 32768-row comparison."""
from __future__ import annotations

import argparse
from collections import Counter
import ctypes as C
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
from statistics import median
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import z3 as z

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT)]
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from hepta.hia_machine_elf import _reference_write_elf_object
from typed_linux import pin,need,fixed,sealed,observe,INDEX
import typed_proof as proof
import compare_typed as base

COMPILER="f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a"
AUTHOR="9b6e4fc13a4fc04755ceb91a994c3e42bc970611580a7f94ad43e3b2a29738ef"
PRODUCER="65cc884a9a55e322c783172f717b9e7dd78bb462bcf103ad3e9dcf30f7175bea"
LINK_SRC="5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418"
LINKER="9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78"
CORPUS="f9fcf18ab731c3734a8ea6e95998bdeda166c251d823106d509500013d33118e"
BENCH="e4b6e2eed518c60b1c25cf29316fd1f9a53541c47a48657ceaa326c17a322884"
N=32768
SPAN=48*N
STRATEGIES=("serial","split")
PANEL=(*base.PANEL,*STRATEGIES)
BANK=(0,1,8,9,10,11)
GUARD=bytes.fromhex("4881fa00800000 7403 31c0 c3")


def packet(plan,width,mode,strategy):
    """One closed plan packet. No caller-provided instructions or addresses."""
    need(type(plan) is str and plan in proof.PLANS and type(width) is int and width in (32,64)
         and mode in base.MODES and strategy in STRATEGIES,"closed loop profile")
    spec=bytes([width,base.MODES.index(mode),STRATEGIES.index(strategy),(len(plan)+1)//2])
    return spec+plan[1::2].encode().ljust(5,b"\0")+b"fold_loop"


def decode(text,w,mode,strategy,n):
    """Read complete supplied bytes, including address forms and loop path.
    A register id denotes a GP register. An offset is from the current RSI.
    All access to caller data is through [RSI+0..40]. No writes to that data.
    """
    chain=mode=="chain"
    split=strategy=="split"
    columns=split and not chain
    delta=split and chain
    init=bytes.fromhex("b878563412" if chain else "31c0")
    if columns:
        init+=bytes.fromhex("31c9 4531c0 4531c9 4531d2 4531db")
    need(text.startswith(GUARD+init),"exact count guard and initialization")
    pc=loop=len(GUARD)+len(init)
    def take():
        nonlocal pc
        need(pc<len(text),"missing instruction")
        byte=text[pc]
        pc+=1
        return byte
    def operand(memory):
        byte=take()
        rex=0
        if byte&0xf0==0x40:
            need(byte in (0x44,0x48,0x4c),"REX R/W only")
            rex,byte=byte,take()
        need((64 if rex&8 else 32)==w,"operand width")
        m=take()
        reg=((m>>3)&7)+(8 if rex&4 else 0)
        if memory:
            need(m&0xc7 in (0x06,0x46),"RSI addressing only")
            off=take() if m&64 else 0
            need(0<=off<=40 and off%8==0,"within a 48-byte record")
            return byte,reg,off
        need(m&0xc7==0xc0 and byte in (1,41),"register ADD/SUB into RAX")
        return byte,reg

    body=[]
    for i in range(n):
        op,reg,off=operand(True)
        need(off==8*i and reg==(BANK[i] if columns else int(delta and i>0)),
             "parameter order or register assignment")
        if i==0:
            need(op==(51 if chain else 3),"prior value XOR or ADD")
        elif columns:
            need(op==3,"column accumulation")
        elif delta and i==1:
            need(op==139,"fresh independent accumulator")
        else:
            need(op in (3,43),"wrapping arithmetic")
        body.append((op,reg,off))
    merge=operand(False) if delta else None
    if delta:
        need(merge[1]==1,"merge RCX")
    footer=pc
    need(text[pc:pc+8]==bytes.fromhex("4883c63048ffca75"),"ADD RSI,48 / DEC RDX / JNZ")
    pc+=8
    back=take()
    need(back>=128 and pc+back-256==loop,"one exact bounded back edge")
    tail=[]
    if columns:
        for i in range(1,n):
            op,reg=operand(False)
            need(reg==BANK[i],"fold every column exactly once")
            tail.append((op,reg))
    need(text[pc:]==b"\xc3","one final RET with no hidden tail")
    return body,merge,tail,footer


def transition(plan,w,mode,strategy,text):
    """Prove preservation of the scalar checksum at one iteration.

    For column accumulation the invariant projects independent partial sums
    through the actual final reduction. The fixed initializer sets every live
    sum to zero. The chained path starts at the exact constant 0x12345678.
    The checked counter and addressing proof lift the step to N records.
    """
    n=(len(plan)+1)//2
    body,merge,tail,footer=decode(text,w,mode,strategy,n)
    old=[z.BitVec("old"+str(i),64) for i in range(n)]
    row=[z.BitVec("row"+str(i),64) for i in range(n)]
    narrow=lambda v:z.Extract(w-1,0,v)
    regs={BANK[i]:narrow(old[i]) for i in range(n)}
    def reduce(s):
        result=s[0]
        for op,r in tail:
            result=result+s[r] if op==1 else result-s[r]
        return result
    before=reduce(regs)
    expected=before^narrow(row[0]) if mode=="chain" else before+narrow(row[0])
    for i,sign in enumerate(plan[1::2],1):
        expected=expected+narrow(row[i]) if sign=="+" else expected-narrow(row[i])
    for op,r,off in body:
        x=narrow(row[off//8])
        if op==51:
            regs[r]=regs[r]^x
        elif op==139:
            regs[r]=x
        elif op==3:
            regs[r]=regs[r]+x
        else:
            regs[r]=regs[r]-x
    if merge:
        op,r=merge
        regs[0]=regs[0]+regs[r] if op==1 else regs[0]-regs[r]
    after=reduce(regs)
    obligation=proof.obligation("loop_step",after!=expected,old+row)
    return obligation,footer


def bounds(w,n):
    j=z.BitVec("record",64)
    ptr=z.BitVec("base",64)
    rank=N-j
    at=ptr+48*j
    # Grant a read-only table of SPAN bytes with a representable one-past
    # pointer. The caller separately guarantees a valid return word.
    pre=z.And(z.ULT(j,N),z.ULE(ptr,(1<<64)-1-SPAN),ptr&7==0)
    failures=[rank==0,z.UGE(rank-1,rank),(rank-1!=0)!=(z.ULT(j+1,N)),
              z.ULT(at,ptr),z.UGT(at+48,ptr+SPAN),at+48!=ptr+48*(j+1)]
    for i in range(n):
        addr=at+8*i
        end=addr+w//8
        failures.extend([z.ULT(addr,at),z.ULT(end,addr),z.UGT(end,at+48),addr&7!=0])
    return proof.obligation("decreasing_counter_and_each_read_in_bounds",
                            z.And(pre,z.Or(*failures)),(j,ptr))


def invoke(tool,raw,cwd,invalid=False):
    with sealed(tool) as (fd,path):
        p=subprocess.run([path],input=raw,capture_output=True,cwd=cwd,
                         pass_fds=(fd,),timeout=40,env={"PATH":""})
    need(p.returncode==(2 if invalid else 0) and not p.stderr and bool(p.stdout)!=invalid,
         "fixed HIA invocation "+str(p.returncode)+" "+repr(p.stderr[:200]))
    return p.stdout


def generate(compiler,work):
    programs={}
    identities={}
    for key,path,src,dest in (
        ("emit",HERE/"fold_loop.hepta",AUTHOR,PRODUCER),
        ("link",HERE.parent/"hia_multi_leaf/native/link.hepta",LINK_SRC,LINKER)):
        raw=fixed(path,src,131072)
        doc=assemble_program(raw)
        canonical=render_assembly(doc).encode()
        need(assemble_program(canonical).canonical_bytes==doc.canonical_bytes,"Core round trip")
        tool=invoke(compiler,raw,work)
        need(pin(tool)==dest and tool==invoke(compiler,canonical,work),"producer identity "+key)
        programs[key]=tool
        identities[key]=dict(source=src,core=doc.sha256,program=dest)
    negatives=[]
    sample=packet("a-b+c",64,"chain","split")
    for i in range(18):
        bad=sample[:i]+bytes((sample[i]^128,))+sample[i+1:]
        negatives.append(bad)
    negatives.extend([sample[:-1],sample+b"\0",b""])
    for invalid in negatives:
        invoke(programs["emit"],invalid,work,True)
    checks=[bounds(w,n) for w in (32,64) for n in range(2,7)]
    result={}
    rows=[]
    queries=[]
    for i,w,plan in base.TRIPLES:
        for m,mode in enumerate(base.MODES):
            for s,strategy in enumerate(STRATEGIES):
                obj=invoke(programs["emit"],packet(plan,w,mode,strategy),work)
                lib=invoke(programs["link"],obj,work)
                bound=bind_scalar_leaf_artifact(obj,lib,"fold_loop")
                text=bound["text"]
                symbol={"name":"fold_loop","offset":0,"size":len(text),"global":True}
                need(bound["entry"]==0 and bound["text_vaddr"]==4096 and
                     _reference_write_elf_object(text,[symbol],[])==obj,"leaf and layout")
                step,footer=transition(plan,w,mode,strategy,text)
                # A corrupted loop target must fail the decoder; never execute it.
                mutant=text[:footer+8]+bytes((text[footer+8]^1,))+text[footer+9:]
                try:
                    decode(mutant,w,mode,strategy,(len(plan)+1)//2)
                except ValueError as exc:
                    need(str(exc)=="one exact bounded back edge","wrong refusal")
                else:
                    raise ValueError("accepted corrupted loop")
                result[i,w,mode,strategy]=lib,text
                rows.append([plan,w,m,s,pin(obj),pin(lib),pin(text),len(text)])
                queries.append(step["smt2_sha256"])
    need(len(rows)==496 and pin(json.dumps(rows,separators=(",",":")).encode())==CORPUS,
         "independent complete object/image/text comparison")
    return result,dict(identities=identities,corpus_order=CORPUS,solver=z.get_version_string(),
                       invalid_packets=len(negatives),invalid_back_edges=len(rows),
                       step_unsat=len(queries),addresses_unsat=len(checks),bounds=checks,
                       step_digests=queries,records=rows)


if __name__=="__main__":
    with TemporaryDirectory(prefix="hia-loops-") as d:
        compiler=fixed(Path(sys.argv[1]).resolve(strict=True),COMPILER,2<<20)
        results,report=generate(compiler,Path(d))
        print(json.dumps(report,sort_keys=True,separators=(",",":")))
