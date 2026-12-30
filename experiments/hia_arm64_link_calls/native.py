# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed three-buffer modules. One larger offline packet, unchanged stack/CPU."""
import json
from struct import pack,unpack_from
import subprocess
import sys

DIRECT = "a0de27a420b22129e82b3173cb26b638accceccff41e05e11518bb82563cb67e"
TREE = "e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e"
TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
M = 1<<20
WIDE = 32*M
ADAPTER = "789a5ab9ecaace64b16e7dc84842a435766b701e7095528931336973033200c5"
EXECUTE = "caeb3805e675fce947b714353773a89181489b3460c1a583a4a5a3da36681a0b"
OBJ = "43fdf7fb9e415a3ef956790e5925daac24037a01e9e339397868fda85f629796"
LAYOUT = "fdea421d8cdc62e0202a9a9e009fb3a93db303cad7a2b33e1e31acb7d76831d9"
SOURCE = "0002ab1210f123c09eaa6309313b0e59e077b27c4f39456d82b52fb9a79bc627"


def need(value,detail):
    if not value:
        raise ValueError(detail)


def build(c,a,scratch):
    src = c.pin(a.HERE/"caller.S",a.S).replace(b"#0x800000",b"#0x2000000")
    base = b".packet 0x1000000 (NOLOAD) : { . += "
    ld = c.pin(a.HERE/"layout.ld",a.LD).replace(base+b"0x800000;",base+b"0x2000000;")
    need(c.digest(src) == SOURCE and c.digest(ld) == LAYOUT,"wide caller")
    (scratch/"caller.S").write_bytes(src)
    (scratch/"layout.ld").write_bytes(ld)
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c","caller.S","-o","caller.o"],
                   cwd=scratch,check=True,timeout=10)
    c.pin(scratch/"caller.o",OBJ)


def check(c,a,raw,code):
    # Match the earlier independent ELF reference after checking exactly the two
    # changes. packet.p_memsz and the immediate of MOVZ X22,...,LSL #16.
    mapped = bytearray(raw)
    size = 64+2*56+40
    movz = 65536+16
    need(unpack_from("<Q",mapped,size)[0] == WIDE,"packet mapping")
    need(unpack_from("<I",mapped,movz)[0] == (0xd2a00016 | ((WIDE>>16)<<5)),"packet bound")
    mapped[size:size+8] = pack("<Q",8*M)
    mapped[movz:movz+4] = pack("<I",0xd2a00016 | ((8*M>>16)<<5))
    a.image(c,bytes(mapped),code)


def link(c,b,a,tmp,tool,src,obj,expected):
    bound,stack = b.bind(c,tool,{expected},src,obj,b"hia_case","f0",b.STACK)
    (tmp/"bound.o").write_bytes(bound)
    subprocess.run(["ld.lld-21","-m","aarch64elf","-static","-s","-z","noexecstack","--build-id=none",
                    "-T","layout.ld","caller.o","bound.o","-o","sample"],cwd=tmp,check=True,timeout=10)
    raw = (tmp/"sample").read_bytes()
    size, = unpack_from("<Q",obj,len(obj)-224)
    check(c,a,raw,obj[64:64+size])
    return dict(bound=c.digest(bound),stack=stack,linked=c.digest(raw))


class Native:
    def __init__(self,h,kit,tmp,indices):
        e = h/"experiments"
        sys.path[:0] = [str(e/p) for p in ("hia_arm64_entry_calls","hia_arm64_entry_binding","hia_arm64_cold_start")]
        sys.path.insert(0,str(h))
        import verify as c
        calls = e/"hia_arm64_entry_calls"
        c.pin(calls/"adapter.py",ADAPTER)
        c.pin(calls/"execute.py",EXECUTE)
        import binding as b
        import execute
        c.pin(h/"hepta/hia_program_runtime.py",execute.VM)
        self.cli,self.binder = kit/"hia-target",kit/"hia-bind"
        c.pin(self.cli,DIRECT)
        c.pin(self.binder,b.TOOL)
        c.pin(e/"hia_driver_entries/drive.py","653439c9fcada891b5339dd2f277bcfcc8f5567ddcb68f8436255c4b14d1a30d")
        c.pin(e/"hia_protocol_entries/link_chain.py","d093089e99638360f07a7e05b27b8021ac71a3c9f36697d1ca411f4d905d52ee")
        sys.path[:0] = [str(e/"hia_driver_entries"),str(e/"hia_protocol_entries")]
        import link_chain
        rows = list(map(json.loads,c.pin(e/"hia_arm64_runtime_targets/hepta.jsonl",TREE).splitlines()))
        need(len(rows) == 570,"Hepta index")
        self.root,self.tmp,self.c,self.b,self.exec,self.a,self.spec = h,tmp,c,b,execute,execute.adapter,link_chain
        self.approved = {i:rows[i] for i in indices}
        self.records = {}
        self.active = None
        build(c,self.a,tmp)

    def load(self,i):
        from hepta.hia_agent_assembly import assemble_program
        row = self.approved[i]
        src = self.c.pin(self.root/row["path"],row["source"])
        need(self.b.profile(src) == "direct" and not row["exports"],"private f0")
        program = assemble_program(src)
        self.exec.inspect(program)
        return program,src

    def package(self,i,src):
        c,row = self.c,self.approved[i]
        for j,target in enumerate(TARGETS):
            obj = c.guest(self.cli,target.encode()+b"\n"+src)
            need(c.digest(obj) == row["objects"][j] and len(obj) == row["sizes"][j],(i,target))
            if not j:
                main = obj
        info = link(c,self.b,self.a,self.tmp,self.binder,src,main,(row["source"],row["objects"][0]))
        self.records[i] = dict(**info,path=row["path"],source=row["source"],objects=row["objects"],
                               core=c.digest(self.program.canonical_bytes),runs=[])
        self.active = i

    def call(self,i,label,raw,o,w,initial=b"",fill=0,negative=False):
        need(raw and 0 <= len(initial) <= w <= 16*M and 0 < o <= 8*M and
             len(raw)+96+o+w < WIDE and fill in (0,90),"fixture extent")
        if i != self.active:
            need(i not in self.records,"ordered single program")
            self.program,src = self.load(i)
        given = [raw,bytes([fill])*o,initial.ljust(w,b"\0")]
        n,left,right,_,steps,peak = self.exec.reference(self.program,"h"+str(i),given)
        if i != self.active:
            self.package(i,src)
        record = self.records[i]
        request = self.a.packet(*given)
        expected = self.a.packet(raw,left,right,n)
        destination = self.tmp/"sample"
        self.c.pin(destination,record["linked"])
        received = self.c.guest(destination,request)
        need(expected == received,(i,label,n,"complete frame"))
        record["runs"].append(dict(test=label,negative=negative,status=n,steps=steps,peak=peak,
                                   before=self.c.digest(request),after=self.c.digest(received),
                                   input_bytes=len(raw),frame_bytes=len(request)))
        # Forward native bytes, after comparing the entire frame with the VM.
        start = 64+len(raw)
        return n,received[start:start+o],received[start+o+16:-16]
