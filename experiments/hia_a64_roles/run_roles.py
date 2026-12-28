"""Rebuild, link and run 58 original HIA service owners on a bound physical Android."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_exec"),str(HERE.parent/"hia_a64_cli")]
import cli_seed as cold
import run_cli
import cli_flow
import run_exec
from cli_seed import need,pin,canonical

SCHEMA = "hepta.hia.a64-role-exec.v1"


def sources():
    names = ("run_roles.py","role_link.py","role_reference.py","role_schedule.py","role_cases.py")
    return dict(files={k:pin((HERE/k).read_bytes()) for k in names},previous=run_exec.sources())


def inventory(s,files):
    return dict(files=len(files),upload_bytes=sum(map(len,files.values())),
                upload_sha256=pin(canonical({k:pin(v) for k,v in files.items()})),
                checks=pin(canonical(s.checks)),subjects=pin(canonical(s.docs)),tasks=pin(canonical(s.rows)),
                roles=s.role_pin,images={key:[len(s.images["run-"+key][0]),pin(s.images["run-"+key][0])]
                                         for key in s.roles})


def report(s,files,clocks,exports):
    need(not exports,"no host exports")
    return dict(plan=inventory(s,files),samples=clocks)


def execute(root,manifest,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not output.exists() and not output.is_relative_to(root),"new isolated private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r,scalar_q
    from role_schedule import Schedule
    from cli import bind
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb","device")}
    profile = r.handoff.basis()
    tools = r.n.device_tools(config,profile)
    counts,git = r.n.process_audit(root,Path(tools["adb"]["resolved_binary"]))

    def no_hosted_seed(event,args):
        if event=="exec" and args[0].co_filename=="<checked HIA basic blocks>":
            raise ValueError("no hosted seed")

    sys.addaudithook(no_hosted_seed)
    doc = dict(schema=SCHEMA,commit=profile["commit"],device={},git_sha256=git,
               adb_sha256=tools["adb"]["sha256"],sources=sources())
    verify = bind(cli_flow.verify,EXPORT=())
    flow = SimpleNamespace(recipe=cli_flow.recipe,verify=verify,report=report)
    trial = bind(run_cli.workload,flow=flow)
    try:
        historic = r.inputs(root)
        schedule = Schedule(root)
        print("checked",len(schedule.rows),"requests",pin(canonical(schedule.rows)),flush=True)
        with TemporaryDirectory(dir=output) as work:
            def follow(*args):
                trial(Path(work),schedule,doc,*args)
            raw = cold.session(tools,config["device"],scalar_q.require_shell_v2_feature,Path(work),
                               cold.files(),doc["device"],follow)
            need(cold.parse(raw)[1]==doc["generations"],"all compiler responses")
        need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"] and
             r.inputs(root)==historic and manifest.read_bytes()==m and sources()==doc["sources"] and
             tools==r.n.device_tools(config,profile),"final custody")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    for name,item in (("checks",schedule.checks),("tasks",schedule.rows),("subjects",schedule.docs)):
        (output/(name+".json")).write_bytes(canonical(item))
    doc["host_process_requests"] = dict(counts)
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified",len(data),pin(data),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","manifest","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
