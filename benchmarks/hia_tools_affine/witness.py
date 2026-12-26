"""Drive one worker session using 256 analytically located first differences.

Each input byte k defines a source that agrees with zero except at k. A
second family has equal behavior for all inputs but a different structure.
The client sends source text only. It never loads generated code.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


FRONT = """hia-asm.v1 hepta.hia.program.v8 byte_example
exports(f)
fn f(x:u8) -> (u8) effects() entry(start)
block start(x:u8)
"""
ONE = '  one:u8 = const() {"value":1}\n'
ZERO = FRONT+'  z:u8 = const() {"value":0}\n  ret(z)\nend\n'
IDENTITY = FRONT+"  ret(x)\nend\n"


def program(k, mismatch):
    value = '  k:u8 = const() {"value":' + str(k) + '}\n'
    if mismatch:
        return FRONT+value+ONE+"""  mask:u8 = const() {"value":128}
  t:u8 = int.sub.wrap(x,k)
  low:u8 = int.sub.wrap(t,one)
  flip:u8 = bit.not(t)
  pick:u8 = bit.and(low,flip)
  answer:u8 = bit.and(pick,mask)
  ret(answer)
end
"""
    return FRONT+value+"""  a:u8 = bit.xor(x,k)
  b:u8 = bit.xor(a,k)
  c:u8 = int.add.wrap(b,k)
  y:u8 = int.sub.wrap(c,k)
  ret(y)
end
"""


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def frame(method, params, key=None):
    d = dict(jsonrpc="2.0", method=method, params=params)
    if key is not None:
        d["id"]=key
    return (json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()


def run(exe, pin):
    raw=exe.read_bytes()
    check(digest(raw)==pin,"tool")
    params=dict(protocolVersion="2025-11-25",clientInfo=dict(name="first",version="1"),capabilities={})
    requests=[frame("initialize",params,0),frame("notifications/initialized",{}),frame("tools/list",{},1)]
    pairs=[]
    for k in range(256):
        for mismatch in (True,False):
            key=2+len(pairs)
            left=ZERO if mismatch else IDENTITY
            right=program(k,mismatch)
            params=dict(name="hia_compare_u8",arguments=dict(baseline=left,candidate=right))
            wire=frame("tools/call",params,key)
            pairs.append((key,k,mismatch,wire))
            requests.append(wire)
    requests.append(frame("ping",{},"after"))
    with tempfile.TemporaryDirectory() as d:
        result=subprocess.run([exe,"mcp"],input=b"".join(requests),timeout=300,
                              capture_output=True,env={"PATH":"","LANG":"C"},cwd=d)
        check(not list(Path(d).iterdir()) and not result.returncode and not result.stderr,"transport")
    lines=result.stdout.splitlines(keepends=True)
    check(len(lines)==515 and all(x.endswith(b"\n") for x in lines),"count")
    check(json.loads(lines[0])["id"]==0 and json.loads(lines[1])["id"]==1 and
          json.loads(lines[-1])==dict(jsonrpc="2.0",id="after",result={}),"session")
    catalog=json.loads(lines[1])["result"]["tools"]
    check([t["name"] for t in catalog]==["hia_guide","hia_check_assembly","hia_assemble","hia_compare_u8","hia_plan_u8","hia_affine_u8"],
          "tools")
    cases=[]
    for (key,k,mismatch,wire),line in zip(pairs,lines[2:-1],strict=True):
        response=json.loads(line)
        check(response["jsonrpc"]=="2.0" and response["id"]==key and
              response["result"]["isError"] is False,"reply")
        data=json.loads(response["result"]["content"][0]["text"])
        check(data["domain"]=="u8" and data["machine_proof"] is False and
              0<data["baseline_bytes"]<=1048576 and 0<data["candidate_bytes"]<=1048576,"scope")
        if mismatch:
            check(data["status"]=="refuted" and data["checked"]==k+1 and
                  data["counterexample"]=={"input":k,"baseline":0,"candidate":128},k)
        else:
            check(data["status"]=="equivalent" and data["checked"]==256 and
                  "counterexample" not in data,k)
        cases.append(dict(k=k,id=key,status=data["status"],checked=data["checked"],
                          request=digest(wire),response=digest(line)))
    check(exe.read_bytes()==raw,"executable")
    return dict(schema="hepta.audit.u8-mcp.v1",tool=pin,client=digest(Path(__file__).read_bytes()),
                session_count=1,raw_reply=digest(result.stdout),requests=digest(b"".join(requests)),
                observations=sum(x["checked"] for x in cases),
                statuses=dict(Counter(x["status"] for x in cases)),cases=cases,
                source_only=True,machine_proof=False,executed_generated_code=False)


if __name__=="__main__":
    os.umask(0o077)
    _,exe,pin,out=sys.argv
    data=run(Path(exe).resolve(),pin)
    with Path(out).open("x") as f:
        json.dump(data,f,sort_keys=True,indent=2)
        f.write("\n")
    print(data["statuses"],data["observations"],digest(Path(out).read_bytes()))
