"""Compile, evaluate and frame worker configuration stages for both native targets."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import FunctionType,SimpleNamespace

HERE=Path(__file__).resolve().parent
CLI=HERE.parent/"hia_a64_cli"
sys.path[:0]=[str(HERE),str(CLI)]
from author_worker import ORIGINAL,AUTHOR,MODES,programs
from worker_cases import CONTROLLER,MANIFEST,cases
import cli_seed as cold
from cli_seed import canonical,pin,need
import cli_flow as flow


def make(root):
    sys.path.insert(0,str(root))
    from plan import r
    import cli
    from cli_cases import Schedule
    s=Schedule.__new__(Schedule)
    s.images={"stage3":cli.product(cli.source())}
    need(pin(s.images["stage3"][0])==cold.IMAGE,"admitted compiler")
    s.rows=[]
    s.saved=set()
    s.role_pin=ORIGINAL
    for name in ("subjects","raw","expected","products","sources","docs","trials","objects"):
        setattr(s,name,{})
    units={}
    for key,src in programs(root).items():
        s.build(key,src)
        units[key]=r.wide.admit(src)
        need(units[key].core==s.docs[key][2],"same verified Core")
    transcript={}
    def record(label,mode,raw,part=None,fail=False):
        rc,response,ticks=r.resume.evaluate.evaluate(units[mode],raw)
        need(rc is not None and (rc==4294967295 and not response if fail else rc==len(response)>0),
             ("unexpected HIA result",label,rc,len(response),ticks))
        handoff=[(*part,len(raw))] if part else None
        s.add(label,mode,raw,result=response,rc=rc,parts=handoff,plain=not fail)
        transcript[label]=[ticks,part]
        return response
    cases(root,record)
    files,outputs=flow.recipe(s)
    meta=dict(schema="hepta.hia.worker-json-schedule.v1",worker=ORIGINAL,author=AUTHOR,controller=CONTROLLER,
              manifest=MANIFEST,tasks=s.rows,programs=s.docs,invocations=transcript,files=len(files),
              calls=len(transcript),handoffs=sum(bool(v[1]) for v in transcript.values()))
    return s,meta


def hooks():
    # There are no external images to export. The inherited verifier
    # still compares each entire body, response and audit interval.
    original=flow.verify
    verify=FunctionType(original.__code__,dict(original.__globals__,EXPORT=()))
    return SimpleNamespace(recipe=flow.recipe,verify=verify,report=flow.report)


def summary(s,meta):
    print("plan",len(s.rows),len(meta["invocations"]),meta["handoffs"],pin(canonical(meta)),flush=True)
    print("driver",pin(flow.recipe(s)[0]["driver"]),flush=True)
    print("calls",Counter((r[1],r[5]) for r in s.rows),flush=True)


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    s,meta=make(root)
    summary(s,meta)
