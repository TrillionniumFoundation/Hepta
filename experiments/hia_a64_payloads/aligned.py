"""Build every x86-64 service from phone M3 and execute the exact Android buffer profile."""
import argparse
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import tempfile
from struct import pack,unpack_from

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from workload_cli import MESSAGES,canonical,pin,need
from device_trial import INVENTORY
from cross_cli import M3

WIDE=HERE.parent/"hia_wide_direct"
SCRIPT="49874db8e4c7dd242075e0eca992a3147d10f8156400e0a27935af82be23805e"
OBJECTS="601afce38298935703ccd106b15d373ad567174cf9310ed5385c779b7117ed3e"
FLAGS=("-Wall","-Wextra","-Werror","-O2","-fno-pie")
LINK=("-no-pie","-Wl,-z,noexecstack","-Wl,--build-id=none")


def invoke(exe,raw,payload,request,sample):
    key,label,n,digest,status,rc,size,expected,_=request
    need(len(payload)==n and pin(payload)==digest,"same input")
    p=subprocess.run([exe],input=pack("<2Q",len(raw),n)+payload,capture_output=True,timeout=15,
                     env={"PATH":"","LANG":"C"},cwd=exe.parent)
    block=p.stdout
    need(not p.stderr and block.startswith(raw),"complete linked text before call")
    if status==86:
        need(rc is None and sample==[0,0] and p.returncode==-4 and block==raw,"same bounds trap")
        return [key,label,-4,None,0,0,0,pin(b""),pin(block)]
    need(status in (0,75) and p.returncode==0 and len(block)==2*len(raw)+24+size and block.endswith(raw),
         "normal call "+key+" "+label)
    code,ns,unchanged=unpack_from("<3Q",block,len(raw))
    data=block[len(raw)+24:-len(raw)]
    need(code==rc and 0<ns<20000000000 and unchanged==sample[1] and pin(data)==expected,
         "status, output or buffer change differs "+key+" "+label)
    return [key,label,p.returncode,code,ns,unchanged,len(data),pin(data),pin(block)]


def run(root,compiler,phone,full,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated Linux")
    need(not out.exists() and not any(out.is_relative_to(p) for p in (root,HERE.parent,phone,full)),"private output")
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    before=(phone/"results.json").read_bytes()
    first=json.loads(before)
    evidence=(full/"results.json").read_bytes()
    doc=json.loads(evidence)
    inventory=(full/"inventory.json").read_bytes()
    mobile=phone/"products/x86-m3"
    need(pin(inventory)==doc["inventory"]==INVENTORY and pin(mobile.read_bytes())==M3 and
         mobile.read_bytes()==compiler.read_bytes() and first["exports"]["x86-m3"]==[628650,M3] and
         all(t["device"]["cleanup_confirmed"] and t["device"]["pin_rechecked"] for t in (first,doc)),
         "verified phone trials")
    program=WIDE/"native.sh"
    original=(WIDE/"direct.json").read_bytes()
    need(pin(program.read_bytes())==SCRIPT and pin(original)==OBJECTS,"pinned wider compiler inputs")
    owners=json.loads(original)["products"]
    rows=json.loads(inventory)["roles"]
    clocks=doc["measurements"]["roles"]
    need(len(rows)==len(clocks)==496 and len(owners)==62,"cross coverage")
    tools={name:Path(shutil.which(name)).resolve() for name in ("gcc","ld","bash")}
    ids={k:pin(p.read_bytes()) for k,p in tools.items()}
    observer=pin((HERE/"observe.c").read_bytes())
    driver=pin(Path(__file__).read_bytes())
    out.mkdir(mode=0o700)
    links={}
    samples=[]
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work=Path(folder)
        wide=work/"wide"
        proc=subprocess.run([tools["bash"],program,root,mobile,wide],cwd=work,capture_output=True,timeout=300)
        need(not proc.returncode and not proc.stderr and proc.stdout.endswith(
             b"HIA_DIRECT_NATIVE_PASS 62 flat images, 62 ELF objects, 3 metered sources\n"),"full HIA toolchain")
        generations={name:pin((wide/name).read_bytes()) for name in
                     ("seed","shim1","wide1","wide2","wide3","bounded1","bounded2","bounded3")}
        need(generations["seed"]==M3 and all(generations[k+str(i)]==v
             for k,value in json.loads(original)["chain"].items()
             for i,v in enumerate(value["generations"],1)),"fixed points from device M3")
        observer_object=work/"caller.o"
        def cc(*args):
            p=subprocess.run([tools["gcc"],*args],cwd=work,capture_output=True,timeout=40,
                             env={"PATH":"/usr/bin:/bin","LANG":"C","TMPDIR":str(work)})
            need(not p.returncode and not p.stderr and not p.stdout,"clean observer build")
        cc(*FLAGS,"-c",HERE/"observe.c","-o",observer_object)
        caller=pin(observer_object.read_bytes())
        for i,(row,sample) in enumerate(zip(rows,clocks,strict=True)):
            key,name=row[:2]
            if i%8==0:
                slug=key.removeprefix("role-")
                owner=owners[slug]
                raw=(wide/(slug+".raw")).read_bytes()
                obj=wide/(slug+".o")
                need(key not in links and pin(raw)==owner["flat_sha256"] and
                     pin(obj.read_bytes())==owner["object_sha256"] and
                     pin((root/"examples/hia_bootstrap"/(slug+".hepta")).read_bytes())==owner["source"],
                     "independent service text and object pins")
                exe=work/key
                cc(*LINK,observer_object,obj,"-o",exe)
                links[key]=[owner["profile"],owner["source"],pin(raw),pin(obj.read_bytes()),pin(exe.read_bytes())]
            need(name=="input"+str(i%8) and exe.name==key and pin(exe.read_bytes())==links[key][-1],"run order")
            samples.append(invoke(exe,raw,MESSAGES[i%8],row,sample))
            need(pin(exe.read_bytes())==links[key][-1],"unchanged linked executable")
    need(not Path(folder).exists() and len(links)==62 and pin(mobile.read_bytes())==M3 and
         before==(phone/"results.json").read_bytes() and evidence==(full/"results.json").read_bytes() and
         observer==pin((HERE/"observe.c").read_bytes()) and driver==pin(Path(__file__).read_bytes())
         and ids=={k:pin(p.read_bytes()) for k,p in tools.items()},"final custody")
    record=dict(schema="hepta.hia.cli-aligned.v1",driver=driver,observer=observer,object=caller,
                tools=ids,phone=pin(before),android=pin(evidence),inventory=INVENTORY,chain=generations,
                objects=OBJECTS,native=SCRIPT,build_log=pin(proc.stdout),links=links,samples=samples,clean=True)
    body=canonical(record)
    (out/"aligned.json").write_bytes(body)
    print("verified",len(body),pin(body),len(samples),"cross-architecture calls")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","full","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
