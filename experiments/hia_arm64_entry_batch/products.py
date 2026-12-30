# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Object serialization and register tooling. Returned objects are inert data."""
from struct import unpack_from
from types import SimpleNamespace
from unittest.mock import patch
import json
import runpy
import sys

from support import q,word,need

I = 1<<20
ALLOC = "6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463"
SAMPLES = {
    488:(b"HIA64ST1"+q(9320),"e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b"),
    484:(b"HIA64RT1"+q(0),"76263fcb609bd7ae69170f9f2e30408093b82bcf7c5f23da670e8d5b9eb804e4"),
    509:(b"HIAALC01"+q(1),ALLOC),
    568:(b"HIAALC01"+q(1),ALLOC),
}


def packet(t,i,label,data,o=65536,w=65536):
    n,buf,_ = t.call("h"+str(i),label,data,o,w)
    need(0 < n <= len(buf),(i,label,n))
    return buf[:n]


def reject(t,i,label,data,o=65536,w=65536):
    n,_,_ = t.call("h"+str(i),label,data,o,w,negative=True)
    need(n == 0xffffffff,(i,label,n))


def elf(raw,machine):
    need(raw[:7] == b"\x7fELF\2\1\1" and unpack_from("<HHI",raw,16) == (1,machine,1),"ELF")


def arm(t):
    from language import setup
    samples = setup(t)
    t.c.pin(t.root/"hepta/hia_machine_aarch64_elf.py",
            "5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c")
    from hepta.hia_machine_aarch64_elf import write_elf_object
    oracle = t.root/"experiments/hia_a64_static/reference.py"
    t.c.pin(oracle,"28e7dc931415f406d4fbec02c396b5eafc82dc292b4fcd843314d672d0484daf")
    with patch.dict(sys.modules,packet=SimpleNamespace(need=need,pin=t.c.digest)):
        expected = runpy.run_path(str(oracle))["expected"]
    support = {}
    for i,(data,digest) in SAMPLES.items():
        obj = packet(t,i,"object",data)
        elf(obj,183 if i in (484,488) else 62)
        need(t.c.digest(obj) == digest,"support object")
        support[i] = obj
        reject(t,i,"short",data[:-1])
    for value in (6,73):
        code = samples.a64_words(value,False)
        raw = write_elf_object(code,[dict(name="f0",offset=0,size=len(code),**{"global":True})],[])
        frame = b"HIA64SE1"+q(1,2,len(code),0,0,0,0)+b"f0"+code
        n,o,_ = t.call("h487",str(value),frame,590856,8)
        need(n == 0 and o[:8+len(raw)] == q(len(raw))+raw,"ARM64 writer")
        parts = [support[488],support[484],o[8:8+len(raw)]]
        exe,text,_ = expected(*parts)
        data = b"HIALINK1"+q(*map(len,parts))+b"".join(parts)
        got = packet(t,489,"link-"+str(value),data,65536,4096)
        need(code == text and got == exe and len(exe) == 65536,"static link bytes")
    reject(t,489,"short",data[:-1],65536,4096)


def containers(t):
    for mode,i in enumerate((543,492,513,511,536,533,534,514),1):
        tag = b"HIACRS01" if i == 514 else f"HIAXKL0{mode}".encode()
        obj = packet(t,i,"module",tag+q(0))
        elf(obj,62)
        symbols = (b"hia_route",b"hia_frontend") if i == 514 else (b"hia_normalize",b"hia_emit")
        need(all(name+b"\0" in obj for name in (b"hia_probe",*symbols)),"references")
        reject(t,i,"unknown-index",tag+q(999))
    data = b"HIASIM16"+q(4,8)+b"demo"+bytes.fromhex("a0048052c0035fd6")
    obj = packet(t,548,"demo",data)
    need(obj[:16] == bytes.fromhex("cffaedfe0c0000010000000001000000")
         and obj[320:328] == data[-8:] and obj.endswith(b"demo\0"),"Mach-O")
    reject(t,548,"truncated",data[:-1])


def register(t):
    head = b"HIAREG01 2 sum\n"
    plan = head+b"mov r0 r1\nadd r0 r2\nret\n"
    for asm,checker,machine in ((550,494,62),(549,495,183),(560,559,0)):
        obj = packet(t,asm,"sum",plan)
        if machine:
            elf(obj,machine)
            need(b"sum\0" in obj,"symbol")
        else:
            need(len(obj) == 94 and obj[:4] == b"d\x86\1\0" and obj[20:28] == b".text\0\0\0"
                 and obj[72:80] == b"sum"+bytes(5),"leaf COFF")
        reject(t,asm,"unknown-op",head+b"unknown r0\nret\n")
        result = packet(t,checker,"sum",head+obj)
        need(result[:32] == b"HIAOKR01"+q(2,3,len(obj)) and result[64:] == obj,"checker readback")
    register_text(t)


def register_text(t):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_opcodes import OPCODES
    u = t.c.pin(t.root/"experiments/hia_line_endings/u32.hepta",
                "b3b99632b4244c764df57bc9894662caaea91e72ba77ddd170de5c22d937e84e")
    for i in (537,553):
        need(packet(t,i,"crlf",u.replace(b"\n",b"\r\n"),I,I) == u,"normalization")
    need(packet(t,544,"raw",b"HBR1"+u) == b"HBR1","prefix")
    n,_,_ = t.call("h544","plain",u)
    need(n == 0,"plain")
    reject(t,544,"short",b"HBE1\xff\xff")
    scan = t.c.pin(t.root/"experiments/hia_mobile_native/scan.hepta",
                   "00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4")
    elf(packet(t,538,"scan",b"HIAVEC01\x01\n"+scan),62)
    targets = (b"x86_64-unknown-linux-gnu",b"aarch64-unknown-linux-gnu",b"aarch64-linux-android",
               b"arm64-apple-macos13",b"arm64-apple-ios16.0",b"x86_64-pc-windows-msvc")
    for target,prefix,cpu in zip(targets,(b"x86_64g\n",b"linux64\n",b"android\n",b"macos13\n",b"ios16.0\n",bytes(8)),
                                 (62,183,183,0,0,None),strict=True):
        name = target.decode()
        raw = packet(t,515,name,b"flow "+target+b"\n"+scan,I,I)
        need(raw == q(6 if cpu is None else 3)+prefix+scan,"target selector")
        if cpu is None:
            continue
        obj = packet(t,540,name,raw[8:])
        if cpu:
            elf(obj,cpu)
        else:
            need(obj[:16] == bytes.fromhex("cffaedfe0c0000010000000001000000"),"Mach-O scan")
    guide = json.loads(packet(t,541,"help",b"help"))
    need(guide["opcodes"] == sorted(OPCODES),"guide")
    demo = packet(t,541,"demo",b"demo")
    need(demo == guide["example"].encode() and assemble_program(demo).sha256 == guide["example_core"],"example")
    need(json.loads(packet(t,541,"spec",b"spec int.add.wrap"))["name"] == "int.add.wrap","operation")
    reject(t,541,"no-such-op",b"spec int.add.warp")
