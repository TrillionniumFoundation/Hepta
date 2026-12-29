"""Assemble, install, update and recover the private toolchain within a source-only session."""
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
from install_author import RELA,LINK,STATIC
from install_flow import make,hooks,cold,pin,need,canonical
from author_link import TOOLS
from author_tools import PROFILE,CLI,job,prior

SCHEDULE="2ce0c299908cc071e50f9d3f1b1f99be5b78fa88aa8915a981ab54827fbf0a7f"
DRIVER="ad84290e2e990c7c45bb5d5676ae5e83e85a1ee1c8c4a0e1ac9e1305a26b8958"
spec=spec_from_file_location("prior_cli_driver",CLI/"run_cli.py")
parent=module_from_spec(spec)
spec.loader.exec_module(parent)


def sources():
    return dict(previous=parent.sources(),local={k:pin((HERE/k).read_bytes()) for k in
                ("install_author.py","install_actions.py","install_plan.py","install_flow.py","activate.sh",
                 "run_cli.py","trace_install.py")},
                relocation={k:pin((RELA/k).read_bytes()) for k in ("rela_author.py","rela_plan.py","rela_flow.py")},
                linker=pin((STATIC/"static.py").read_bytes()),
                links={k:pin((LINK/k).read_bytes()) for k in ("author_link.py","link_plan.py","link_flow.py")},
                inherited={k:pin((TOOLS/k).read_bytes()) for k in ("author_tools.py","tool_plan.py","tool_flow.py")},
                parent={k:pin((PROFILE/k).read_bytes()) for k in ("author_profile.py","queue.sh")},
                worker=pin(Path(job.__file__).read_bytes()),controller=pin(Path(prior.author.old.__file__).read_bytes()))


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
    doc=dict(schema="hepta.hia.private-install-android.v1",commit=basis["commit"],sources=sources(),device={},
             adb_sha256=tools["adb"]["sha256"],git_sha256=git)
    try:
        before=r.inputs(root)
        s,meta=make(root)
        print("checked",len(meta["actions"]),"install actions",len(s.tools.rows),"encoder cases",flush=True)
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
    need(len(products)==96,"all tools, objects, linked images and vectors")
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
