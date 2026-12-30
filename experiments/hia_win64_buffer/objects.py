# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent source mnemonics and full COFF / linked PE readback for the read-only buffer profile."""
from pathlib import Path
from struct import pack,unpack_from,iter_unpack
import re

from hashlib import sha256
from oracle import assembly

UNWIND=bytes.fromhex("01 07 02 00 07 01 91 00")


def need(v,message):
    if not v:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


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


def reference(fn):
    label=fn["name"]
    src=assembly(fn,False).decode().splitlines()
    # Reuse the independent mnemonic oracle for all arithmetic and the CFG.
    start=src.index("3: sub rsp,1152")+1
    lines=[".text",".intel_syntax noprefix",f".globl {label}",label+":",f".seh_proc {label}",
           "sub rsp,1160",".seh_stackalloc 1160",".seh_endprologue",
           "mov r10,rcx","mov r11,rdx","cmp r11,65535","jbe 1f"]
    def fail(status):
        lines.extend([f"mov eax,{status}","shl rax,32","add rsp,1160","ret"])
    fail(1)
    lines.extend(["1: test r11,r11","jz 3f","test r10,r10","jnz 2f"])
    fail(2)
    lines.extend(["2: mov rax,r10","add rax,r11","jnc 3f"])
    fail(3)
    lines.append("3:")
    carriers=("r8d","r9d","DWORD PTR [rsp+1200]","DWORD PTR [rsp+1208]")
    for i in range(len(fn["params"])-1):
        lines.extend([f"mov eax,{carriers[i]}",src[start+1]])
        start+=2
    for op in src[start:]:
        op=op.replace("rdi","r10").replace("rsi","r11").replace("add rsp,1152","add rsp,1160")
        lines.append(op)
    return ("\n".join(lines)+"\n.seh_endproc\n").encode()


def expected(name,code):
    # Reconstruct the complete HIA COFF envelope using independently assembled code.
    need(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,62}",name) and 0<len(code)<=8192,"code/name")
    x=(144+len(code)+3)&~3
    symbols=x+8+12+30
    obj=bytearray(pack("<HHIIIHH",0x8664,3,0,symbols,2,0,0))
    def section(label,size,ptr,flags,rel=0,rc=0):
        obj.extend(pack("<8sIIIIIIHHI",label,0,0,size,ptr,rel,0,rc,0,flags))
    section(b".text",len(code),144,0x60500020)
    section(b".xdata",8,x,0x40300040)
    section(b".pdata",12,x+8,0x40300040,x+20,3)
    obj.extend(bytes(144-len(obj))+code+bytes(x-144-len(code)))
    obj.extend(UNWIND+pack("<III",0,len(code),0))
    for off,sym in ((0,0),(4,0),(8,1)):
        obj.extend(pack("<IIH",off,sym,3))
    extra=name.encode()+b"\0" if len(name)>8 else b""
    label=pack("<II",0,4) if extra else name.encode()
    obj.extend(pack("<8sIhHBB",label,0,1,32,2,0))
    obj.extend(pack("<8sIhHBB",b"UWDATA",0,2,0,3,0))
    obj.extend(pack("<I",len(extra)+4)+extra)
    return bytes(obj)


def compare(run,fn,obj,path):
    name=fn["name"]
    run(["clang-21","--target=x86_64-pc-windows-msvc","-x","assembler","-c","-","-o","ref.obj"],reference(fn))
    ref=contents(Path("ref.obj").read_bytes())
    code=ref[".text"][0]
    need(not ref[".text"][2] and ref[".xdata"][0]==UNWIND
         and ref[".pdata"][0]==pack("<III",0,len(code),0),"oracle unwind")
    need(obj==expected(name,code),"Clang mismatch "+name)
    path.write_bytes(obj)
    info=run(["llvm-readobj-21","--unwind","--symbols","--relocations",path])
    need(info.count(b"IMAGE_REL_AMD64_ADDR32NB")==3 and b"ALLOC_LARGE size=1160" in info
         and b"Name: "+name.encode()+b"\n" in info,"LLVM COFF")
    return code


# Exact independent x86_64-pc-windows-msvc -O2 C call site.
CALLER=bytes.fromhex("""
48 83 ec 38 45 8b 50 0c 45 8b 58 08 41 8b 00 45 8b
48 04 44 89 54 24 28 44 89 5c 24 20 41 89 c0 e8
00 00 00 00 48 35 78 56 34 12 48 83 c4 38 c3
""")


