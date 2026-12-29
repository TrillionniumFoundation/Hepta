"""Compare every HIA relocation against LLD linking the actual inert phone objects."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import shutil
import sys
import tempfile
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from rela_flow import make,verify,rebuild,report,old,need,pin,canonical
import link_linux as tools
from rela_author import ALIGNED,START
from cross_cli import M3,CROSS

reconstruct=FunctionType(tools.reconstruct.__code__,
                        dict(tools.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


def compare(root,s,compiler,work,external,seed=None):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    previous={k:v for k,v in external.items() if not k.startswith("rela-")}
    result,text=tools.compare(root,s,compiler,work,previous,seed)
    native={"host":M3,"x86-m3":M3,"x86-cross":CROSS}
    records=[]
    def run(program,label,src,status=0):
        path=work/program
        need(pin(path.read_bytes())==native[program],"reviewed compiler or comparator")
        p=subprocess.run([path],input=src,cwd=work,capture_output=True,timeout=30,env={"LANG":"C","PATH":""})
        need(not p.stderr and p.returncode==status and pin(path.read_bytes())==native[program],
             ("native relocation",program,label,p.returncode))
        records.append([program,label,len(src),pin(src),status,len(p.stdout),pin(p.stdout)])
        return p.stdout
    def write(name,raw,mode):
        path=work/name
        with path.open("xb") as out:
            out.write(raw)
        path.chmod(mode)
    for name,source in s.rela.programs.items():
        generated=run("host",name,source)
        need(generated==run("x86-m3",name,source) and run("x86-cross",name,source)==s.rela.images[name][0],
             "same relocation generators "+name)
        info=inspect_executable(generated)
        need(info["machine"]=="EM_X86_64" and not info["dynamic_loader"] and info["interpreter"] is None and
             info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"static HIA application")
        native[name]=pin(generated)
        write(name,generated,0o500)
    for tag,app,code,src,body,status,plain in s.rela.commands:
        if app not in s.rela.programs:
            continue
        actual=run(app,tag,src,2 if status else 0)
        need(actual==body,"same complete response "+tag)
        if not status:
            need(external["rela-"+tag]==actual,"actual device result "+tag)
    linker=Path(shutil.which("ld.lld"))
    identity=pin(linker.read_bytes())
    flags=["-m","aarch64elf","--oformat=binary","-Ttext=0x402000"]
    caller=external["rela-emit"]
    write("actual-caller.o",caller,0o400)
    linked=[]
    for row in s.link.rows.values():
        raw=external["object-"+row.name]
        target="scalar-"+row.key+".o"
        write(target,raw,0o400)
        path=work/("linked-"+row.key+".bin")
        p=subprocess.run([linker,*flags,"--defsym=__hia_scalar="+row.name,"actual-caller.o",target,"-o",path],
                         cwd=work,env={"LANG":"C","PATH":"/usr/bin:/bin","TMPDIR":str(work)},
                         capture_output=True,timeout=30)
        need(not p.stdout and not p.stderr and p.returncode==0,("independent LLD",row.key,p.returncode))
        actual=path.read_bytes()
        image=external["rela-link-"+row.key]
        n=ALIGNED+len(row.body)
        need(len(actual)==n and actual==image[START:START+n] and actual[ALIGNED:]==row.body and
             (work/target).read_bytes()==raw and (work/"actual-caller.o").read_bytes()==caller and
             external["rela-run-"+row.key]==external["vector-"+row.key]==row.answer,"exact LLD text "+row.key)
        linked.append([row.name,pin(raw),len(actual),pin(actual),pin(image),pin(row.answer)])
    need(pin(linker.read_bytes())==identity,"unchanged system linker")
    result["relocation"]=dict(images=native,records=records,caller=[len(caller),pin(caller)],lld=identity,
                              flags=flags,linked=linked)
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
    result.update(schema="hepta.hia.relocation-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(tools.__file__).read_bytes()),
                  streams=streams)
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),streams,len(result["relocation"]["records"]),len(physical))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
