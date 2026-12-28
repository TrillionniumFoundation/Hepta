"""Measure the complete two opt-in emit calls, outside native counting trials."""
import json
import os
from pathlib import Path
from statistics import median
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_tuned as bench
from common import trial, tree, checked, run, require, OLD


def main():
    report = json.loads((HERE/"results/measurements.json").read_bytes())
    baseline = json.loads((OLD/"results/measurements.json").read_bytes())
    cpu = report["cpu"]
    os.sched_setaffinity(0,{cpu})
    rows = []
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        tree(Path(temp),core_only=True)
        from bounded import emit as prior
        from tuned import emit as selected
        program, plan = checked()
        args = dict(plan=plan, foreign_buffer_exports=(("context_tokens",run.LIMIT),))
        fns = dict(advanced=lambda:prior(program,**args),
                   tuned=lambda:selected(program,choices=bench.CHOSEN,**args))
        digests = {"advanced":baseline["identity"]["build"]["candidate_sha256"],
                   "tuned":report["identity"]["build"]["object_sha256"]}
        for key in fns:
            require(fns[key]().sha256==digests[key],"warmup output drift")
        for pair in range(14):
            for key in (list(fns) if pair%2==0 else reversed(fns)):
                action = fns[key]
                start = time.thread_time_ns()
                image = action()
                elapsed = time.thread_time_ns()-start
                require(image.sha256==digests[key],"changed measured image")
                rows.append({"pair":pair,"name":key,"thread_ns":elapsed})
    times = {k:[r["thread_ns"] for r in rows if r["name"]==k] for k in fns}
    print(json.dumps({"scope":"warm Python emit from verified Core and prepared plan, includes upstream checks",
                      "cpu":cpu,"script_sha256":run.digest(Path(__file__).read_bytes()),"objects":digests,
                      "raw":rows,"thread_median_ns":{key:median(v) for key,v in times.items()},
                      "paired_tuned_over_advanced":median(x/y for x,y in zip(times["tuned"],times["advanced"],strict=True))},
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main()