def probe(obj):
    code,_,rel=contents(obj)[".text"]
    need(code==CALLER and len(rel)==10,"Windows C instructions")
    where,index,kind=unpack_from("<IIH",rel)
    table,n=unpack_from("<II",obj,8)
    need(where==33 and index<n and kind==4,"REL32")
    zero,offset=unpack_from("<II",obj,table+18*index)
    pos=table+18*n+offset
    need(zero==0 and obj[pos:pos+12]==b"choose_byte\0","C target")
    return code


def inspect_pe(image,functions):
    start=unpack_from("<I",image,60)[0]
    need(image[:2]==b"MZ" and image[start:start+4]==b"PE\0\0","PE")
    cpu,count,_,_,_,size,flags=unpack_from("<HHIIIHH",image,start+4)
    need(cpu==0x8664 and flags&0x2000 and 1<=count<=16,"DLL")
    opt=start+24
    need(unpack_from("<H",image,opt)[0]==0x20b and not unpack_from("<I",image,opt+16)[0],"no entry")
    ranges=[]
    for i in range(count):
        _,v,va,size_raw,file,_,_,_,_,kind=unpack_from("<8sIIIIIIHHI",image,opt+size+i*40)
        need(file+size_raw<=len(image) and kind&0xa0000000!=0xa0000000,"PE permissions")
        ranges.append((va,va+min(v,size_raw),file,kind))
    def area(addr,n,execute=False):
        rows=[row for row in ranges if row[0]<=addr and addr+n<=row[1]]
        need(len(rows)==1 and bool(rows[0][3]&0x20000000)==execute,"RVA")
        base,_,file,_=rows[0]
        off=addr-base+file
        return image[off:off+n]
    exp,n,imp,imp_n=unpack_from("<IIII",image,opt+112)
    need(not imp and not imp_n,"imports")
    data=area(exp,n)
    num,count,table,names,orders=unpack_from("<IIIII",data,20)
    need(num==count==len(functions)+1,"exports")
    syms={}
    for i in range(count):
        string=unpack_from("<I",area(names+i*4,4))[0]-exp
        need(0<=string<n,"name RVA")
        name=data[string:data.index(0,string)].decode()
        idx=unpack_from("<H",area(orders+i*2,2))[0]
        need(idx<num and name not in syms,"ordinal")
        syms[name]=unpack_from("<I",area(table+idx*4,4))[0]
    need(set(syms)==set(functions)|{"probe_caller"},"inventory")
    at,size=unpack_from("<II",image,opt+136)
    entries=list(iter_unpack("<III",area(at,size)))
    need(len(entries)==count and all(a[1]<=b[0] for a,b in zip(entries,entries[1:])),"function extent")
    for name,code in functions.items():
        addr=syms[name]
        need(area(addr,len(code),True)==code,"linked function")
        rows=[r for r in entries if r[0]==addr]
        need(len(rows)==1 and rows[0][1]==addr+len(code) and area(rows[0][2],8)==UNWIND,"linked unwind")
    caller=syms["probe_caller"]
    fixed=CALLER[:33]+pack("<i",syms["choose_byte"]-caller-37)+CALLER[37:]
    need(area(caller,len(fixed),True)==fixed,"linked Win64 C caller")
    return {"exports":count,"function_entries":len(entries),"hia_frames":len(functions),
            "dll_sha256":digest(image),"imports":0,"native_windows_run":False}


def link(run,functions):
    src=b"""typedef unsigned char byte;
typedef unsigned long long U;
extern U choose_byte(const byte *,U,unsigned,unsigned,unsigned,unsigned);
U probe_caller(const byte *p,U n,const unsigned *a){
    return choose_byte(p,n,a[0],a[1],a[2],a[3])^0x12345678u;
}
"""
    run(["clang-21","--target=x86_64-pc-windows-msvc","-ffreestanding","-O2","-funwind-tables",
         "-fno-stack-protector","-x","c","-c","-","-o","caller.obj"],src)
    Path("caller.bin").write_bytes(probe(Path("caller.obj").read_bytes()))
    run(["lld-link-21","/dll","/noentry","/nodefaultlib","/machine:x64","/timestamp:0","/opt:noicf",
         "/out:suite.dll","/export:probe_caller",*["/export:"+name for name in functions],
         *[f"flow{i}.obj" for i in range(len(functions))],"caller.obj"])
    image=Path("suite.dll").read_bytes()
    result=inspect_pe(image,functions)
    llvm=run(["llvm-readobj-21","--coff-exports","--unwind","suite.dll"])
    need(llvm.count(b"RuntimeFunction {")==result["function_entries"]
         and llvm.count(b"Export {")==result["exports"],"LLVM PE")
    return image,result
