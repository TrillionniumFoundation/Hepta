"""Replay six isolated HIA readers on the same 71 assembly slices for attribution."""
import argparse
import csv
import json
import os
from pathlib import Path
import resource
import runpy
import signal
import subprocess
import sys
import time


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure_fast.py"))
MODES=("full",*M["PINS"])
HEADER=("block","turn","rank","position","mode","slice","wall_ns","user_us","system_us",
        "voluntary","involuntary","minor_faults","major_faults")


def run(native,root,flow,results,output):
    n=M["load"](native)
    need,pin,digest=(n[k] for k in ("need","pin","digest"))
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(all(x==x.resolve() for x in (native,root,flow,results,output)) and not
         any(output.is_relative_to(x) for x in (native,root,flow,results,HERE)),"private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    f=n["instance"](flow)
    schedule=n["bind"](f["schedule"],PROFILE=MODES)
    fast=results/"fast.json"
    data=json.loads(fast.read_bytes())
    sha=digest(fast.read_bytes())
    need(data["code"]==M["sources"]() and data["baseline"]==M["NATIVE"],"source")
    tools=results/"bin"
    src=root/"experiments/hia_workspace_frontend/producer.py"
    pin(src,f["PRODUCER"])
    p=runpy.run_path(str(src))
    m=runpy.run_path(str(root/"experiments/hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM,m["time_limit"])
    inventory=[]
    pins={"full":n["FULL"],**{k:v[1] for k,v in M["PINS"].items()}}

    def validate():
        pin(fast,sha)
        for mode in MODES:
            pin(tools/mode,pins[mode])
            need(data["images"][mode]["sha256"]==pins[mode],"identity")

    validate()
    for row in data["inventory"]:
        raw=pin(root/"examples/hia_bootstrap"/(row["name"]+".hepta"),row["source"])
        graph=p["command"](tools/"planner",p["PLANNER"],b"\x04"+raw)
        frames=[]
        for _,_,source in p["slices"](raw,graph):
            reply=p["command"](tools/"reader",p["READER"],source)
            frames.append((source,reply))
        need([[1,len(a),len(b),digest(a),digest(b)] for a,b in frames]==
             [r for r in row["requests"] if r[0]==1],"frame identity")
        inventory.append(frames)
    need(len(inventory)==62 and sum(map(len,inventory))==71,"coverage")
    env=m["ENV"]

    def draw(mode,frames):
        for index,(source,expected) in enumerate(frames):
            signal.setitimer(signal.ITIMER_REAL,15)
            try:
                a=resource.getrusage(resource.RUSAGE_CHILDREN)
                start=time.perf_counter_ns()
                proc=subprocess.run([tools/mode],input=source,cwd=tools,env=env,capture_output=True)
                elapsed=time.perf_counter_ns()-start
                b=resource.getrusage(resource.RUSAGE_CHILDREN)
            finally:
                signal.setitimer(signal.ITIMER_REAL,0)
            need(not proc.stderr and proc.returncode==0 and proc.stdout==expected,"reply")
            yield index,*f["delta"](elapsed,a,b)

    blocks=[]
    initial=os.sched_getaffinity(0)
    need(initial==set(data["blocks"][0]["cpus"]),"CPU set")
    for i,block in enumerate(data["blocks"]):
        validate()
        cpus=set(block["cpus"])
        os.sched_setaffinity(0,cpus)
        try:
            for frames in inventory:
                for mode in MODES:
                    list(draw(mode,frames))
            csv_path=output/f"reader-{i}.csv"
            start=f["stamp"]()
            with csv_path.open("x",newline="") as fp:
                writer=csv.writer(fp,lineterminator="\n")
                writer.writerow(HEADER)
                for turn,rank,names in schedule(i):
                    for position,mode in enumerate(names):
                        for row in draw(mode,inventory[rank]):
                            writer.writerow((i,turn,rank,position,mode,*row))
            finish=f["stamp"]()
            need(os.sched_getaffinity(0)==cpus,"affinity")
            blocks.append(dict(start=start,finish=finish,cpus=sorted(cpus),sha256=digest(csv_path.read_bytes())))
            print("isolated reader",i,finish,flush=True)
        finally:
            os.sched_setaffinity(0,initial)
        validate()
    out=dict(schema="hia.workspace.reader-pass.v1",source=sha,code=digest(Path(__file__).read_bytes()),
             modes=MODES,images=pins,blocks=blocks)
    path=output/"ablation.json"
    path.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(digest(path.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("native","root","flow","results","output"):
        p.add_argument("--"+key,type=Path,required=True)
    run(**vars(p.parse_args()))
