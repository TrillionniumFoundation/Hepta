"""Measure four-command HIA, Rust and C++ workspace pipelines with balanced mixed-route controls."""
import argparse
from contextlib import redirect_stdout
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import subprocess
import sys
from types import FunctionType


HERE=Path(__file__).resolve().parent
FLOWS="d8da4d522c8fa682d1dec363db98e84a2c0da7c808ca5b771ba42285f6dde5c1"
BUILDER="0130cdae27fcfa9281d060e74dc025b638ecde9e58b453d478ca4f1c2963f284"
BUILD="38dbb65764793849bc1f855ee0a66d30f6cad9027cfbd6ae2b22e4fdecc343b3"
FULL="8bf39ef25056601c89e2c250be6a74b7a37744fe5b1478e82fbe131ff561e5d4"
ROUTES={
    "stock":("planner","reader","hia","writer"),
    "hia":("plan_fused","full","lanes_short","writer_opt"),
    "rust_shared":("plan_rust","full","rust","writer_opt"),
    "cpp_shared":("plan_cpp","full","cpp","writer_opt"),
    "rust":("plan_rust","reader_rust","rust","writer_rust"),
    "cpp":("plan_cpp","reader_cpp","cpp","writer_cpp"),
}
FILES=("measure.py","readers.py","support.cpp","support.rs","writer.cpp","writer.rs")


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(path,expected):
    data=path.read_bytes()
    need(digest(data)==expected,"changed "+path.name)
    return data


def sources():
    return {key:digest((HERE/key).read_bytes()) for key in FILES}


def bind(fn,**values):
    return FunctionType(fn.__code__,dict(fn.__globals__,**values))


def instance(flow):
    pin(flow/"flow.py",FLOWS)
    pin(flow/"build.py",BUILDER)
    f=runpy.run_path(str(flow/"flow.py"))
    f["schedule"]=bind(f["schedule"],PROFILE=tuple(ROUTES))
    f["trace"]=bind(f["trace"],roles=bind(f["roles"],ROUTES=ROUTES))
    return f


def build(root,previous,scan,originals,driver,output,meta,m):
    tools=output/"bin"
    tools.mkdir(mode=0o700)
    for label,row in meta["images"].items():
        pin(originals/label,row["sha256"])
        shutil.copyfile(originals/label,tools/label)
        (tools/label).chmod(0o500)
    versions={name:subprocess.check_output([cc,"--version"],text=True).splitlines()[0]
              for name,cc in (("rust","rustc"),("cpp","g++"))}
    need(versions==meta["versions"] and m["FLAGS"]==meta["flags"],"compiler options")
    code=runpy.run_path(str(HERE/"readers.py"))
    subprocess.run([sys.executable,"-I","-B",HERE/"readers.py","--root",root,"--previous",previous,
                    "--scan",scan,"--output",output],cwd=output,timeout=45,check=True)
    source=pin(scan/"full.hepta",code["FULL"])
    pin(driver,meta["driver"])
    hia=subprocess.run([driver],input=source,cwd=output,env=m["ENV"],capture_output=True,timeout=30,check=True)
    need(not hia.stderr and digest(hia.stdout)==FULL,"full HIA reader")
    (tools/"full").write_bytes(hia.stdout)
    (tools/"full").chmod(0o500)
    new={"full.hepta":code["FULL"]}
    for name,cc,ext in (("cpp","g++","cpp"),("rust","rustc","rs")):
        shutil.copyfile(HERE/("writer."+ext),output/("writer."+ext))
        for part in ("reader","writer"):
            label=part+"_"+name
            src=part+"."+ext
            new[src]=digest((output/src).read_bytes())
            subprocess.run([cc,*m["FLAGS"][name],src,"-o",tools/label],cwd=output,timeout=120,check=True)
            (tools/label).chmod(0o500)
            print(label,digest((tools/label).read_bytes()),flush=True)
    images={p.name:m["binary_info"](p) for p in tools.iterdir()}
    need(all(images[name]==row for name,row in meta["images"].items()),"baseline executables")
    need(len({v["sha256"] for v in images.values()})==len(images),"duplicate binaries")
    return tools,images,new


