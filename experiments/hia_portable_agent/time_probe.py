"""Fixed-order-balanced microbenchmarks of two exact Python header changes."""
import argparse
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import statistics
import sys
from time import CLOCK_MONOTONIC_RAW, clock_gettime_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe_replay import variants, need, digest, PLAN


def suite(root,inputs,plan,cpu):
    os.sched_setaffinity(0,{cpu})
    need(digest(plan.read_bytes())==PLAN,"plan")
    functions = dict(zip(("baseline","scan","prefix","threshold"),variants(root),strict=True))
    docs = []
    for line in plan.read_text("ascii").splitlines():
        path,sha,_,_,_,row,*_ = line.split()
        if row=="0":
            raw = (inputs/path).read_bytes()
            need(digest(raw)==sha,path)
            docs.append(raw)
    need(len(docs)==611,"corpus")
    rows = {}
    for name,data,loops in (
        ("bytes",docs,2),
        ("str",[x.decode("utf8") for x in docs],1),
        ("blank",[b"\n"*16383+b"hia-asm.v1 x"],5),
        ("comments",[b"# comment\r\n"*16383+b"hia-asm.v2 x"],3),
        ("tiny",[b"hia-asm.v1 x",b"hia-asm.v2 x",b"{}"]*1024,3)):
        baseline = [functions["baseline"](item) for item in data]
        for f in functions.values():
            need([f(item) for item in data]==baseline,"warmup")
        timings = []
        time_by_variant = {k:[] for k in functions}
        for order in permutations(functions):
            pair = []
            for label in order:
                need(os.sched_getaffinity(0)=={cpu},"cpu")
                fn = functions[label]
                start = clock_gettime_ns(CLOCK_MONOTONIC_RAW)
                produced = [[fn(item) for item in data] for _ in range(loops)]
                elapsed = clock_gettime_ns(CLOCK_MONOTONIC_RAW)-start
                need(produced==[baseline]*loops,"result")
                del produced
                pair.append([label,elapsed])
                time_by_variant[label].append(elapsed)
            timings.append(pair)
        median = {k:statistics.median(v)/loops for k,v in time_by_variant.items()}
        rows[name] = dict(n=len(data),repeats=loops,measurements_ns=timings,
                          median_batch_ns=median,
                          speedup={k:median["baseline"]/v for k,v in median.items()})
    model = next(s.split(":")[-1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                 if s.startswith("model name"))
    return dict(schema="hepta.hia.header-baselines.v1",driver=digest(Path(__file__).read_bytes()),
                checker=digest((HERE/"probe_replay.py").read_bytes()),inputs=PLAN,model=model,cpu=cpu,
                python=platform.python_version(),adopted=False,workloads=rows)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--hepta",type=Path,required=True)
    cli.add_argument("--inputs",type=Path)
    cli.add_argument("--plan",type=Path,default=HERE.parent/"hia_agent_audit/products.plan")
    cli.add_argument("--cpu",required=True,type=int)
    args = cli.parse_args()
    print(json.dumps(suite(args.hepta.resolve(strict=True),(args.inputs or args.hepta).resolve(strict=True),
                          args.plan.resolve(strict=True),args.cpu),indent=2,sort_keys=True))
