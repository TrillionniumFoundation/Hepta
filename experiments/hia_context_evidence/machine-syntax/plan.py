"""Round-trip explicit layout contracts against a fresh read-only HIA MCP response."""
import argparse, importlib.util, json, signal, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
syntax=module("syntax",HERE/"contract.py")
client=module("client",BASE/"agent-machine/replay.py")
PINS=("071e54d7ef444f23edbaa00f83f4332a687bff26651900287208cdcc104d845f",
      "1df7de9f9ac39396ade7701c2fe3ae340734eeb7ad7c7db180da6921361768d3")

def replay(c):
    observed=json.loads((BASE/"agent-machine/observed.json").read_bytes())
    fixed=[]
    for folder,name,pin in (
        ("scalar-general","campaign.json","03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be"),
        ("scalar-fallback","fallback.json","102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f")):
        data=(BASE/folder/name).read_bytes()
        assert syntax.digest(data)==pin
        fixed.extend(json.loads(data)["cases"])
    assert len(fixed)==len(observed["plans"])==96
    checked=[]
    for n in range(0,len(fixed),2):
        pending={}
        for row in fixed[n:n+2]:
            args=dict(source=row["source"],expected_source_sha256=syntax.digest(row["source"].encode()),
                      target=syntax.TARGET,plan=row["plan"])
            key=c.send("tools/call",dict(name="hia_plan_check",arguments=args))
            pending[key]=args
        responses={}
        for _ in pending:
            frame=c.receive()
            assert frame["id"] in pending and frame["id"] not in responses
            responses[frame["id"]]=c.value(frame)
        for key,args in pending.items():
            val=responses[key]
            i=len(checked)
            old=observed["plans"][i]
            assert syntax.digest(syntax.canonical(val))==old["receipt"]
            src=args["source"].encode()
            raw=syntax.render(args,val,val["text_bytes"])
            parsed,limit,_=syntax.parse(raw,src)
            assert syntax.canonical(parsed)==syntax.canonical(args) and syntax.render(parsed,val,limit)==raw
            result=syntax.check(raw,src,val)
            assert all(result[k]==old[k] for k in ("core","plan","object","instructions"))
            if not i:
                assert raw==(HERE/"weighted.hiaplan").read_bytes()
            checked.append(result)
        print("checked",len(checked),file=sys.stderr,flush=True)
    return dict(profile="hia-plan.v1",cases=checked,unique_cores=len({q["core"] for q in checked}),
                objects=len({q["object"] for q in checked}),instructions=sum(q["instructions"] for q in checked))

def main(a):
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("use -I -B")
    assert syntax.digest((BASE/"agent-machine/plan.py").read_bytes())==PINS[0]
    if a.command=="verify":
        raw=a.layout.read_bytes()
        source=a.source.read_bytes()
        args,_,_=syntax.parse(raw,source)
    signal.signal(signal.SIGALRM,client.timeout)
    c=client.Client(a.checkout.resolve(strict=True))
    try:
        assert c.start()==PINS[1]
        if a.command=="replay":
            return replay(c)
        if a.command=="example":
            args=c.call("hia_plan_profile",{})["example"]["arguments"]
            val=c.call("hia_plan_check",args)
            return syntax.render(args,val,a.budget)
        op=c.one("tools/call",dict(name="hia_plan_check",arguments=args))
        if "error" in op:
            raise syntax.Diagnostic("E_ARGUMENTS",1,"declared MCP schema")
        if op["result"]["isError"]:
            raise syntax.Diagnostic("E_BACKEND",1,c.value(op,False))
        val=c.value(op)
        return dict(verified=syntax.check(raw,source,val),instructions=val["locations"])
    finally:
        c.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--checkout",required=True,type=Path)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("replay")
    example=sub.add_parser("example")
    example.add_argument("--budget",type=int,required=True)
    check=sub.add_parser("verify")
    check.add_argument("source",type=Path)
    check.add_argument("layout",type=Path)
    try:
        result=main(parser.parse_args())
    except syntax.Diagnostic as e:
        print(json.dumps(e.info,sort_keys=True),file=sys.stderr)
        sys.exit(2)
    if isinstance(result,bytes):
        sys.stdout.buffer.write(result)
    else:
        print(json.dumps(result,sort_keys=True,indent=2))
