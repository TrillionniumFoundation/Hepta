"""Run the same 62-source producer with four HIA readers, Rust and C++."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/"build.py"))
N,B,F,M,pin,need,digest=(D[k] for k in ("N","B","F","M","pin","need","digest"))
ROUTES={k:("plan_fused",k,"lanes_short","writer_opt") for k in ("combined","fused","lines","direct")}
ROUTES.update({k:B["ROUTES"][k] for k in ("rust","cpp")})
bind=M["bind"]
schedule=bind(F["schedule"],PROFILE=tuple(ROUTES))
trace=bind(F["trace"],roles=bind(F["roles"],ROUTES=ROUTES))


def validate(doc):
    inventory,flow,prior=D["original"](doc["previous"])
    need(doc["schema"]=="hia.reader.direct-build.v1" and doc["reference"]==D["REPORT"]
         and doc["checks"]==D["CONTROL"] and doc["code"]==D["sources"](),"sources")
    need(doc["pins"]=={k:list(v) for k,v in D["PINS"].items()},"command pins")
    images=doc["images"]
    need(len({v["sha256"] for v in images.values()})==len(images)==25 and
         all(v["static_exec"] and v["bytes"]>0 for v in images.values()),"binary set")
    need(all(images[k]==v for k,v in doc["previous"]["images"].items()),"original commands")
    for key,(_source,seed,optimized) in D["PINS"].items():
        need(images[key]["sha256"]==optimized and images[key+"_seed"]["sha256"]==seed,"compiled readers")
    checks=doc["controls"]
    for key in ("syntax","limits"):
        need(checks[key]==doc["previous"]["readers"][key],key)
    need(checks["vm"]["transcript"]==M["CHECK"]["DIRTY"] and checks["dirty"]==prior["dirty"] and
         checks["extra"]["transcript"]==prior["extra"]["transcript"],"existing controls")
    need(sum(checks["lanes"]["counts"].values())==2355 and checks["lane_vm"]["cases"]==309,"new controls")
    return inventory,flow


def characterize(root,build,inventory):
    # Recreate the actual bounded slices via the pinned producer. This
    # attribution pass runs before warm-up, separately from measurement.
    src=root/"experiments/hia_workspace_frontend/producer.py"
    pin(src,F["PRODUCER"])
    p=runpy.run_path(str(src))
    tools=build/"bin"
    stats=Counter()
    for item in inventory:
        raw=pin(root/"examples/hia_bootstrap"/(item["name"]+".hepta"),item["source"])
        graph=p["command"](tools/"planner",p["PLANNER"],b"\x04"+raw)
        requests=[q for q in item["requests"] if q[0]==1]
        for (_,_,frame),(_,size,n,sha,out) in zip(p["slices"](raw,graph),requests,strict=True):
            need(len(frame)==size and digest(frame)==sha,"source slice")
            for key in ("fused_seed","lines_seed","direct_seed"):
                reply=p["command"](tools/key,D["PINS"][key[:-5]][1],frame)
                need(len(reply)==n and digest(reply)==out,"seed response")
            stats["frames"]+=1
            for line in frame.splitlines():
                stats["lines"]+=1
                if b" = " in line:
                    stats["assignments"]+=1
                    stats["two_space_v"]+=int(line.startswith(b"  v") and line[-1]>32 and len(line)>=8)
                    op=line.partition(b" = ")[2].partition(b"(")[0]
                    if op in (b"const",b"call",b"int.cast"):
                        stats[op.decode()]+=1
    need(stats["frames"]==71,"frame count")
    return dict(stats)


def run(root,build,out,cpus):
    doc=json.loads((build/"build.json").read_bytes())
    inventory,_flow=validate(doc)
    profile=characterize(root,build,inventory)
    print("Frame profile",profile,flush=True)
    # Retain the original timers, full stock reference, image checks and
    # CPU affinity blocks. The original flow schedule balances six routes.
    execute=bind(N["run"],ROUTES=ROUTES,validate=validate,schedule=schedule,trace=trace,__file__=__file__)
    execute(root,build,out,cpus)
    pairs=json.loads((out/"pairs.json").read_bytes())
    pairs.update(schema="hia.reader.direct-pairs.v1",profile=profile,routes=ROUTES)
    (out/"pairs.json").write_text(json.dumps(pairs,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("root","build","out"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--cpus",type=int,nargs=2,required=True)
    args=parser.parse_args()
    run(args.root.resolve(),args.build.resolve(),args.out.resolve(),args.cpus)
