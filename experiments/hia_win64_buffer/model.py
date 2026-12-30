# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Restricted Win64 code shape and local guard implications for the fixed suite."""
from collections import Counter
from struct import pack,unpack_from
import z3 as z
from objects import need,inspect_pe,UNWIND

hx=bytes.fromhex
RETURN=hx("48 81 c4 88 04 00 00 c3")
BYTE=hx("4c 39 d8 72 02 0f 0b 41 0f b6 04 02")
WORD=hx("49 83 fb 08 73 02 0f 0b 4c 89 d9 48 83 e9 08 48 39 c8 76 02 0f 0b 49 8b 04 02")
# Treat each guarded load as one unit. No branch in the graph may enter it midway.
FIXED=[
    (BYTE,"read1"),(WORD,"read8"),(RETURN,"ret"),
    (hx("48 01 c8 73 02 0f 0b"),"add_checked"),
    (hx("48 29 c8 73 02 0f 0b"),"sub_checked"),
    (hx("48 83 f9 40 72 02 0f 0b 48 d3 e8"),"shr_checked"),
    (hx("4c 89 d8"),"length"),
    (hx("48 85 c0 48 0f 45 d1 48 89 d0"),"select"),
    *((hx("48 39 c8 0f "+cc+" c0 0f b6 c0"),"compare") for cc in ("94","95","92","96","97","93")),
    *((hx(op),"alu") for op in ("48 01 c8","48 29 c8","48 0f af c1","48 21 c8","48 09 c8",
                                "48 31 c8","48 f7 d0","48 83 f0 01","0f b6 c0","89 c0")),
]


