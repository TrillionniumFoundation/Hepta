# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bounded COFF/PE readback and Z3 comparison against the existing SysV object."""
from struct import pack,unpack_from,iter_unpack
from types import FunctionType
import z3
from fixtures import need

UNWIND=bytes.fromhex("01 06 03 00 06 02 02 60 01 70 00 00")


def contents(obj):
    machine,count,stamp,table,symbols,opt,flags=unpack_from("<HHIIIHH",obj)
    need(machine==0x8664 and opt==flags==0 and 0<count<16,"AMD64 COFF object")
    sections={}
    for i in range(count):
        name,vs,va,size,off,r,l,rc,lc,kind=unpack_from("<8sIIIIIIHHI",obj,20+40*i)
        name=name.rstrip(b"\0").decode()
        need(name not in sections and not (vs or va) and off+size<=len(obj)
             and r+rc*10<=len(obj),"COFF section")
        sections[name]=(obj[off:off+size],kind,obj[r:r+rc*10])
    return sections


def inspect(obj,name,frame):
    need(0<len(obj)<=1094,"COFF size")
    sections=contents(obj)
    text=sections[".text"][0]
    need(1<=len(text)<=791 and text[-1:]==b"\xc3","function extent")
    # Reconstruct every byte, including section padding, relocation addends,
    # symbol binding, all-zero timestamp and COFF long-name table.
    head=144 if frame else 64
    end=head+len(text)
    aligned=(end+3)&~3
    symbols=aligned+(54 if frame else 0)
    want=bytearray(pack("<HHIIIHH",0x8664,3 if frame else 1,0,symbols,2 if frame else 1,0,0))
    def section(label,size,at,flags,rel=0,nrel=0):
        want.extend(pack("<8sIIIIIIHHI",label,0,0,size,at,rel,0,nrel,0,flags))
    section(b".text",len(text),head,0x60500020)
    if frame:
        section(b".xdata",12,aligned,0x40300040)
        section(b".pdata",12,aligned+12,0x40300040,aligned+24,3)
    want.extend(bytes(head-len(want))+text+bytes(aligned-end))
    if frame:
        want.extend(UNWIND+pack("<III",0,len(text),0))
        for off,i in [(0,0),(4,0),(8,1)]:
            want.extend(pack("<IIH",off,i,3))
    long=name.encode()+b"\0" if len(name)>8 else b""
    label=pack("<II",0,4) if long else name.encode()
    want.extend(pack("<8sIhHBB",label,0,1,32,2,0))
    if frame:
        want.extend(pack("<8sIhHBB",b"UWDATA",0,2,0,3,0))
    want.extend(pack("<I",4+len(long))+long)
    need(want==obj,"unaccounted COFF bytes")
    return text


def strip(text,n,frame):
    # At entry the return address occupies bytes 0..7. Home slots are +8..39.
    # Removing the exact fixed prologue leaves a register-only instruction stream.
    head=bytes.fromhex("57 56 48 83 ec 08") if frame else b""
    tail=bytes.fromhex("48 83 c4 08 5e 5f c3") if frame else b"\xc3"
    for i in range(4,n):
        disp=8+32+8*(i-4)+(24 if frame else 0)
        head+=bytes([0x44,0x8b,0x54+8*(i-4),0x24,disp])
    need(text.startswith(head) and text.endswith(tail) and len(text)>len(head)+len(tail),"ABI envelope")
    return text[len(head):-len(tail)]+text[-1:]


def specification(ops,low):
    # Plan-level unsigned 32-bit semantics, independent of machine carriers.
    regs={f"r{i+1}":v for i,v in enumerate(low)}
    flags={}
    for op,d,*args in ops:
        if op=="lit":
            regs[d]=z3.BitVecVal(int(args[0],16),32)
            continue
        if op=="inv":
            regs[d]=~regs[d]
            continue
        y=regs[args[0]]
        if op=="mov":
            regs[d]=y
            continue
        x=regs[d]
        if op in flags:
            regs[d]=z3.If(flags[op],y,x)
        elif op in ("cmp","sub"):
            flags=dict(clt=z3.ULT(x,y),cge=z3.UGE(x,y),ceq=x==y,cne=x!=y,
                       cle=z3.ULE(x,y),cgt=z3.UGT(x,y))
            if op=="sub":
                regs[d]=x-y
        elif op=="add":
            regs[d]=x+y
            flags=dict(clt=z3.ULT(x+y,x),cge=z3.UGE(x+y,x))
        else:
            regs[d]={"xor":x^y,"ior":x|y,"and":x&y,"mul":x*y}[op]
            flags={}
    return z3.ZeroExt(32,regs["r0"])


