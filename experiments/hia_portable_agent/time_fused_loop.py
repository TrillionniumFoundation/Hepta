"""Matched Linux host calls from an already admitted Core to a checked frame.

No generated loop runs. Each raw interval includes the actual sealed-ELF
launch(es), standard input/output and byte framing. The wider interval adds
request derivation and the same independent whole-file and semantic gate.
"""
from __future__ import annotations

import argparse
import ctypes as C
from pathlib import Path
import platform
import random
from statistics import median
import struct
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fused_loop as fused
from fused_loop import advisor,loop
from check_loop import fixed,pin,need,base
from choose_loop import wire
import trial_core_loop as fixture

PANEL=("three","one")
ROUNDS=4


def summary(rows,field):
    ratios=[median(item[1]/item[0] for item in row[field]) for row in rows]
    return dict(profiles=len(rows),median_one_over_three=median(ratios),
                faster=sum(value<1 for value in ratios),
                below_098=sum(value<0.98 for value in ratios),
                above_102=sum(value>1.02 for value in ratios),
                median_ns={name:median(median(item[j] for item in row[field]) for row in rows)
                           for j,name in enumerate(PANEL)})


def run(compiler,work,seed):
    program=fused.build_pipeline(compiler,work)
    selector=advisor.build_selector(compiler,work)
    emit,link=fixture.rebuild(compiler,work)
    def three(raw):
        hint=loop.invoke(selector,raw,work)
        obj=loop.invoke(emit,hint,work)
        lib=loop.invoke(link,obj,work)
        return struct.pack("<8sQQ",b"HIALOOP1",len(obj),len(lib))+hint+obj+lib
    def one(raw):
        return loop.invoke(program,raw,work)
    functions=(three,one)
    cpu=C.CDLL(None).sched_getcpu
    cpu.argtypes=[]
    cpu.restype=C.c_int
    rng=random.Random(seed)
    pending=[]
    reference=[]
    # Validate both launch paths, the exact frozen frame set and every
    # business binding before collecting any time observations.
    for i,w,p in base.TRIPLES:
        _,core=fixture.business(p,w)
        for mode in base.MODES:
            args=core,w,p,mode
            request=advisor.query(*args)
            frame=three(request)
            need(frame==one(request),"warmup frame comparison")
            _,proof,_,_=fused.verify_frame(*args,frame)
            index=proof["record_index"]
            reference.append([index,len(frame),pin(frame)])
            pending.append((args,index,frame))
    need(len(reference)==248 and pin(wire(reference))==fused.FRAME_INDEX,"warmup corpus")
    rng.shuffle(pending)
    rows=[]
    for args,index,reference_frame in pending:
        core,w,p,mode=args
        order=[[0,1],[1,0]]*(ROUNDS//2)
        rng.shuffle(order)
        raw_times=[]
        full_times=[]
        cpu_log=[]
        for pair in order:
            raw_ns=[None,None]
            full_ns=[None,None]
            edges=[None,None]
            for j in pair:
                call=functions[j]
                first=cpu()
                start=perf_counter_ns()
                request=advisor.query(*args)
                issued=perf_counter_ns()
                frame=call(request)
                received=perf_counter_ns()
                result=fused.verify_frame(*args,frame)
                checked=perf_counter_ns()
                last=cpu()
                need(frame==reference_frame and result[1]["record_index"]==index and
                     start<issued<received<checked and min(first,last)>=0,"timed comparison")
                raw_ns[j]=received-issued
                full_ns[j]=checked-start
                edges[j]=[first,last]
            raw_times.append(raw_ns)
            full_times.append(full_ns)
            cpu_log.append(edges)
        rows.append(dict(index=index,plan=p,width=w,mode=mode,order=order,raw_ns=raw_times,
                         full_ns=full_times,cpus=cpu_log))
    changes=sum(a!=b for row in rows for edge in row["cpus"] for a,b in edge)
    return dict(schema="hepta.hia.fused-loop-timing.v1",driver=pin(Path(__file__).read_bytes()),
                compiler=loop.COMPILER,images=[pin(t) for t in (selector,emit,link,program)],
                image_bytes=[len(t) for t in (selector,emit,link,program)],
                panel=PANEL,seed=seed,frame_index_sha256=fused.FRAME_INDEX,
                clock="perf_counter_ns",profiles=len(rows),pairs_per_profile=ROUNDS,
                samples=len(rows)*ROUNDS*2,observed_cpu_changes=changes,affinity_changed=False,
                time_fields={"raw_ns":"sealed ELF calls and output framing only",
                             "full_ns":"business request, raw interval and final independent verification"},
                excluded=["tool rebuild","source parsing","MCP or network IO","generated loop execution"],
                summary={field:summary(rows,field) for field in ("raw_ns","full_ns")},
                observations=rows)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--seed",type=int,default=97183831)
    opts=cli.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","native Linux x86-64")
    compiler=fixed(opts.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-pipeline-timing-") as root:
        report=run(compiler,Path(root),opts.seed)
    sys.stdout.buffer.write(wire(report)+b"\n")
