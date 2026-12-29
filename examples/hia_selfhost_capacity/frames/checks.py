"""Exercise the explicit private-projection command with one and multiple call sites."""
import json
import sys
import subprocess
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import pack_into

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from caller import entry,KINDS,REFERENCE
from specialize import build,eligible,transform,request,independent,digest,need,encode,invoke,FIRST
from project import project


def sample(count,index,kind):
    doc=json.loads(entry(index,kind))
    for i in range(1,count):
        caller=deepcopy(doc["functions"][1])
        caller["name"]="extra_"+str(i)
        doc["functions"].append(caller)
    return encode(doc)


def check(tool):
    def cli(raw,helper,mode,rc=0):
        proc=subprocess.run([sys.executable,"-IB",HERE/"project.py",tool,"--helper",helper,
                             "--format",mode],input=raw,cwd=Path.cwd(),
                            capture_output=True,timeout=120)
        need(proc.returncode==rc and bool(proc.stdout)==(rc==0) and bool(proc.stderr)==(rc!=0),
             str((helper,mode,proc.returncode,proc.stderr[:200])))
        return proc.stdout
    rows=[]
    for count,index in ((1,511),(2,16),(3,63)):
        for kind in KINDS:
            raw=sample(count,index,kind)
            report,core,image=project(tool,raw,"view",True)
            need(report["calls"]==count and report["removed_per_call"]==index,"call sites")
            if count==1:
                need(digest(image)==REFERENCE,"pinned image")
            text=cli(raw,"view","core")
            binary=cli(raw,"view","object")
            decision=json.loads(cli(raw,"view","receipt"))
            need(text==core and binary==image and not decision["object_emitted"] and
                 decision["candidate"]==report["candidate"],"three requests")
            need(decision["exports"]==report["exports"] and len(decision["exports"])==count,
                 "retained callers")
            rows.append(report)
    raw=sample(1,16,"readbuf")
    for input_bytes,helper in [(raw,"view_size"),(raw,"unknown"),(entry(0,"readbuf"),"view")]:
        cli(input_bytes,helper,"object",2)
    p=json.loads(invoke(tool,FIRST+raw)[1])
    # Exercise policy on individual metadata differences, outside the compiler.
    negatives={"publishing":dict(exports=["view","view_size"]),"schema":dict(schema="other")}
    tests=[]
    for label,kwargs in negatives.items():
        bad=deepcopy(p)
        bad.update(kwargs)
        tests.append((label,bad))
    for label in ("effects","nonempty","second_view","source","value","unreachable"):
        bad=deepcopy(p)
        f=bad["functions"][0]
        if label=="effects":
            f["effects"]=["read"]
        if label=="nonempty":
            f["blocks"][0]["ops"]=[dict(op="const")]
        if label=="second_view":
            for line in (f,f["blocks"][0]):
                line["params"][0]["type"]="readbuf"
        if label=="source":
            f["return_loans"]=[f["params"][0]["name"]]
        if label=="value":
            f["blocks"][0]["term"]["values"]=[f["params"][0]["name"]]
        if label=="unreachable":
            bad["functions"]=bad["functions"][:1]
        tests.append((label,bad))
    for name,bad in tests:
        try:
            eligible(bad,"view")
        except ValueError:
            continue
        raise ValueError("eligibility "+name)
    with TemporaryDirectory() as tmp:
        editor=Path(tmp)/"projection"
        build(tool,editor)
        packet=request(p,"view")
        rc,product=invoke(editor,packet)
        need(not rc and product==independent(p,"view"),"unchanged control")
        for word,different in enumerate((513,0,0,1,0,5,0,1)):
            changed=bytearray(packet)
            pack_into("<Q",changed,8*word,different)
            need(invoke(editor,changed)==(2,b""),"header condition")
        changed=bytearray(packet)
        changed[64]=2
        need(invoke(editor,changed)==(2,b""),"typed argument")
    return dict(schema="hepta.hia.projection-controls.v1",cli_calls=21,preview_rows=rows,
                unsupported_cli=3,policy_rejections=[name for name,_ in tests],typed_rejections=9,
                driver=digest(Path(__file__).read_bytes()),tool=digest((HERE/"project.py").read_bytes()),
                objects_executed=False)


if __name__=="__main__":
    result=check(Path(sys.argv[1])/"second/compiler")
    print(json.dumps(result,sort_keys=True,indent=2))
