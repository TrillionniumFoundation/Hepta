"""Linux replay of the HIA selector, including the subsequent independent ELF gate."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loop_policy as advisor
import trial_core_loop as audit
from check_loop import need,pin,fixed,base
from choose_loop import wire
from loop_policy import loop,core_loop

V8="654530920395622beac190b432b0869f74ea73a804b941d2ea9eb15558de41c8"
BINDING="11935b93906f2ef888cb04cec5c51343756fcf0e4a432abc94780afaeaea8982"


def run(compiler,work):
    v8=json.loads(fixed(HERE/"policy-v8.json",V8,1<<20))
    binding=json.loads(fixed(HERE/"binding.json",BINDING,1<<20))
    frozen=json.loads(fixed(HERE/"strategy.json",advisor.POLICY,1<<20))
    checks=json.loads(fixed(HERE/"check-loop.json",advisor.CHECKS,1<<20))
    known={proof["smt2_sha256"] for proof in checks["bounds"]}
    need(binding["policy_sha256"]==v8["policy_sha256"]==advisor.POLICY and
         v8["source"]==advisor.SOURCE and v8["training_sha256"]==advisor.TRAINING and
         v8["records_sha256"]==loop.CORPUS and v8["ordered_trace_sha256"]==advisor.TRACE,
         "replay provenance")
    selector=advisor.build_selector(compiler,work)
    emit,link=audit.rebuild(compiler,work)
    records=advisor.record_bytes()
    chosen=Counter()
    invalid=Counter()
    native=Counter()
    trace=[]
    contexts=set()
    bindings=[]
    sources=[]

    def reject(key,why,fn,*args):
        try:
            fn(*args)
        except ValueError as e:
            need(str(e)==why,"unexpected refusal for "+key+": "+str(e))
            invalid[key]+=1
        else:
            raise ValueError("accepted "+key)

    def malformed(name,data):
        loop.invoke(selector,data,work,invalid=True)
        native[name]+=1

    for i,w,plan in base.TRIPLES:
        raw,core=audit.business(plan,w)
        sources.append([plan,w,pin(raw),core.sha256])
        sibling=plan[:1]+("+" if plan[1]=="-" else "-")+plan[2:]
        reject("wrong_width","typed ABI mismatch",advisor.query,core,96-w,plan,"stream")
        reject("wrong_dependency","ordered fold does not match Core",
               advisor.query,core,w,sibling,"stream")
        reject("inferred_mode","closed loop profile",advisor.query,core,w,plan,"auto")

        for mode in base.MODES:
            profile=core,w,plan,mode
            request=advisor.query(*profile)
            need(len(request)==18 and request[2]==255,"reserved decision slot")
            answer=loop.invoke(selector,request,work)
            result=advisor.verify(*profile,answer)
            reference=audit.choose.recommend(*profile,frozen,checks["records"])
            need(result==reference,"legacy suggestion mismatch")
            name=result["strategy"]
            chosen[name]+=1

            # Forward the exact response bytes to the next HIA program.
            obj=loop.invoke(emit,answer,work)
            lib=loop.invoke(link,obj,work)
            check=core_loop.bind(*profile,name,records,obj,lib)
            index=check["record_index"]
            need(check["step_unsat"]==checks["step_digests"][index]
                 and check["reads_unsat"] in known,"independent semantic obligations")
            fields=("core_sha256","plan","width","mode","strategy","packet",
                    "object_sha256","image_sha256","text_sha256","text_bytes")
            need(all(result[k]==check[k] for k in fields),"whole-file identity")
            trace.append([request.hex(),answer.hex(),index,pin(obj),pin(lib),check["text_sha256"]])
            bindings.append(pin(wire(check)))

            # A legitimate but different product must never satisfy this request.
            for j,label in ((0,"reply_width"),(1,"reply_mode"),(4,"reply_sign")):
                changed=bytearray(answer)
                changed[j]^={0:96,1:1,4:6}[j]
                reject(label,"strategy context mismatch",advisor.verify,*profile,bytes(changed))
            other=answer[:2]+bytes([answer[2]^1])+answer[3:]
            reject("reply_strategy","strategy outside frozen policy",advisor.verify,*profile,other)
            for label,bad in (("response_is_query",request),("short",answer[:-1]),
                              ("trailing",answer+b"\0"),("mutable",bytearray(answer))):
                reject(label,"strategy reply shape",advisor.verify,*profile,bad)
            malformed("supplied_zero",request[:2]+b"\0"+request[3:])
            malformed("supplied_one",request[:2]+b"\1"+request[3:])

            key=w,mode,request[3]
            if key not in contexts:
                contexts.add(key)
                need(advisor.recommend(selector,*profile,work)==result,"combined entry")
                reject("changed_selector","selector identity",advisor.recommend,
                       selector[:-1],*profile,work)
                malformed("truncated",request[:-1])
                malformed("extended",request+b"\0")
                malformed("empty",b"")
                for offset in range(18):
                    bad=request[:offset]+bytes([request[offset]^128])+request[offset+1:]
                    malformed("changed_field",bad)

    need(len(contexts)==20 and len(trace)==248 and len(set(bindings))==248 and
         chosen==v8["strategy_counts"]=={"serial":4,"split":244} and
         sum(native.values())==916 and sum(invalid.values())==2376,"complete matrix")
    need(pin(wire(sources))==binding["core_sources_sha256"] and
         pin(wire(trace))==advisor.TRACE and
         pin(wire([r[2] for r in trace]))==binding["policy_indices_sha256"]==v8["indices_sha256"],
         "complete interpreter and Core agreement")
    return dict(schema="hepta.hia.frozen-loop-native.v1",driver=pin(Path(__file__).read_bytes()),
                binder=pin((HERE/"loop_policy.py").read_bytes()),
                compiler=loop.COMPILER,source=advisor.SOURCE,canonical=advisor.NORMALIZED,
                selector_core=advisor.CORE,selector_image=pin(selector),selector_bytes=len(selector),
                emitter=pin(emit),linker=pin(link),policy_sha256=advisor.POLICY,
                training_sha256=advisor.TRAINING,records_sha256=loop.CORPUS,
                interpreter_report=V8,ordered_trace_sha256=pin(wire(trace)),
                business_cores=len(sources),source_identities_sha256=pin(wire(sources)),
                contexts=len(contexts),selected=len(trace),strategy_counts=chosen,
                verified_object_and_image_pairs=len(bindings),bindings_sha256=pin(wire(bindings)),
                native_refusals=native,authority_refusals=invalid,final_loops_executed=False,
                timing_measured=False)


if __name__=="__main__":
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 host")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-policy-") as root:
        result=run(compiler,Path(root))
    sys.stdout.buffer.write(wire(result)+b"\n")
