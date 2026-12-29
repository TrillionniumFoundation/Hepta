"""Rebuild all phone products, then package only the verified Darwin objects and official observers."""
import argparse
from base64 import b64encode
import gzip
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
from darwin_flow import make,verify,rebuild,report,blocks,old,need,pin,canonical,NAME
import link_linux as previous

reconstruct=FunctionType(previous.reconstruct.__code__,
                        dict(previous.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


def compare(root,s,compiler,work,external,seed=None):
    ext={k:v for k,v in external.items() if not k.startswith("macho-")}
    result,text=previous.compare(root,s,compiler,work,ext,seed)
    out=bytearray()
    exe=work/"native-d"
    for name,request,expected,obj in s.apple.accesses:
        def invoke(flags):
            need(pin(exe.read_bytes())==result["images"]["native-d"],"reviewed native container")
            p=subprocess.run([exe,*flags,"--cursor=4104"],cwd=work,capture_output=True,input=request,
                             timeout=15,env={"PATH":"","LANG":"C"})
            need(not p.returncode and p.stdout==expected and
                 pin(exe.read_bytes())==result["images"]["native-d"],"native Mach-O output")
            return p
        audit=invoke(["--audit"])
        plain=invoke([])
        need(not plain.stderr and plain.stdout[8:]==obj==external["macho-"+name],"inert device file "+name)
        out.extend(request+audit.stderr+audit.stdout+plain.stdout+plain.stdout[8:])
    result["darwin"]=old.metrics(blocks(s,text[NAME]),out)
    result["machos"]={k:[len(v),pin(v)] for k,v in external.items() if k.startswith("macho-")}
    return result,text


def transfer(root,raw,meta,physical):
    support=("qualify_hia_macos_arm64_scalar.py","macos_arm64_scalar_observer.c","macos_arm64_scalar_observer.S")
    files={k:(root/"tools"/k).read_bytes() for k in support}
    for name,key,n,body,size,digest,*rest in meta["entries"]:
        item=physical["macho-"+name]
        need([len(item),pin(item)]==[size,digest],"Mach-O handoff")
        files[name+".o"]=item
    data=dict(schema="hepta.hia.darwin-transfer.v1",android=pin(raw),schedule=meta,
              files={k:b64encode(v).decode("ascii") for k,v in files.items()})
    return canonical(data)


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
    packet=transfer(root,raw,meta,stored())
    need(not Path(d).exists() and before==r.inputs(root) and physical==stored() and
         raw==(device/"results.json").read_bytes(),"clean observer and stable source")
    result.update(schema="hepta.hia.darwin-delivery-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(previous.__file__).read_bytes()),
                  streams=streams,transfer=[len(packet),pin(packet)])
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    (out/"darwin.json.gz").write_bytes(gzip.compress(packet,mtime=0))
    print("verified",len(data),pin(data),streams,len(physical),len(packet),pin(packet))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
