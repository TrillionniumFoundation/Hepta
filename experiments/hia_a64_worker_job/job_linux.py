"""Rebuild both native targets, replay the private journal, then reconstruct every Android byte."""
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
from job_flow import make,verify,IMAGES,cold,flow,pin,need,canonical
from cross_cli import CROSS,M3


def rebuild(s,doc,external):
    image,text=s.images["stage3"]
    boot=cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                              for g in doc["generations"])+image
    need(cold.parse(boot)==(image,doc["generations"]) and len(boot)==doc["device"]["stdout_bytes"]
         and pin(boot)==doc["device"]["stdout_sha256"],"complete cold boot")
    raw=flow.rebuild(s,doc["samples"],external)+s.suffix
    need(pin(raw)==doc["suite"]["stream_sha256"] and len(raw)==doc["suite"]["stream_bytes"],"complete job stream")
    measured,products=verify(s,raw)
    need(not products and all(doc[k]==v for k,v in flow.report(s,s.package[0],measured,products).items()),
         "reconstructed ARM64 observations")
    return [len(boot),len(raw)]


def linux(root,compiler,phone,work,arm,doc):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from cli_cases import profile
    prior=(phone/"results.json").read_bytes()
    provenance=json.loads(prior)
    need(provenance["device"]["cleanup_confirmed"] and provenance["device"]["pin_rechecked"],"original physical run")
    images={}
    events=[]
    def image(name,raw):
        info=inspect_executable(raw)
        need(info["machine"]=="EM_X86_64" and info["interpreter"] is None and not info["dynamic_loader"]
             and info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"] and info["sha256"]==pin(raw),
             "static executable")
        images[name]=pin(raw)
        path=work/name
        with path.open("xb") as f:
            f.write(raw)
        path.chmod(0o500)

    def compile_image(tool,target,src):
        path=work/tool
        need(pin(path.read_bytes())==images[tool],"compiler pin")
        start=monotonic_ns()
        command=subprocess.run([path],input=src,capture_output=True,env={"PATH":"","LANG":"C"},cwd=work,timeout=30)
        elapsed=monotonic_ns()-start
        need(not command.stderr and not command.returncode and pin(path.read_bytes())==images[tool],
             "compiler process "+tool)
        raw=command.stdout
        events.append([tool,target,len(src),pin(src),len(raw),pin(raw),elapsed])
        return raw

    original=compiler.read_bytes()
    need(pin(original)==M3,"independent M3")
    image("host",original)
    source=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    for key,src,digest in (("x86-m3",source,M3),("x86-cross",cold.files()["cli.hepta"],CROSS)):
        actual=(phone/"products"/key).read_bytes()
        need(pin(actual)==digest and [len(actual),digest]==provenance["exports"][key]
             and compile_image("host",key,profile(src))==actual,"reproduce prior phone product")
        image(key,actual)
    local={}
    for i,key in enumerate(IMAGES):
        src=arm.subjects[key]
        native=compile_image("x86-m3",key,profile(src))
        need(native==compile_image("host",key,profile(src)),"independently rebuilt Linux "+key)
        image("m"+str(i),native)
        local[key]=pin(native)
        need(compile_image("x86-cross",key,src)==arm.images[key][0],"all ARM64 bytes "+key)

    s,meta=make(root,local)
    files,_=s.package
    for name,raw in files.items():
        with (work/name).open("xb") as f:
            f.write(raw)
    shell=Path("/bin/sh").resolve(strict=True)
    start=monotonic_ns()
    p=subprocess.run([shell,"driver"],cwd=work,env={"PATH":"/usr/bin:/bin","LANG":"C"},
                     stdin=subprocess.DEVNULL,capture_output=True,timeout=90)
    elapsed=monotonic_ns()-start
    need(not p.returncode and not p.stderr,("Linux supervisor",p.returncode))
    pos=0
    external={}
    count=len(IMAGES)
    for i,(row,other) in enumerate(zip(s.rows[count:],arm.rows[count:],strict=True),count):
        name,key,n,digest,cap,status,rc,size,expected,plain=row
        need(p.stdout[pos:pos+7]==f"{i:04d}{status:03d}".encode(),"observed status "+name)
        pos+=7
        result=p.stdout[pos:pos+size]
        need(len(result)==size and pin(result)==expected and
             (s.expected[name] is None or s.expected[name]==result),"Linux response "+name)
        pos+=size
        # The invalid source has OS exit 2 on Linux and 75 on Android. Each receipt
        # carries that local status. Both HIA classifiers must return state 4.
        need(row[:2]==other[:2] and row[6:]==other[6:] and bool(status)==bool(other[5]),
             "cross-platform response "+name)
        if row[2:4]!=other[2:4]:
            need(name in ("invalid-status","invalid-reopen-status") and
                 dict(json.loads(s.raw[name]),exit_code=75)==json.loads(arm.raw[name]),"local exit code")
        if arm.expected[name] is None:
            external[name]=result
    need(p.stdout[pos:]==s.suffix and len(external)==3,"complete readback and all three standalone plans")
    streams=rebuild(arm,doc,external)
    need(pin(compiler.read_bytes())==M3 and prior==(phone/"results.json").read_bytes()
         and all(pin((work/k).read_bytes())==v for k,v in images.items())
         and all((work/k).read_bytes()==v for k,v in files.items()),"unchanged files and images")
    return dict(schema="hepta.hia.worker-job-linux.v1",prior=pin(prior),images=images,builds=events,
                shell=pin(shell.read_bytes()),streams=streams,linux_stream=[len(p.stdout),pin(p.stdout)],
                elapsed_ns=elapsed,suffix=meta["suffix"],runner=meta["runner"],tasks=s.rows[count:],
                journal=meta["journal"],driver=meta["inventory"]["driver"])


def run(root,compiler,phone,device,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated Linux host")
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
         and doc["schedule"]==trial.SCHEDULE and pin(s.package[0]["driver"])==trial.DRIVER,"bound schedule")
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as d:
        result=linux(root,compiler,phone,Path(d),s,doc)
    need(not Path(d).exists() and before==r.inputs(root) and raw==(device/"results.json").read_bytes(),
         "final custody")
    result.update(android=pin(raw),schedule=trial.SCHEDULE,clean=True,observer=pin(Path(__file__).read_bytes()))
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),len(result["tasks"]),result["streams"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
