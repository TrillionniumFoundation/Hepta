"""Freeze once, then start a second MCP service using only source and the frozen text."""
import argparse
import json
from pathlib import Path
import runpy
import signal
import sys

HERE=Path(__file__).resolve().parent
LIB=runpy.run_path(str(HERE/"plan.py"))
syntax=LIB["syntax"]
client=LIB["client"]

def corpus():
    for folder,name in (("scalar-general","campaign.json"),("scalar-fallback","fallback.json")):
        for row in json.loads((HERE.parent/folder/name).read_bytes())["cases"]:
            yield row

def rows(c,cases):
    for start in range(0,len(cases),2):
        pending={}
        for args in cases[start:start+2]:
            ident=c.send("tools/call",dict(name="hia_plan_check",arguments=args))
            pending[ident]=args
        replies={}
        for _ in pending:
            reply=c.receive()
            assert reply["id"] in pending and reply["id"] not in replies
            replies[reply["id"]]=c.value(reply)
        for ident,args in pending.items():
            yield args,replies[ident]

def run(c,mode):
    previous=json.loads((HERE/"observed.json").read_bytes())["cases"]
    assert len(previous)==96
    if mode=="freeze":
        proposals=[dict(source=r["source"],expected_source_sha256=syntax.digest(r["source"].encode()),
                        target=syntax.TARGET,plan=r["plan"]) for r in corpus()]
        archived=[]
        for old,(args,result) in zip(previous,rows(c,proposals),strict=True):
            raw=syntax.render(args,result,old["limit"])
            assert syntax.digest(raw)==old["sidecar"]
            archived.append(raw.decode("ascii"))
        return archived

    # No serialized plan or ELF hex is fed back to this server.
    archive=(HERE/"layouts.json").read_bytes()
    fixed=json.loads(archive)
    src=[r["source"].encode() for r in corpus()]
    messages=[syntax.parse(t.encode("ascii"),b)[0] for t,b in zip(fixed,src,strict=True)]
    checked=[]
    for i,(args,result) in enumerate(rows(c,messages)):
        raw=fixed[i].encode("ascii")
        assert args["source"].encode()==src[i]
        facts=syntax.check(raw,src[i],result)
        assert facts==previous[i]
        checked.append(facts)
    assert len(checked)==len(previous)
    return dict(archive=syntax.digest(archive),count=len(checked),instructions=sum(v["instructions"] for v in checked),
                receipts=syntax.digest(syntax.canonical(checked)),verified_after_new_session=True)

if __name__=="__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("freeze","verify"))
    p.add_argument("--checkout",type=Path,required=True)
    a=p.parse_args()
    signal.signal(signal.SIGALRM,client.timeout)
    assert syntax.digest((HERE.parent/"agent-machine/plan.py").read_bytes())==LIB["PINS"][0]
    c=client.Client(a.checkout.resolve(strict=True))
    try:
        assert c.start()==LIB["PINS"][1]
        print(json.dumps(run(c,a.mode),sort_keys=True,indent=2))
    finally:
        c.close()
