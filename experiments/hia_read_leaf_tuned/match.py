"""Keep the original SSE2 controls and add a second Rust/C++ pair with the micro-optimizations."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_tuned as bench
from common import OLD, trial, run, require, T, V
from ports import sources

SLOTS = {"mixed_rs":"port_rs","mixed_cpp":"port_cpp"}
REVERSE = {v:k for k,v in SLOTS.items()}


def freeze():
    names = ("ports.py","match.py","results/measurements.json","freeze.json")
    return {name:run.digest((HERE/name).read_bytes()) for name in names}


def link(tmp,rustc,base):
    previous = json.loads((OLD/"results/measurements.json").read_bytes())["identity"]["build"]
    src = sources()
    commands = []
    for i,(name,text) in enumerate(src.items()):
        path = name+(".rs" if name=="port_rs" else ".cpp")
        (tmp/path).write_text(text)
        cmd = [*previous["commands"][i+1][:-3],path,"-o",name+".o"]
        run.command(rustc if i==0 else "g++",*cmd[1:],cwd=tmp)
        require(not run.command("nm","-u",name+".o",cwd=tmp).strip(),"unexpected helper")
        commands.append(cmd)
    redirect = ["objcopy","--redefine-sym","mixed_rs_tokens=port_rs_tokens",
                "--redefine-sym","mixed_cpp_tokens=port_cpp_tokens","timed.o","match.o"]
    link = [("match.o" if x=="timed.o" else x) for x in base["commands"][3]]+["port_rs.o","port_cpp.o"]
    for cmd in (redirect,link):
        run.command(*cmd,cwd=tmp)
        commands.append(cmd)
    linked = {}
    for line in run.command("nm","-S","runner",cwd=tmp).decode().splitlines():
        fields = line.split()
        if len(fields)==4 and fields[3] in ("port_rs_tokens","port_cpp_tokens",*base["linked"]):
            linked[fields[3]] = {"address":fields[0],"bytes":int(fields[1],16)}
    require(len({v["address"] for v in linked.values()})==10 and all(linked[k]==v for k,v in base["linked"].items()),
            "old entry moved")
    return {"commands":commands, "linked":linked,"source_sha256":{k:run.digest(v.encode()) for k,v in src.items()},
            "binary_sha256":{k:run.digest((tmp/k).read_bytes()) for k in ("port_rs.o","port_cpp.o","match.o","runner")}}


def summarize(raw,meta,cpu):
    # Use the exact prior validation, pairing, clocks and sign intervals.
    expected = {"port_rs","port_cpp","advanced","tuned","lane_rs","lane_cpp"}
    require({row["counter"] for row in raw}==expected,"missing entry")
    remapped = [dict(row,counter=REVERSE.get(row["counter"],row["counter"])) for row in raw]
    summary = bench.summarize(remapped,meta,cpu)
    for clock in summary.values():
        for old,new in SLOTS.items():
            clock["timings"][new]=clock["timings"].pop(old)
            clock["ratios"]["tuned_over_"+new]=clock["ratios"].pop("tuned_over_"+old)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--rustc",default="rustc")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--replay",action="store_true")
    args=p.parse_args()
    lock=json.loads((HERE/"matched-freeze.json").read_bytes())
    main_record=json.loads((HERE/"results/measurements.json").read_bytes())
    source=main_record["identity"]
    cpu=main_record["cpu"]
    out=args.output.resolve()
    require(lock==freeze() and source["freeze"]==bench.freeze(),"changed configuration")
    require(not any(k.startswith("HEPTA_") for k in os.environ),"unexpected selector")
    require(cpu in os.sched_getaffinity(0),"CPU unavailable")
    require(args.replay or not out.exists(),"fresh output required")
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".match-") as work:
        tmp=Path(work)
        tree,paths=V.snapshot(tmp)
        prior=json.loads((trial.PRIOR/"results/measurements.json").read_bytes())
        _,build=bench.build(tree,tmp,args.hepta.resolve(),args.rustc,prior)
        require(build==source["build"],"changed first experiment")
        extra=link(tmp,args.rustc,build)
        identity={"freeze":lock,"build":extra}
        for key,control in (("controls",T.controls),("lane_cases",trial.lane.cases)):
            identity[key]=bench.check(tmp,cpu,[(s,T.oracle(s)[0]) for s in control()])
            require(identity[key]==source[key],"changed controls")
        if args.replay:
            report=json.loads((out/"measurements.json").read_bytes())
            require(identity==report["identity"] and report["cpu"]==cpu
                    and set(report["workloads"])=={"historical","runtime"},"different rebuild")
        else:
            report={"identity":identity,"cpu":cpu,"kernel":platform.release(),"python":platform.python_version(),
                    "cpu_model":next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                                     if s.startswith("model name")), "workloads":{}}
        for label,meta,rows,cases,stream in T.populations(tree,paths,args.runtime.resolve()):
            first=main_record["workloads"][label]
            require(meta==first["population"] and rows==(trial.PRIOR/"results"/(label+".jsonl")).read_bytes()
                    and bench.check(tmp,cpu,cases)==first["checks"],"different workload or output")
            if args.replay:
                saved=report["workloads"][label]
                require(saved["population"]==meta and saved["checks"]==first["checks"]
                        and saved["summary"]==summarize(saved["raw"],meta,cpu),"wrong samples")
            else:
                raw=bench.collect(tmp,cpu,stream)
                for row in raw:
                    row["counter"]=SLOTS.get(row["counter"],row["counter"])
                report["workloads"][label]={"population":meta,"checks":first["checks"],"raw":raw,
                                            "summary":summarize(raw,meta,cpu)}
            print(label,{k:round(v["median"],4) for k,v in
                  report["workloads"][label]["summary"]["elapsed_ns"]["ratios"].items()},flush=True)
        require(lock==freeze() and source["freeze"]==bench.freeze(),"input drift")
        if not args.replay:
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
