# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One fixed static A64 call. Inspect the complete mapped image before QEMU."""
from pathlib import Path
from struct import pack,unpack_from
import subprocess

HERE = Path(__file__).resolve().parent
S = "0b236079f6e9e831bf2ee083297c781a4af8d5a12cfa5b870bc2c32567769d4a"
LD = "27334b3aa90b7687cd613b134e5c61ca595a68778ff4864609a76438c8f704fe"
CALLER = "6e4649687b3ef4a0ecae510bafea68bd21f600f064424fd6ad14193620a6c0ad"
STUB = "ca7cd076e82f9b487ea54b9bd5459d8bf86a6739a44d7e2e76519715d7c5663f"
GUARD = bytes(range(0xb0,0xc0))


def build(c,tmp):
    c.pin(HERE/"caller.S",S)
    c.pin(HERE/"layout.ld",LD)
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c",HERE/"caller.S",
                    "-o","caller.o"],cwd=tmp,check=True,timeout=10)
    c.pin(tmp/"caller.o",CALLER)


def image(c,raw,text):
    # Validate the only instructions that can run, segment bounds, mappings
    # and permissions. The stripped, non-loadable section table is ignored.
    n = len(text)+65536
    end = (n+65536+65535)&-65536
    c.need(raw[:64] == pack("<16sHHIQQQIHHHHHH",b"\x7fELF\2\1\1",2,183,1,0x400000,64,end+40,
                            0,64,56,4,64,6,5),"ELF header")
    rows = [(1,5,65536,0x400000,0x400000,n,n,65536),
            (1,6,end,0x800000,0x800000,0,8<<20,65536),
            (1,6,end,0x1000000,0x1000000,0,8<<20,65536),
            (0x6474e551,6,0,0,0,0,0,0)]
    for i,row in enumerate(rows):
        c.need(unpack_from("<II6Q",raw,64+56*i) == row,"program header")
    c.need(c.digest(raw[65536:65536+232]) == STUB and not any(raw[65536+232:131072]),"reviewed caller")
    c.need(raw[131072:131072+len(text)] == text,"unaltered callee")
    c.need(len(raw) == end+424 and not any(raw[131072+len(text):end]),"page tail")


def link(c,b,exe,tool,tmp,src,source,expected):
    c.need(c.digest(src) == source,"source")
    obj = c.guest(exe,src)
    bound,stack = b.bind(c,tool,{(source,expected)},src,obj,b"hia_case","f0",b.STACK)
    (tmp/"bound.o").write_bytes(bound)
    subprocess.run(["ld.lld-21","-m","aarch64elf","-static","-s","-z","noexecstack","--build-id=none",
                    "-T",HERE/"layout.ld","caller.o","bound.o","-o","sample"],cwd=tmp,timeout=10,check=True)
    size, = unpack_from("<Q",obj,len(obj)-224)
    raw = (tmp/"sample").read_bytes()
    image(c,raw,obj[64:64+size])
    return dict(bound=c.digest(bound),linked=c.digest(raw),stack=stack,object=expected,source=source)


def packet(data,out,work,status=0):
    return pack("<II3Q",status,0x5aa5544a,len(data),len(out),len(work))+GUARD+data+GUARD+out+GUARD+work+GUARD


def run(c,tmp,info,request,want):
    c.need(96 < len(request) == len(want) < 8<<20,"one bounded frame")
    path = tmp/"sample"
    c.pin(path,info["linked"])
    got = c.guest(path,request)
    c.need(got == want,("complete frame",c.digest(request),c.digest(got),c.digest(want)))
    return c.digest(got)
