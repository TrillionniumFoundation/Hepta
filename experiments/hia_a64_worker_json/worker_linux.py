"""Use the independently reproduced phone compilers for Linux and reconstruct the ARM64 observations."""
import argparse
import json
import os
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from worker_plan import CLI,MODES,make,pin,need,canonical,cold,flow,hooks
from cross_cli import CROSS,M3


def reconstruct(plan,doc):
    image,text=plan.images["stage3"]
    stream=cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                                for g in doc["generations"])+image
    need(cold.parse(stream)==(image,doc["generations"]) and len(stream)==doc["device"]["stdout_bytes"]
         and pin(stream)==doc["device"]["stdout_sha256"],"cold compiler stream")
    raw=flow.rebuild(plan,doc["samples"],{})
    need(pin(raw)==doc["suite"]["stream_sha256"] and len(raw)==doc["suite"]["stream_bytes"],"device data")
    measured,products=hooks().verify(plan,raw)
    need(not products and all(doc[k]==v for k,v in flow.report(plan,flow.recipe(plan)[0],measured,products).items()),
         "exact observations")
    return len(stream),len(raw)


def linux(root,compiler,phone,work,s):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from cli_cases import profile
    data=(phone/"results.json").read_bytes()
    summary=json.loads(data)
    need(summary["device"]["cleanup_confirmed"] and summary["device"]["pin_rechecked"],"physical provenance")
    images={}
    events=[]
    def image(name,raw):
        info=inspect_executable(raw)
        need(info["machine"]=="EM_X86_64" and info["interpreter"] is None and not info["dynamic_loader"]
             and info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"] and info["sha256"]==pin(raw),
             "static image")
        images[name]=pin(raw)
        path=work/name
        path.write_bytes(raw)
        path.chmod(0o500)

    def call(tool,tag,msg,status=0):
        path=work/tool
        need(pin(path.read_bytes())==images[tool],"command before")
        start=monotonic_ns()
        p=subprocess.run([path],input=msg,capture_output=True,env={"PATH":"","LANG":"C"},cwd=work,timeout=20)
        ns=monotonic_ns()-start
        need(not p.stderr and p.returncode==status and pin(path.read_bytes())==images[tool],
             ("status or identity",tool,tag,p.returncode))
        events.append([tool,tag,len(msg),pin(msg),p.returncode,len(p.stdout),pin(p.stdout),ns])
        return p.stdout

    original=compiler.read_bytes()
    need(pin(original)==M3,"independent M3")
    image("host",original)
    source=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    for key,src,digest in (("x86-m3",source,M3),("x86-cross",cold.files()["cli.hepta"],CROSS)):
        actual=(phone/"products"/key).read_bytes()
        need(pin(actual)==digest and [len(actual),digest]==summary["exports"][key]
             and call("host",key,profile(src))==actual,"complete Linux product")
        image(key,actual)
    results={}
    for key in MODES:
        src=s.subjects[key]
        generated=call("x86-m3",key,src)
        need(generated==call("host",key,src),"same x86-64 object "+key)
        image(key,generated)
        need(call("x86-cross",key,src)==s.images[key][0],"all ARM64 bytes "+key)
    for row in s.rows[len(MODES):]:
        name,key,n,digest,cap,status,rc,size,expected,plain=row
        flags,parts=s.trials[name]
        need(not flags and not cap,"plain protocol")
        wire=s.raw[name]
        if parts:
            wire=b"".join(results[k][pos:pos+count] for k,pos,count in parts)
        need(len(wire)==n and pin(wire)==digest and wire==s.raw[name],"actual prior output")
        result=call(key,name,wire,2 if status else 0)
        need(len(result)==size and pin(result)==expected and result==s.expected[name],"byte comparison "+name)
        results[name]=result
    need(pin(compiler.read_bytes())==M3 and data==(phone/"results.json").read_bytes()
         and all(pin((work/k).read_bytes())==v for k,v in images.items()),"no drift")
    return dict(trial=pin(data),images=images,calls=events)


def run(root,compiler,phone,device,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 host")
    need(not any(out.is_relative_to(p) for p in (root,HERE.parent,phone,device)),"private output")
    os.umask(0o077)
    sys.path.insert(0,str(root))
    from plan import r
    before=r.inputs(root)
    s,meta=make(root)
    raw=(device/"results.json").read_bytes()
    doc=json.loads(raw)
    need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"] and doc["sources"]==trial.sources()
         and canonical(meta)==(device/"schedule.json").read_bytes() and pin(canonical(meta))==trial.SCHEDULE
         and doc["schedule"]==trial.SCHEDULE and pin(flow.recipe(s)[0]["driver"])==trial.DRIVER,"bound schedule")
    lengths=reconstruct(s,doc)
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as d:
        result=linux(root,compiler,phone,Path(d),s)
    need(not Path(d).exists() and before==r.inputs(root) and raw==(device/"results.json").read_bytes(),
         "final custody")
    result.update(schema="hepta.hia.worker-json-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  streams=lengths,clean=True,driver=pin(Path(__file__).read_bytes()))
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),len(result["calls"]),lengths)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
