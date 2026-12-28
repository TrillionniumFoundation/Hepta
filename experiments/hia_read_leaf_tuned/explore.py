"""Select a loop configuration using only every eighth historical file."""
from pathlib import Path
import argparse
import ctypes
import json
import os
import random
from statistics import median
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from common import trial, tree, checked, T, run, require

CORE = ("loop","indexed","ranges")
GROUPS = {
    "layout":[(), CORE+("narrow","fall"), CORE+("narrow","fall","carry"), CORE+("narrow","fall","carry","align"),
              CORE+("narrow","fall","stops","carry"), CORE+("narrow","fall","stops","carry","align"),
              CORE+("fall","carry"), CORE+("fall","carry","align")],
    "branch":[(), CORE, CORE+("fall",), CORE+("fall","stops"), CORE+("narrow",),
              CORE+("narrow","fall"), CORE+("narrow","fall","stops"), CORE+("narrow","fall","stops","carry"),
              CORE+("narrow","fall","stops","carry","align"), CORE+("narrow","fall","carry")],
    "address": [(),("loop",), ("loop","indexed"),("loop","carry"),
                ("loop","indexed","carry"),("loop","indexed","ranges"),
                ("loop","indexed","carry","ranges"),("loop","indexed","carry","ranges","align")],
}


def pilot(tmp,snap,group,repeats):
    import bounded
    import tuned
    cpu = max(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    records = list(map(json.loads,(trial.PRIOR/"results/historical.jsonl").read_bytes().splitlines()))[::8]
    samples = [((snap/r["path"]).read_bytes(),r["tokens"]) for r in records]
    tests = samples+[(s,T.oracle(s)[0]) for s in (*T.controls(),*trial.lane.cases())]
    report = {"group":group,"files":len(samples),"checks":len(tests),"sample_sha256":run.digest(run.pack(samples)),
              "test_sha256":run.digest(run.pack(tests)), "clock":"thread_ns","cpu":cpu,"variants":[]}
    baseline = json.loads((trial.HERE/"results/measurements.json").read_bytes())["identity"]["build"]
    p,plan = checked()
    images = []
    for i,choices in enumerate(GROUPS[group]):
        obj = tmp/f"candidate{i}.o"
        so = obj.with_suffix(".so")
        kw = dict(plan=plan,foreign_buffer_exports=(("context_tokens",run.LIMIT),))
        image = tuned.emit(p,**kw,choices=choices) if choices else bounded.emit(p,**kw)
        require(choices or image.sha256==baseline["candidate_sha256"],"baseline drift")
        require(all(image.sha256!=r["object_sha256"] for r in report["variants"]),"duplicate implementation")
        obj.write_bytes(image.object_bytes)
        run.command("ld","-shared","-z","noexecstack","-o",so.name,obj.name,cwd=tmp)
        fn = ctypes.CDLL(so).context_tokens
        fn.argtypes = [ctypes.c_char_p,ctypes.c_uint64]
        fn.restype = ctypes.c_uint64
        for j,(data,wanted) in enumerate(tests):
            got = fn(data,len(data))
            require(got==wanted,f"{choices} case {j} got {got} expected {wanted}")
        images.append(fn)
        report["variants"].append({"choices":choices,"object_sha256":image.sha256,
                                   "text_bytes":len(image.text_bytes),"raw_ns":[]})
    total = sum(t for _,t in samples)
    for i in range(repeats):
        order = list(range(len(images)))
        random.Random(i+8593).shuffle(order)
        for k in order:
            fn = images[k]
            start = time.thread_time_ns()
            result = sum(fn(data,len(data)) for data,_ in samples)
            elapsed = time.thread_time_ns()-start
            require(total==result,"timed mismatch")
            report["variants"][k]["raw_ns"].append(elapsed)
    reference = report["variants"][0]["raw_ns"]
    for row in report["variants"]:
        row["median_ns"] = median(row["raw_ns"])
        row["paired_to_first"] = median(x/y for x,y in zip(row["raw_ns"],reference,strict=True))
        print(row["choices"],row["text_bytes"],row["median_ns"],round(row["paired_to_first"],5))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("group",choices=GROUPS)
    p.add_argument("--output",type=Path)
    p.add_argument("--repeats",type=int,default=51)
    args=p.parse_args()
    require(args.repeats>0 and (not args.output or not args.output.exists()),"invalid experiment")
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tmp=Path(td)
        snap,_=tree(tmp)
        report=pilot(tmp,snap,args.group,args.repeats)
    if args.output:
        args.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
