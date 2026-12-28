"""Compare the fused HIA workspace route with three checked readers and two mixed native routes."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import subprocess
import sys
from types import FunctionType


HERE = Path(__file__).resolve().parent
FLOW = "d8da4d522c8fa682d1dec363db98e84a2c0da7c808ca5b771ba42285f6dde5c1"
BUILDER = "0130cdae27fcfa9281d060e74dc025b638ecde9e58b453d478ca4f1c2963f284"
BUILD = "38dbb65764793849bc1f855ee0a66d30f6cad9027cfbd6ae2b22e4fdecc343b3"
ROUTES = {
    "base": ("plan_fused","reader_opt","lanes_short","writer_opt"),
    "ranges": ("plan_fused","ranges","lanes_short","writer_opt"),
    "words": ("plan_fused","words","lanes_short","writer_opt"),
    "both": ("plan_fused","both","lanes_short","writer_opt"),
    "rust": ("plan_rust","both","rust","writer_opt"),
    "cpp": ("plan_cpp","both","cpp","writer_opt"),
}
PINS = {
    "ranges": ("ef1b3928d336a3521d7053824940c34f542bd068f88cee8c1afda63e3c63c73a",
               "24a95ffe69a9e7005208618d7fa57b9c44b35244dd8c1233f88af661e6ddbbc1"),
    "words": ("e587e11014f8ff45384ac0910283c3004659a5afac8678d11fdf356f83cfbe72",
              "f4088248b63440ea9af3ad8fa81ef03bba5494fb6fd31c5effce6b6b5531082a"),
    "both": ("c6a2791deafaeea4daad3032186d7e40b3886f582d85633f51a751fd2325a007",
             "c1efca3f95b0825e02335ee423dbf5c2997793a37a8cb9529fce735d7e794b52"),
}


def bind(fn, **values):
    return FunctionType(fn.__code__, dict(fn.__globals__, **values))


def loaded(flow):
    from hashlib import sha256
    for name, pin in (("flow.py", FLOW), ("build.py", BUILDER)):
        if sha256((flow/name).read_bytes()).hexdigest()!=pin:
            raise ValueError(name)
    F = runpy.run_path(str(flow/"flow.py"))
    F["schedule"] = bind(F["schedule"], PROFILE=tuple(ROUTES))
    F["trace"] = bind(F["trace"], roles=bind(F["roles"], ROUTES=ROUTES))
    return F


def run(root, compare, flow, originals, driver, output, cpus):
    F = loaded(flow)
    need, pin, digest = (F[k] for k in ("need","pin","digest"))
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolation")
    need(all(p.resolve()==p for p in (root,compare,flow,originals,driver,output)) and
         not any(output.is_relative_to(p) for p in (root,compare,flow,originals)), "paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools = output/"bin"
    tools.mkdir(mode=0o700)
    meta = json.loads(pin(originals/"build.json", BUILD))
    images = meta["images"]
    pin(driver,meta["driver"])
    pin(compare/"measure_records.py", F["BUILD"]["MEASURE"])
    comp = runpy.run_path(str(compare/"measure_records.py"))
    comp["validate"](root)
    exp = root/"experiments"
    producer = exp/"hia_workspace_frontend/producer.py"
    pin(producer,F["PRODUCER"])
    f = runpy.run_path(str(producer))
    m = runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM,m["time_limit"])
    for key, row in images.items():
        pin(originals/key,row["sha256"])
        shutil.copyfile(originals/key,tools/key)
        (tools/key).chmod(0o500)
    for key, (source,image) in PINS.items():
        generate = subprocess.run([sys.executable,"-I","-B",HERE/"reader.py",root,key],
                                  cwd=output,timeout=45,capture_output=True,check=True)
        need(not generate.stderr and digest(generate.stdout)==source,"source "+key)
        (output/(key+".hepta")).write_bytes(generate.stdout)
        built = subprocess.run([driver],input=generate.stdout,cwd=output,env=m["ENV"],
                               timeout=30,capture_output=True,check=True)
        need(not built.stderr and digest(built.stdout)==image,"build "+key)
        (tools/key).write_bytes(built.stdout)
        (tools/key).chmod(0o500)
        images[key] = m["binary_info"](tools/key)
    initial, pair = os.sched_getaffinity(0),set(cpus)
    need(len(pair)==2 and pair<initial, "pair")
    siblings=[Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
              for k in sorted(pair)]
    need(len(set(siblings))==2,"physical cores")

    def validate():
        need(all(m["binary_info"](tools/name)==item for name,item in images.items()), "executable drift")
        need(m["source_files"]()==meta["planner_sources"] and comp["local"]()==meta["record_sources"],"input drift")
        pin(driver,meta["driver"])
        pin(originals/"build.json",BUILD)
        comp["validate"](root)

    validate()
    checks=F["controls"](root,tools,comp,m,images)
    saved, inventory=F["reference"](root,tools,f,m,comp,images)
    frames=[(raw,ref) for _,_,_,requests in saved for stage,raw,ref in requests if stage==1]
    need(len(frames)==71, "reader coverage")
    for key in PINS:
        for raw,ref in frames:
            m["invoke"](tools/key,raw,ref)
        for raw in (b"",b"x",b"hia-asm.v1 hepta.hia.program.v9 test\nfn f0(\n"):
            m["invoke"](tools/key,raw,None)
    print("Matched all positive frames and controls",F["stamp"](),flush=True)
    result=dict(schema="hia.workspace.reader.v1",code=digest(Path(__file__).read_bytes()),
                author=digest((HERE/"reader.py").read_bytes()),flow=FLOW,build=BUILD,
                original=meta["head"],driver=meta["driver"],images=images,sources=PINS,
                routes=ROUTES,controls=checks,reader_frames=len(frames),reader_refusals=3,
                inventory=inventory,siblings=siblings,blocks=[],cpu=next(x.split(":",1)[1].strip() for x in
                Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")))
    for block, affinity in enumerate((initial,pair)):
        validate()
        os.sched_setaffinity(0,affinity)
        try:
            for item in saved:
                for key in ROUTES:
                    F["trace"](key,f,tools,images,item,m["ENV"])
            path = output/f"flow-{block}.csv"
            before,start = os.getloadavg(),F["stamp"]()
            print("Begin",block,start,flush=True)
            with path.open("x",newline="") as fp:
                writer=csv.writer(fp,lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn,rank,names in F["schedule"](block):
                    for pos,name in enumerate(names):
                        for row in F["trace"](name,f,tools,images,saved[rank],m["ENV"]):
                            writer.writerow((block,turn,rank,pos,name,*row))
            finish,after = F["stamp"](),os.getloadavg()
            need(os.sched_getaffinity(0)==affinity, "affinity changed")
            result["blocks"].append(dict(block=block,cpus=sorted(affinity),start=start,finish=finish,
                                         before=before,after=after,sha256=digest(path.read_bytes())))
            print("Passed",block,finish,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        validate()
    (output/"reader.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","driver","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
