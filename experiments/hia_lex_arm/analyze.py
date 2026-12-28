"""Validate the complete lexer measurements and report within-block comparisons."""
import argparse
from pathlib import Path
import json
from statistics import median
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import check_pie,fixtures,digest,require
from pack import BYTE_COUNT,TOKENS,STREAM

NAMES=("hia_lex","cpp_lex","rust_lex","hia_table","cpp_table","rust_table")
ORDER=(0,1,5,2,4,3)
META=dict(files=411,bytes=BYTE_COUNT,tokens=TOKENS,guards=19,edge_cases=40960,input_checksum="d7720d9830abf5e7",
          rows_crc32="7117e30e",output_bytes=199976460,abi_calls=630,retry_files=49,chunks=219,
          extra_input_bytes=17099589,lf_probes=3837,rebased=4335653,fallback=0)


def check(record):
    require({k:record.get(k) for k in META}==META,"wrong inputs, outputs or coverage")
    cpu,rot=record["cpu"],record["rotation"]
    require(type(cpu) is int and 0<=cpu<1024 and type(rot) is int and 0<=rot<6 and record["pid"]>0,"invalid metadata")
    raw=record["records"]
    require(len(raw)==42,"incomplete run")
    blocks=[]
    for i in range(7):
        rows={}
        for j,k in enumerate(ORDER):
            b,pos,name,ns,thread,n=raw[i*6+j]
            require((b,pos)==(i-1,j) and name==NAMES[(k+rot+max(i-1,0))%6] and
                    type(ns) is int and type(thread) is int and ns>0 and thread>0 and n==TOKENS,"bad timing")
            rows[name]=(ns,thread)
        blocks.append(rows)
    return blocks


def summarize(records):
    require(records and len({r["cpu"] for r in records})==1,"moved CPU")
    require(len({r["pid"] for r in records})==len(records),"repeated process")
    blocks=[check(r) for r in records]
    metrics={}
    for idx,kind in enumerate(("wall","thread")):
        for phase,lo,hi in (("first",0,1),("warm",1,7)):
            peers={}
            for name in NAMES:
                numerator="hia_lex" if name.endswith("_lex") else "hia_table"
                med=[median(b[name][idx] for b in p[lo:hi]) for p in blocks]
                ratios=[median(b[numerator][idx]/b[name][idx] for b in p[lo:hi]) for p in blocks]
                peers[name]={"ms":median(med)/1e6,"hia_time_over":median(ratios),"process_ratios":ratios,
                             "slower_blocks":sum(b[numerator][idx]>b[name][idx] for p in blocks for b in p[lo:hi])}
            metrics[phase+"_"+kind]=peers
    rot=[r["rotation"] for r in records]
    return {"coverage":META,"cpu":records[0]["cpu"],"processes":len(records),"rotations":rot,"input_sha256":STREAM,
            "complete_rotation_cycles":len(set(rot.count(i) for i in range(6)))==1,"measurements":metrics}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--image",type=Path,required=True)
    p.add_argument("--stdout",type=Path,nargs="+",required=True)
    args=p.parse_args()
    rows=[json.loads(line) for path in args.stdout for line in path.read_bytes().splitlines() if line.strip()]
    report=summarize(rows)
    report["elf"]=check_pie(args.image.read_bytes(),fixtures())
    report["stdout_sha256"]=[digest(path.read_bytes()) for path in args.stdout]
    print(json.dumps(report,indent=2,sort_keys=True))
