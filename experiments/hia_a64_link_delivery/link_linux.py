"""Replay the producer jobs, reconstruct the phone and independently run native integer comparisons."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from link_flow import make,verify,rebuild,report,old,need,pin,canonical
import tool_linux as tools
from cross_cli import M3,CROSS

reconstruct=FunctionType(tools.reconstruct.__code__,
                        dict(tools.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


def compare(root,s,compiler,work,external,seed=None):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    previous={k:v for k,v in external.items() if k.startswith(("tool-","object-"))}
    result,text=tools.replay(root,s,compiler,work,previous,seed)
    pins={"host":M3,"x86-m3":M3,"x86-cross":CROSS}
    records=[]
    def run(program,label,src,rc=0):
        path=work/program
        need(pin(path.read_bytes())==pins[program],"known local compiler or comparator")
        p=subprocess.run([path],input=src,cwd=work,capture_output=True,timeout=30,env={"LANG":"C","PATH":""})
        need(p.returncode==rc and not p.stderr and pin(path.read_bytes())==pins[program],
             ("native execution",program,label,p.returncode))
        records.append([program,label,len(src),pin(src),rc,len(p.stdout),pin(p.stdout)])
        return p.stdout
    def build(name,src):
        generated=run("host",name,src)
        need(generated==run("x86-m3",name,src),"same complete x86 product "+name)
        info=inspect_executable(generated)
        need(info["machine"]=="EM_X86_64" and not info["dynamic_loader"] and info["interpreter"] is None and
             info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"static HIA executable")
        path=work/name
        with path.open("xb") as f:
            f.write(generated)
        path.chmod(0o500)
        pins[name]=pin(generated)
    need(run("x86-cross","caller",s.link.entry)==s.link.caller and
         run("x86-cross","linker",s.link.source)==s.link.builder[0],"same ARM64 linker and caller")
    build("linux-linker",s.link.source)
    for tag,app,code,raw,answer,status,flag,plain in s.link.commands:
        if app!="linker":
            continue
        data=run("linux-linker",tag,raw,2 if status else 0)
        need(data==answer,"full linked output "+tag)
        if not status:
            need(external["image-"+tag[5:]]==data,"actual phone link "+tag)
    for row in s.link.rows.values():
        name="linux-"+row.key
        build(name,row.host)
        actual=run(name,"run-"+row.key,row.query)
        need(external["vector-"+row.key]==actual==row.answer,"same integer results "+row.name)
    need(not run("linux-a","short-cases",s.link.rows["hia_portable_u8_added"].query[:47],2),
         "malformed control")
    result["link"]=dict(records=records,images=pins)
    return result,text


def run(root,compiler,phone,device,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 Linux")
    need(not any(out.is_relative_to(q) for q in (root,HERE.parent,phone,device)),"isolated output")
    os.umask(0o077)
    sys.path.insert(0,str(root))
    from plan import r
    before=r.inputs(root)
    raw=(device/"results.json").read_bytes()
    doc=json.loads(raw)
    s,meta=make(root)
    need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and doc["sources"]==trial.sources()
         and canonical(meta)==(device/"schedule.json").read_bytes() and pin(canonical(meta))==trial.SCHEDULE
         and doc["schedule"]==trial.SCHEDULE and pin(s.package[0]["driver"])==trial.DRIVER,"fixed physical trial")
    streams,physical=reconstruct(s,doc)
    def stored():
        files={}
        for item,data in physical.items():
            path=device/"products"/item
            files[item]=path.read_bytes()
            need(files[item]==data and path.stat().st_mode & 0o777==0o400,"inert original phone product")
        return files
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as d:
        result,_=compare(root,s,compiler,Path(d),stored(),phone/"products")
    need(not Path(d).exists() and before==r.inputs(root) and physical==stored() and
         raw==(device/"results.json").read_bytes(),"clean observer and stable source")
    result.update(schema="hepta.hia.link-delivery-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(tools.__file__).read_bytes()),
                  streams=streams)
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),streams,len(result["link"]["records"]),len(physical))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