def control(root,tools,images,F,m,comp):
    cases=F["controls"](root,tools,comp,m,images)
    writers=runpy.run_path(str(root/"experiments/hia_workspace_writer/controls.py"))
    for name in ("rust","cpp"):
        label="writer_"+name
        # Run the same producer oracle, pinning only the executable under test.
        state=writers["invoke"].__globals__
        original=state["WRITER"]
        buf=io.StringIO()
        try:
            state["WRITER"]=images[label]["sha256"]
            with redirect_stdout(buf):
                writers["check"](tools/label)
        finally:
            state["WRITER"]=original
        expected=dict(cases["writer"]["writer"],writer=images[label]["sha256"])
        need(json.loads(buf.getvalue())==expected,"native writer controls")
        cases["writer"][label]=expected
        for raw in (b"",b"x",b"hia-asm.v1 hepta.hia.program.v9 test\nfn f0(\n"):
            m["invoke"](tools/("reader_"+name),raw,None)
    return cases


def run(root,compare,flow,originals,previous,scan,driver,output,cpus):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(all(p.resolve()==p for p in (root,compare,flow,originals,previous,scan,driver,output))
         and not any(output.is_relative_to(p) for p in (root,compare,flow,originals,previous,scan)), "paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    F=instance(flow)
    meta=json.loads(pin(originals/"build.json",BUILD))
    code=sources()
    pin(compare/"measure_records.py",F["BUILD"]["MEASURE"])
    comp=runpy.run_path(str(compare/"measure_records.py"))
    comp["validate"](root)
    exp=root/"experiments"
    producer=exp/"hia_workspace_frontend/producer.py"
    pin(producer,F["PRODUCER"])
    f=runpy.run_path(str(producer))
    m=runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM,m["time_limit"])
    tools,images,new=build(root,previous,scan,originals,driver,output,meta,m)
    initial,pair=os.sched_getaffinity(0),set(cpus)
    need(len(pair)==2 and pair<initial,"two physical cores")
    siblings=[Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
              for k in sorted(pair)]
    need(len(set(siblings))==2,"physical cores")

    def validate():
        need(all(m["binary_info"](tools/name)==row for name,row in images.items()),"executable changes")
        need(sources()==code and m["source_files"]()==meta["planner_sources"] and
             comp["local"]()==meta["record_sources"],"source changes")
        pin(originals/"build.json",BUILD)
        pin(driver,meta["driver"])
        for key,value in new.items():
            pin((scan if key=="full.hepta" else output)/key,value)
        comp["validate"](root)

    validate()
    cases=control(root,tools,images,F,m,comp)
    print("Passed controls",F["stamp"](),flush=True)
    saved,inventory=F["reference"](root,tools,f,m,comp,images)
    checks=0
    for item in saved:
        for stage,raw,expected in item[-1]:
            if stage in (1,3):
                for name in ("rust","cpp"):
                    m["invoke"](tools/ROUTES[name][stage],raw,expected)
                checks+=1
    need(checks==327,"reader and writer requests")
    print("Native frame comparison",checks,F["stamp"](),flush=True)
    result=dict(schema="hia.workspace.native.v1",code=code,flow=FLOWS,build=BUILD,head=meta["head"],
                tree=meta["tree"],driver=meta["driver"],images=images,generated=new,routes=ROUTES,
                controls=cases,frames_before_measurement=checks,inventory=inventory,siblings=siblings,
                blocks=[],cpu=next(x.split(":",1)[1].strip() for x in
                Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")))
    for block,affinity in enumerate((initial,pair)):
        validate()
        os.sched_setaffinity(0,affinity)
        try:
            for item in saved:
                for name in ROUTES:
                    F["trace"](name,f,tools,images,item,m["ENV"])
            path=output/f"flow-{block}.csv"
            start,before=F["stamp"](),os.getloadavg()
            print("Begin",block,start,flush=True)
            with path.open("x",newline="") as fp:
                writer=csv.writer(fp,lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn,rank,names in F["schedule"](block):
                    for pos,name in enumerate(names):
                        for row in F["trace"](name,f,tools,images,saved[rank],m["ENV"]):
                            writer.writerow((block,turn,rank,pos,name,*row))
            finish,after=F["stamp"](),os.getloadavg()
            need(os.sched_getaffinity(0)==affinity,"affinity changed")
            result["blocks"].append(dict(block=block,cpus=sorted(affinity),start=start,finish=finish,
                                         before=before,after=after,sha256=digest(path.read_bytes())))
            print("Passed",block,finish,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        validate()
    (output/"native.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","previous","scan","driver","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
