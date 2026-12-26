"""Drive a single read-only hia-tools MCP session over the recorded assembly cases."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def run(root, exe, prior, manifest):
    require(sha(prior) == "e2de8a85a3e1c10b7554b7edc1d287c8e5b11841a1ccde75fba18fc1148a693c", "prior")
    rows = {r["path"]:r for r in json.loads(prior)["rows"] if r["command"][-1]=="assemble"}
    for role in ("agent_tools", "agent_tools_link", "agent_tools_rebuild", "agent_tools_mcp", "agent_u8_table", "agent_affine_leaf", "agent_arm_packet"):
        name="examples/hia_bootstrap/"+role+".hepta"
        p=manifest["components"][role]
        rows[name]=dict(path=name,command=["flat","assemble"],artifact=p["sha256"],bytes=p["bytes"])
    require(len(rows)==341 and sha(exe.read_bytes())==manifest["executable"]["sha256"], "starting state")
    records = []
    with tempfile.TemporaryDirectory() as tmp:
        with subprocess.Popen([exe,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              cwd=tmp,env={"PATH":"","LANG":"C"}) as proc:
            def send(method,params,i):
                obj=dict(jsonrpc="2.0",method=method,params=params)
                if i is not None:
                    obj["id"]=i
                raw=json.dumps(obj,sort_keys=True,separators=(",",":")).encode()+b"\n"
                proc.stdin.write(raw)
                proc.stdin.flush()
                if i is None:
                    return
                line=proc.stdout.readline((2<<20)+8193)
                require(line.endswith(b"\n"), "response frame")
                value=json.loads(line)
                require(value["id"]==i and value["jsonrpc"]=="2.0", "correlation")
                return value["result"], sha(raw), sha(line)
            init=send("initialize",dict(clientInfo=dict(name="corpus",version="1"),capabilities={},
                         protocolVersion="2025-11-25"),0)
            send("notifications/initialized",{},None)
            catalog=send("tools/list",{},1)
            names=[t["name"] for t in catalog[0]["tools"]]
            require(names==["hia_guide","hia_check_assembly","hia_assemble","hia_compare_u8","hia_plan_u8","hia_affine_u8"],"catalog")
            for i,(path,r) in enumerate(sorted(rows.items()),2):
                source=(root/path).read_bytes()
                if "source" in r:
                    require(sha(source)==r["source"],path)
                p=dict(name=names[2],arguments=dict(source=source.decode(),target=r["command"][0]))
                reply,request,response=send("tools/call", p, i)
                require(reply.get("isError") is False and len(reply["content"])==1, path)
                output=bytes.fromhex(reply["content"][0]["text"])
                require(sha(output)==r["artifact"] and len(output)==r["bytes"],path)
                records.append(dict(path=path,source=sha(source),target=r["command"][0],id=i,
                                    request=request,response=response,artifact=sha(output),bytes=len(output)))
                if i%50==0:print(i-1,flush=True)
            proc.stdin.close()
            require(proc.stdout.read(1)==b"" and proc.wait(timeout=10)==0 and not list(Path(tmp).iterdir()),
                    "session end")
    return dict(schema="hepta.audit.mcp-assembly.v1",catalog=catalog[2],initialize=init[2],
                executable=sha(exe.read_bytes()),records=records,discovery=names,generated_code_executed=False,
                sessions=1,host_lowering=False)

if __name__=="__main__":
    root, exe, prior, manifest, outfile=map(lambda p:Path(p).resolve(),sys.argv[1:])
    obj=run(root,exe,prior.read_bytes(),json.loads(manifest.read_bytes()))
    with outfile.open("x") as out:
        json.dump(obj,out,sort_keys=True,indent=2)
        out.write("\n")
    print(len(obj["records"]),sum(x["bytes"] for x in obj["records"]),sha(outfile.read_bytes()))
