"""Native recomposition and independent checks, with no execution of output loops."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fused_loop as fused
from fused_loop import loop,advisor
from check_loop import base,pin,fixed,need
from choose_loop import wire
import trial_core_loop as audit

V8="2496642ccbf4d959c0d5769c25c30fca40392512f6636e3529b731b17c8f69f9"
BINDING="11935b93906f2ef888cb04cec5c51343756fcf0e4a432abc94780afaeaea8982"


def run(compiler,work):
    replay=json.loads(fixed(HERE/"fused-v8.json",V8,65536))
    anchor=json.loads(fixed(HERE/"binding.json",BINDING,65536))
    checks=json.loads(fixed(HERE/"check-loop.json",advisor.CHECKS,1<<20))
    expected=json.loads(fixed(HERE/"strategy.json",advisor.POLICY,1<<20))
    program=fused.build_pipeline(compiler,work)
    reads={x["smt2_sha256"] for x in checks["bounds"]}
    native=Counter()
    invalid=Counter()
    selected=Counter()
    contexts=set()
    frames=[]
    trace=[]
    sources=[]
    binds=[]

    def refuse(name,why,call,*args):
        try:
            call(*args)
        except ValueError as error:
            need(str(error)==why,name+" refusal mismatch "+str(error))
            invalid[name]+=1
        else:
            raise ValueError("accepted "+name)

    def bad_request(name,raw):
        loop.invoke(program,raw,work,invalid=True)
        native[name]+=1

    for i,w,plan in base.TRIPLES:
        raw,core=audit.business(plan,w)
        sources.append([plan,w,pin(raw),core.sha256])
        for mode in base.MODES:
            profile=core,w,plan,mode
            packet=advisor.query(*profile)
            frame=loop.invoke(program,packet,work)
            answer,proof,obj,lib=fused.verify_frame(*profile,frame)
            need(answer==audit.choose.recommend(*profile,expected,checks["records"]),
                 "offline policy mismatch")
            idx=proof["record_index"]
            need(proof["step_unsat"]==checks["step_digests"][idx] and
                 proof["reads_unsat"] in reads,"ELF proof disagreement")
            frames.append([idx,len(frame),pin(frame)])
            trace.append([packet.hex(),answer["packet"],idx,pin(obj),pin(lib),proof["text_sha256"]])
            binds.append(pin(wire(proof)))
            selected[answer["strategy"]]+=1
            # Keep the original and mutation separate. Never load the frame or its ELF contents.
            def flip(offset):
                return frame[:offset]+bytes([frame[offset]^1])+frame[offset+1:]
            for label,malformed in (("magic",flip(0)),("object_length",flip(8)),
                                    ("image_length",flip(16)),("truncate",frame[:-1]),
                                    ("extra",frame+b"\0")):
                refuse(label,"frame header or length",fused.verify_frame,*profile,malformed)
            refuse("context","strategy context mismatch",fused.verify_frame,*profile,flip(25))
            refuse("other_strategy","strategy outside frozen policy",fused.verify_frame,*profile,flip(26))
            for label,offset in (("rel_header",42),("rel_text",42+64),
                                 ("dso_header",42+len(obj)),("dso_text",42+len(obj)+4096)):
                refuse(label,"whole-file identity",fused.verify_frame,*profile,flip(offset))
            refuse("mutable","frame type or extent",fused.verify_frame,*profile,bytearray(frame))
            for bit in (0,1):
                bad_request("preset",packet[:2]+bytes([bit])+packet[3:])
            key=w,mode,packet[3]
            if key not in contexts:
                contexts.add(key)
                need(fused.build(program,*profile,work)==(answer,proof,obj,lib),"combined entry")
                refuse("program","pipeline identity",fused.build,program[:-1],*profile,work)
                for off in range(18):
                    bad_request("field",packet[:off]+bytes([packet[off]^128])+packet[off+1:])
                for item in (packet[:-1],packet+b"\0",b""):
                    bad_request("size",item)
    need(len(trace)==len(frames)==len(set(binds))==248 and len(contexts)==20 and
         selected=={"serial":4,"split":244} and sum(native.values())==916 and
         sum(invalid.values())==2996,"complete native matrix")
    need(pin(wire(sources))==anchor["core_sources_sha256"] and
         pin(wire(trace))==replay["reference_trace_sha256"]==advisor.TRACE and
         pin(wire(frames))==replay["frame_index_sha256"]==fused.FRAME_INDEX and
         sum(x[1] for x in frames)==replay["total_bytes"] and
         pin(wire([r[2] for r in trace]))==anchor["policy_indices_sha256"],
         "independent source, product and frame replay")
    return dict(schema="hepta.hia.fused-loop-linux.v1",driver=pin(Path(__file__).read_bytes()),
                verification=pin((HERE/"fused_loop.py").read_bytes()),compiler=loop.COMPILER,
                source=fused.SOURCE,normalized=fused.NORMALIZED,core=fused.CORE,
                program=pin(program),program_bytes=len(program),interpreter=V8,
                business_cores=len(sources),contexts=len(contexts),frames=len(frames),
                total_bytes=sum(r[1] for r in frames),frame_index_sha256=pin(wire(frames)),
                reference_trace_sha256=pin(wire(trace)),binding_sha256=pin(wire(binds)),
                strategy_counts=selected,verified_object_and_image_pairs=len(binds),
                native_refusals=native,authority_refusals=invalid,
                final_loops_executed=False,simulated_allocator_on_host=False)


if __name__=="__main__":
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-fused-loop-") as d:
        result=run(compiler,Path(d))
    sys.stdout.buffer.write(wire(result)+b"\n")
