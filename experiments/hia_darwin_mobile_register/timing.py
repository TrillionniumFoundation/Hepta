# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure only three original, preverified macOS HIA objects from choices_report."""
from itertools import permutations
import json
import math
from pathlib import Path
import random
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from native_replay import host,need,digest,pinned,run,FLAGS,request,MAC,IOS,ANDROID

LABELS=("baseline","add","mul")
CALLS=1<<22
BLOCKS=12
SEED=991361
NATIVE="11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5"
CLAIMS="e1ee4c66a9573089057c3d2e848833010e59bb57611bc57e30aaa696bbc3e87f"
CHOICES="c91a0ff9782f8827c1597dfc993947913b31ef41160bdb87e1b69c8b20d93b89"


def candidates(live,tool,assembly):
    from mobile_check import leaf,mach
    from verify import inspect
    import android_elf
    records=json.loads(pinned(live/"choices_report.json",CLAIMS))
    spec=json.loads(pinned(live/"choices.json",CHOICES))
    plans=spec["plans"]
    need(len(plans)==3,"three explicit plans")
    objects={}
    identities={}
    for target in (MAC,IOS,ANDROID):
        row,=[r for r in records if r["target"]==target]
        text=spec["source"].encode()
        need(digest(text)==row["source_sha256"],"source")
        raw=run([assembly],("flow "+target+"\n").encode()+text)
        need(digest(raw)==row["baseline_sha256"] and row["baseline_bytes"]==68,"baseline object")
        ids=[digest(raw)]
        if target==MAC:
            body=inspect(raw,"macosx",1)[0]["_context_scale"]
            need(len(body)==68,"baseline body")
            objects["baseline"]=(raw,body)
        for i,plan in enumerate(plans):
            item=row["attempts"][i]
            need(i==item["index"] and digest(plan.encode())==item["plan_sha256"],"plan")
            obj=request(tool,target,plan)
            need(digest(obj)==item["candidate_sha256"],"candidate bytes")
            ids.append(digest(obj))
            if target==ANDROID:
                code=android_elf.parse(obj,["context_scale"])[0]["context_scale"]
            else:
                code=inspect(obj,"macosx" if target==MAC else "iphoneos",1)[0]["_context_scale"]
                need(mach("context_scale",code,target)==obj,"object wrapper")
            need(len(code)==item["candidate_bytes"],i)
            leaf(code,2)
            if i==0:
                # The rejected candidate is never passed to the linker.
                need(item["proof"]=="none" and item["reason"]=="different_return","rejected plan")
                a,b=item["witness"]["u32_arguments"]
                need((3*a+b)&0xffffffff!=(3*a-b)&0xffffffff,"counterexample exists")
                continue
            need(item["proof"]=="live_u32_return" and
                 item["reason"]=="verified_text_reduction","accepted plan only")
            if target==MAC:
                objects[LABELS[i]]=(obj,code)
        need(row["index"]==2 and row["selected_sha256"]==ids[3],"length winner")
        identities[target]=ids
    return objects,identities


def link(objects,out):
    from verify import inspect
    flags=FLAGS+["-O3","-fno-lto"]
    run(flags+["-c",HERE/"bench.c","-o",out/"caller.o"])
    result={}
    for name in LABELS:
        raw,body=objects[name]
        f=out/(name+".o")
        f.write_bytes(raw)
        exe=out/name
        run(flags+[out/"caller.o",f,"-o",exe])
        image=exe.read_bytes()
        syms,meta=inspect(image,"macosx",2)
        need(meta["has_signature_command"] and syms["_context_scale"].startswith(body),name)
        asm=run(["otool","-tvV",exe]).decode()
        calls=sum(1 for line in asm.splitlines() if "bl\t_context_scale" in line or
                  ("\tbl\t" in line and "_context_scale" in line))
        addresses=[int(line.split()[0],16) for line in run(["nm","-n",exe]).decode().splitlines()
                   if line.endswith(" T _context_scale")]
        need(len(addresses)==1,"entry symbol")
        result[name]=dict(object_bytes=len(raw),text_bytes=len(body),text=digest(body),
                          image=digest(image),object=digest(raw),entry_mod64=addresses[0]%64,
                          direct_calls=calls)
    return result


def exercise(out):
    randomizer=random.Random(SEED)
    records=[]
    for block in range(BLOCKS):
        sequence=list(permutations(LABELS))
        randomizer.shuffle(sequence)
        for position,order in enumerate(sequence):
            seed=randomizer.getrandbits(32)
            reverse=(block+position)%2
            observed={}
            times={}
            for name in order:
                lines=run([out/name,str(seed),str(reverse)]).decode().splitlines()
                need(len(lines)==2,"mode count")
                for line in lines:
                    mode,ns,*answer=map(int,line.split())
                    need(mode in (1,8) and len(answer)==mode and ns>0,"timing")
                    need(observed.setdefault(mode,answer)==answer,"results")
                    times.setdefault(str(mode),{})[name]=ns
            records.append(dict(block=block,order=order,seed=seed,rev=reverse,ns=times))
    return records


def analyze(rows):
    need(len(rows)==BLOCKS*6,"balanced blocks")
    report={}
    for mode in ("1","8"):
        sets=[[r["ns"][mode] for r in rows if r["block"]==b] for b in range(BLOCKS)]
        per_call={}
        for name in LABELS:
            values=sorted(pair[name]/CALLS for group in sets for pair in group)
            per_call[name]=dict(median=median(values),min=values[0],max=values[-1])
        measures={}
        for a,b in [("mul","add"),("add","baseline"),("mul","baseline")]:
            samples=[[math.log(p[a]/p[b]) for p in group] for group in sets]
            pool=[x for group in samples for x in group]
            rng=random.Random(701)
            boot=sorted(math.exp(median(x for group in rng.choices(samples,k=BLOCKS)
                                        for x in group)) for _ in range(5000))
            measures[a+"_over_"+b]=dict(median=math.exp(median(pool)),ci95=[boot[124],boot[4874]],
                                         faster=sum(x<0 for x in pool),pairs=len(pool))
        report[mode]=dict(ns_per_call=per_call,paired_elapsed_ratio=measures)
    return report


def main(core,mobile,portable,local,live,build,out):
    host(core,mobile,portable,local,out)
    tool=build/"mobile-reg"
    pinned(tool,NATIVE)
    objects,ids=candidates(live,tool,local/"hia-cross")
    linked=link(objects,out)
    rows=exercise(out)
    raw="".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in rows).encode()
    (out/"timings.jsonl").write_bytes(raw)
    report=dict(bench=digest((HERE/"bench.c").read_bytes()),caller=digest((out/"caller.o").read_bytes()),
                cpu=run(["sysctl","-n","machdep.cpu.brand_string"]).decode().strip(),
                clang=run(["clang","--version"]).decode().splitlines()[0],
                calls=CALLS,blocks=BLOCKS,seed=SEED,objects=ids,linked=linked,
                raw_sha256=digest(raw),results=analyze(rows))
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    if sys.argv[1:2]==["--holdout"]:
        SEED=271828
        del sys.argv[1]
    main(*(Path(s).resolve() for s in sys.argv[1:]))
