"""One request and two constrained Linux standalone targets. No output execution here."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fused_loop as fused
import standalone_arm_loop as armfile
from standalone_arm_loop import arm,advisor,loop
from check_loop import fixed,pin,need

SOURCE="82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44"
NORMALIZED="c7209caafa3d763fde812fbbc75720aa0b3a91b1937098f7aed26f226bf58cea"
CORE="582091f88464ee3c013640c5cc4b24ce9ce7a21e151ecf0bf9bdbda44bf2a5b4"
PROGRAM="d57368af10bfefd67996960204e6778911ab6f6ae61983798d1883253058cab6"
CALLER="7541466a5812c2c07ed44a13dc571857a3517c03d9e9a4ae77fcf31f55976acc"
OBSERVATION="4451f9ad1b770255541ec77d43caf82cf130fbbefccc8fe50e5688b477b8d1e8"
LEDGER="d2396067703c237726deb7dc82f2409841ee52ae78fbcbe01544cb17303983ac"
PAIRS="38a10ce3de8f6e34e4fb188823123e6c97abc152d45d7c0ba32f6665b7a56b15"


def _digest(rows):
    return pin(json.dumps(rows,separators=(",",":")).encode("ascii"))


@lru_cache(maxsize=1)
def ledger():
    doc=json.loads(fixed(HERE/"standalone-x86-v8.json",OBSERVATION,65536))
    rows=doc["ledger"]
    need(len(rows)==248 and _digest(rows)==LEDGER==doc["ordered_images_and_answers"] and
         doc["source"]==SOURCE and doc["caller"]==CALLER and doc["input_table"]==armfile.TABLE,
         "x86 reference identity")
    combined=[]
    for (idx,identity,v),(other,arm_id,ref) in zip(rows,armfile.ledger(),strict=True):
        need((idx,v)==(other,ref),"cross-target order and answer")
        combined.append((idx,identity,arm_id,v))
    need(_digest(combined)==PAIRS==doc["paired_images_and_answers"],"complete pair inventory")
    return tuple(combined)


def build_tools(compiler,cwd):
    """Fixed source production and independent companion tools, in that order."""
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"compiler identity")
    raw=fixed(HERE/"standalone_x86_loop.hepta",SOURCE,65536)
    # The request dispatch, original selector and original x86 emitter
    # are byte-for-byte the same as the corresponding prefixed stages.
    wrapper=fixed(HERE/"loop_entry.hia.inc",fused.WRAPPER,16384).split(b"\nfn object_stage(")[0]
    entry=wrapper.split(b"\n",1)[1].replace(b"min_cap:usize = const 16384",b"min_cap:usize = const 1024")
    entry=entry.replace(b"call object_stage(",b"call emit_emit(")
    stages=fused.reconstruct().split(b"\nfn sel_recommend(",1)[1].split(b"\nfn link_link(",1)[0]
    need(raw.endswith(entry+b"\nfn sel_recommend("+stages+b"\n"),"x86 reviewed module suffix")
    core=loop.assemble_program(raw)
    canonical=loop.render_assembly(core).encode()
    need(core.sha256==CORE and pin(canonical)==NORMALIZED and
         loop.assemble_program(canonical).canonical_bytes==core.canonical_bytes,"x86 standalone Core")
    x86=loop.invoke(compiler,raw,cwd)
    need(len(x86)==32307 and pin(x86)==PROGRAM and x86==loop.invoke(compiler,canonical,cwd),
         "x86 standalone producer")
    a64=armfile.build_program(compiler,cwd)
    frame=fused.build_pipeline(compiler,cwd)
    _,object_program=arm.build_programs(compiler,cwd)
    return x86,a64,frame,object_program


def caller():
    # R12 advances over the input, R13 is the remaining extent.
    # Linux syscalls may clobber RCX and R11. The checked function
    # preserves R12. The process stack is aligned before CALL.
    raw=bytes.fromhex(
        "41bc00005000 41bd00001800 "
        "31c0 31ff 4c89e6 4c89ea 0f05 4885c0 7e50 4901c4 4929c5 75e7 "
        "31c0 31ff 4c89e6 ba01000000 0f05 4885c0 7535 "
        "31ff be00005000 ba00800000 e8b7000000 "
        "49890424 bf01000000 be00006800 ba08000000 b801000000 0f05 4883f808 750b "
        "31ff eb0c bf02000000 eb05 bf03000000 b83c000000 0f05 0f0b")
    need(pin(raw)==CALLER and raw[68]==0xe8 and
         256+73+int.from_bytes(raw[69:73],"little",signed=True)==512,"System V CALL target")
    return raw


def layout(text):
    need(type(text) is bytes and 16<=len(text)<=128,"closed x86 extent")
    end=512+len(text)
    out=pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",2,62,1,0x400100,
             64,0,0,64,56,3,0,0,0)
    out+=pack("<IIQQQQQQ",1,5,0,0x400000,0x400000,end,end,65536)
    out+=pack("<IIQQQQQQ",1,6,65536,0x500000,0x500000,8,1572872,65536)
    out+=pack("<IIQQQQQQ",0x6474e551,6,0,0,0,0,0,16)
    return ((out.ljust(256,b"\0")+caller()).ljust(512,b"\0")+text).ljust(65544,b"\0")


def check_x86(image,text,index):
    need(type(image) is bytes and len(image)==65544,"immutable x86 extent")
    need(image==layout(text),"x86 ELF and entry")
    item,=[row for row in ledger() if row[0]==index]
    need(pin(image)==item[1],"selected x86 program")
    return item


def bind(core,width,plan,mode,frame,arm_object,x86_image,arm_image):
    """Compare both ABIs and the actual artifacts against one verified Core."""
    decision,xproof,obj,lib=fused.verify_frame(core,width,plan,mode,frame)
    position=xproof["record_index"]
    text=obj[64:64+xproof["text_bytes"]]
    idx,xsha,asha,_=check_x86(x86_image,text,position)
    checked=armfile.bind(core,width,plan,mode,decision["strategy"],arm_object,arm_image)
    aproof=checked["object_binding"]
    need(checked["image_sha256"]==asha and aproof["index"]==idx==position,
         "selected image pair")
    for key in ("core_sha256","width","plan","mode","strategy","packet"):
        need(decision[key]==xproof[key]==aproof[key],"decision disagreement")
    return dict(schema="hepta.hia.linux-loop-pair.v1",index=position,policy_sha256=advisor.POLICY,
                core_sha256=core.sha256,width=width,plan=plan,mode=mode,strategy=decision["strategy"],
                x86=dict(image_sha256=xsha,caller_sha256=CALLER,object_binding=xproof),
                a64=checked,stdin_bytes=1572864,stdout_bytes=8,
                result_encoding="u64 little endian",executed=False)


def build(tools,core,width,plan,mode,cwd):
    """Create a checked pair. Both executable files are generated solely by HIA."""
    need(type(tools) is tuple and len(tools)==4 and
         all(type(tool) is bytes and pin(tool)==digest for tool,digest in zip(
             tools,(PROGRAM,armfile.PROGRAM,fused.PROGRAM,arm.SOURCES[1][4]),strict=True)),
         "reviewed pair producers")
    request=advisor.query(core,width,plan,mode)
    x86,a64,frame,arm_obj=(loop.invoke(t,request,cwd) for t in tools)
    certificate=bind(core,width,plan,mode,frame,arm_obj,x86,a64)
    return certificate,x86,a64
