"""Verify private Android activation and comparable Linux HIA decisions on fresh processes."""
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
import challenge
import run_cli as trial
from install_flow import make,verify,rebuild,report,old,need,pin,canonical
import rela_linux as tools
from install_actions import adapter,inventory
from install_flow import blocks
from cross_cli import M3,CROSS

reconstruct=FunctionType(tools.reconstruct.__code__,
                        dict(tools.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


def compare(root,s,compiler,work,external,seed=None):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    previous={k:v for k,v in external.items() if not k.startswith("slot-")}
    result,text=tools.compare(root,s,compiler,work,previous,seed)
    state=s.install
    local=work/"installation"
    local.mkdir(mode=0o700)
    suite=local/"suite"
    suite.mkdir(mode=0o700)
    (local/"source").mkdir(mode=0o700)
    def write(name,data,mode=0o400):
        path=suite/name
        with path.open("xb") as out:
            out.write(data)
        path.chmod(mode)
    def run(name,src,expected=0):
        path=work/name
        digest=pin(path.read_bytes())
        p=subprocess.run([path],input=src,cwd=suite,capture_output=True,timeout=30,env={"LANG":"C","PATH":""})
        need(p.returncode==expected and not p.stderr and digest==pin(path.read_bytes()),"native call "+name)
        return p.stdout

    # The three approved compilers were reconstructed by the preceding checks.
    for k,digest in (("host",M3),("x86-m3",M3),("x86-cross",CROSS)):
        need(pin((work/k).read_bytes())==digest,"native tool identity")
    native=run("host",state.source)
    need(native==run("x86-m3",state.source) and run("x86-cross",state.source)==state.image[0],"same policy")
    info=inspect_executable(native)
    need(info["machine"]=="EM_X86_64" and not info["dynamic_loader"] and info["interpreter"] is None and
         info["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"approved Linux policy")
    write("i-policy",native,0o500)
    write("i-activate",adapter(state,pin(native)))
    write("i-scenario",state.script)
    write("i-test",b"set -eu\nprintf '%s%s' \"$1\" \"$2\"\n")
    write("tiny.cases",s.package[0]["tiny.cases"])
    # Stage independently regenerated images. The shell on Linux launches only
    # the native HIA policy. Its test hook records the selected name and mode.
    generated={path:image for v in state.slots.values() for path,(image,_) in v.values()}
    for path,image in generated.items():
        write(path,image)
    env={"LANG":"C","PATH":"/usr/bin:/bin","TMPDIR":str(suite)}
    shell=Path("/bin/sh").resolve(strict=True)
    p=subprocess.run([shell,"i-scenario"],cwd=suite,env=env,capture_output=True,
                     stdin=subprocess.DEVNULL,timeout=120)
    need(p.returncode==0 and not p.stderr,("install scenario",p.returncode,p.stderr[:60]))
    obs=old.metrics(list(blocks(s,host=True)),p.stdout)
    need(not obs["samples"] and all((suite/path).read_bytes()==v for path,v in generated.items()) and
         not list(suite.glob("[AB].*")) and all(not (suite/path).exists() for path in
         ("i-active","i-next","i-pending","i-stage")) and (suite/"i-policy").read_bytes()==native,
         "private staging unchanged, versions removed")
    # Repeat all full invocations via native Linux HIA. No recovered ARM image
    # is passed to an executable loader on Linux.
    probes=[]
    for tag,frame,action,mode,*_ in state.events:
        if not action.startswith("X") or mode!="full":
            continue
        image=run("x86-cross",trial.cold.files()["cli.hepta"])
        need(image==external["slot-"+tag+"-self"]==s.images["stage3"][0],"same installed compiler")
        probes.append([tag,"self",pin(image)])
        for row in s.link.rows.values():
            actual=run("linux-"+row.key,row.query)
            need(actual==row.answer==external["slot-"+tag+"-run-"+row.key],"restored scalar "+row.name)
            probes.append([tag,row.key,pin(actual)])
    matrix=challenge.evidence(*(inventory(slot) for slot in state.slots.values()),
                              run=lambda src,status:run("installation/suite/i-policy",src,status))
    result["installation"]=dict(matrix=matrix,challenge=pin(Path(challenge.__file__).read_bytes()),native=pin(native),adapter=pin((suite/"i-activate").read_bytes()),
        scenario=pin(state.script),scenarios=len(state.events),probes=probes,observed=obs)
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
    result.update(schema="hepta.hia.private-install-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(tools.__file__).read_bytes()),
                  streams=streams)
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),streams,result["installation"]["scenarios"],len(physical))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
