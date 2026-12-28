"""Exercise the installed v26 schema commands on sealed input and pinned catalog examples."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CATALOG="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
SAMPLES="29b1276ac1dfd9bbf4368bf07a92c9d5d920e665ec0915ee6cab14e53a6044ce"
ORIGINAL="b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f"
CURRENT="9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def wire(role,body,identity=CATALOG):
    return struct.pack("<Q",role)+identity.encode()+body


def encode(row):
    return json.dumps(row,sort_keys=True,separators=(",",":")).encode()


def cases():
    raw=(HERE/"instances.json").read_bytes()
    need(digest(raw)==SAMPLES,"catalog samples")
    for role,field,index,row in json.loads(raw):
        kind="input" if field=="inputSchema" else ("proof" if role==7 else "response")
        data=encode(row)
        yield kind,"accept",wire(role,data),0
        yield kind,"missing",wire(role,b"{}"),1
        yield kind,"unexpected",wire(role,encode(dict(row,notInSchema=0))),1
        yield kind,"wrong-catalog",wire(role,data,"0"*64),4294967293
        yield kind,"wrong-role",wire(0,data),4294967293
        yield kind,"incomplete",wire(role,data[:-1]),None
        if kind=="proof" and index==0:
            checks=row["result"]["checks"]
            need(len(checks)==1,"retained proof")
            yield kind,"retained",wire(255,encode(dict(checks=checks))),0
            yield kind,"duplicate",wire(255,encode(dict(checks=checks*2))),1


def observe(root,folder,manifest):
    from tests.hia_controller_stdio_fixture import sealed_reference_bytes
    def snapshot():
        raw=(folder/"hia-controller.json").read_bytes()
        need(digest(raw)==manifest,"controller")
        files=json.loads(raw)["files"]
        need(files["HIA_AGENT_NATIVE_TOOL_CATALOG.json"]==CATALOG and len(files)==19
             and all(digest((folder/k).read_bytes())==v for k,v in files.items()),"members")
    snapshot()
    rows=[]
    count=Counter()
    for k,case,payload,expected in cases():
        with sealed_reference_bytes(payload) as fd:
            os.lseek(fd,0,os.SEEK_SET)
            run=subprocess.run([folder/("hia-agent-mcp-"+k+"-schema")],stdin=fd,env={"PATH":""},
                               capture_output=True,timeout=3)
        need(not run.stderr and run.returncode==0 and len(run.stdout)==8,
             ("transport",k,case,len(rows),run.returncode,len(run.stdout)))
        status,=struct.unpack("<Q",run.stdout)
        need(status==expected if expected is not None else status in (4294967292,4294967293,4294967294,4294967295),
             ("status",k,case,len(rows),status,expected))
        rows.append([k,case,digest(payload),status])
        count[k+"."+case]+=1
    snapshot()
    need(len(rows)==362,"case coverage")
    return dict(cases=dict(count),total=len(rows),transcript=digest(encode(rows)))


def main(root,current,out,*old):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"use -IB")
    sys.path.insert(0,str(root))
    os.umask(0o077)
    report=observe(root,current,CURRENT)
    if old:
        need(len(old)==1 and report==observe(root,old[0],ORIGINAL),"installed schema difference")
    report.update(script=digest(Path(__file__).read_bytes()),current=CURRENT,
                  original=ORIGINAL if old else None,catalog=CATALOG,instances=SAMPLES)
    with out.open("x") as stream:
        stream.write(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("PASS",report["total"],report["transcript"],digest(out.read_bytes()))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
