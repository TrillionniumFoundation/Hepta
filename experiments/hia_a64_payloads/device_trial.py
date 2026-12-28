"""Run a fresh CLI bootstrap and all products in an original bound phone session."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from types import FunctionType,SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from workload_cli import Work,cold,pin,need,canonical,flow
import run_cli

INVENTORY="14de311c3dbb7f5643b3c2d23bc928db096a00ab5f6f0bc0f8fae33c57aedf05"
DRIVER="511323d785701e95438133029d2e3c74d14e8da014c7c7589f7fb168e998db9b"


def sources():
    own={name:pin((HERE/name).read_bytes()) for name in ("support.py","workload_cli.py","device_trial.py")}
    return dict(cli=run_cli.sources(),own=own)


def trial(root,manifest,objects,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolated")
    need(not any(out.is_relative_to(p) for p in (root,HERE.parent,objects)),"private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r,scalar_q
    m=manifest.read_bytes()
    cfg={k:json.loads(m)[k] for k in ("device","adb")}
    profile=r.handoff.basis()
    tools=r.n.device_tools(cfg,profile)
    counts,git=r.n.process_audit(root,Path(tools["adb"]["resolved_binary"]))

    def no_interpreter(event,args):
        if event=="exec" and args[0].co_filename=="<checked HIA basic blocks>":
            raise ValueError("no hosted seed")

    sys.addaudithook(no_interpreter)
    doc=dict(schema="hepta.hia.cli-payloads.v1",commit=profile["commit"],device={},git_sha256=git,
             adb_sha256=tools["adb"]["sha256"],sources=sources())
    try:
        before=r.inputs(root)
        w=Work(root,objects)
        files,outputs=w.recipe()
        inventory=canonical(w.inventory)
        need(pin(inventory)==INVENTORY and pin(files["driver"])==DRIVER,"fixed test plan")
        print("admitted",len(w.calls),len(w.links),pin(inventory),flush=True)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            def verify(schedule,data):
                try:
                    return w.verify(data)
                except Exception:
                    (out/"incomplete.bin").write_bytes(data)
                    raise

            # Reuse the original checksum gates, negative controls and
            # cleanup verbatim. Only the closed command list changes.
            api=SimpleNamespace(recipe=lambda s:(files,outputs),verify=verify,
                                report=lambda s,f,e,p:w.report(f,e,p))
            original=run_cli.workload
            execute=FunctionType(original.__code__,dict(original.__globals__,flow=api))
            def follow(*args):
                execute(Path(tmp),w.s,doc,*args)
            data=cold.session(tools,cfg["device"],scalar_q.require_shell_v2_feature,Path(tmp),
                              cold.files(),doc["device"],follow)
            need(cold.parse(data)[1]==doc["generations"],"cold CLI")
        need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and
             before==r.inputs(root) and sources()==doc["sources"] and manifest.read_bytes()==m and
             tools==r.n.device_tools(cfg,profile) and (files,outputs)==w.recipe(),"custody")
    except Exception as error:
        doc["incomplete"]=type(error).__name__
        (out/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"]=dict(counts)
    (out/"inventory.json").write_bytes(inventory)
    (out/"results.json").write_bytes(canonical(doc))
    print("verified",pin(canonical(doc)),doc["host_process_requests"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","manifest","objects","out"):
        p.add_argument("--"+name,type=Path,required=True)
    trial(*(v.resolve() for v in vars(p.parse_args()).values()))
