"""Run CLI-built x86-64 M3 on the same service sources and cross-check native observations."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
from time import monotonic_ns
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from workload_cli import CLI,MESSAGES,cold,canonical,pin,need
from device_trial import INVENTORY
from cross_cli import M3

REJECTED={"role-agent_response_schema","role-mcp_input_diagnostic","role-mcp_sdk_request","role-mcp_service_setup"}


def zero_reference(original):
    # Change only the initial fill of the existing result array in the
    # independent interpreter. No observed response bytes are changed.
    def allocate(b):
        if len(b)==1048576 and b==b"\xa5"*1048576:
            return bytearray(len(b))
        return bytearray(b)
    return FunctionType(original.__code__,dict(original.__globals__,bytearray=allocate),
                        original.__name__,original.__defaults__,original.__closure__)


def run(root,compiler,phone,inventory,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated Linux")
    need(not out.exists() and not any(out.is_relative_to(v) for v in (root,HERE.parent,phone)),"fresh output")
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    sys.path.insert(0,str(root))
    from plan import r
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from cli_cases import profile
    doc=(phone/"results.json").read_bytes()
    evidence=json.loads(doc)
    m3=(phone/"products/x86-m3").read_bytes()
    need(evidence["device"]["cleanup_confirmed"] and evidence["device"]["pin_rechecked"]
         and evidence["exports"]["x86-m3"]==[628650,M3] and m3==compiler.read_bytes()
         and pin(m3)==M3 and pin(inventory.read_bytes())==INVENTORY,"admitted M3 and inventory")
    refs=json.loads(inventory.read_bytes())["roles"]
    sources,role_hash=r.resume.roster(root)
    subjects=json.loads((CLI/"subjects.json").read_bytes())
    original=r.resume.evaluate.evaluate
    zero=zero_reference(original)
    zero.__kwdefaults__=original.__kwdefaults__
    images={}
    checks=[]
    samples=[]
    counts=Counter()

    def invoke(path,expected,data):
        need(pin(path.read_bytes())==expected,"identity before")
        start=monotonic_ns()
        p=subprocess.run([path],input=data,capture_output=True,timeout=20,cwd=work,env={"PATH":"","LANG":"C"})
        samples.append(monotonic_ns()-start)
        need(not p.stderr and pin(path.read_bytes())==expected,"identity after")
        return p.returncode,p.stdout

    def admit(key,data):
        meta=inspect_executable(data)
        need(meta["sha256"]==pin(data) and meta["machine"]=="EM_X86_64" and meta["interpreter"] is None and
             not meta["dynamic_loader"] and meta["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"image")
        path=work/key
        with path.open("xb") as f:
            f.write(data)
        path.chmod(0o500)
        return path

    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work=Path(tmp)
        exe=admit("mobile",m3)
        for name,src in sources.items():
            key="role-"+name
            need(pin(src)==subjects[key][1],"same source")
            program=profile(src)
            build,data=invoke(exe,M3,program)
            need(invoke(compiler,M3,program)==(build,data),"independent complete image "+key)
            images[key]=[pin(src),pin(program),build,len(data),pin(data)]
            if key in REJECTED:
                need(build==2 and data==b"","expected compile refusal")
                continue
            need(build==0 and data,"build "+key)
            path=admit(key,data)
            unit=r.wide.admit(src)
            need(unit.core==subjects[key][2],"same verified Core")
            for i,payload in enumerate(MESSAGES):
                label="input"+str(i)
                a,= [v for v in refs if v[:2]==[key,label]]
                rc,expected,steps=zero(unit,payload)
                need([len(payload),pin(payload)]==a[2:4] and rc==a[5] and len(expected)==a[6]
                     and steps==a[8],"identical Core control")
                status,reply=invoke(path,images[key][-1],payload)
                need((a[4],status) in ((0,0),(75,2),(75,3),(86,-4)) and reply==expected,
                     "Linux observation "+key+" "+label)
                same=pin(reply)==a[7]
                counts[(a[4],status,bool(reply),same)]+=1
                checks.append([key,label,status,len(reply),pin(reply),a[7]])
    need(not Path(tmp).exists() and len(checks)==464 and len(samples)==588 and len(images)==62
         and m3==compiler.read_bytes()==(phone/"products/x86-m3").read_bytes()
         and (phone/"results.json").read_bytes()==doc,"complete cross trial")
    record=dict(schema="hepta.hia.cli-roles.v1",driver=pin(Path(__file__).read_bytes()),phone=pin(doc),
                inventory=INVENTORY,roster=role_hash,compiler=M3,images=images,calls=checks,ns=samples,clean=True)
    raw=canonical(record)
    (out/"roles.json").write_bytes(raw)
    print("verified",len(raw),pin(raw),counts)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","inventory","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
