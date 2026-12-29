"""Cold start on the bound phone, then compare legacy and explicit unsigned scalar output on identical inputs."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
import json
import os
from pathlib import Path
import sys
import tempfile
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from scalar_flow import make,hooks,cold,pin,need,canonical
from scalar_adapter import RECOVERY
from recovery_plan import DELIVERY
from delivery_plan import CONTROL,JOB,CLI

SCHEDULE="260a58868460334626534707651582ce0f16d354196290a6d393e179cf864879"
DRIVER="2688c4b6945b3298f61d2e5627e8539ac036ef1b6dd89275c13a3540876638fe"
spec=spec_from_file_location("prior_cli_driver",CLI/"run_cli.py")
parent=module_from_spec(spec)
spec.loader.exec_module(parent)


def sources():
    return dict(previous=parent.sources(),local={k:pin((HERE/k).read_bytes()) for k in
                ("scalar_adapter.py","scalar_flow.py","scalar_plan.py","run_cli.py","trace_scalar.py")},
                recovery={k:pin((RECOVERY/k).read_bytes()) for k in ("recovery_flow.py","recovery_plan.py","slot.sh")},
                prior={k:pin((DELIVERY/k).read_bytes()) for k in ("author_delivery.py","delivery_flow.py","delivery_plan.py","delivery.sh")},
                queue=pin((JOB/"job_plan.py").read_bytes()),policy=pin((CONTROL/"author_control.py").read_bytes()))


def run(root,manifest,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not out.is_relative_to(root) and not out.is_relative_to(HERE.parent),"private work")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r,scalar_q
    cfg=manifest.read_bytes()
    settings={k:json.loads(cfg)[k] for k in ("adb","device")}
    basis=r.handoff.basis()
    tools=r.n.device_tools(settings,basis)
    requests,git=r.n.process_audit(root,Path(tools["adb"]["resolved_binary"]))

    def no_interpreter(event,args):
        if event=="exec" and args[0].co_filename=="<checked HIA basic blocks>":
            raise ValueError("no hosted seed")

    sys.addaudithook(no_interpreter)
    doc=dict(schema="hepta.hia.scalar-cli-android.v1",commit=basis["commit"],sources=sources(),device={},
             adb_sha256=tools["adb"]["sha256"],git_sha256=git)
    try:
        before=r.inputs(root)
        s,meta=make(root)
        print("checked",len(s.rows)+len(s.frames),"queue calls",len(s.stage.rows),"recovery operations",len(s.typed.tests),"paired CLI tests",flush=True)
        need(pin(canonical(meta))==SCHEDULE and pin(s.package[0]["driver"])==DRIVER,"verified test plan")
        base=parent.workload
        execute=FunctionType(base.__code__,dict(base.__globals__,flow=hooks()))
        with tempfile.TemporaryDirectory(dir=out) as temp:
            products={}
            def apply(*args):
                products.update(execute(Path(temp),s,doc,*args))
            stream=cold.session(tools,settings["device"],scalar_q.require_shell_v2_feature,Path(temp),
                                cold.files(),doc["device"],apply)
            need(cold.parse(stream)==(s.images["stage3"][0],doc["generations"]),"compiler boot")
        need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"]
             and r.inputs(root)==before and sources()==doc["sources"] and cfg==manifest.read_bytes()
             and r.n.device_tools(settings,basis)==tools,"final custody")
    except Exception as exc:
        doc["incomplete"]=type(exc).__name__
        (out/"incomplete.json").write_bytes(canonical(doc))
        raise
    need(set(products)=={"partition-arm64","bytesum-arm64"},"exact product set")
    folder=out/"products"
    folder.mkdir(mode=0o700)
    for key,image in products.items():
        path=folder/key
        with path.open("xb") as stream:
            stream.write(image)
        path.chmod(0o400)
        need(path.read_bytes()==image,"inert private product "+key)
    doc.update(host_process_requests=dict(requests),schedule=SCHEDULE)
    data=canonical(doc)
    (out/"schedule.json").write_bytes(canonical(meta))
    (out/"results.json").write_bytes(data)
    print("verified",len(data),pin(data),doc["suite"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","manifest","output"):
        p.add_argument("--"+k,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
