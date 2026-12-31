"""Execute the original writers and declared complete regression gates."""
from __future__ import annotations
import argparse, hashlib, json, os, re
from pathlib import Path
import subprocess, sys, time, traceback, unittest

def require(value, message):
    if not value: raise ValueError(message)
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def create(path,raw):
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item.id()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("writers","source116","generation251"),required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--input",type=Path,required=True)
    a=p.parse_args();source=a.source.resolve(strict=True);out=a.output.resolve(strict=True)
    require(Path.cwd()==source,"exact source cwd required")
    data=json.loads(a.input.read_bytes());sys.path.insert(0,str(source))
    report={"schema":"hepta.audit.main4fd-catalog367-child.v1","stage":a.stage,"status":"FAIL","commands":[],
            "scope":data["scope"]}
    started=time.monotonic_ns()
    try:
        if a.stage!="writers":
            selectors=data["selectors"][a.stage]
            suite=unittest.defaultTestLoader.loadTestsFromNames(selectors)
            ids=list(flatten(suite))
            require(len(ids)==data["counts"][a.stage] and len(set(ids))==len(ids),
                    "complete natural suite count differs")
            require(ids==data["expected_ids"][a.stage],
                    "complete fixed natural method identities/order differ")
            require(all(any(x==s or x.startswith(s+".") for s in selectors) for x in ids),
                    "discovery left the declared complete selector domain")
            create(out/"DISCOVERED.json",wire(ids));report["discovered"]=ids
        for ordinal,declared in enumerate(data["commands"][a.stage],1):
            suffix=list(declared)
            if suffix[0]=="@SLOTS":
                suffix[0]=str(a.input.parent/"SLOTS.py")
                suffix.extend(("--source",str(source),"--report",str(out/("SLOTS_"+suffix[2]+".json"))))
            command=[sys.executable,"-B",*suffix]
            op=out/("%02d.stdout"%ordinal);ep=out/("%02d.stderr"%ordinal)
            row={"ordinal":ordinal,"declared":declared,"argv":command,"started_ns":time.monotonic_ns(),
                 "stdout":str(op),"stderr":str(ep)}
            create(out/("%02d.REQUEST.json"%ordinal),wire(row))
            with op.open("xb",buffering=0) as stdout,ep.open("xb",buffering=0) as stderr:
                result=subprocess.run(command,cwd=source,env=dict(os.environ),stdin=subprocess.DEVNULL,
                                      stdout=stdout,stderr=stderr,check=False)
                os.fsync(stdout.fileno());os.fsync(stderr.fileno())
            row.update(returncode=result.returncode,elapsed_ns=time.monotonic_ns()-row["started_ns"],
                       stdout_pin=pin(op.read_bytes()),stderr_pin=pin(ep.read_bytes()))
            report["commands"].append(row);create(out/("%02d.RETURNED.json"%ordinal),wire(row))
            require(result.returncode==0,"original command failed: "+repr(declared))
        if a.stage=="writers":
            for name in ("write","check"):
                item=json.loads((out/("SLOTS_"+name+".json")).read_bytes())
                require(item["status"]=="PASS" and len(item["slots"])==3,"original three-slot replay failed")
            report["three_slots"]="original ordinary write and final complete byte replay"
        else:
            raw=(out/"01.stderr").read_text()
            count=data["counts"][a.stage]
            require(re.search(r"\nRan "+str(count)+r" tests? in ",raw) is not None
                    and raw.rstrip().endswith("OK"),"original strict gate did not finish the entire clean suite")
            completed=re.findall(r"^\S+ \(([^()\n]+)\)",raw,re.MULTILINE)
            require(completed==report["discovered"],"complete strict-gate IDs/order differ from discovery")
            report["completed"]=completed
        report["status"]="PASS"
    except BaseException as error:
        report["error"]={"type":type(error).__name__,"message":str(error)}
        create(out/"ERROR.txt",traceback.format_exc().encode())
    finally:
        report["elapsed_ns"]=time.monotonic_ns()-started
        create(out/"REPORT.json",wire(report))
    return 0 if report["status"]=="PASS" else 1
if __name__=="__main__":
    raise SystemExit(main())
