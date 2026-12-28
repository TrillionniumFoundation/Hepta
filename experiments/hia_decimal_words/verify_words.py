"""Materialize the three new direct register plans with identical ABI and corpus."""
from argparse import ArgumentParser
from base64 import b64encode,b64decode
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import HERE,OLD,PLAN,env,body,digest,require
from prepare import updated,changed_source
from validate import Arm,Native,boundaries,corpus

NAMES=("hia_word","hia_fast","hia_stream")


def stream_text(repo):
    prefix=env.source_text(repo).split(b"fn unsigned_decimal(",1)[0]
    return prefix+(HERE/"stream.hepta.inc").read_bytes()


def programs(repo):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    base,_=env.program(repo)
    changed,_=updated(repo)
    streamed=verify_program(assemble_program(stream_text(repo)))
    return dict(zip(NAMES,(base,changed,streamed),strict=True))


def audit(tmp,repo,rustc,old,dest):
    env.snapshot(tmp)
    from wide import WordPlan
    previous=json.loads((OLD/"results/verified.json").read_bytes())
    require(digest(old)==previous["objects_sha256"],"changed peer objects")
    manifest=json.loads(old)
    del manifest["objects"]["hia_stock"],manifest["objects"]["rust_checked"]
    test=programs(repo)
    dll,arm,host=env.stock(tmp,test["hia_stream"],rustc)
    peers={"host_stream":Native(dll,"decimal_batch")}
    info={}
    for name,core in test.items():
        obj,meta=WordPlan(core,"decimal_batch").build(name)
        text=body(obj,name)
        peers[name]=Arm(text)
        info[name]=dict(plan=meta,sha256=digest(obj),text_sha256=digest(text),bytes=len(text))
        manifest["objects"][name]=dict(info[name],elf=b64encode(obj).decode())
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
    require(previous["corpus"]==result and cases==previous["generated_examples"] and calls==previous["calls_per_peer"],
            "incomplete comparison")
    manifest["revised_source_sha256"]=digest(changed_source(repo))
    manifest["stream_source_sha256"]=digest(stream_text(repo))
    raw=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
    if dest:
        with dest.open("xb") as f:
            f.write(raw)
    return dict(objects_sha256=digest(raw),plans=info,host=host["x86"],official_arm=host["arm"],
            guards=guards,generated_examples=cases,calls=calls,corpus=result)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--parent",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--write",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args.hepta,args.rustc.resolve(),args.parent.read_bytes(),args.write),
                         indent=2,sort_keys=True))
