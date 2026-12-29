"""Run both stages of the private queue on Linux and reconstruct the complete phone streams."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from profile_flow import make,verify,rebuild,report,pin,canonical,need
import recovery_linux as legacy
from scalar_linux import scalar
from native_queue import replay_queue

reconstruct=FunctionType(legacy.reconstruct.__code__,
                         dict(legacy.reconstruct.__globals__,verify=verify,rebuild=rebuild,report=report))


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
        result["profile"]=replay_queue(s,work,device/"products")
        need(result["profile"]["delivered"]==doc["published"],"all published images")
    need(not Path(d).exists() and before==r.inputs(root) and raw==(device/"results.json").read_bytes(),
         "final custody")
    result.update(schema="hepta.hia.scalar-delivery-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),previous=pin(Path(legacy.__file__).read_bytes()),
                  native=pin((HERE/"native_queue.py").read_bytes()),
                  scalar_observer=pin(Path(sys.modules["scalar_linux"].__file__).read_bytes()))
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),len(result["scalar"]["executions"]),result["streams"],len(result["profile"]["events"]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
