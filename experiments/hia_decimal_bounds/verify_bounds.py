"""Rebuild the two certified memory-access plans and perform full differential checks."""
from argparse import ArgumentParser
from base64 import b64encode,b64decode
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import HERE,WORDS,env,body,digest,require
from verify_words import programs
from validate import Arm,Native,boundaries,corpus
import cursor


def audit(tmp,repo,rustc,old,dest):
    env.snapshot(tmp)
    from proven import ProvenPlan
    from schedule import ScheduledPlan
    previous=json.loads((WORDS/"results/verified.json").read_bytes())
    require(digest(old)==previous["objects_sha256"],"changed peer objects")
    manifest=json.loads(old)
    del manifest["objects"]["hia_word"],manifest["objects"]["hia_fast"]
    base=programs(repo)["hia_stream"]
    revised=cursor.program(repo)
    dll,arm,provenance=env.stock(tmp,revised,rustc)
    peers={"host_cursor":Native(dll,"decimal_batch")}
    info={}
    certificates={}
    for name,emitter,core in (("hia_bound",ProvenPlan,base),("hia_cursor",ScheduledPlan,revised)):
        plan=emitter(core,"decimal_batch")
        obj,meta=plan.build(name)
        certificates[name]=plan.evidence
        text=body(obj,name)
        peers[name]=Arm(text)
        info[name]=dict(plan=meta,sha256=digest(obj),text_sha256=digest(text),bytes=len(text))
        manifest["objects"][name]=dict(info[name],elf=b64encode(obj).decode())
    # Untimed ablation distinguishes source changes and scheduling.
    plain,meta=ProvenPlan(revised,"decimal_batch").build("unscheduled")
    peers["unscheduled"]=Arm(body(plain,"unscheduled"))
    guards={key:f.guards() for key,f in peers.items()}
    calls=0
    def check(data,spans,out,index):
        nonlocal calls
        n=len(out)
        for f in peers.values():
            f.check(data,spans,n,out,n//12,index%2)
            f.check(data,spans+b"\x01",0,b"",env.INVALID,index%2)
            if n:
                f.check(data,spans,n-1,b"",env.SHORT,index%2)
            if n<env.LIMIT-1 and index%13==0:
                f.check(data,spans,n+1,out,n//12,index%2)
        calls+=2+bool(n)+int(n<env.LIMIT-1 and index%13==0)
    cases=boundaries(check)
    result=corpus(check)
    require(previous["corpus"]==result and cases==previous["generated_examples"] and calls==previous["calls"],
            "incomplete comparison")
    manifest["cursor_source_sha256"]=digest(cursor.source(repo))
    del manifest["revised_source_sha256"]
    raw=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
    if dest:
        with dest.open("xb") as f:
            f.write(raw)
    return dict(objects_sha256=digest(raw),plans=info,official=provenance,certificates=certificates,
            guards=guards,generated_examples=cases,calls=calls,corpus=result,unscheduled_object=digest(plain))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--words",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--write",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args.hepta,args.rustc.resolve(),args.words.read_bytes(),args.write),
                         indent=2,sort_keys=True))
