"""Compare true four-byte stdout from compiled x86-64 commands with the same phone calls."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic_ns
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from scalar_flow import make,verify,rebuild,report,pin,canonical,need
import recovery_linux as legacy
from cross_cli import M3,CROSS

reconstruct=FunctionType(legacy.reconstruct.__code__,
                         dict(legacy.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


def scalar(s,work):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    builds=[]
    executions=[]
    pins={"x86-m3":M3,"host":M3,"x86-cross":CROSS}
    def invoke(tool,raw):
        exe=work/tool
        need(pin(exe.read_bytes())==pins[tool],"known native program")
        start=monotonic_ns()
        p=subprocess.run([exe],input=raw,cwd=work,capture_output=True,timeout=30,env={"PATH":"","LANG":"C"})
        elapsed=monotonic_ns()-start
        need(not p.stderr and p.returncode==0 and pin(exe.read_bytes())==pins[tool],"clean CLI "+tool)
        return p.stdout,elapsed
    for key,source in s.typed.sources.items():
        generated=None
        for compiler in ("host","x86-m3","x86-cross"):
            result,ticks=invoke(compiler,source)
            builds.append([compiler,key,len(source),pin(source),len(result),pin(result),ticks])
            if compiler=="host":
                generated=result
            else:
                expected=generated if compiler=="x86-m3" else s.typed.images[key][0]
                need(result==expected,"same complete target "+key)
        info=inspect_executable(generated)
        need(info["machine"]=="EM_X86_64" and info["interpreter"] is None and not info["dynamic_loader"] and
             info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"standalone x86-64")
        name="typed-"+key
        pins[name]=pin(generated)
        path=work/name
        with path.open("xb") as f:
            f.write(generated)
        path.chmod(0o500)
    # Linux M3's plain interface shares stdin and stdout with the phone. The
    # Android-only cursor, argument and oversize guards are checked on Android.
    for name,key,raw,expected,rc,flag,status,option in s.typed.tests:
        if option or status:
            continue
        result,ticks=invoke("typed-"+key,raw)
        need(result==expected,"platform outputs "+name)
        executions.append([name,key,len(raw),pin(raw),0,result.hex(),ticks])
    need(len(executions)==31,"all common commands")
    return dict(images=pins,builds=builds,executions=executions)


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
         and doc["schedule"]==trial.SCHEDULE and pin(s.package[0]["driver"])==trial.DRIVER,"fixed schedule")
    out.mkdir(mode=0o700)
    compare=FunctionType(legacy.queue.linux.__code__,dict(legacy.queue.linux.__globals__,rebuild=reconstruct))
    with tempfile.TemporaryDirectory(dir=out) as d:
        work=Path(d)
        result=compare(root,compiler,phone,work,s,doc,device)
        result["recovery"]=legacy.direct(s,work,(device/"products/bytesum-arm64").read_bytes())
        result["scalar"]=scalar(s,work)
    need(not Path(d).exists() and before==r.inputs(root) and raw==(device/"results.json").read_bytes(),
         "final custody")
    result.update(schema="hepta.hia.scalar-cli-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(legacy.__file__).read_bytes()))
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),len(result["scalar"]["executions"]),result["streams"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
