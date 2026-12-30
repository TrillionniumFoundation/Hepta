# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rederive .text from checked Core and build all seven ELF sections separately."""
from hashlib import sha256
import inspect
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
COMPILER="34413d50f011350ecbc45bddbdac8bb28deb14b5153a1bb01066676030a37c83"


def check(test,detail):
    if not test:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def words():
    with TemporaryDirectory() as folder:
        obj=Path(folder)/"arith.o"
        subprocess.run(["clang-21","-target","aarch64-linux-gnu","-c",HERE/"arith.S","-o",obj],check=True)
        raw=obj.read_bytes()
        table=unpack_from("<Q",raw,40)[0]
        n,names=unpack_from("<HH",raw,60)
        pos=unpack_from("<Q",raw,table+64*names+24)[0]
        sections=[]
        for i in range(n):
            index,kind=unpack_from("<II",raw,table+i*64)
            check(kind not in (4,9),"unexpected relocation")
            if raw[pos+index:pos+index+6]==b".text\0":
                sections.append(unpack_from("<QQ",raw,table+i*64+24))
        (start,length),=sections
        check(length==56,"arithmetic model")
        return unpack_from("<14I",raw,start)


def object_file(code):
    names=b"\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    strings=b"\0$x\0f0\0"
    syms=bytes(24)
    for name,info,size in [(0,3,0),(1,0,0),(4,18,len(code))]:
        syms+=pack("<IBBHQQ",name,info,0,1,0,size)
    def aligned(v):
        return v+b"\0"*(-len(v)%8)
    text=aligned(code)
    sy=64+len(text)
    st=sy+len(syms)
    sh=st+len(strings)
    pieces=aligned(text+syms+strings+names)
    meta=pack("<16sHHIQQQIHHHHHH",b"\x7fELF\2\1\1",1,183,1,0,0,64+len(pieces),0,64,0,0,64,7,5)
    sections=bytes(64)
    for label,ty,flags,off,n,link,info,al,sz in [
       (".text",1,6,64,len(code),0,0,16,0),
       (".rela.text",4,0,sy,0,3,1,8,24),
       (".symtab",2,0,sy,len(syms),4,3,8,24),
       (".strtab",3,0,st,len(strings),0,0,1,0),
       (".shstrtab",3,0,sh,len(names),0,0,1,0),
       (".note.GNU-stack",1,0,sh+len(names),0,0,0,1,0)]:
        index=names.index(b"\0"+label.encode()+b"\0")+1
        sections+=pack("<IIQQQQIIQQ",index,ty,flags,0,off,n,link,info,al,sz)
    return meta+pieces+sections


def reference(root,region,compiler):
    sys.path.insert(0,str(region))
    import oracle,extend
    product=oracle.model(root)
    source=(HERE/"objects.hepta.inc").read_bytes()
    expected=product(source)[0]
    check(digest(expected)==COMPILER and compiler.read_bytes()==expected,"compiler model")
    g,cli=extend.setup(root)
    from hepta.hia_agent_assembly import assemble_program
    code=cli.r.n.encoding
    text=inspect.getsource(code.reference)
    text=oracle.reference(text,g.once)
    text=g.once(text,'int(attrs["value"])','int(attrs["value"]) % (1<<64)')
    text=g.once(text,'            elif name == "int.add.wrap":','''            elif name in ("int.add.checked","int.mul.checked","int.sub.checked"):
                if name=="int.add.checked":
                    c.add("x9","x10")
                    guard("ae")
                elif name=="int.sub.checked":
                    c.sub("x9","x10")
                    guard("ae")
                else:
                    if ty in ("u64","usize"):
                        emit(extra[2])
                        compare_imm(12,0)
                        guard("e")
                    emit(extra[4])
                if name!="int.sub.checked" and ty in ("u8","u32"):
                    emit(extra[5 if ty=="u8" else 6])
                    compare_imm(12,0)
                    guard("e")
            elif name=="bool.not":
                compare_imm(9,0)
                emit(extra[8])
            elif name in signed and types[args[0]]=="i64":
                c.cmp("x9","x10")
                emit(extra[signed[name]])
            elif name == "int.add.wrap":''')
    scope=dict(code.reference.__globals__,anchor=oracle.words(),extra=words(),
               signed={"compare.lt":10,"compare.le":11,"compare.gt":12,"compare.ge":13})
    exec(text,scope)
    def encode(raw):
        program=assemble_program(raw)
        doc=assemble_program(oracle.canonical(program)).as_dict()
        fn,=doc["functions"]
        check([v["type"] for v in fn["params"]]==["readbuf","mutbuf"] and fn["returns"]==["u32"],"entry")
        types={}
        for b in fn["blocks"]:
            for v in b["params"]+[v for op in b["ops"] for v in op["out"]]:
                check(v["name"] not in types,"SSA")
                types[v["name"]]=v["type"]
        scope["types"]=types
        data=scope["reference"](SimpleNamespace(doc=doc))
        return object_file(data),program
    return encode
