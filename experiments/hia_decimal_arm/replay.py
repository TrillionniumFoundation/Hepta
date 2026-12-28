"""Reconstruct the matched phone summary and process-paired ratios from frozen records."""
from argparse import ArgumentParser
from copy import deepcopy
from itertools import product
from pathlib import Path
from statistics import median
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import parts,digest,require,SOURCES
from manifest import CORE,SOURCE,body
from pack import BYTE_COUNT,TOKENS,STREAM,REV


def ratios(rows,num,den,index):
    values=[[block[num][index]/block[den][index] for block in proc[1:]] for proc in rows]
    centers=[median(v) for v in values]
    require(len(centers)==6 and all(len(v)==6 for v in values),"incomplete pairs")
    draws=sorted(median(group) for group in product(centers,repeat=6))
    cut=len(draws)//40
    return {"median":median(centers),"process_medians":centers,"bootstrap95":[draws[cut],draws[-1-cut]],
            "slower_blocks":sum(x>1 for v in values for x in v)}


def checked(build,inputs,summary,parts,manifest,names):
    require(build["abi"]=="arm64-v8a" and build["api"]==26 and build["negative_mutations"]==4 and
            build["minimum_load_alignment"]>=16384 and build["source_sha256"]==SOURCE and
            build["core_sha256"]==CORE and build["bundle_sha256"]==digest(parts["objects.json"]),"wrong build")
    keys=SOURCES
    require(build["sources"]=={k:digest(parts[k]) for k in keys},"source drift")
    require(build["linked"].keys()==set(names) and len({k["offset"] for k in build["linked"].values()})==6,"alias")
    require(summary["elf"]=={k:build[k] for k in ("sha256","bytes","linked","minimum_load_alignment")},"wrong ELF")
    for key,record in manifest["objects"].items():
        from base64 import b64decode
        data=body(b64decode(record["elf"],validate=True),key)
        linked=build["linked"][key]
        require(digest(data)==record["text_sha256"]==linked["sha256"] and len(data)==linked["bytes"],"wrong body")
    require(inputs["revision"]==REV and inputs["stream_sha256"]==STREAM and inputs["bytes"]==BYTE_COUNT
            and inputs["tokens"]==TOKENS and inputs["files"]==411,"input changed")


def replay(tmp,root,objects,repo):
    files=parts(objects,repo)
    pins=json.loads((HERE/"results/kit.json").read_bytes())["files"]
    require({k:digest(v) for k,v in files.items()}==pins,"different package")
    for key,raw in files.items():
        (tmp/key).write_bytes(raw)
    def load(key):
        return json.loads((root/key).read_bytes())
    build,inputs,summary=map(load,("build.json","inputs.json","summary.json"))
    rotations=summary["rotations"]
    require(sorted(rotations)==list(range(6)),"bad rotations")
    paths=[root/f"run-{i}.json" for i in rotations]
    runs=[json.loads(f.read_bytes()) for f in paths]
    require([r["rotation"] for r in runs]==rotations,"wrong file order")
    manifest=json.loads(objects)
    # Use an isolated interpreter to separate preceding and current kit modules.
    code="""import sys,json
sys.path.insert(0,sys.argv[1])
from analyze import check, summarize, NAMES
from build import fixtures
from copy import deepcopy
fixtures()
runs=json.load(sys.stdin)
negative=[]
for case in ("changed_sum","reused_process","changed_outputs","changed_crc","repeated_slot"):
    fake=deepcopy(runs)
    if case=="changed_sum":
        fake[5]["records"][40][-1]^=1
    elif case=="reused_process":
        fake[0]["pid"]=fake[1]["pid"]
    elif case=="changed_outputs":
        fake[3]["output_bytes"]+=1
    elif case=="changed_crc":
        fake[4]["rows_crc32"]="00000000"
    else:
        fake[1]["records"][1][2]=fake[1]["records"][0][2]
    try:
        summarize(fake)
    except ValueError:
        negative.append(case)
    else:
        raise ValueError("changed measurement admitted")
print(json.dumps([NAMES, summarize(runs), [check(r) for r in runs], negative]))
"""
    result=subprocess.check_output([sys.executable,"-I","-B","-c",code,str(tmp)],input=json.dumps(runs).encode())
    names,computed,blocks,negative=json.loads(result)
    require(computed["complete_rotation_cycles"],"incomplete cycle")
    require(dict(computed,elf=summary["elf"],stdout_sha256=[digest(p.read_bytes()) for p in paths])==summary,
            "wrong measurement summary")
    checked(build,inputs,summary,files,manifest,names)
    changed=deepcopy(build)
    changed["linked"]["hia_decimal"]["sha256"]="0"*64
    altered=dict(summary,elf=dict(summary["elf"],linked=changed["linked"]))
    try:
        checked(changed,inputs,altered,files,manifest,names)
    except ValueError:
        negative.append("changed_decimal")
    else:
        raise ValueError("changed code admitted")
    paired={}
    for a in ("hia_decimal","hia_stock"):
        for b in names:
            if b!=a:
                paired[a+"_over_"+b]={kind:ratios(blocks,a,b,i) for i,kind in enumerate(("wall","thread"))}
    first={k:v["ms"] for k,v in summary["measurements"]["first_wall"].items()}
    warm={k:v["ms"] for k,v in summary["measurements"]["warm_wall"].items()}
    return dict(observations=252,warm_blocks=36,processes=6,paired=paired,first_ms=first,warm_ms=warm,
                prepare_ms=summary["prepare_ms"],load_ms=summary["load_ms"],
                negative=negative,image_sha256=build["sha256"],summary_sha256=digest((root/"summary.json").read_bytes()))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--objects",type=Path,required=True)
    p.add_argument("--root",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(replay(Path(tmp),args.root,args.objects.read_bytes(),args.hepta),sort_keys=True,indent=2))
