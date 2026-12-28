"""Interleave eight complete workspace routes and ten isolated readers."""
import argparse
import csv
import json
import os
from pathlib import Path
import random
import resource
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/"build.py"))
A,M,B,F,need,pin,digest=(D[k] for k in ("A","M","B","F","need","pin","digest"))
bind=M["M"]["bind"]
PINS=D["PINS"]
READERS=("regular","direct",*PINS,"listed_seed","reader_rust","reader_cpp")
ROUTES={"paren":("plan_fused","paren","lanes_short","writer_opt")}
for name in ("regular","direct","paren","paired","listed"):
    ROUTES[name+"_four"]=("plan_fused",name,"lanes_short","wave")
for lang in ("rust","cpp"):
    ROUTES[lang+"_four"]=M["ROUTES"][lang+"_four"]
BASES=("paren",)
schedule=bind(M["schedule"],ROUTES=ROUTES)
observer=bind(M["observer"],ROUTES=ROUTES,BASES=BASES)
manifest=bind(A["validate"],HERE=HERE,ROUTES=ROUTES)


def validate(doc):
    inventory,flow=M["validate"](doc["base"])
    need(doc["schema"]=="hia.workspace.listed-build.v1" and doc["code"]==D["sources"](),"driver")
    need(doc["sources"]=={k:list(v) for k,v in PINS.items()} and doc["readers"]==list(READERS),"sources")
    checks=doc["checks"]
    need(checks["paths"]==["reader","paren","paired","digits","types","listed","listed_seed"],"differential")
    for key,v in doc["base"]["previous"]["readers"].items():
        need(v==checks[key],key)
    prior=json.loads((D["PRIOR"]/"edges.json").read_bytes())
    need(checks["edges"]==prior["process"] and checks["vm"]==prior["vm"],"original edges and dirty VM")
    for key,count in (("boundary",1484),("partial",352)):
        need(sum(checks[key]["counts"].values())==count and len(bytes.fromhex(checks[key]["transcript"]))==32,
             "extra controls")
    images=doc["images"]
    need(len(images)==len(set(v["sha256"] for v in images.values()))==31 and
         all(v["static_exec"] and v["bytes"]>0 for v in images.values()),"independent commands")
    need(all(images[k]==v for k,v in doc["base"]["images"].items()),"previous commands")
    need(all(images[k]["sha256"]==v[1] for k,v in PINS.items()) and
         images["listed_seed"]["sha256"]==D["SEED"],"candidate identities")
    return inventory,flow


# Keep the exact original source inventory, stock producer, command and
# complete reply checks. Bind only the route set, manifests and observer.
workspace=bind(M["measure"],__file__=__file__,HERE=HERE,validate=validate,observer=observer,
               schedule=schedule,ROUTES=ROUTES)


def isolated_order(block):
    rng=random.Random(295031+block)
    for turn in range(10):
        ranks=list(range(71))
        rng.shuffle(ranks)
        for rank in ranks:
            for pos,offset in enumerate((0,1,9,2,8,3,7,4,6,5)):
                yield turn,rank,pos,READERS[(turn+rank+block+offset)%10]


def isolated(root,build,out):
    raw=(out/"pairs.json").read_bytes()
    pairs=json.loads(raw)
    meta=json.loads(pin(out/"build.json",pairs["build"]))
    inventory,flow=validate(meta)
    manifest(pairs,inventory)
    tools,images=build/"bin",meta["images"]
    comp,m,producer=B["modules"](root,flow)
    samples,observed=F["reference"](root,tools,producer,m,comp,images)
    need(observed==inventory,"same producer")
    frames=[(msg,reply) for item in samples for stage,msg,reply in item[3] if stage==1]
    need(len(frames)==71,"actual slices")
    folder=out/"isolated"
    folder.mkdir(mode=0o700)
    doc=dict(schema="hia.workspace.listed-slices.v1",pairs=digest(raw),readers=READERS,blocks=[])

    def once(key,rank):
        msg,reply=frames[rank]
        before=resource.getrusage(resource.RUSAGE_CHILDREN)
        start=time.perf_counter_ns()
        run=subprocess.run([tools/key],input=msg,capture_output=True,env=m["ENV"],cwd=tools,timeout=15)
        elapsed=time.perf_counter_ns()-start
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        need((run.returncode,run.stdout,run.stderr)==(0,reply,b""),"isolated reply")
        return F["delta"](elapsed,before,after)

    def verify():
        validate(meta)
        manifest(pairs,inventory)
        pin(build/"build.json",pairs["build"])
        need(all(m["binary_info"](tools/k)==v for k,v in images.items()),"image drift")
        comp["validate"](root)

    initial=os.sched_getaffinity(0)
    need(sorted(initial)==pairs["blocks"][0]["cpus"],"same available CPUs")
    for block,base in enumerate(pairs["blocks"]):
        verify()
        cpus=base["cpus"]
        os.sched_setaffinity(0,cpus)
        try:
            for rank in range(71):
                for key in READERS:
                    once(key,rank)
            path=folder/f"flow-{block}.csv"
            before,start=os.getloadavg(),F["stamp"]()
            with path.open("x",newline="") as handle:
                writer=csv.writer(handle,lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn,rank,pos,key in isolated_order(block):
                    writer.writerow((block,turn,rank,pos,key,1,0,*once(key,rank)))
            finish,after=F["stamp"](),os.getloadavg()
            need(sorted(os.sched_getaffinity(0))==cpus,"CPU drift")
            doc["blocks"].append(dict(block=block,cpus=cpus,before=before,after=after,start=start,
                                      finish=finish,sha256=digest(path.read_bytes())))
            print("Passed isolated",block,finish,after,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        verify()
    (folder/"pairs.json").write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","build","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    args=p.parse_args()
    paths=[getattr(args,k).resolve() for k in ("root","build","out")]
    workspace(*paths,args.cpus)
    isolated(*paths)
