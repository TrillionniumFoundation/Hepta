"""Reproduce all published loop objects from actual context selections."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT/"tests")]
from context_artifact import Builder,planner,need,pin,loop,wire,FRAMES,TOOLS
from test_hia_context_planner import source,read


def cli(tool,request,proof,timing,mode="receipt",ok=True):
    proc=subprocess.run([sys.executable,"-IB",HERE/"context_artifact.py",request,
                         "--compiler",tool,"--proof-key",proof,"--timing-key",timing,
                         "--format",mode],env={"PATH":"/usr/bin:/bin"},cwd=ROOT,
                        timeout=120,capture_output=True)
    need(proc.returncode==(0 if ok else 2) and bool(proc.stdout)==ok and
         bool(proc.stderr)!=ok, str((mode,proc.returncode,proc.stderr[-200:])))
    return proc.stdout


def compare(tools,tmp):
    builds=[Builder(path,tmp) for path in tools]
    need([b.identity for b in builds]==[loop.COMPILER,FRAMES],"two reviewed tools")
    rows=[]
    def one(raw):
        plan=planner.plan_context(planner.read_request(raw))
        need(plan["status"]=="candidates" and plan["cost"]["suggestion"]=="original",
             "explicit selection required")
        for item in plan["candidates"]:
            key=item["proof_key"],item["timing_key"]
            left=builds[0].emit(raw,*key)
            right=builds[1].emit(raw,*key)
            a,obj,image=left
            b=right[0]
            need(a["compiler"]==loop.COMPILER and b["compiler"]==FRAMES and
                 {**a,"compiler":FRAMES}==b and left[1:]==right[1:],"direct parity")
            rows.append([pin(raw),plan["plan"],plan["width"],item["name"],*key,
                         pin(obj),pin(image),b["reference"]["text_sha256"]])
    req=read("context-records.json")
    for expression,width,*_ in read("packed-static.json")["checked"]["records"]:
        req["terms"]=[dict(sign="+",offset=0,source=source(expression,width))]
        one(wire(req))
    one((HERE/"context-images.json").read_bytes())
    need(len(rows)==598 and len(set(row[4] for row in rows))==598,"candidate coverage")
    counts=Counter(r[3] for r in rows)
    index=pin(wire(rows))
    for b in builds:
        need(set(b.programs)==set(TOOLS),"emitters and linker")
    del rows[:]
    for group in read("wide-static.json")["checks"]["groups"]:
        req["terms"]=[dict(sign=sign,offset=offset,source=source(expression,group["width"]))
                      for sign,offset,expression,_ in group["inputs"]]
        one(wire(req))
    need(len(rows)==560,"composed reductions")
    grouped=pin(wire(rows))
    examples={}
    for label in ("records","images"):
        path=HERE/("context-"+label+".json")
        raw=path.read_bytes()
        req=planner.read_request(raw)
        plan=planner.plan_context(req)
        chosen=plan["candidates"][-1]
        key=chosen["proof_key"],chosen["timing_key"]
        receipt,obj,image=builds[1].emit(raw,*key)
        need(json.loads(cli(tools[1],path,*key))==receipt,"receipt parity")
        need(cli(tools[1],path,*key,mode="object")==obj,"object parity")
        need(cli(tools[1],path,*key,mode="image")==image,"image parity")
        other=deepcopy(req)
        other["workload"]["calls"]-=1
        replacement=tmp/(label+".json")
        replacement.write_bytes(wire(other))
        cli(tools[1],replacement,*key,ok=False)
        cli(tools[1],path,"0"*64,key[1],ok=False)
        examples[label]=receipt
    return dict(schema="hepta.hia.context-products.v1",compilers=[b.identity for b in builds],
                built_tools_per_compiler=len(TOOLS),counts=counts,individual=598,individual_index=index,
                grouped=560,grouped_index=grouped,comparisons=1158,cli_successes=6,cli_refusals=4,
                examples=examples,image_execution=False,deployed=False,
                driver=pin(Path(__file__).read_bytes()),adapter=pin((HERE/"context_artifact.py").read_bytes()),
                planner=pin(Path(planner.__file__).read_bytes()))


if __name__=="__main__":
    need(len(sys.argv)==3,"usage: context_artifact_trial.py X FRAMES")
    with TemporaryDirectory(prefix="hia-context-trial-") as directory:
        report=compare([Path(p).resolve(strict=True) for p in sys.argv[1:]],Path(directory))
    print(json.dumps(report,indent=2,sort_keys=True))
