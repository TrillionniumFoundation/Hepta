"""Verify a standalone AArch64 fold program against the companion object and business Core."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arm_loop as arm
from arm_loop import loop,advisor
from check_loop import need,pin,fixed

SOURCE="5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3"
CORE="aca6ebe71e8e0fa1487d1e48455004b32b5bd4326be830053fedb26082549c36"
NORMALIZED="2919d5968149d0405a87afb86dfd72ce6228cea5772a7d0951eda7824212f8aa"
PROGRAM="650cea348808e626174ffbefdca4c5466423a152f00ee131c769e1bb389eac98"
V8="446cc6002dc8b156fad41c1ad861c9d87a66e3a42f16f136069ee1dce978d3a9"
LEDGER="36de2e0d09145adb3aa13d6b68bc869a9fb87cc0c1bfcc024472ec91515e7333"
CALLER="bceac98002db99ea9d8e23709f2496f5140e8d89c3e32497a6235d9c6b24f650"
TABLE="82beeb71bb2558609b1367307e9cb0e9d4c8241ffc7669832fd1295d28317401"
SIZE=65544


@lru_cache(maxsize=1)
def ledger():
    report=json.loads(fixed(HERE/"standalone-arm-v8.json",V8,65536))
    rows=report["ledger"]
    need(report["ordered_images_and_answers"]==LEDGER==
         pin(json.dumps(rows,separators=(",",":")).encode()) and
         report["input_table"]==TABLE and report["source"]==SOURCE and report["caller"]==CALLER and
         len({i for i,h,v in rows})==len(rows)==248,"reference index")
    return tuple(tuple(row) for row in rows)


def build_program(compiler,work):
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"compiler identity")
    raw=fixed(HERE/"standalone_arm_loop.hepta",SOURCE,65536)
    selected=fixed(HERE/"frozen_arm_loop.hepta",arm.SOURCES[1][1],65536)
    need(raw.endswith(selected.split(b"\n",1)[1]),"frozen source suffix")
    doc=loop.assemble_program(raw)
    canonical=loop.render_assembly(doc).encode()
    need(doc.sha256==CORE and pin(canonical)==NORMALIZED and
         loop.assemble_program(canonical).canonical_bytes==doc.canonical_bytes,"standalone Core")
    image=loop.invoke(compiler,raw,work)
    need(len(image)==31489 and pin(image)==PROGRAM and image==loop.invoke(compiler,canonical,work),
         "standalone producer identity")
    return image


def caller():
    # x19 advances from 0x500000 to 0x680000. x20 counts unread bytes.
    # A single extra read must report EOF. BL targets the exact checked
    # function at 0x400200. One 8-byte write follows its return.
    words=[
        0xd2a00a13,0xd2a00314,0xd2800000,0xaa1303e1,0xaa1403e2,0xd28007e8,
        0xd4000001,0xf100001f,0x5400030d,0x8b000273,0xeb000294,0x54fffee1,
        0xd2800000,0xaa1303e1,0xd2800022,0xd28007e8,0xd4000001,0xb50001e0,
        0xd2800000,0xd2a00a01,0xd2900002,0x9400002b,0xf9000260,
        0xd2800020,0xaa1303e1,0xd2800102,0xd2800808,0xd4000001,0xf100201f,
        0x540000a1,0xd2800000,0x14000004,0xd2800040,0x14000002,0xd2800060,
        0xd2800ba8,0xd4000001,0xd4200000]
    code=pack("<38I",*words)
    need(pin(code)==CALLER and 256+4*(21+(words[21]&0x3ffffff))==512,"static entry")
    return code


def layout(text):
    """Reference only. Candidate ELF bytes come exclusively from HIA."""
    need(type(text) is bytes and 16<=len(text)<=128 and len(text)%4==0,"A64 text extent")
    end=512+len(text)
    out=pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",2,183,1,0x400100,
             64,0,0,64,56,3,0,0,0)
    out+=pack("<IIQQQQQQ",1,5,0,0x400000,0x400000,end,end,65536)
    out+=pack("<IIQQQQQQ",1,6,65536,0x500000,0x500000,8,1572872,65536)
    out+=pack("<IIQQQQQQ",0x6474e551,6,0,0,0,0,0,16)
    out=out.ljust(256,b"\0")+caller()
    return (out.ljust(512,b"\0")+text).ljust(SIZE,b"\0")


def check_image(image,text,index):
    need(type(image) is bytes and len(image)==SIZE,"standalone immutable extent")
    need(image==layout(text),"standalone ELF, entry and payload")
    row,=[entry for entry in ledger() if entry[0]==index]
    need(pin(image)==row[1],"standalone selected image")
    return row[1]


def bind(core,width,plan,mode,strategy,obj,image):
    """Read-only full ET_REL and final ET_EXEC binding. No payload is executed."""
    proof=arm.bind(core,width,plan,mode,strategy,obj,frozen=True)
    text=obj[64:64+proof["text_bytes"]]
    identity=check_image(image,text,proof["index"])
    return dict(schema="hepta.hia.a64-loop-file.v1",object_binding=proof,
                image_sha256=identity,image_bytes=SIZE,entry_sha256=CALLER,
                architecture="AArch64",target="aarch64-linux-gnu",format="ELF64 ET_EXEC",
                dynamic_dependencies=[],stdin_bytes=1572864,stdout_bytes=8,
                result_encoding="unsigned 64-bit little endian",executed=False)


def build(program,frozen_object_program,core,width,plan,mode,work):
    """Return verified materials using only pinned native producers."""
    need(type(program) is bytes and pin(program)==PROGRAM,"standalone producer identity")
    proof,obj=arm.build(frozen_object_program,core,width,plan,mode,work)
    request=advisor.query(core,width,plan,mode)
    image=loop.invoke(program,request,work)
    checked=bind(core,width,plan,mode,proof["strategy"],obj,image)
    need(checked["object_binding"]==proof,"frozen companion object proof")
    return checked,obj,image
