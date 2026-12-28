"""Recompute the 74-source comparison with fixed symbols and two timing regimes."""
from argparse import ArgumentParser
from base64 import b64decode
from itertools import product
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixture import HERE,BOUNDS,require,digest,recipe,body,REPEAT
from inspect_link import inspect

NAMES=("hia_cursor","cpp_decimal","rust_decimal","hia_stream","hia_decimal","hia_bound")
ORDER=(0,1,5,2,4,3)


def paired(blocks,name,idx):
    values=[[b[NAMES[0]][idx]/b[name][idx] for b in group] for group in blocks]
    process=[median(row) for row in values]
    draws=sorted(median(sample) for sample in product(process,repeat=6))
    cut=len(draws)//40
    return dict(median=median(process),interval95=[draws[cut],draws[-1-cut]],
                slower_blocks=sum(q>1 for p in values for q in p),process=process)


def independently(runs,report):
    blocks=[]
    for run in runs:
        proc=[]
        require(len(run["records"])==78 and run["repeat"]==REPEAT,"incomplete record")
        for i in range(13):
            count=1 if i<=6 else REPEAT
            block={}
            for j,k in enumerate(ORDER):
                phase,slot,name,wall,cpu,total=run["records"][6*i+j]
                require((phase,slot)==(i-1,j) and name==NAMES[(k+run["rotation"]+max(0,i-1))%6],
                        "wrong position")
                require(total==count*11357 and min(wall,cpu)>0,"wrong workload or time")
                block[name]=(wall/count,cpu/count)
            proc.append(block)
        blocks.append(proc)
    results={}
    for phase,start,end in (("first",0,1),("warm",1,7),("repeat",7,13)):
        current=[p[start:end] for p in blocks]
        stats={}
        for name in NAMES:
            data={}
            for i,metric in enumerate(("wall","thread")):
                original=report["measurements"][phase+"_"+metric][name]
                paired_data=paired(current,name,i)
                ns=median(median(b[name][i] for b in p) for p in current)
                require(paired_data["median"]==original["hia_time_over"] and ns/1e6==original["ms"]
                        and paired_data["process"]==original["process_ratios"] and
                        paired_data["slower_blocks"]==original["slower_blocks"],"independent ratio mismatch")
                data[metric]=dict(paired_data,ns_per_sweep=ns)
            stats[name]=data
        results[phase]=stats
    return results


def check(tmp,kit,repo,root,image):
    files,data,pins=recipe(kit,repo,tmp)
    ref=json.loads((HERE/"results/kit.json").read_bytes())
    require(pins=={k:v for k,v in ref.items() if k not in ("bytes","sha256")},"kit drift")
    for key,raw in files.items():
        (tmp/key).write_bytes(raw)
    def load(key):
        return json.loads((root/(key+".json")).read_bytes())
    build,inputs,report=map(load,("build","inputs","summary"))
    previous=json.loads((BOUNDS/"results/bounds-411-1/build.json").read_bytes())
    heldout=pins["corpus"]
    require(inputs==dict(revision=heldout["revision"],stream_sha256=heldout["stream_sha256"],files=74,
            tokens=heldout["tokens"],bytes=heldout["bytes"],file_sha256=digest(data),file_bytes=len(data)),"inputs")
    require(build["abi"]=="arm64-v8a" and build["api"]==26 and build["negative_mutations"]==5 and
            build["minimum_load_alignment"]>=16384 and build["bundle_sha256"]==digest(files["objects.json"]),"wrong build")
    for key in ("api","abi","commands","compiler","ndk","core_sha256","source_sha256","bundle_sha256"):
        require(build[key]==previous[key],"build drift in "+key)
    require(build["sources"]=={k:digest(files[k]) for k in previous["sources"]},"source drift")
    require(set(build["linked"])==set(NAMES) and len({k["offset"] for k in build["linked"].values()})==6,"alias")
    for name,row in build["linked"].items():
        require(all(row[field]==previous["linked"][name][field] for field in ("sha256","bytes")),"body changed")
    for name,item in json.loads(files["objects.json"])["objects"].items():
        text=body(b64decode(item["elf"],validate=True),name)
        require(digest(text)==build["linked"][name]["sha256"],"wrong object")
    if image:
        _,_,symbols=inspect(image,build)
        require(set(symbols)==set(NAMES),"incorrect symbols")
        for name,(addr,code) in symbols.items():
            require(digest(code)==previous["linked"][name]["sha256"],"prior symbol changed")
    order=report["rotations"]
    require(sorted(order)==list(range(6)),"incomplete rotations")
    paths=[root/f"run-{k}.json" for k in order]
    runs=[json.loads(p.read_bytes()) for p in paths]
    require([run["rotation"] for run in runs]==order,"order")
    script="""import json,sys
from copy import deepcopy
sys.path.insert(0,sys.argv[1])
from analyze import fixtures,summarize
fixtures()
runs=json.load(sys.stdin)
for key in ("count","burst","position","crc","pid","repeat","extra","missing"):
    rows=deepcopy(runs)
    if key=="count": rows[0]["records"][4][5]+=1
    if key=="burst": rows[0]["records"][43][5]=rows[0]["records"][0][5]
    if key=="position": rows[2]["records"][43][2]=rows[2]["records"][42][2]
    if key=="crc": rows[4]["rows_crc32"]="0"*8
    if key=="pid": rows[3]["pid"]=rows[2]["pid"]
    if key=="repeat": rows[0]["repeat"]-=1
    if key=="extra": rows[1]["records"].append(rows[1]["records"][-1])
    if key=="missing": rows[1]["records"].pop()
    try: summarize(rows)
    except ValueError: continue
    raise ValueError("changed record accepted: "+key)
print(json.dumps(summarize(runs)))
"""
    fresh=json.loads(subprocess.check_output([sys.executable,"-I","-B","-c",script,tmp],input=json.dumps(runs).encode()))
    fresh.update(stdout_sha256=[digest(p.read_bytes()) for p in paths],
                 elf={k:build[k] for k in ("sha256","bytes","linked","minimum_load_alignment")})
    require(fresh==report,"summary drift")
    return dict(negative=8,order=order,measurements=independently(runs,report),image_sha256=build["sha256"],
                previous_image_sha256=previous["sha256"],linked_exact_match=6,inspected_as_data=bool(image),
                summary_sha256=digest((root/"summary.json").read_bytes()),observations=6*78)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--kit",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--image",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp),args.kit,args.hepta,args.root,args.image),sort_keys=True,indent=2))
