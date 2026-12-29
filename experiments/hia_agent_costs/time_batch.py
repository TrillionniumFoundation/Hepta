"""Process-inclusive cost of the fixed decision kernel, measured separately from building objects."""
from pathlib import Path
from statistics import median
import json
import platform
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import batch_plan as plan
from check_batch import oracle,pin
from batch_plan import need,digest


def run(tool):
    need(digest(tool)==plan.X86,'image')
    rates=plan.freeze()
    data=json.loads((HERE/'forecast.json').read_bytes())['forecasts']
    jobs=[v['request'] for v in data.values() if v['best'] is not None]
    need(len(jobs)==10,'priced jobs')
    samples={}
    labels=[1,10,100,1000,plan.LIMIT]
    rows={n:[] for n in labels}
    with tempfile.TemporaryDirectory() as tmp:
        for n in labels:
            group=(jobs*((n+9)//10))[:n]
            raw=b''.join(plan.frame(j,rates) for j in group)
            expected=oracle(raw)
            samples[n]=(raw,expected)
        # Every size occupies every position twice. Each measurement includes a new process.
        for r in range(10):
            order=labels[r%5:]+labels[:r%5]
            for n in (order if r<5 else order[::-1]):
                raw,expected=samples[n]
                begin=time.monotonic_ns()
                p=subprocess.run([tool],input=raw,capture_output=True,timeout=30,cwd=tmp,env={'PATH':''})
                elapsed=time.monotonic_ns()-begin
                need(p.returncode==0 and not p.stderr and p.stdout==expected,'kernel result')
                rows[n].append(elapsed)
        # Compare a single ten-frame command to the same ten commands launched individually.
        raw,expected=samples[10]
        repeat=[]
        for i in range(10):
            begin=time.monotonic_ns()
            procs=[subprocess.run([tool],input=raw[k:k+392],capture_output=True,timeout=30,cwd=tmp,env={'PATH':''})
                   for k in range(0,len(raw),392)]
            total=time.monotonic_ns()-begin
            need(all(not p.returncode and not p.stderr for p in procs) and
                 b''.join(p.stdout for p in procs)==expected,'individual')
            repeat.append(total)
        need(not list(Path(tmp).iterdir()),'unexpected output')
    check=[]
    for i in range(10):
        begin=time.monotonic_ns()
        results=plan.checked(tool,jobs)
        elapsed=time.monotonic_ns()-begin
        need(results['priced']==10,'client')
        check.append(elapsed)
    need(digest(tool)==plan.X86,'changed')
    cpu=next(v.split(':',1)[1].strip() for v in Path('/proc/cpuinfo').read_text().splitlines()
             if v.startswith('model name'))
    return dict(schema='hia.experimental.batch-cost.v1',clock='monotonic_ns',tool=plan.X86,host=cpu,
                kernel=platform.release().split('-')[0],checker=digest(Path(__file__)),source=plan.SOURCE,
                profile=plan.CONTEXT,exclusive_cpu=False,initial_tool_build_charged=False,
                candidate_generation_charged=False,selection_only=True,candidate_used=False,
                series=[dict(n=n,rows=rows[n],median_ns=median(rows[n]),median_ns_per_frame=median(rows[n])/n,
                             source=pin(samples[n][0]),reply=pin(samples[n][1])) for n in labels],
                separate_process_times_for_ten=repeat,checked_batch_times_for_ten=check,
                checked_median_ns=median(check),separate_median_ns=median(repeat))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
