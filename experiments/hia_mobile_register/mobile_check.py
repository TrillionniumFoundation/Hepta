# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent HIAREG01 AArch64 leaf and Apple object checks. Standard library only."""
import re
from struct import pack,unpack

MAC="arm64-apple-macos13"
IOS="arm64-apple-ios16.0"
ANDROID="aarch64-linux-android"
MOBILE="032c33e75a4003130545c1768367eb5874cfaa223446fc5d581435ccd2bc3e62"


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def leaf(body:bytes,arity:int=6)->None:
    """Check only the straight-line register ABI. Supply arity for definite assignment."""
    need(type(arity) is int and 1<=arity<=6,"argument count")
    need(isinstance(body,bytes) and 12<=len(body)<=1032 and len(body)%4==0,"body size")
    code=unpack("<%dI"%(len(body)//4),body)
    need(code[-2:]==(0x2a0903e0,0xd65f03c0),"mov w0,w9 and ret x30")
    registers={0,1,2,3,4,5,9,10,11}
    defined=set(range(arity))
    conditions=set()
    i=steps=0
    while i<len(code)-2:
        word=code[i]
        i+=1
        steps+=1
        need(steps<=128,"plan length")
        dst,rn,rm=word&31,(word>>5)&31,(word>>16)&31
        template=word&0xffe0fc00
        if template==0x6b000000 and dst==31:
            need(rn in defined and rm in defined,"cmp inputs")
            conditions={0,1,2,3,8,9}
            continue
        need(dst in registers,"destination")
        if word&0xffc00000 in (0x12800000,0x52800000):
            # MOVK high is only emitted following a MOVZ low to the same register.
            if word&0xffe00000==0x52800000 and code[i]&0xffe0001f==0x72a00000|dst:
                i+=1
        elif template==0x2a000000 and rn==31:
            need(rm in defined,"mov input")
        elif template==0x2a200000:
            need(rn==31 and rm==dst and dst in defined,"mvn")
        elif word&0xffe00c00==0x1a800000:
            need(rm==dst and rm in defined and rn in defined and
                 (word>>12)&15 in conditions,"csel")
        else:
            need(rn==dst and dst in defined and rm in defined,"binary inputs")
            if template==0x2b000000:
                conditions={2,3}
            elif template==0x6b000000:
                conditions={0,1,2,3,8,9}
            else:
                need(template in (0x0a000000,0x2a000000,0x4a000000,0x1b007c00),"binary opcode")
                conditions=set()
        defined.add(dst)
    need(9 in defined,"undefined return register")


def mach(symbol:str,body:bytes,target:str)->bytes:
    """Rebuild an entire object. symbol is the undecorated HIA name."""
    need(isinstance(symbol,str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}",symbol),"symbol")
    need(target in (MAC,IOS),"Apple target")
    leaf(body)
    platform,minimum=(1,13) if target==MAC else (2,16)
    names=b"\0_"+symbol.encode("ascii")+b"\0"
    size=len(body)
    start=(320+size+7)&-8
    header=pack("<8I",0xfeedfacf,0x100000c,0,1,4,280,0,0)
    header+=pack("<II16s4Q4I",25,152,b"",0,size,320,size,7,7,1,0)
    header+=pack("<16s16s2Q8I",b"__text",b"__TEXT",0,size,320,4,start,0,0x80000400,0,0,0)
    header+=pack("<6I",50,24,platform,minimum<<16,0,0)
    header+=pack("<6I",2,24,start,1,start+16,len(names))
    header+=pack("<20I",11,80,0,0,0,1,1,*([0]*13))
    entry=pack("<IBBHQ",1,15,1,0,0)
    return (header.ljust(320,b"\0")+body).ljust(start,b"\0")+entry+names
