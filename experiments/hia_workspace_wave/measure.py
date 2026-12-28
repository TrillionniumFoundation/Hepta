"""Compare four matched pairs of routes with one versus four parts per writer process."""
import argparse
import csv
import json
import os
from pathlib import Path
import random
import runpy
import sys

HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/"build.py"))
B,F,M,N,W,pin,need,digest=(D[k] for k in ("B","F","M","N","W","pin","need","digest"))
BASES=("regular","direct","rust","cpp")
ROUTES={k:("plan_fused",k,"lanes_short","writer_opt") for k in D["READERS"]}
ROUTES.update({k:B["ROUTES"][k] for k in ("rust","cpp")})
for key in BASES:
    writer="wave_"+key if key in ("rust","cpp") else "wave"
    ROUTES[key+"_four"]=(*ROUTES[key][:3],writer)
CHECKS={"valid_ok":77,"cap_ok":2,"cap_refused":1,"short_refused":4,
        "header_refused":18,"byte_refused":7,"late_ok":1,"late_refused":1}


def validate(doc):
    inventory,flow=N["validate"](doc["previous"])
    need(doc["schema"]=="hia.workspace.grouped-build.v1" and doc["code"]==D["sources"](),"code")
    need(doc["readers"]=={k:list(v) for k,v in D["READERS"].items()} and doc["writer"]==D["HIA"]
         and doc["native"]==D["NATIVE"] and doc["twice"]==["rust","cpp"],"sources")
    need(doc["checks"]==dict(counts=CHECKS,
         transcript="09a0da1a025758fa4239ee21b651449649e56ca3a63633ab4ca2b6c19a81c508"),"controls")
    images=doc["images"]
    need(len({v["sha256"] for v in images.values()})==len(images)==25 and
         all(v["static_exec"] and v["bytes"]>0 for v in images.values()),"binary set")
    need(all(images[k]==v for k,v in doc["previous"]["images"].items()),"original tools")
    need(all(images[k]["sha256"]==v[1] for k,v in D["READERS"].items()),"readers")
    need(images["wave"]["sha256"]==D["OPT"] and images["wave_seed"]["sha256"]==D["SEED"]
         and {"wave_rust","wave_cpp"}<=images.keys(),"writer binaries")
    return inventory,flow


def schedule(block):
    rng=random.Random(115992+block)
    for turn in range(8):
        ranks=list(range(62))
        rng.shuffle(ranks)
        for rank in ranks:
            names=[tuple(ROUTES)[(turn+rank+block+i)%8] for i in (0,1,7,2,6,3,5,4)]
            yield turn,rank,names


def observer(original,grouped):
    logical=[row for row in original[3] if row[0]==3]
    roles=M["bind"](F["roles"],ROUTES=ROUTES)

    def commands(producer,key,tools,images,send):
        if key not in BASES:
            send=W["transport"](send,tools/ROUTES[key][3],logical)
        return roles(producer,key,tools,images,send)

    trace=M["bind"](F["trace"],roles=commands)

    def run(key,producer,tools,images,env):
        item=original if key in BASES else grouped
        return trace(key,producer,tools,images,item,env)
    return run


def measure(root,build,out,cpus):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(not any(out.is_relative_to(p) for p in (root,build,HERE.parent)),"private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    raw=(build/"build.json").read_bytes()
    meta=json.loads(raw)
    inventory,flow=validate(meta)
    comp,m,producer=B["modules"](root,flow)
    tools,images=build/"bin",meta["images"]
    source=digest(Path(__file__).read_bytes())

    def verify():
        validate(meta)
        pin(build/"build.json",digest(raw))
        pin(Path(__file__),source)
        need(all(m["binary_info"](tools/k)==v for k,v in images.items()),"binary drift")
        comp["validate"](root)

    verify()
    samples,observed=F["reference"](root,tools,producer,m,comp,images)
    need(observed==inventory,"stock producer inputs and replies")
    trials,groups=[],[]
    for rank,sample in enumerate(samples):
        grouped=W["combine"](sample)
        for stage,request,answer in grouped[3]:
            if stage!=3:
                continue
            groups.append([rank,len(request),len(answer),digest(request),digest(answer)])
            for key in ("wave_seed","wave","wave_rust","wave_cpp"):
                need(producer["command"](tools/key,images[key]["sha256"],request)==answer,"four-part bytes")
        trials.append(observer(sample,grouped))
    need(len(groups)==64,"writer frame count")
    print("Writer ranges",len(groups),flush=True)
    initial,pair=os.sched_getaffinity(0),set(cpus)
    topology,siblings=M["topology"](pair)
    need(topology=="sysfs" and len(pair)==len(set(siblings))==2 and pair<initial,"CPU pair")
    info=dict(schema="hia.workspace.grouped-pairs.v1",code=source,build=digest(raw),routes=ROUTES,
              groups=groups,siblings=siblings,blocks=[],cpu=next(v.split(":",1)[1].strip()
              for v in Path("/proc/cpuinfo").read_text().splitlines() if v.startswith("model name")))
    for block,mask in enumerate((initial,pair)):
        verify()
        os.sched_setaffinity(0,mask)
        try:
            for trial in trials:
                for key in ROUTES:
                    trial(key,producer,tools,images,m["ENV"])
            path=out/f"flow-{block}.csv"
            before,start=os.getloadavg(),F["stamp"]()
            print("Begin",block,start,before,flush=True)
            with path.open("x",newline="") as handle:
                writer=csv.writer(handle,lineterminator="\n")
                writer.writerow(F["COLUMNS"])
                for turn,rank,names in schedule(block):
                    for pos,name in enumerate(names):
                        for row in trials[rank](name,producer,tools,images,m["ENV"]):
                            writer.writerow((block,turn,rank,pos,name,*row))
            finish,after=F["stamp"](),os.getloadavg()
            need(os.sched_getaffinity(0)==mask,"affinity drift")
            info["blocks"].append(dict(block=block,cpus=sorted(mask),start=start,finish=finish,before=before,
                                       after=after,sha256=digest(path.read_bytes())))
            print("Passed",block,finish,after,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        verify()
    (out/"build.json").write_bytes(raw)
    (out/"pairs.json").write_text(json.dumps(info,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","build","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    args=p.parse_args()
    measure(args.root.resolve(),args.build.resolve(),args.out.resolve(),args.cpus)
