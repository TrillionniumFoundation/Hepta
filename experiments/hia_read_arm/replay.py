"""Reconcile saved device records with their build report and source fixtures."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"android"))
import analyze
from build import PIN,fixtures
from images import body,require,digest,CORE,SOURCE
from pack import BYTE_COUNT,REV,STREAM,TOKENS


def interval(values):
    # Use processes as the six resampling units. Enumerating all
    # 6^6 draws eliminates Monte Carlo error in this percentile description.
    require(len(values)==6,"expected six processes")
    boot=sorted(median(row) for row in product(values,repeat=6))
    index=len(boot)//40
    return [boot[index],boot[-1-index]]


def paired(rows,numerator,denominator):
    ratios=[[b[numerator][0]/b[denominator][0] for b in process[1:]] for process in rows]
    centers=[median(v) for v in ratios]
    return dict(warm_wall_ratio=median(centers),slower_warm_blocks=sum(r>1 for block in ratios for r in block),
                process_medians=centers,bootstrap95=interval(centers))


def replay(root):
    def load(name):
        return json.loads((root/name).read_bytes())
    build=load("build.json")
    data=load("inputs.json")
    summary=load("summary.json")
    files=[root/f"run-{i}.json" for i in range(6)]
    records=[json.loads(f.read_bytes()) for f in files]
    require([r["rotation"] for r in records]==list(range(6)),"incomplete rotation")
    current=fixtures()
    table="hia_table" in build["linked"]
    pin=PIN
    if table:
        trial=json.loads((HERE/"results/table.json").read_bytes())
        pin=trial["kit"]["bundle_sha256"]
        require(build["linked"]["hia_table"]["sha256"]==trial["text"] and
                build["linked"]["hia_table"]["bytes"]==trial["bytes"],"table instructions changed")
        del current["hia_scalar"]
        analyze.NAMES=tuple("hia_table" if k=="hia_scalar" else k for k in analyze.NAMES)
    report=analyze.summarize(records)
    require(report["complete_rotation_cycles"] and report["processes"]==6,"unbalanced series")
    require(summary==dict(report,stdout_sha256=[digest(f.read_bytes()) for f in files],elf=summary["elf"]),
            "stale summary")
    require(summary["elf"]=={k:build[k] for k in ("sha256","bytes","linked","minimum_load_alignment")},
            "image report difference")
    require(build["abi"]=="arm64-v8a" and build["api"]==26 and build["bundle_sha256"]==pin
            and build["core_sha256"]==CORE and build["source_sha256"]==SOURCE
            and build["negative_mutations"]==4 and build["minimum_load_alignment"]>=16384,"build scope")
    require(set(build["linked"])==set(analyze.NAMES),"missing implementation")
    for k,obj in current.items():
        raw=body(obj,k)
        link=build["linked"][k]
        require(digest(raw)==link["sha256"] and len(raw)==link["bytes"],"linked symbol changed")
    for k in ("runner.c","controls.cc","rust_scalar.rs","rust_swar.rs"):
        data_src=(Path(analyze.__file__).parent/k).read_bytes()
        if table and k=="runner.c":
            data_src=data_src.replace(b"hia_scalar",b"hia_table")
        require(build["sources"][k]==digest(data_src),"source drift")
    require(data["stream_sha256"]==STREAM and data["files"]==411 and data["bytes"]==BYTE_COUNT
            and data["tokens"]==TOKENS and data["revision"]==REV,"input drift")
    series=[analyze.check(r) for r in records]
    pairs=[("hia_neon",k) for k in analyze.NAMES if k!="hia_neon"]
    if "hia_scalar" in analyze.NAMES:
        pairs.extend([("hia_scalar","cpp_scalar"),("hia_scalar","rust_scalar")])
    if "hia_table" in analyze.NAMES:
        pairs.extend(("hia_table",k) for k in analyze.NAMES if k!="hia_table")
    return dict(processes=6,warm_blocks=36,observations=252,image_sha256=build["sha256"],
                saved_summary_sha256=digest((root/"summary.json").read_bytes()),
                pairs={x+"_over_"+y:paired(series,x,y) for x,y in pairs})


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--root",type=Path,default=HERE/"results/arm-411-1")
    print(json.dumps(replay(p.parse_args().root),sort_keys=True,indent=2))