def prove(checker,sysv,text,name,n,frame,ops):
    # Reuse the original decoder with the Win64 carrier order, after checking
    # the complete entry and exit bytes. No memory operands can occur inside.
    body=strip(text,n,frame)
    scope=dict(checker.decode.__globals__)
    scope.update(ABI=(1,2,8,9,10,11),inspect=lambda data,_:data)
    if not frame:
        scope["SCRATCH"]={0,1,2,8,9,10,11}
    decode=FunctionType(checker.decode.__code__,scope)
    low=[z3.BitVec(f"p{i}",32) for i in range(n)]
    def carriers(k):
        return [z3.Concat(z3.BitVec(f"{k}{i}",32),x) for i,x in enumerate(low)]
    original,_=checker.decode(sysv,name,carriers("s"))
    actual,_=decode(body,name,carriers("w"))
    solver=z3.Solver()
    solver.set(timeout=5000)
    solver.add(z3.Or(original!=actual,specification(ops,low)!=actual))
    result=solver.check()
    need(result!=z3.unknown,"solver inconclusive "+name)
    need(result==z3.unsat,"unproved return equivalence "+name)


# Fixed, fully decoded -O2 Windows/x64 probe from the cited Clang build.
# This is independent of the register plan and not an input to the emitter.
# Reserve 32+16+8. From a=RCX read elements 5,4,3,2,0,1. Elements 5 and 4
# go to [rsp+40] and [rsp+32]. The call target is the only permitted fixup.
CALLER=bytes.fromhex("""
48 83 ec 38 44 8b 51 14 44 8b 59 10 44 8b 49 0c
44 8b 41 08 8b 01 8b 51 04 44 89 54 24 28 44 89
5c 24 20 89 c1 e8 00 00 00 00 35 78 56 34 12
48 83 c4 38 c3
""")


def probe(obj):
    code,kind,rel=contents(obj)[".text"]
    need(code==CALLER and len(rel)==10,"Windows C call instructions")
    where,index,how=unpack_from("<IIH",rel)
    table,symbols=unpack_from("<II",obj,8)
    need(where==38 and how==4 and index<symbols,"REL32")
    zero,offset=unpack_from("<II",obj,table+18*index)
    pos=table+18*symbols+offset
    need(not zero and obj[pos:pos+14]==b"weighted_fold\0","Windows call target")
    return code


def pe(image,functions):
    need(image[:2]==b"MZ","DOS header")
    start=unpack_from("<I",image,60)[0]
    need(image[start:start+4]==b"PE\0\0","PE signature")
    cpu,count,_,_,_,size,flags=unpack_from("<HHIIIHH",image,start+4)
    need(cpu==0x8664 and flags&0x2000 and 1<=count<=16,"Win64 DLL")
    opt=start+24
    need(unpack_from("<H",image,opt)[0]==0x20b and unpack_from("<I",image,opt+16)[0]==0,"PE32+ no entry")
    ranges=[]
    for i in range(count):
        _,vsize,rva,n,off,_,_,_,_,kind=unpack_from("<8sIIIIIIHHI",image,opt+size+i*40)
        need(off+n<=len(image) and (kind&0xa0000000)!=0xa0000000,"PE section extent/permissions")
        ranges.append((rva,rva+min(n,vsize),off,kind))
    def area(addr,n,execute=False):
        rows=[x for x in ranges if x[0]<=addr and addr+n<=x[1]]
        need(len(rows)==1 and bool(rows[0][3]&0x20000000)==execute,"RVA or execute bit")
        base,_,file_off,_=rows[0]
        off=file_off+addr-base
        return image[off:off+n]
    def directory(i):
        return unpack_from("<II",image,opt+112+8*i)
    exp,exp_n=directory(0)
    need(directory(1)==(0,0),"no imports")
    table=area(exp,exp_n)
    num,names,targets,keys,ordinals=unpack_from("<IIIII",table,20)
    need(num==names==len(functions)+1,"export count")
    used={}
    for i in range(names):
        off=unpack_from("<I",area(keys+i*4,4))[0]-exp
        need(0<=off<len(table),"export name offset")
        label=table[off:table.index(0,off)].decode()
        idx=unpack_from("<H",area(ordinals+i*2,2))[0]
        need(idx<num and label not in used,"export ordinal or name")
        used[label]=unpack_from("<I",area(targets+idx*4,4))[0]
    need(set(used)==set(functions)|{"probe_caller"},"export inventory")
    at,n=directory(3)
    records=list(iter_unpack("<III",area(at,n)))
    need(all(i[1]<=j[0] for i,j in zip(records,records[1:])),"overlapping function entries")
    for name,(code,frame) in functions.items():
        addr=used[name]
        need(area(addr,len(code),True)==code,"DLL code identity")
        rows=[r for r in records if r[0]<addr+len(code) and r[1]>addr]
        need(len(rows)==int(frame),"function table coverage")
        if frame:
            begin,end,unwind=rows[0]
            need(begin==addr and end==addr+len(code) and area(unwind,12)==UNWIND,"linked unwind record")
    caller=used["probe_caller"]
    delta=used["weighted_fold"]-(caller+42)
    expected=CALLER[:38]+pack("<i",delta)+CALLER[42:]
    need(area(caller,len(CALLER),True)==expected,"linked C call target")
    return {"exports":names,"runtime_functions":len(records),"no_imports":True,
            "linked_hia_frames":sum(frame for _,frame in functions.values())}
