# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent HIAREG02 reader. No imports from the assembler or authoring pass."""
import re
from struct import pack, unpack, unpack_from

TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
SOURCE = "8335876c722482106cc1ae7b41e8350c871e3ad478c0fd684422146d3b60db8d"
IMAGE = "aba57e2b0f6991e563999158cb726a168882142b699ba2b6f9177a3552db4ed0"
MASK = 0xffffffff


def need(ok, message):
    if not ok:
        raise ValueError(message)


def apple(symbol,body,index):
    platform,minimum=(1,13) if index == 2 else (2,16)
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


def windows(symbol,body):
    name = symbol.encode()
    top = 64+len(body)
    header = pack("<HHIIIHH",0xaa64,1,0,top,1,0,0)
    section = pack("<8sIIIIIIHHI",b".text",0,0,len(body),64,0,0,0,0,0x60500020)
    long = len(name)>8
    entry = pack("<8sIHHBB",pack("<II",0,4) if long else name,0,1,32,2,0)
    names = name+b"\0" if long else b""
    return header+section+bytes(4)+body+entry+pack("<I",4+len(names))+names


def unix(symbol,body):
    size = len(body)
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    public = b"\0$x\0"+symbol.encode()+b"\0"
    syms = (64+size+7)&-8
    strings = syms+96
    nstart = strings+len(public)
    end = nstart+len(names)
    table = (end+7)&-8
    elf = bytearray(pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",1,183,1,0,0,table,0,
                         64,0,0,64,6,4))
    elf.extend(body)
    elf.extend(bytes(syms-len(elf)+24))
    elf.extend(pack("<IBBHQQ",0,3,0,1,0,0))
    elf.extend(pack("<IBBHQQ",1,0,0,1,0,0))
    elf.extend(pack("<IBBHQQ",4,18,0,1,0,size))
    elf.extend(public+names+bytes(table-end)+bytes(64))
    def section(title,kind,flags,at,extent,link,info,align,stride):
        elf.extend(pack("<IIQQQQIIQQ",names.index(title+b"\0"),kind,flags,0,at,extent,link,info,align,stride))
    section(b".text",1,6,64,size,0,0,16,0)
    section(b".symtab",2,0,syms,96,3,3,8,24)
    section(b".strtab",3,0,strings,len(public),0,0,1,0)
    section(b".shstrtab",3,0,nstart,len(names),0,0,1,0)
    section(b".note.GNU-stack",1,0,end,0,0,0,1,0)
    return bytes(elf)


def extract(obj,index,name):
    need(type(index) is int and 0<=index<5 and 90<=len(obj)<=2048,"extent or target")
    need(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,62}",name),"name")
    off = 64
    if index<2:
        need(len(obj)>=584,"ELF")
        size, = unpack_from("<Q",obj,len(obj)-288)
    elif index<4:
        need(len(obj)>=344,"Apple")
        off = 320
        size, = unpack_from("<Q",obj,144)
    else:
        size, = unpack_from("<I",obj,36)
    need(4<=size<=1028 and size%4==0 and off+size<=len(obj),"text size")
    body = obj[off:off+size]
    expected = unix(name,body) if index<2 else apple(name,body,index) if index<4 else windows(name,body)
    need(obj == expected,"object outside text")
    return off,body


# Reconstruct one canonical spelling and definite reads from final instruction fields.
def instructions(body,arity):
    need(type(arity) is int and 1<=arity<=6 and 4<=len(body)<=1028 and len(body)%4==0,"ABI")
    code = unpack("<%dI"%(len(body)//4),body)
    need(code[-1]==0xd65f03c0,"ret x30")
    defined = set(range(arity))
    permitted = {}
    order = {0:"eq",1:"ne",2:"hs",3:"lo",8:"hi",9:"ls"}
    lines = []
    j = 0
    while j<len(code)-1:
        need(len(lines)<128,"instruction budget")
        word = code[j]
        j += 1
        d,n,m,a = word&31,word>>5&31,word>>16&31,word>>10&31
        fixed = word & 0xffe0fc00
        dst,imm = d,None
        if word&0xffc00000 in (0x12800000,0x52800000):
            # MOVN/Z and, for a split literal only, its high MOVK.
            inv = word>>30&1 == 0
            shift = (word>>21&1)*16
            value = (word>>5&65535)<<shift
            imm = value^MASK if inv else value
            if code[j]&0xffe0001f == 0x72a00000|d:
                need(not inv and not shift,"movk pair")
                imm |= (code[j]>>5&65535)<<16
                j += 1
                need((imm&65535) not in (0,65535) and (imm>>16) not in (0,65535),"split literal")
            else:
                hi,lo = imm>>16,imm&65535
                mode = (True,0) if hi==65535 else (False,0) if hi==0 else (False,16) if lo==0 else (True,16)
                need((inv,shift)==mode,"literal encoding")
            op,reads = "lit",()
        elif fixed in (0x2a000000,0x2a200000,0x4b000000) and n==31:
            op,reads = {0x2a000000:"mov",0x2a200000:"not",0x4b000000:"neg"}[fixed],(m,)
        elif word&0xffe00000 in (0x0b000000,0x4b000000):
            op,reads = ("sub" if word>>30&1 else "add"),(n,m)
            need(word>>15&1==0,"shift")
            if a:
                op,imm = op+".lsl",a
        elif fixed in (0x0a000000,0x2a000000,0x4a000000):
            op,reads = {0x0a000000:"and",0x2a000000:"orr",0x4a000000:"eor"}[fixed],(n,m)
        elif word&0xffe08000 == 0x1b000000:
            op,reads = ("mul",(n,m)) if a==31 else ("madd",(n,m,a))
        elif word&0xffc00000 in (0x11000000,0x51000000):
            op,reads,imm = ("sub.i" if word>>30&1 else "add.i"),(n,),word>>10&4095
        elif word&0xffe08000 == 0x53000000:
            op,reads,imm = "lsl",(n,),31-a
            need(m==(-imm&31),"UBFM shift fields")
        elif word&0xfffffc1f == 0x7200001f:
            op,reads,dst = "tst.1",(n,),None
            permitted = {0:"eq",1:"ne"}
        elif word&0xffe0fc1f == 0x6b00001f:
            op,reads,dst = "cmp",(n,m),None
            permitted = order
        elif word&0xffe00c00 == 0x1a800000:
            cond = word>>12&15
            need(cond in permitted,"condition")
            op,reads = "sel."+permitted[cond],(n,m)
        else:
            raise ValueError("instruction")
        need(defined.issuperset(reads),"register input")
        if dst is not None:
            need(dst<10,"register output")
            defined.add(dst)
        lines.append((op,dst,reads,imm))
    return lines


def inspect(obj,index,plan):
    need(isinstance(plan,str) and 17<=len(plan)<=4096,"source size")
    lines = plan.split("\n")
    match = re.fullmatch(r"HIAREG02 ([1-6]) ([A-Za-z][A-Za-z0-9_]{0,62})",lines[0])
    need(match and lines[-2:]==["ret",""],"envelope")
    arity,name = int(match[1]),match[2]
    off,body = extract(obj,index,name)
    ops = instructions(body,arity)
    for line,(op,dst,reads,imm) in zip(lines[1:-2],ops,strict=True):
        args = reads if dst is None else (dst,)+reads
        base = " ".join(f"w{i}" for i in args)
        exact = f"{op} {base}" + ("" if imm is None else f" {imm}")
        need(line==exact or op in ("add","sub") and line==f"{op}.lsl {base} 0","source readback")
    return name,arity,off,body,ops
