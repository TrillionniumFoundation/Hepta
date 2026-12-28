"""Recheck runner identity, record order and correctness before any timing summaries."""
import argparse
import json
from pathlib import Path
from statistics import median
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import check_pie,fixtures,digest,require
from pack import BYTE_COUNT,TOKENS,STREAM

NAMES=("hia_neon","hia_scalar","rust_swar","rust_scalar","cpp_neon","cpp_scalar")
ORDER=(0,1,5,2,4,3)


def check(record):
    require({k:record.get(k) for k in ("files","bytes","tokens","guards","edge_cases","input_checksum","edge_checksum")}==
           dict(files=411,bytes=BYTE_COUNT,tokens=TOKENS,guards=6,edge_cases=92160,
                input_checksum="d7720d9830abf5e7",edge_checksum="143dc8a30c474c65"),"wrong inputs or missing controls")
    cpu,rot=record["cpu"],record["rotation"]
    require(type(cpu) is int and 0<=cpu<1024 and type(rot) is int and 0<=rot<6 and record["pid"]>0,"bad host metadata")
    raw=record["records"]
    require(len(raw)==42,"incomplete runner output")
    blocks=[]
    for i in range(7):
        rows={}
        for j,pos in enumerate(ORDER):
            b,k,name,ns,thread,tokens=raw[i*6+j]
            require((b,k)==(i-1,j) and name==NAMES[(pos+rot+max(i-1,0))%6]
                    and type(ns) is int and type(thread) is int and ns>0 and thread>0 and tokens==TOKENS,"bad row")
            rows[name]=(ns,thread)
        blocks.append(rows)
    return blocks


def summarize(records):
    require(records and len({r["cpu"] for r in records})==1,"missing runs or CPU changed")
    require(len({r["pid"] for r in records})==len(records),"duplicate process")
    blocks=[check(r) for r in records]
    result={}
    for idx,kind in enumerate(("wall","thread")):
        for stage,lo,hi in (("first",0,1),("warm",1,7)):
            entries={}
            for name in NAMES:
                med=[median(b[name][idx] for b in p[lo:hi]) for p in blocks]
                paired=[median(b["hia_neon"][idx]/b[name][idx] for b in p[lo:hi]) for p in blocks]
                entries[name]={"ms":median(med)/1e6,"hia_time_over":median(paired),
                               "process_ratios":paired,"slower_blocks":sum(b["hia_neon"][idx]>b[name][idx] for p in blocks for b in p[lo:hi])}
            result[stage+"_"+kind]=entries
    rot=[r["rotation"] for r in records]
    return {"cpu":records[0]["cpu"],"processes":len(records),"rotations":rot,
            "complete_rotation_cycles":len(set(rot.count(i) for i in range(6)))==1,
            "input_sha256":STREAM,"measurements":result}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--image",type=Path,required=True)
    p.add_argument("--stdout",type=Path,nargs="+",required=True)
    args=p.parse_args()
    records=[json.loads(l) for path in args.stdout for l in path.read_bytes().splitlines() if l.strip()]
    report=summarize(records)
    report["elf"]=check_pie(args.image.read_bytes(),fixtures())
    report["stdout_sha256"]=[digest(path.read_bytes()) for path in args.stdout]
    print(json.dumps(report,sort_keys=True,indent=2))
