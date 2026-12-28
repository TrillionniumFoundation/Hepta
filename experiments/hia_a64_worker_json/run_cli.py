"""Cold start on the bound phone, then run the eight HIA configuration CLI entries."""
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
from worker_plan import CLI,make,summary,hooks,cold,flow,pin,need,canonical

SCHEDULE="7fd215bf4deeb1242fcdb17ae4b757d40749275669471cf19f09896acbe5e1ce"
DRIVER="a3b92b539f978a420b3a6cbfb93846b2bf98ba1109ed7464aa8fcc10deba8aa1"
spec=spec_from_file_location("prior_cli_driver",CLI/"run_cli.py")
parent=module_from_spec(spec)
spec.loader.exec_module(parent)


def sources():
    return dict(previous=parent.sources(),local={k:pin((HERE/k).read_bytes()) for k in
                ("author_worker.py","worker_cases.py","worker_plan.py","run_cli.py","trace_worker.py")})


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
    doc=dict(schema="hepta.hia.worker-json-android.v1",commit=basis["commit"],sources=sources(),device={},
             adb_sha256=tools["adb"]["sha256"],git_sha256=git)
    try:
        before=r.inputs(root)
        s,meta=make(root)
        summary(s,meta)
        need(pin(canonical(meta))==SCHEDULE and pin(flow.recipe(s)[0]["driver"])==DRIVER,"verified test plan")
        base=parent.workload
        execute=FunctionType(base.__code__,dict(base.__globals__,flow=hooks()))
        with tempfile.TemporaryDirectory(dir=out) as temp:
            def apply(*args):
                need(execute(Path(temp),s,doc,*args)=={},"no retained product")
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
