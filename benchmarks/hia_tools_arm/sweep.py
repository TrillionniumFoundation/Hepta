"""Exercise every allowed factor, bias and matching symbol in one MCP session."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_machine_elf import write_elf_object


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def packet(method, data, rid):
    o = {"jsonrpc":"2.0", "method":method, "params":data}
    if rid is not None:
        o["id"] = rid
    return (json.dumps(o,separators=(",",":"),sort_keys=True)+"\n").encode()


def source(factor, bias):
    return f"""hia-asm.v1 hepta.hia.program.v8 explicit_affine
exports(eval_byte)
fn eval_byte(x:u8) -> (u8) effects() entry(bb)
block bb(x:u8)
  a:u8 = const() {{"value":{factor}}}
  p:u8 = int.mul.wrap(x,a)
  b:u8 = const() {{"value":{bias}}}
  y:u8 = int.add.wrap(p,b)
  ret(y)
end
"""


def run(exe,pin):
    check(sha256(exe.read_bytes()).hexdigest()==pin,"tool pin")
    frames=[packet("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                                         clientInfo=dict(name="batch",version="1")),0),
            packet("notifications/initialized",{},None),packet("tools/list",{},1)]
    checks=[]
    for ix,factor in enumerate((2,3,5,9)):
        for bias in range(256):
            src=source(factor,bias)
            text=bytes([141,68,63+64*ix,bias,15,182,192,195])
            expected=write_elf_object(text,[dict(name="eval_byte",offset=0,size=8,**{"global":True})],[])
            for different in (False,True):
                args=dict(source=src,factor=factor,bias=bias ^ int(different))
                rid=2+len(checks)
                frames.append(packet("tools/call",dict(name="hia_affine_u8",arguments=args),rid))
                checks.append((rid,factor,bias,None if different else expected))
    frames.append(packet("ping",{},"complete"))
    data=b"".join(frames)
    with tempfile.TemporaryDirectory() as tmp:
        request=subprocess.run([exe,"mcp"],input=data,timeout=600,env={"PATH":"","LANG":"C"},cwd=tmp,
                               capture_output=True)
    check(not request.stderr and request.returncode==0 and request.stdout.endswith(b"\n"),"transport")
    lines=list(map(json.loads,request.stdout.splitlines()))
    check(len(lines)==2051 and lines[0]["result"]["protocolVersion"]=="2025-11-25","envelope")
    check([t["name"] for t in lines[1]["result"]["tools"]][-1]=="hia_affine_u8","discovery")
    check(lines[-1]=={"jsonrpc":"2.0","id":"complete","result":{}},"ready")
    hashes={f:set() for f in (2,3,5,9)}
    sum_bytes=0
    for (rid,factor,bias,expected), row in zip(checks,lines[2:-1],strict=True):
        check(row["id"]==rid and row["jsonrpc"]=="2.0",rid)
        payload=row["result"]
        check(payload["isError"] is (expected is None), (rid,factor,bias,payload))
        message=payload["content"][0]["text"]
        if expected is None:
            check(message=="The source does not admit this affine leaf plan.",rid)
        else:
            check(message==expected.hex(),(factor,bias))
            sum_bytes+=len(expected)
            hashes[factor].add(sha256(expected).hexdigest())
    check(len(set.union(*hashes.values()))==1024,"distinct outputs")
    check(sha256(exe.read_bytes()).hexdigest()==pin,"tool drift")
    return dict(schema="hepta.audit.affine-sweep.v1",profile="u8",tool=pin,executed=False,
                accepted=1024,refused=1024,product_bytes=sum_bytes,session_count=1,
                source=sha256(Path(__file__).read_bytes()).hexdigest(),
                request=sha256(data).hexdigest(),response=sha256(request.stdout).hexdigest(),
                by_factor={str(f):len(v) for f,v in hashes.items()})


if __name__=="__main__":
    os.umask(0o077)
    _,exe,pin,dest=sys.argv
    result=run(Path(exe).resolve(),pin)
    with Path(dest).open("x") as f:
        json.dump(result,f,sort_keys=True,indent=2)
        f.write("\n")
    print(result,sha256(Path(dest).read_bytes()).hexdigest())