def envelope(n):
    # Seven-byte allocation, pointer and length copied to R10/R11. The three
    # status paths all restore the stack and never read the supplied pointer.
    head=hx("48 81 ec 88 04 00 00 49 89 ca 49 89 d3")
    def status(i):
        return b"\xb8"+pack("<I",i)+hx("48 c1 e0 20")+RETURN
    need(0<=n<=4 and len(status(1))==17,"arity")
    head+=hx("49 81 fb ff ff 00 00 76 11")+status(1)
    head+=hx("4d 85 db 74 2f 4d 85 d2 75 11")+status(2)
    head+=hx("4c 89 d0 4c 01 d8 73 11")+status(3)
    need(len(head)==91 and UNWIND==pack("<BBBBBBH",1,7,2,0,7,1,1160//8),"entry extent")
    # Each scalar is zero-extended by a 32-bit MOV and stored to an aligned slot.
    for i in range(n):
        head+=hx(("44 89 c0","44 89 c8")[i]) if i<2 else hx("8b 84 24")+pack("<I",1160+40+8*(i-2))
        head+=hx("48 89 84 24")+bytes(4)
    return head


def inspect(code,n):
    cached=envelope(n)
    need(code[:91]==cached[:91],"Win64 descriptor checks")
    pc=91
    for i in range(n):
        end=pc+(11 if i<2 else 15)
        need(code[pc:end-4]==cached[pc:end-4],"incoming scalar")
        offset=unpack_from("<I",code,end-4)[0]
        need(128<=offset<1152 and offset%8==0,"argument slot")
        pc=end
    need(pc==len(cached),"body offset")
    seen=set()
    branches=[]
    counts=Counter()
    while pc<len(code):
        seen.add(pc)
        if code.startswith(b"\x48\xb8",pc):
            pc+=10
            counts["immediate"]+=1
        elif code[pc:pc+4] in (hx("48 8b 84 24"),hx("48 8b 8c 24"),hx("48 8b 94 24"),hx("48 89 84 24")):
            disp=unpack_from("<I",code,pc+4)[0]
            need(disp<1152 and disp%8==0,"out of frame")
            counts["stack_store" if code[pc+1]==0x89 else "stack_load"]+=1
            pc+=8
        elif code[pc]==0xe9 or code.startswith(hx("85 c0 0f 84"),pc):
            pc+=5 if code[pc]==0xe9 else 8
            branches.append(pc+unpack_from("<i",code,pc-4)[0])
            counts["branch"]+=1
        else:
            for raw,label in FIXED:
                if code.startswith(raw,pc):
                    pc+=len(raw)
                    counts[label]+=1
                    break
            else:
                raise ValueError(f"unmodeled instruction at {pc}")
    need(pc==len(code) and counts["read1"]+counts["read8"]>0 and counts["ret"]>0,"extent")
    need(max(seen)==len(code)-len(RETURN) and code.endswith(RETURN) or
         max(seen)==len(code)-5 and code[-5:-4]==b"\xe9","fallthrough")
    need(all(target in seen for target in branches),"edge into protected fragment or outside body")
    return dict(counts)


def logic():
    findings={}
    def test(name,cond,claim,control=False):
        solver=z.Solver()
        solver.set(timeout=5000)
        solver.add(cond)
        need(solver.check()==z.sat,"empty domain")
        solver.add(z.Not(claim))
        result=solver.check()
        need(result==(z.sat if control else z.unsat),name)
        findings[name]=str(result)
    ptr,n,i=z.BitVecs("ptr n i",64)
    ext=lambda x:z.ZeroExt(1,x)
    carry=z.ULT(ptr+n,ptr)
    # Decode the exact order of CMP/JBE, TEST/JZ, TEST/JNZ and ADD/JNC.
    actual=z.If(z.UGT(n,65535),1,z.If(n==0,0,z.If(ptr==0,2,z.If(carry,3,0))))
    spec=z.If(z.UGT(n,65535),1,z.If(z.And(n!=0,ptr==0),2,z.If(z.UGE(ext(ptr)+ext(n),2**64),3,0)))
    test("descriptor",True,actual==spec)
    test("null_empty",z.And(ptr==0,n==0),actual==0)
    for width in (1,8):
        check=z.ULT(i,n) if width==1 else z.And(z.UGE(n,8),z.ULE(i,n-8))
        contained=z.ULE(ext(i)+width,ext(n))
        test(f"guard_{width}",True,check==contained)
        test(f"range_{width}",z.And(actual==0,check),
             z.And(z.UGE(ptr+i,ptr),z.ULT(ptr+i+width-1,ptr+n),
                   ext(ptr+i+width-1)==ext(ptr)+ext(i)+width-1))
    test("control_short_word",actual==0,z.ULE(i,n-8)==z.ULE(ext(i)+8,ext(n)),True)
    test("control_naive_end",actual==0,z.ULE(i+1,n)==z.ULE(ext(i)+1,ext(n)),True)
    rsp=z.BitVec("entry_rsp",64)
    domain=z.And((rsp&15)==8,z.UGE(rsp,1160),z.ULE(rsp,2**64-56))
    after=rsp-1160
    test("frame",domain,z.And((after&15)==0,z.ULT(after+1151,rsp),
                             after+1200==rsp+40,after+1208==rsp+48,after+1160==rsp))
    return findings


def controls(functions,arities,dll):
    rejected=[]
    def reject(label,fn,*args):
        try:
            fn(*args)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("accepted "+label)
    def flip(data,pos):
        return data[:pos]+bytes([data[pos]^1])+data[pos+1:]
    name="choose_byte"
    code=functions[name]
    n=arities[name]
    for label,at in (("status",22+1),("stack_arg",code.index(hx("8b 84 24 b0 04 00 00"))+3),
                     ("byte_guard",code.index(BYTE)+3),("load_base",code.index(BYTE)+len(BYTE)-1)):
        reject(label,inspect,flip(code,at),n)
    branch=code.index(hx("85 c0 0f 84"))
    target=code.index(BYTE)+7
    invalid=code[:branch+4]+pack("<i",target-branch-8)+code[branch+8:]
    reject("jump_into_read",inspect,invalid,n)
    word=functions["read_part"]
    reject("word_guard",inspect,flip(word,word.index(WORD)+3),arities["read_part"])
    reject("linked_text",inspect_pe,flip(dll,dll.index(code)+11),functions)
    reject("linked_unwind",inspect_pe,flip(dll,dll.index(UNWIND)+6),functions)
    return rejected
