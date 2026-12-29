"""Run the same HIA transitions and native x86-64 scalar returns under the guarded ABI caller."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
from struct import pack
import subprocess
import sys
import tempfile
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from recovery_flow import make,rebuild,verify,report,segments,metrics,pin,canonical,cold,need
from recovery_plan import prepare
import delivery_linux as queue
from cross_cli import M3,CROSS

OBSERVER="183b169ea48d081d8f1d446b7205ad9dbc1aeb3307c4b332ca951e5d8ed8f150"
LINUX={
    "A":("73ccc6835e2bb924795067013ff83c7757e9cb859d3f36a27060eb16f879d794",
         "bc8d94563acf2e6f85b01f972c1dc9e5d4478ac294e46ccbc3ba9f59659a3683"),
    "B":("0291180fac61c4b8a3f1fe404297e20caee683c8b2ce90bd337aa5ed711bd682",
         "7b648e030916318c8a34794dc69c3af5f3cb72add2e9d9a149f3bc5e2b271654")
}


def reconstruct(s,doc,external):
    image,text=s.images["stage3"]
    boot=cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                              for g in doc["generations"])+image
    need(cold.parse(boot)==(image,doc["generations"]) and len(boot)==doc["device"]["stdout_bytes"]
         and pin(boot)==doc["device"]["stdout_sha256"],"complete source boot")
    raw=rebuild(s,doc,external)
    need(pin(raw)==doc["suite"]["stream_sha256"] and len(raw)==doc["suite"]["stream_bytes"],"complete work stream")
    measured,exports=verify(s,raw)
    need(all(doc[k]==v for k,v in report(s,s.package[0],measured,exports).items()),"full physical observations")
    return [len(boot),len(raw)]


def direct(s,work,original):
    from cli_cases import profile
    observer=HERE.parent/"hia_a64_payloads/observe.c"
    need(pin(observer.read_bytes())==OBSERVER,"original guarded caller")
    gcc=Path(shutil.which("gcc")).resolve(strict=True)
    gcc_pin=pin(gcc.read_bytes())
    directory=work/"direct"
    directory.mkdir(mode=0o700)
    builds=[]
    def invoke(tool,source):
        exe=work/tool
        identity=CROSS if tool=="x86-cross" else M3
        need(pin(exe.read_bytes())==identity,"verified compiler")
        p=subprocess.run([exe],input=source,cwd=directory,capture_output=True,timeout=30,env={"PATH":"","LANG":"C"})
        need(not p.returncode and not p.stderr and pin(exe.read_bytes())==identity,"native compilation")
        builds.append([tool,len(source),pin(source),len(p.stdout),pin(p.stdout)])
        return p.stdout
    def build(source):
        result=invoke("x86-m3",source)
        need(result==invoke("host",source),"independently reproduced executable or object")
        return result
    def write(name,raw,mode=0o400):
        path=directory/name
        with path.open("xb") as f:
            f.write(raw)
        path.chmod(mode)
    policy=build(profile(s.stage.src["policy"]))
    write("policy",policy,0o500)
    stage=prepare(s,pin(policy))
    need(stage.rows==s.stage.rows and stage.src==s.stage.src and stage.products==s.stage.products,
         "identical recovery inputs")
    for key,source in stage.src.items():
        need(invoke("x86-cross",source)==stage.products[key][0],"independent ARM64 program "+key)
    need(original==stage.products["A"][0],"delivered phone product")
    write("delta.artifact",original)
    write("candidate",stage.products["B"][0])
    flags=["-Wall","-Wextra","-Werror","-O2","-fno-pie","-no-pie","-Wl,-z,noexecstack","-Wl,--build-id=none"]
    linked={}
    text={}
    for key in ("A","B"):
        src=stage.src[key]
        raw=build(src)
        obj=build(src.replace(b" selfhost\n",b" selfhost_elf\n"))
        need((pin(raw),pin(obj))==LINUX[key] and len(raw)==1549,"checked raw text and relocatable ELF "+key)
        text[key]=raw
        write(key+".o",obj)
        name="linked"+key
        p=subprocess.run([gcc,*flags,observer,key+".o","-o",name],cwd=directory,capture_output=True,timeout=40,
                         env={"PATH":"/usr/bin:/bin","LANG":"C","TMPDIR":str(directory)})
        need(not p.returncode and not p.stderr and not p.stdout,"guarded caller link "+key)
        linked[name]=pin((directory/name).read_bytes())
    for key,payload in stage.samples.items():
        write("data-"+key,pack("<2Q",len(text["A"]),len(payload))+payload)
    write("slot.sh",stage.files["slot.sh"])
    write("driver",stage.driver)
    p=subprocess.run(["/bin/sh","driver"],cwd=directory,stdin=subprocess.DEVNULL,capture_output=True,timeout=120,
                     env={"PATH":"/usr/bin:/bin","LANG":"C"})
    need(not p.returncode and not p.stderr,("native selectors",p.returncode))
    result=metrics(list(segments(stage,text)),p.stdout)
    need((directory/"active").read_bytes()==b"A" and not (directory/"pending").exists()
         and (directory/"delta.artifact").read_bytes()==original and
         (directory/"candidate").read_bytes()==stage.products["B"][0] and
         all(pin((directory/key).read_bytes())==v for key,v in linked.items()) and
         pin(gcc.read_bytes())==gcc_pin and pin(observer.read_bytes())==OBSERVER,"restored and unchanged")
    result.update(versions={k:list(v) for k,v in LINUX.items()},policy=pin(policy),linked=linked,observer=OBSERVER,
                  compiler=gcc_pin,flags=flags,builds=builds,driver=pin(stage.driver),slot=pin(stage.files["slot.sh"]))
    return result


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
    compare=FunctionType(queue.linux.__code__,dict(queue.linux.__globals__,rebuild=reconstruct))
    with tempfile.TemporaryDirectory(dir=out) as d:
        work=Path(d)
        result=compare(root,compiler,phone,work,s,doc,device)
        result["recovery"]=direct(s,work,(device/"products/bytesum-arm64").read_bytes())
    need(not Path(d).exists() and before==r.inputs(root) and raw==(device/"results.json").read_bytes(),
         "final custody")
    result.update(schema="hepta.hia.worker-recovery-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),queue_observer=pin(Path(queue.__file__).read_bytes()))
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),len(result["recovery"]["samples"]),result["streams"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
