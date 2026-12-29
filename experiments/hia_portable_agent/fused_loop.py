"""Explicit Linux dev pipeline. Build only the pinned composition and bind all returned bytes."""
from __future__ import annotations

import re
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loop_policy as advisor
from loop_policy import core_loop,loop
from check_loop import need,pin,fixed

WRAPPER="de04f6532e39973959c08d584b753cee8ba4d86d32b866985d49ea7f31de6942"
SOURCE="8fa88262b37bb2ab9e5fc706a7d438aff65b2e488e66a5059ba477f49399521c"
CORE="46796c46f7f79ebad8bb6c991df447e3cdd5d6c946887c10f39cd5b8d56e1ae5"
NORMALIZED="578928f6afe08772997dc566716b893af0f647c96413517d9592e64951e41b91"
PROGRAM="f7f0455c0db2bb912e17c8f48b4814ce182c3d764af658318d70326e0d14590e"
FRAME_INDEX="a216f49fa19ab0cbe257a56af68670d3e43a7cc3f41dae07afc0f9cff1f37720"


def reconstruct():
    # Prefix only function definitions and calls in each source.
    entry=fixed(HERE/"loop_entry.hia.inc",WRAPPER,16384)
    pieces=[entry.rstrip(b"\n")]
    for prefix,path,identity in (
        (b"sel_",HERE/"recommend_loop.hepta",advisor.SOURCE),
        (b"emit_",HERE/"fold_loop.hepta",loop.AUTHOR),
        (b"link_",HERE.parent/"hia_multi_leaf/native/link.hepta",loop.LINK_SRC),
    ):
        header,src=fixed(path,identity,131072).split(b"\n",1)
        need(header==b"hia-asm.v2 hepta.hia.program.v9 selfhost_exec","source profile")
        body=re.sub(rb"^fn (?=\w+\()",b"fn "+prefix,src,flags=re.M)
        body=re.sub(rb" = call (?=\w+\()",b" = call "+prefix,body)
        pieces.append(body.rstrip(b"\n"))
    result=b"\n".join(pieces)+b"\n"
    need(pin(result)==SOURCE,"reconstructed pipeline")
    return result


def build_pipeline(compiler,cwd):
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"compiler identity")
    raw=reconstruct()
    need(raw==fixed(HERE/"fused_loop.hepta",SOURCE,131072),"assembled source identity")
    core=loop.assemble_program(raw)
    canonical=loop.render_assembly(core).encode()
    need(core.sha256==CORE and pin(canonical)==NORMALIZED and
         loop.assemble_program(canonical).canonical_bytes==core.canonical_bytes,
         "composed Core identity")
    image=loop.invoke(compiler,raw,cwd)
    need(len(image)==59465 and pin(image)==PROGRAM and image==loop.invoke(compiler,canonical,cwd),
         "pipeline identity")
    return image


def verify_frame(core,width,plan,mode,frame):
    """Validate all supplied bytes without loading or invoking machine code."""
    need(type(frame) is bytes and 42<=len(frame)<=14602,"frame type or extent")
    marker,a,b=struct.unpack_from("<8sQQ",frame)
    need(marker==b"HIALOOP1" and 656<=a<=1024 and 4097<=b<=13536 and len(frame)==42+a+b,
         "frame header or length")
    decision=advisor.verify(core,width,plan,mode,frame[24:42])
    obj=frame[42:42+a]
    lib=frame[42+a:]
    proof=core_loop.bind(core,width,plan,mode,decision["strategy"],advisor.record_bytes(),obj,lib)
    fields=("core_sha256","width","plan","mode","packet","strategy","object_sha256",
            "image_sha256","text_sha256","text_bytes")
    need(all(decision[k]==proof[k] for k in fields),"decision and object disagreement")
    return decision,proof,obj,lib


def build(program,core,width,plan,mode,cwd):
    """One invocation of the pinned HIA program. The returned ELF is never loaded."""
    need(type(program) is bytes and pin(program)==PROGRAM,"pipeline identity")
    request=advisor.query(core,width,plan,mode)
    return verify_frame(core,width,plan,mode,loop.invoke(program,request,cwd))
