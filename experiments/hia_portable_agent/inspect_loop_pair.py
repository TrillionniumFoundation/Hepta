"""Offline admission of a pinned pair of Linux programs. No candidate execution."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dual_loop as dual
from dual_loop import loop,advisor
from check_loop import need,pin,fixed,base
from choose_loop import wire
from trial_core_loop import business

SOURCE="cac7d828c4db20b7f89c35149dc37a4954cf82c46cb317399895062b32cc5d35"
NORMAL="66f96f5956b1e62943df3edd54d6437036f086f15c3d38ea27973fdb49a0b69f"
CORE="0ddb9ce195197ec613ad282cd046fbddf8d03a78cfb9db2caac531f7cf1a0124"
PROGRAM="cbd2d451727c698961add8df897050b6e99ceb45eaf3cebfde653c938e5339d3"
PROGRAM_BYTES=26591
OBSERVATION="bf72d995c154879d914aa757f54baecb62224f0109c23200df2908bfa6d3ecb6"
FRAMES="6b6ff46e13a649d2a46ea4281e880fc672583da109d2a4b4f8799206370617b7"


def rebuild(compiler,cwd):
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"reviewed host compiler")
    raw=fixed(HERE/"inspect_loop_pair.hepta",SOURCE,65536)
    doc=loop.assemble_program(raw)
    canonical=loop.render_assembly(doc).encode()
    need(doc.sha256==CORE and pin(canonical)==NORMAL and
         loop.assemble_program(canonical).canonical_bytes==doc.canonical_bytes,
         "inspector Core")
    image=loop.invoke(compiler,raw,cwd)
    need(len(image)==PROGRAM_BYTES and pin(image)==PROGRAM and image==loop.invoke(compiler,canonical,cwd),
         "inspector producer")
    return image


def inspect(inspector,core,width,plan,mode,x86,a64,cwd):
    """Run only the reviewed inspector on immutable data, then check the decision."""
    need(type(inspector) is bytes and pin(inspector)==PROGRAM,"inspector identity")
    need(type(x86) is type(a64) is bytes and len(x86)==len(a64)==65544,
         "two immutable standalone images")
    frame=advisor.query(core,width,plan,mode)+x86+a64
    result=loop.invoke(inspector,frame,cwd)
    decision=advisor.verify(core,width,plan,mode,result)
    index=loop.proof.PLANS.index(plan)*8+4*int(width==64)+2*base.MODES.index(mode)+result[2]
    row,=[x for x in dual.ledger() if x[0]==index]
    need((pin(x86),pin(a64))==row[1:3],"independent final pair identities")
    return dict(schema="hepta.hia.pair-inspection.v1",index=index,packet=result.hex(),
                core_sha256=core.sha256,strategy=decision["strategy"],policy_sha256=advisor.POLICY,
                inspector=PROGRAM,frame_sha256=pin(frame),executed_targets=False)


def bind(inspector,core,width,plan,mode,frame,arm_object,x86,a64,cwd):
    """Require the independent Core, companion-object and symbolic checks as well."""
    note=inspect(inspector,core,width,plan,mode,x86,a64,cwd)
    cert=dual.bind(core,width,plan,mode,frame,arm_object,x86,a64)
    need(all(note[k]==cert[k] for k in ("core_sha256","strategy","index","policy_sha256")) and
         note["packet"]==cert["x86"]["object_binding"]["packet"]==cert["a64"]["object_binding"]["packet"],
         "independent admission disagreement")
    return dict(inspection=note,binding=cert)


def run(compiler,cwd,full):
    reference=json.loads(fixed(HERE/"inspect-pair-v8.json",OBSERVATION,8192))
    need(reference["source"]==SOURCE and reference["ordered_frames_sha256"]==FRAMES,"V8 identity")
    inspector=rebuild(compiler,cwd)
    xprog,aprog,frame_prog,arm_prog=dual.build_tools(compiler,cwd)
    frames=[]
    seen=set()
    refusals=Counter()
    bindings=[]
    def reject(b,kind):
        loop.invoke(inspector,b,cwd,invalid=True)
        refusals[kind]+=1
    for _,w,p in base.TRIPLES:
        _,core=business(p,w)
        for mode in base.MODES:
            ctx=(core,w,p,mode)
            query=advisor.query(*ctx)
            x=loop.invoke(xprog,query,cwd)
            a=loop.invoke(aprog,query,cwd)
            if full:
                result=bind(inspector,*ctx,loop.invoke(frame_prog,query,cwd),
                            loop.invoke(arm_prog,query,cwd),x,a,cwd)
                note=result["inspection"]
                bindings.append(pin(wire(result["binding"])))
            else:
                note=inspect(inspector,*ctx,x,a,cwd)
            raw=query+x+a
            packet=bytes.fromhex(note["packet"])
            frames.append([note["index"],pin(raw),packet.hex()])
            need(note["frame_sha256"]==frames[-1][1],"inspector input")
            def flip(i,kind,mask=1):
                reject(raw[:i]+bytes([raw[i]^mask])+raw[i+1:],kind)
            reject(raw[1:],"short_frame")
            reject(raw+b"\0","long_frame")
            reject(packet+x+a,"prefilled")
            flip(4,"different_sign",6)
            flip(1,"different_mode")
            flip(0,"different_width",96)
            for start in (18,65562):
                for off,label in ((18,"isa"),(24,"entry"),(96,"file_extent"),(104,"mapping_extent"),
                                  (180,"stack"),(256,"startup"),(512,"count_guard")):
                    flip(start+off,label)
                end=start+int.from_bytes(raw[start+96:start+104],"little")
                flip(end-1,"return")
                if start==18:
                    pos=end-(3 if mode=="stream" else 12 if packet[2] else 13)
                    need(raw[pos] in (1,3,41,43),"x86 arithmetic control")
                    flip(pos,"valid_opcode",40)
                else:
                    pos=end-(8 if mode=="stream" else 20)+3
                    need((raw[pos]&127) in (11,75),"A64 arithmetic control")
                    flip(pos,"valid_opcode",64)
            key=w,mode,query[3]
            if key not in seen:
                seen.add(key)
                for j in range(18):
                    flip(j,"request_field",128)
                for start in (18,65562):
                    end=start+int.from_bytes(raw[start+96:start+104],"little")
                    flip(end,"first_padding")
                    flip(start+65543,"last_byte")
                reject(query+a+x,"swapped")
    expected=dict(reference["refusals"])
    need(expected.pop("short_output")==248,"V8-only capacity control")
    need(len(seen)==20 and len(frames)==248 and pin(wire(frames))==FRAMES and
         dict(refusals)==expected and len(bindings)==(248 if full else 0),"cross-implementation coverage")
    return dict(schema="hepta.hia.dual-inspection-native.v1",driver=pin(Path(__file__).read_bytes()),
                source=SOURCE,core=CORE,normalized=NORMAL,inspector=pin(inspector),compiler=loop.COMPILER,
                inspector_bytes=len(inspector),policy=advisor.POLICY,paired_images=dual.PAIRS,
                contexts=len(seen),accepted=len(frames),ordered_frames_sha256=FRAMES,
                additional_symbolic_bindings=len(bindings),
                ordered_bindings_sha256=pin(wire(bindings)) if bindings else None,
                refusals=refusals,rejected=sum(refusals.values()),executed_targets=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler",type=Path)
    parser.add_argument("--bind",action="store_true",help="add both companion and Z3 checks")
    args=parser.parse_args()
    compiler=fixed(args.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-loop-inspect-") as root:
        report=run(compiler,Path(root),args.bind)
    sys.stdout.buffer.write(wire(report)+b"\n")
