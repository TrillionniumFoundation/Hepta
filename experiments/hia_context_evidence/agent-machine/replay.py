"""Black-box stdio replay. No target loading, host secrets or external services."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess as sp
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def digest(b):
    return sha256(b).hexdigest()

def canonical(row):
    return json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def timeout(*_):
    raise TimeoutError("preview response timed out")

class Client:
    def __init__(self,root):
        self.process=sp.Popen([sys.executable,"-I","-S","-B",HERE/"plan.py","--checkout",root],
                             stdin=sp.PIPE,stdout=sp.PIPE)
        self.counter=0

    def send(self,method,params,notify=False):
        row=dict(jsonrpc="2.0",method=method,params=params)
        if not notify:
            self.counter+=1
            row["id"]=self.counter
        self.process.stdin.write(canonical(row)+b"\n")
        self.process.stdin.flush()
        return self.counter

    def receive(self):
        signal.alarm(62)
        try:
            x=json.loads(self.process.stdout.readline(2*1024*1024))
            assert x["jsonrpc"]=="2.0"
            return x
        finally:
            signal.alarm(0)

    def one(self,method,params):
        token=self.send(method,params)
        reply=self.receive()
        assert reply["id"]==token
        return reply

    def value(self,msg,ok=True):
        result=msg["result"]
        obj=result["structuredContent"]
        assert obj==json.loads(result["content"][0]["text"])
        assert obj["ok"] is ok and result["isError"] is (not ok)
        assert not (obj["executed"] or obj["published"] or obj["deployment_authority"])
        return obj["result" if ok else "diagnostic"]

    def call(self,name,args,ok=True):
        return self.value(self.one("tools/call",dict(name=name,arguments=args)),ok)

    def start(self):
        start=self.one("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                 clientInfo=dict(name="bounded-plan-replay",version="1")))["result"]
        assert start["serverInfo"]["name"]=="hepta-plan-study"
        self.send("notifications/initialized",{},True)
        tools=self.one("tools/list",{})["result"]["tools"]
        assert len({t["name"] for t in tools})==len(tools)==10
        return digest(canonical(tools))

    def close(self):
        self.process.stdin.close()
        assert self.process.wait(timeout=55)==0 and not self.process.stdout.read()

def controls(client):
    profile=client.call("hia_plan_profile",{})
    example=profile["example"]
    name,start=example["name"],example["arguments"]
    assert name=="hia_plan_check"
    ctx=client.call("hia_context_contracts",{})
    sugar=ctx["example"]
    expansion=client.call(sugar["name"],sugar["arguments"])
    assert start["plan"]["core_sha256"]==sugar["arguments"]["expected_core_sha256"]
    assert start["source"] in expansion.values()
    good=client.call(name,start)
    assert good["object_sha256"]=="641fc809232f913b28a1f595a98bf79f03e7ec813ecc1d291be8dd55649042a4"
    slow=deepcopy(start)
    slow["plan"]["steps"][0]["target"]="r10"
    slow["plan"]["steps"][1]["target"]="r11"
    padded=client.call(name,slow)
    assert good["identity"]==padded["identity"] and good["core_sha256"]==padded["core_sha256"]
    assert good["text_bytes"]==14 and padded["text_bytes"]==20
    denied={}
    for field,value in (("path","local"),("execute",True),("target","arm64-apple-macos13"),
                        ("budget",-1),("bytes","forbidden")):
        row=client.one("tools/call",dict(name=name,arguments={**start,field:value}))
        assert row["error"]["code"]==-32602
        denied[field]=-32602
    for label,path,value in (("register",("plan","steps",0,"target"),"rbx"),
                             ("wrong_type",("plan","steps",0,"swap"),1),
                             ("shell",("plan","command"),"unused"),("extra",("plan","steps",0,"foo"),False),
                             ("extent",("plan","steps"),start["plan"]["steps"]*22)):
        args=deepcopy(start)
        v=args
        for k in path[:-1]:
            v=v[k]
        v[path[-1]]=value
        assert client.one("tools/call",dict(name=name,arguments=args))["error"]["code"]==-32602
        denied[label]=-32602
    for label,path,value,code in (
             ("source",("expected_source_sha256",),"0"*64,"E_SOURCE"),
             ("core",("plan","core_sha256"),"0"*64,"E_PLAN_CORE"),
             ("symbol",("plan","function"),"other","E_PLAN_PROFILE"),
             ("live",("plan","steps",0,"target"),"rsi",7),
             ("swap",("plan","steps",2,"swap"),True,5),
             ("return",("plan","return_from"),"rsi",11),
             ("order",("plan","steps"),list(reversed(start["plan"]["steps"])),6)):
        args=deepcopy(start)
        v=args
        for k in path[:-1]:
            v=v[k]
        v[path[-1]]=value
        refused=client.call(name,args,False)
        if type(code) is int:
            assert refused["code"]=="E_PLAN_REFUSED" and refused["controller_code"]==code and refused["output_unchanged"],refused
        else:
            assert refused["code"]==code,refused
        denied[label]=refused
    return dict(profile=profile,expanded_sha256=digest(canonical(expansion)),short=good,long=padded,
                explicit_long=slow["plan"],denied=denied,chosen_for_text_budget_bytes=14,
                choice="short",timed_speedup_claimed=False)

def full(client):
    fixed=[]
    for folder,name,pin in (
        ("scalar-general","campaign.json","03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be"),
        ("scalar-fallback","fallback.json","102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f")):
        data=(BASE/folder/name).read_bytes()
        assert digest(data)==pin
        fixed.extend(json.loads(data)["cases"])
    assert len(fixed)==96
    verified=[]
    for i in range(0,len(fixed),2):
        ids={}
        for item in fixed[i:i+2]:
            args=dict(source=item["source"],expected_source_sha256=digest(item["source"].encode()),
                      target="x86_64-unknown-linux-gnu",plan=item["plan"])
            ident=client.send("tools/call",dict(name="hia_plan_check",arguments=args))
            ids[ident]=item
        both={}
        for _ in ids:
            received=client.receive()
            assert received["id"] in ids and received["id"] not in both
            both[received["id"]]=received
        for ident,item in ids.items():
            outgoing=both[ident]
            assert not outgoing.get("result",{}).get("isError",True),(i,str(outgoing)[:400])
            val=client.value(outgoing)
            assert val["identity"]["expression_equal"] and val["identity"]["decoded_boundaries_equal"]
            assert val["object_sha256"]==digest(bytes.fromhex(item["object_hex"]))
            assert val["plan_sha256"]==digest(canonical(item["plan"]))
            assert val["core_sha256"]==item["plan"]["core_sha256"]
            verified.append(dict(core=val["core_sha256"],plan=val["plan_sha256"],object=val["object_sha256"],
                            instructions=len(val["locations"]),text_bytes=val["text_bytes"],
                            receipt=digest(canonical(val)),degree=val["identity"]["degree"]))
        print("checked",i+2,file=sys.stderr,flush=True)
    return verified

if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("use -I -B")
    signal.signal(signal.SIGALRM,timeout)
    client=Client(Path(sys.argv[1]).resolve())
    try:
        result=dict(service=digest((HERE/"plan.py").read_bytes()),catalog=client.start())
        if sys.argv[2]=="controls":
            result["controls"]=controls(client)
        elif sys.argv[2]=="plans":
            result["plans"]=full(client)
        else:
            raise ValueError("choose controls or plans")
        print(json.dumps(result,sort_keys=True,indent=2))
    finally:
        client.close()
