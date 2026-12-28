"""Reconcile matched device outputs against the pinned kit and compute within-block ratios."""
from argparse import ArgumentParser
from copy import deepcopy
from itertools import product
from pathlib import Path
from statistics import median
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import files,digest,require


def paired(rows,num,den,index):
    ratios=[[block[num][index]/block[den][index] for block in process[1:]] for process in rows]
    centers=[median(p) for p in ratios]
    require(len(centers)==6 and all(len(p)==6 for p in ratios),"incomplete paired blocks")
    draws=sorted(median(row) for row in product(centers,repeat=6))
    cut=len(draws)//40
    return {"median":median(centers),"process_medians":centers,"bootstrap95":[draws[cut],draws[-1-cut]],
            "slower_blocks":sum(x>1 for p in ratios for x in p)}


def check_build(build,inputs,summary,pins):
    import analyze
    import images
    import pack
    from build import fixtures
    require(build["abi"]=="arm64-v8a" and build["api"]==26 and build["bundle_sha256"]==pins["objects.json"]
            and build["source_sha256"]==images.SOURCE and build["core_sha256"]==images.CORE and
            build["minimum_load_alignment"]>=16384 and build["negative_mutations"]==4,"wrong build")
    require(build["sources"]=={k:pins[k] for k in ("runner.c","controls.cc","cpp_table.cc",
                             "rust_table.rs","rust_swar.rs","adapters.ll","counter.ld")},"source drift")
    require(build["commands"][1]==["clang++","--target=aarch64-linux-android26","-O3","-march=armv8-a",
            "-fPIE","-fno-lto","-std=c++17","-fno-exceptions","-fno-rtti","-c","cpp_table.cc","-o","table.o"],
            "C++ table command")
    require(summary["elf"]=={k:build[k] for k in ("sha256","bytes","linked","minimum_load_alignment")} and
            set(build["linked"])==set(analyze.NAMES),"ELF report drift")
    for key,raw in fixtures().items():
        symbol=images.body(raw,key)
        linked=build["linked"][key]
        require(len(symbol)==linked["bytes"] and digest(symbol)==linked["sha256"],"changed linked "+key)
    require(inputs["files"]==411 and inputs["revision"]==pack.REV and inputs["bytes"]==pack.BYTE_COUNT
            and inputs["tokens"]==pack.TOKENS and inputs["stream_sha256"]==pack.STREAM,"inputs changed")
    require(len({v["offset"] for v in build["linked"].values()})==6,"aliased entries")


def replay(tmp,root,objects):
    parts=files(objects)
    pins=json.loads((HERE/"results/kit.json").read_bytes())["files"]
    require({k:digest(v) for k,v in parts.items()}==pins,"different kit")
    for key,data in parts.items():
        (tmp/key).write_bytes(data)
    sys.path.insert(0,str(tmp))
    import analyze
    def load(key):
        return json.loads((root/key).read_bytes())
    build,inputs,summary=map(load,("build.json","inputs.json","summary.json"))
    paths=[root/f"run-{i}.json" for i in range(6)]
    runs=[json.loads(p.read_bytes()) for p in paths]
    check_build(build,inputs,summary,pins)
    computed=analyze.summarize(runs)
    require(computed["numerator"]=="hia_table" and computed["complete_rotation_cycles"] and
            sorted(computed["rotations"])==list(range(6)),"bad rotations")
    require(dict(computed,elf=summary["elf"],stdout_sha256=[digest(p.read_bytes()) for p in paths])==summary,
            "summary mismatch")
    negative=[]
    for label in ("changed_sum","same_process","same_slot","changed_build"):
        altered=deepcopy(runs)
        try:
            if label=="changed_sum":
                altered[5]["records"][41][5]^=1
            elif label=="same_process":
                altered[2]["pid"]=altered[4]["pid"]
            elif label=="same_slot":
                altered[0]["records"][2][2]=altered[0]["records"][1][2]
            else:
                changed=deepcopy(build)
                changed["linked"]["rust_table"]["sha256"]="0"*64
                changed_summary=dict(summary,elf=dict(summary["elf"],linked=changed["linked"]))
                check_build(changed,inputs,changed_summary,pins)
            analyze.summarize(altered)
        except ValueError:
            negative.append(label)
            continue
        raise ValueError("negative control admitted")
    rows=[analyze.check(r) for r in runs]
    comparison={}
    for num,den in [("hia_table",name) for name in analyze.NAMES if name!="hia_table"]+[
            ("cpp_table","cpp_neon"),("rust_table","rust_swar"),("cpp_table","rust_table")]:
        comparison[num+"_over_"+den]={tag:paired(rows,num,den,j) for j,tag in enumerate(("wall","thread"))}
    prev=json.loads((HERE.parent/"hia_read_arm/results/arm-411-2/build.json").read_bytes())["linked"]
    stable={k:build["linked"][k]["sha256"]==prev[k]["sha256"] for k in sorted(prev.keys()&build["linked"].keys())}
    return {"observations":252,"warm_blocks":36,"processes":6,"pairs":comparison,"negative":negative,
            "same_code_as_series2":stable,"image":build["sha256"],"summary":digest((root/"summary.json").read_bytes())}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--objects",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        print(json.dumps(replay(Path(work),args.root,args.objects.read_bytes()),sort_keys=True,indent=2))
