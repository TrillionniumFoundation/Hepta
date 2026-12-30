# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Five fixed in-memory VM cases and an independently assembled HIA arithmetic check."""
import json
from pathlib import Path
import resource
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed
import meter

SOURCE = "6609837d5c907c1b4e736c2582f6e592acb059e20483f604774628c25f1b2c44"
IMAGE = "7778f492fbd4ec56f91d9e6da8d94ca8a60f375076a7cf4f1bedb27d51958b2b"


def build(root,region,tmp,c):
    _,ref,_ = c.layout4.setup(root,region)
    source = c.pin(HERE/"meter.hepta.inc",SOURCE)
    c.need(source == meter.source(root),"meter source")
    image = c.arm(region/"g3",source)
    c.need(c.digest(image) == IMAGE and image == ref(source)[0],"meter ELF")
    dest = tmp/"meter"
    c.save(dest,image)
    return dest


def expected(index,name,orig,check,c):
    status,out,work = (orig[k] for k in ("status","output","work"))
    c.need(orig["resources"] == check["vm_resources"] and orig["steps"] == check["steps"]
           and status == check["result"] and c.digest(out) == check["output"]
           and c.digest(work) == check["state"],"pinned VM result")
    if index == 564:
        values = (0,0,0,0) if name == "outcome-1" else (0,357,1,14)
        c.need(status == 40 and out[:40] == b"HSHOUR01"+pack("<4Q",*values),"outcome")
    elif name == "cut":
        c.need(status == 14*65536+2 and not any(out)
               and work[:24] == b"HSPERR01"+pack("<QQ",14,2),"truncated")
    else:
        c.need(status == 0 and out[:16] == b"HSRP0001"+pack("<Q",1),"map")


def run_case(index,program,frames,payload,check,c,exe):
    import observe_heap as record
    import arithmetic as ar
    import bounds
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded
    name = check["case"]
    limit = check.get("heap_limit",1<<20)
    c.need(limit in (1<<20,3<<20),"fixed heap")
    def test(cap):
        return record.observe(program,frames,payload,limit,cap)
    orig = test(None)
    expected(index,name,orig,check,c)
    trace = orig["trace"]
    ops = ar.events(trace)
    used = orig["consumed"]
    upper = bounds.ceiling(index,payload,check,trace)
    c.need(used <= upper <= record.ARENA,"envelope")
    peak = orig["resources"]["peak_bytes"]
    info = ar.count(used,ops)
    c.need(info[:6] == (used,peak,orig["resources"]["owners_created"],orig["resources"]["allocations"],0,0),
           "live ledger")
    cases = {}
    low = None
    caps = {record.ARENA,used}
    if index == 238 and used:
        try:
            record.observe(program,frames,payload,1<<20)
        except HIAProgramBudgetExceeded as exc:
            c.need(exc.code == "heap","expected evaluator stop")
            low = "E_HIA_BUDGET_HEAP"
        else:
            raise ValueError("unexpected low-budget evaluator success")
        caps.add(1<<20)

    # Every non-empty request has one boundary at which it will be
    # the first refusal. Keep exact samples at each boundary minus one.
    charged = 0
    for tag,value in ops:
        if tag == 0 and value:
            charged += value
            caps.add(charged-1)
    thresholds = []
    receipts = bytearray()
    for q in sorted(caps):
        measured = ar.compare(c,exe,q,ops)
        denied = measured[5]
        sim = test(q)
        route = sim["trace"]
        if denied:
            before = next(k for k,e in enumerate(route) if e[0] == "new" and not e[3])
            seen = route[:before]
            c.need(seen == trace[:before] and
                   route[before][:3] == trace[before][:3] and route[before][4] == trace[before][4] and
                   sum(t[0] == "new" for t in seen)+1 == denied and
                   sum(t[2] for t in seen if t[0] == "new") == measured[0],"first refusal")
            c.need(sim["status"] == (983041 if index == 238 else 4294967294)
                   and sim["consumed"] == measured[0],"modeled failure path")
            receipts.extend(pack("<QQI",q,denied,sim["status"])+sim["output"]+sim["work"])
            if q == (1 << 20):
                c.need(denied == 4,"low-quota rejection")
                cases[q] = dict(first_refused=denied,prior_charged=measured[0],vm_status=sim["status"])
            else:
                c.need(q+1 == measured[0]+route[before][2],"threshold")
                thresholds.append(f"{q} {denied} {measured[0]} {sim['status']}")
        else:
            c.need(sim == orig and measured == info,"identical successful trace")
            cases[q] = dict(same_trace_and_state=True)
    c.need(len(thresholds) == orig["resources"]["allocations"],"complete threshold set")
    return dict(prior_heap_stop=low,minus_one=thresholds,refusal_digest=c.digest(receipts),
                steps=orig["steps"],status=orig["status"],input=c.digest(payload),vm_heap=limit,
                output=c.digest(orig["output"]),work=c.digest(orig["work"]),frame_pages_model=orig["frame_pages"],
                live_peak=peak,total=used,suffix_model_peak=info[7],upper_bound=upper,
                remaining_if_fit=record.ARENA-used if used <= record.ARENA else None,
                trace=[f"{fn} +{n}" if tag == "new" else f"{fn} -{value}"
                       for (tag,k,n,ok,fn),(op,value) in zip(trace,ops,strict=True)],limits=cases)


def verify(root,runtime,ledger,events,semantic,region,core,tmp):
    sys.path[1:1] = [str(root),str(core)]
    import compile_filters as c
    c.pin(root/"hepta/hia_program_runtime.py",fixed.VM)
    import observe_heap as record
    import arithmetic as ar
    exe = build(root,region,tmp,c)
    controls = ar.controls(c,exe)
    runs = {}
    for index,program,requests,prior in fixed.subjects(root,runtime,ledger,events,semantic,c):
        frames = record.review(program)
        runs[index] = {r["case"]:run_case(index,program,frames,requests[r["case"]],r,c,exe)
                       for r in prior["checks"]}
    return dict(runtime_objects_executed=False,meter=IMAGE,source=SOURCE,
                quota=record.ARENA,controls=controls,cases=runs)


if __name__ == "__main__":
    for setting,cap in [(resource.RLIMIT_CPU,40),(resource.RLIMIT_AS,2 << 30),
                        (resource.RLIMIT_CORE,0),(resource.RLIMIT_STACK,8 << 20)]:
        resource.setrlimit(setting,(cap,cap))
    with TemporaryDirectory() as directory:
        inputs = [Path(value).resolve(strict=True) for value in sys.argv[1:]]
        print(json.dumps(verify(*inputs,Path(directory)),sort_keys=True,indent=2))
