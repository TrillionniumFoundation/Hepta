"""Matched x86-64 fold contexts. Compare arbitrary and identical fixed-count contracts."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
SOURCES={
    "check_loop.py":"3b71513ae89fc0f08ed3e921256cb12f5cf4974ea150de657166c4aa75ee4e4f",
    "compare_typed.py":"e4b6e2eed518c60b1c25cf29316fd1f9a53541c47a48657ceaa326c17a322884",
    "typed_proof.py":"7b679ba4d3a2a2fdf21b4525a22d155979a2711c507c0545f04c18e5e8fbf303",
    "typed_linux.py":"04e7850b5ff1c25da72f5425ec22dd85df154ae6b8eceda2ab09bd81ddd09edd",
}
for filename,identity in SOURCES.items():
    if sha256((HERE/filename).read_bytes()).hexdigest()!=identity:
        raise ValueError("unexpected source "+filename)
import check_loop as loop
from check_loop import base,need,pin,fixed,observe

FIXED=tuple(k+"_fixed" for k in base.COMPILERS)
PANEL=(*loop.PANEL,*FIXED)
ROUNDS=24
SCHEMA="hepta.hia.typed-x86-loop-comparison.v1"


def guarded_sources():
    # Preserve the exact old compilation in its own DSO. In the second
    # compilation give all three optimizers the same count precondition
    # and the same return on out-of-domain counts as the two HIA loops.
    result={}
    for lang,source in base.workloads().items():
        lines=[]
        count=0
        for line in source.splitlines():
            if ("(const void*," if lang=="cpp" else "(_unused:*const u8,") in line:
                pattern=" count){" if lang=="cpp" else "count:usize)->u64{"
                guard="if(count!=32768)return 0;" if lang=="cpp" else "if count!=32768{return 0;}"
                need(line.count(pattern)==1,"loop signature")
                line=line.replace(pattern,pattern+guard)
                count+=1
            lines.append(line)
        need(count==248,"one fixed-count guard per inlined "+lang+" loop")
        result[lang]="\n".join(lines)+"\n"
    return result


def two_builds(paths,work):
    regular,guarded=work/"regular",work/"guarded"
    for d in (regular,guarded):
        d.mkdir(mode=0o700)
    existing,meta=base.build(paths,regular)
    extra=guarded_sources()
    original=base.workloads
    try:
        base.workloads=lambda:extra
        specialized,fmeta=base.build(paths,guarded)
    finally:
        base.workloads=original
    need(meta["tools"]==fmeta["tools"],"same tools in both comparisons")
    for lang in base.COMPILERS:
        need(meta["builds"][lang]["source"]!=fmeta["builds"][lang]["source"],
             "missing count guard "+lang)
    return (existing,specialized),dict(regular=meta,guarded=fmeta)


def orders(rng):
    # Two 12-by-12 balanced Williams squares. Each entry occurs exactly
    # twice in each slot and immediately before each other entry twice
    # within rounds. Inter-round transitions are outside the design.
    count=len(PANEL)
    need(count==12,"twelve-way comparison")
    first=[0,1,11,2,10,3,9,4,8,5,7,6]
    rows=[]
    for _ in range(2):
        panel=list(range(count))
        rng.shuffle(panel)
        for t in range(count):
            rows.append([panel[(b+t)%count] for b in first])
    rng.shuffle(rows)
    need(len(rows)==ROUNDS and all(sorted(r)==list(range(count)) for r in rows),
         "one visit per job in every round")
    slots=Counter((slot,p) for row in rows for slot,p in enumerate(row))
    adjacent=Counter((a,b) for row in rows for a,b in zip(row,row[1:]))
    need(len(slots)==144 and set(slots.values())=={2} and
         len(adjacent)==132 and set(adjacent.values())=={2},"unbalanced order")
    return rows


def ratios(group,mode,left,right):
    a,b=PANEL.index(left),PANEL.index(right)
    estimates=[median(ns[a]/ns[b] for ns in row[mode]["ns"]) for row in group]
    return dict(median=median(estimates),profiles=len(estimates),
                below_one=sum(x<1 for x in estimates),
                within_two_percent=sum(0.98<=x<=1.02 for x in estimates),
                below_098=sum(x<0.98 for x in estimates),above_102=sum(x>1.02 for x in estimates))


def summary(records):
    result={}
    for w in (32,64,None):
        group=[r for r in records if not w or r["width"]==w]
        result[str(w or "all")]={m:{a:{b:ratios(group,m,a,b) for b in PANEL if a!=b}
                                   for a in loop.STRATEGIES} for m in base.MODES}
    return result


def timed(hia,built,libs,generated,seed):
    need(base.N==loop.N==32768,"fixed loop count")
    raw=base.data()
    data=raw.tobytes()
    need(len(data)==loop.SPAN,"input extent")
    # Provide an extra non-input row for the N+1 count rejection check.
    backing=C.create_string_buffer(loop.SPAN+48+63)
    pos=(-C.addressof(backing))%64
    address=(C.c_uint64*len(raw)).from_buffer(backing,pos)
    C.memmove(address,data,len(data))
    need(C.addressof(address)%64==0 and C.addressof(address)+loop.SPAN<=base.FULL,
         "aligned, nonwrapping table")
    libc=C.CDLL(None)
    cpu=libc.sched_getcpu
    cpu.restype=C.c_int
    cpu.argtypes=[]
    rng=random.Random(seed)
    sequence=base.TRIPLES.copy()
    rng.shuffle(sequence)
    records=[]
    driver=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.POINTER(C.c_uint64),C.c_uint64)
    def func(k,name,g=0):
        return base.pointer(libs[g][k],name,built[g][k][1][name][1])
    wrong_counts=0
    for i,w,plan in sequence:
        n=(len(plan)+1)//2
        tag=f"{i}_{w}"
        image,text=hia[i,w]
        stream,chain=base.expected(plan,w,raw)
        with base.loaded(image) as (lib,fd):
            leaf=base.pointer(lib,"combine",text)
            observe(fd,leaf,text)
            addresses=[leaf]+[func(k,"leaf_"+tag) for k in base.COMPILERS]
            T=C.c_uint32 if w==32 else C.c_uint64
            for entry in addresses:
                f=C.CFUNCTYPE(T,*([T]*n))(entry)
                for j in range(0,192,6):
                    args=raw[j:j+n]
                    sol=args[0]+sum((1 if op=="+" else -1)*v
                                   for op,v in zip(plan[1::2],args[1:],strict=True))
                    need(f(*args)==sol&((1<<w)-1),"single-call mismatch "+tag)
            record=dict(plan=plan,width=w)
            modes=list(base.MODES)
            rng.shuffle(modes)
            record["mode_order"]=modes
            for mode in modes:
                with ExitStack() as stack:
                    want=stream if mode=="stream" else chain
                    dispatch=driver(func("gxx",f"{mode}_dispatch_{n}_{w}"))
                    jobs=[(dispatch,ptr,address,base.N) for ptr in addresses]
                    name=mode+"_"+tag
                    jobs.extend((driver(func(k,name)),None,address,base.N) for k in base.COMPILERS)
                    live=[]
                    for strategy in loop.STRATEGIES:
                        shared,code=generated[i,w,mode,strategy]
                        dl,handle=stack.enter_context(base.loaded(shared))
                        entry=base.pointer(dl,"fold_loop",code)
                        observe(handle,entry,code)
                        live.append((handle,entry,code))
                        jobs.append((driver(entry),None,address,base.N))
                    jobs.extend((driver(func(k,name,1)),None,address,base.N) for k in base.COMPILERS)
                    trial=orders(rng)
                    need(len(jobs)==len(PANEL)==12,"panel")
                    alignment=[C.cast(fn,C.c_void_p).value%64 for fn,*_ in jobs]
                    for idx in range(7,12):
                        fn,arg,p,count=jobs[idx]
                        for bad in (0,count-1,count+1):
                            need(fn(arg,p,bad)==0,"guard "+PANEL[idx])
                            wrong_counts+=1
                    for idx in trial[0]:
                        fn,*argv=jobs[idx]
                        need(fn(*argv)==want,"warmup mismatch "+PANEL[idx]+" "+tag+" "+mode)
                    samples,cpus=[],[]
                    for permutation in trial:
                        values=[None]*len(PANEL)
                        cores=[None]*len(PANEL)
                        for idx in permutation:
                            fn,*argv=jobs[idx]
                            first=cpu()
                            begin=perf_counter_ns()
                            value=fn(*argv)
                            dt=perf_counter_ns()-begin
                            last=cpu()
                            need(value==want and dt>0 and first>=0 and last>=0,
                                 "timing mismatch "+PANEL[idx]+" "+tag+" "+mode)
                            values[idx]=dt
                            cores[idx]=[first,last]
                        samples.append(values)
                        cpus.append(cores)
                    for binding in live:
                        observe(*binding)
                    need(bytes(address)==data,"unexpected table mutation")
                    record[mode]=dict(checksum=want,ns=samples,order=trial,cpus=cpus,
                                      driver_mod64=alignment)
            observe(fd,leaf,text)
            records.append(record)
    changes=sum(a!=b for row in records for mode in base.MODES
                for sample in row[mode]["cpus"] for a,b in sample)
    total=len(records)*2*ROUNDS*len(PANEL)
    need(len(records)==124 and total==71424 and wrong_counts==3720,"complete observations")
    return dict(panel=PANEL,modeled_input_rows=base.N,row_words=6,table_sha256=pin(data),
                table_mod64=0,timetable_seed=seed,clock="perf_counter_ns",samples_per_cell=ROUNDS,
                observed_cpu_changes=changes,samples=total,logical_fold_evaluations=total*base.N,
                spot_checks=len(records)*4*32,warmups=len(records)*2*len(PANEL),
                wrong_counts=wrong_counts,affinity_changed=False,
                summary=summary(records),observations=records,
                details=[
                    "The first four use one shared indirect-call driver.",
                    "The next three inline the expression for arbitrary counts.",
                    "Serial and split are explicit HIA loops. The final three are matched inline controls.",
                    "All last five profiles return zero for any count other than 32768.",
                    "One sample includes Python dispatch, input reads and checksum. No build time.",
                    "No samples removed. The panel order indexes all time and CPU observations.",
                    "Ratios are HIA strategy divided by reference within each round, then the median",
                    "within profile and the median across profiles. Smaller times are faster."])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--products",required=True,type=Path)
    cli.add_argument("--compiler",required=True,type=Path)
    cli.add_argument("--seed",default=base.SEED,type=int)
    for key,name in zip((*base.COMPILERS,"ld","objdump"),("g++","clang++","rustc","ld","objdump"),strict=True):
        cli.add_argument("--"+key,default=name)
    opts=cli.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","native Linux x86-64")
    need(0<=opts.seed<2**32,"unsigned seed")
    compiler=fixed(opts.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    paths=base.tool_names(opts)
    hia=base.hia_products(opts.products.resolve(strict=True))
    with TemporaryDirectory(prefix="hia-loop-") as cwd:
        work=Path(cwd)
        generated,checked=loop.generate(compiler,work)
        built,meta=two_builds(paths,work)
        static=[base.compare(hia,ds) for ds in built]
        report=dict(schema=SCHEMA,status="PASS",input_index=base.INDEX,
                    driver=pin(Path(__file__).read_bytes()),helpers=SOURCES,
                    compiler=loop.COMPILER,checked=checked,compilation=meta,static=static)
        with ExitStack() as stack:
            libs=[{k:stack.enter_context(base.loaded(b[k][0]))[0] for k in base.COMPILERS}
                  for b in built]
            report["timing"]=timed(hia,built,libs,generated,opts.seed)
        print(json.dumps(report,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
