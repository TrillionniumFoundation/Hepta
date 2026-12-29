"""Independent matched stream-only comparison with an explicit HIA SSE2 plan."""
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
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
DRIVER="09aab5fd0e161955d79b0a50195a48fec9e56642015622b9e08cc7f1ed77d84f"
if sha256((HERE/"time_loop.py").read_bytes()).hexdigest()!=DRIVER:
    raise ValueError("unexpected comparison driver")
import time_loop as trial
from time_loop import loop,base,need,pin,observe,fixed

SOURCE="73d49f43302f0af03f78647bb075480eb46fd752b883ac6d0e2427551531a53c"
CORPUS="5877552c7371d72e95c5da76cb3982bafc901461c55ff0c176a2b8d0eba329eb"
N=loop.N
SPAN=loop.SPAN
PANEL=(*loop.STRATEGIES,"packed",*trial.FIXED)


def packet(plan,width):
    original=loop.packet(plan,width,"stream","split")
    return original[:2]+b"\x02"+original[3:]


def request(core,width,plan):
    loop.proof.profile(core,width,plan)
    return packet(plan,width)


def decode(text,w,n):
    """All GP, SIMD and memory operands have fixed forms.

    Preserve a pair of 64-bit lanes per XMM register. MOVDQU permits
    the 8-byte-aligned rows in the original contract. Each PSRLDQ 8
    selects the original high lane as the new low lane.
    """
    need(text.startswith(loop.GUARD),"count and zero return")
    pc=len(loop.GUARD)
    def take(n):
        nonlocal pc
        need(pc+n<=len(text),"truncated body")
        data=text[pc:pc+n]
        pc+=n
        return data
    for xmm in range(3):
        need(take(4)==bytes([0x66,15,239,192+9*xmm]),"PXOR self")
    start=pc
    loads=[]
    for row in range(2):
        for pair in range((n+1)//2):
            need(take(4)==b"\xf3\x0f\x6f\x5e","MOVDQU xmm3,[rsi+disp8]")
            offset=take(1)[0]
            need(offset==48*row+16*pair and offset<=80,"pair within the two rows")
            need(take(3)==b"\x66\x0f\xd4","PADDQ")
            mod=take(1)[0]
            need(mod==195+8*pair,"ordered pair and xmm3")
            loads.append((offset//8,(mod>>3)&7))
    need(take(9)==bytes.fromhex("4883c6604883ea0275"),"two-row stride and JNZ")
    back=take(1)[0]
    need(back>=128 and pc+back-256==start,"two-row bounded back edge")
    tail=[]
    shifts=[False]*3
    for col in range(n):
        pair=col//2
        if col&1:
            need(take(5)==bytes([102,15,115,216+pair,8]),"PSRLDQ xmm,8")
            shifts[pair]=True
        need(take(4)==b"\x66\x48\x0f\x7e","MOVQ")
        mod=take(1)[0]
        need(mod==192+8*pair+int(col!=0),"MOVQ to RAX or RCX")
        index=((mod>>3)&7)*2+int(shifts[pair])
        if col==0:
            need(index==0,"first column")
            continue
        if w==64:
            need(take(1)==b"\x48","64-bit merge")
        opcode,dest=take(2)
        need(opcode in (1,41) and dest==200,"add/sub RCX into RAX")
        tail.append((index,opcode))
    need(text[pc:]==b"\xc3","terminal RET")
    return loads,tail


def transition(plan,w,text):
    n=(len(plan)+1)//2
    loads,tail=decode(text,w,n)
    state=[z.BitVec(f"x{i}",64) for i in range(6)]
    rows=[z.BitVec(f"r{i}",64) for i in range(12)]
    narrow=lambda t:z.Extract(w-1,0,t)
    def project(values):
        result=narrow(values[0])
        for i,op in tail:
            value=narrow(values[i])
            result=result+value if op==1 else result-value
        return result
    want=project(state)
    for base_index in (0,6):
        want=want+narrow(rows[base_index])
        for col,sign in enumerate(plan[1::2],1):
            term=narrow(rows[base_index+col])
            want=want+term if sign=="+" else want-term
    # Independent PADDQ operations have no carry between 64-bit lanes.
    lanes=state.copy()
    for src,dst in loads:
        for lane in (0,1):
            idx=2*dst+lane
            lanes[idx]=lanes[idx]+rows[src+lane]
    return loop.proof.obligation("two_row_projection",project(lanes)!=want,state+rows)


def bounds(pairs):
    j=z.BitVec("block",64)
    ptr=z.BitVec("base",64)
    rank=N-2*j
    at=ptr+96*j
    pre=z.And(z.ULT(j,N//2),z.ULE(ptr,(1<<64)-1-SPAN),ptr&7==0)
    failures=[z.ULT(rank,2),z.UGE(rank-2,rank),(rank-2!=0)!=z.ULT(j+1,N//2),
              z.ULT(at,ptr),z.UGT(at+96,ptr+SPAN),at+96!=ptr+96*(j+1)]
    for row in range(2):
        for pair in range(pairs):
            addr=at+48*row+16*pair
            end=addr+16
            failures.extend([z.ULT(addr,at+48*row),z.ULT(end,addr),
                             z.UGT(end,at+48*(row+1)),addr&7!=0])
    return loop.proof.obligation("decreasing_even_count_and_unaligned_reads",
                                z.And(pre,z.Or(*failures)),(j,ptr))


def generate(compiler,work,producer):
    programs=[]
    identities=[]
    for path,src,target in ((HERE/"packed_loop.hepta",SOURCE,producer),
                            (HERE.parent/"hia_multi_leaf/native/link.hepta",loop.LINK_SRC,loop.LINKER)):
        raw=fixed(path,src,1<<17)
        core=loop.assemble_program(raw)
        canonical=loop.render_assembly(core).encode()
        need(loop.assemble_program(canonical).canonical_bytes==core.canonical_bytes,"Core")
        tool=loop.invoke(compiler,raw,work)
        need(pin(tool)==target and tool==loop.invoke(compiler,canonical,work),"tool identity")
        programs.append(tool)
        identities.append(dict(source=src,core=core.sha256,program=target))
    emit,link=programs
    sample=packet("a+b-c",64)
    for i in range(18):
        loop.invoke(emit,sample[:i]+bytes([sample[i]^128])+sample[i+1:],work,True)
    for invalid in [sample[:1]+b"\x01"+sample[2:],sample[:2]+b"\x01"+sample[3:],sample[:-1],sample+b"\0"]:
        loop.invoke(emit,invalid,work,True)
    reads=[bounds(i) for i in (1,2,3)]
    rows=[]
    proofs=[]
    result={}
    for i,w,p in base.TRIPLES:
        obj=loop.invoke(emit,packet(p,w),work)
        lib=loop.invoke(link,obj,work)
        bound=loop.bind_scalar_leaf_artifact(obj,lib,"fold_loop")
        code=bound["text"]
        symbol={"name":"fold_loop","offset":0,"size":len(code),"global":True}
        need(bound["entry"]==0 and bound["text_vaddr"]==4096 and
             loop._reference_write_elf_object(code,[symbol],[])==obj,"exact SSE2 product")
        proofs.append(transition(p,w,code)["smt2_sha256"])
        need(code[-3] in (1,41),"terminal merge operation")
        corrupted=code[:-3]+bytes([code[-3]^40])+code[-2:]
        try:
            transition(p,w,corrupted)
        except ValueError as e:
            need(str(e).startswith("counterexample two_row_projection "),"arithmetic SAT")
        else:
            raise ValueError("wrong reduction accepted")
        # The first MOVDQU displacement must be zero.
        bad=code[:28]+b"\x60"+code[29:]
        try:
            decode(bad,w,(len(p)+1)//2)
        except ValueError as e:
            need(str(e)=="pair within the two rows","load displacement")
        else:
            raise ValueError("wrong load accepted")
        rows.append([p,w,pin(obj),pin(lib),pin(code),len(code)])
        result[i,w]=(lib,code)
    need(len(rows)==124 and pin(json.dumps(rows,separators=(",",":")).encode())==CORPUS,
         "independent packed object/image/text identities")
    return result,dict(identities=identities,ordered_records_sha256=CORPUS,records=rows,
                       step_unsat=len(proofs),step_digests=proofs,arithmetic_sat=124,
                       read_proofs=reads,displacements_rejected=124,invalid_packets=22,
                       solver=z.get_version_string())


def order(rng):
    result=[]
    for _ in range(4):
        seq=list(range(6))
        rng.shuffle(seq)
        for t in range(6):
            result.append([seq[(i+t)%6] for i in [0,1,5,2,4,3]])
    rng.shuffle(result)
    slots=Counter((k,j) for line in result for k,j in enumerate(line))
    pairs=Counter((a,b) for row in result for a,b in zip(row,row[1:]))
    need(len(result)==24 and len(slots)==36 and len(pairs)==30 and
         set(slots.values())==set(pairs.values())=={4},"balanced six-way panel")
    return result


def stats(rows):
    def ratios(group,left,right):
        i,j=PANEL.index(left),PANEL.index(right)
        cells=[median(t[i]/t[j] for t in row["ns"]) for row in group]
        return dict(median=median(cells),profiles=len(cells),
                    below_098=sum(v<0.98 for v in cells),above_102=sum(v>1.02 for v in cells),
                    within_two_percent=sum(0.98<=v<=1.02 for v in cells))
    result={}
    for w in (32,64,None):
        selected=[r for r in rows if not w or r["width"]==w]
        result[str(w or "all")]={a:{b:ratios(selected,a,b) for b in PANEL if a!=b} for a in PANEL[:3]}
    return result


def timed(original,packed,controls,libs,seed):
    raw=base.data()
    data=raw.tobytes()
    def alloc(alignment):
        # ctypes retains the backing allocation. Include an extra guard row.
        b=C.create_string_buffer(SPAN+48+63)
        address=(C.c_uint64*len(raw)).from_buffer(b,(alignment-C.addressof(b))%64)
        C.memmove(address,data,SPAN)
        need(C.addressof(address)%64==alignment and C.addressof(address)+SPAN<=base.FULL,
             "input alignment and extent")
        return address
    aligned=alloc(0)
    odd=alloc(8)
    libc=C.CDLL(None)
    cpu=libc.sched_getcpu
    cpu.restype=C.c_int
    cpu.argtypes=[]
    rng=random.Random(seed)
    profiles=base.TRIPLES.copy()
    rng.shuffle(profiles)
    driver=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.POINTER(C.c_uint64),C.c_uint64)
    records=[]
    for i,w,p in profiles:
        want=base.expected(p,w,raw)[0]
        with ExitStack() as stack:
            images=[original[i,w,"stream",s] for s in loop.STRATEGIES]+[packed[i,w]]
            jobs=[]
            mapped=[]
            for image,text in images:
                dl,fd=stack.enter_context(base.loaded(image))
                ptr=base.pointer(dl,"fold_loop",text)
                observe(fd,ptr,text)
                mapped.append((fd,ptr,text))
                jobs.append(driver(ptr))
            name=f"stream_{i}_{w}"
            for k in base.COMPILERS:
                ptr=base.pointer(libs[k],name,controls[k][1][name][1])
                jobs.append(driver(ptr))
            need(len(jobs)==len(PANEL)==6,"complete panel")
            schedule=order(rng)
            for idx in schedule[0]:
                func=jobs[idx]
                for wrong in (0,N-1,N+1):
                    need(func(None,aligned,wrong)==0,"count guard")
                need(func(None,odd,N)==want,"8 mod 16 input "+PANEL[idx])
                need(func(None,aligned,N)==want,"aligned input "+PANEL[idx])
            samples=[]
            cpus=[]
            for row in schedule:
                times=[None]*6
                edges=[None]*6
                for idx in row:
                    func=jobs[idx]
                    first=cpu()
                    begin=perf_counter_ns()
                    value=func(None,aligned,N)
                    dt=perf_counter_ns()-begin
                    last=cpu()
                    need(value==want and dt>0 and min(first,last)>=0,"timing "+PANEL[idx])
                    times[idx]=dt
                    edges[idx]=[first,last]
                samples.append(times)
                cpus.append(edges)
            for b in mapped:
                observe(*b)
            need(bytes(aligned)==bytes(odd)==data,"input mutation")
            records.append(dict(plan=p,width=w,checksum=want,order=schedule,ns=samples,cpus=cpus,
                                driver_mod64=[C.cast(fn,C.c_void_p).value%64 for fn in jobs]))
    by_key={(r["plan"],r["width"]):r["checksum"] for r in records}
    answers=[[p,w,str(by_key[p,w])] for i,w,p in base.TRIPLES]
    independent=pin(json.dumps(answers,separators=(",",":")).encode())
    need(independent=="6f0b248c22c2a17705022d7ded0cffa3d4d37e62e8136e3be443ba39509ae9e9",
         "independent lane interpreter")
    samples=len(records)*24*6
    migrations=sum(a!=b for row in records for sample in row["cpus"] for a,b in sample)
    return dict(panel=PANEL,answers_sha256=independent,mode="stream",table_sha256=pin(data),table_mod64=0,timetable_seed=seed,
                clock="perf_counter_ns",rounds=24,samples=samples,observed_cpu_changes=migrations,
                logical_records=samples*N,unaligned_checks=124*6,warmups=124*6,
                wrong_counts=124*6*3,summary=stats(records),observations=records,
                scope="Matched count guards. One FFI call, loads and reduction per sample. All times kept.",
                interpretation="Median of per-profile paired median time ratios. Below one is faster here.")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compiler",required=True,type=Path)
    gate=cli.add_mutually_exclusive_group(required=True)
    gate.add_argument("--identify",action="store_true",help="build only, do not run the new emitter")
    gate.add_argument("--emitter-sha256",help="independently approved packed emitter identity")
    cli.add_argument("--seed",type=int,default=97183831)
    cli.add_argument("--static-only",action="store_true")
    for key,name in zip((*base.COMPILERS,"ld","objdump"),("g++","clang++","rustc","ld","objdump"),strict=True):
        cli.add_argument("--"+key,default=name)
    opts=cli.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","native Linux x86-64")
    compiler=fixed(opts.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-packed-") as cwd:
        work=Path(cwd)
        if opts.identify:
            raw=fixed(HERE/"packed_loop.hepta",SOURCE,1<<17)
            doc=loop.assemble_program(raw)
            normalized=loop.render_assembly(doc).encode()
            need(loop.assemble_program(normalized).canonical_bytes==doc.canonical_bytes,"Core")
            executable=loop.invoke(compiler,raw,work)
            need(executable[:4]==b"\x7fELF" and executable==loop.invoke(compiler,normalized,work),
                 "matching ELF images")
            print(json.dumps(dict(source=SOURCE,core=doc.sha256,compiler=loop.COMPILER,
                                  bytes=len(executable),emitter=pin(executable),emitter_executed=False),
                             sort_keys=True,separators=(",",":")))
            return
        need(len(opts.emitter_sha256)==64 and all(c in "0123456789abcdef" for c in opts.emitter_sha256),
             "expected lowercase emitter identity")
        packed,checked=generate(compiler,work,opts.emitter_sha256)
        report=dict(schema="hepta.hia.sse2-stream-comparison.v1",driver=pin(Path(__file__).read_bytes()),
                    helper=DRIVER,compiler=loop.COMPILER,checked=checked,timing=None)
        if not opts.static_only:
            existing,scalar=loop.generate(compiler,work)
            report["scalar_corpus"]=scalar["corpus_order"]
            guarded=trial.guarded_sources()
            original=base.workloads
            try:
                base.workloads=lambda:guarded
                built,meta=base.build(base.tool_names(opts),work)
            finally:
                base.workloads=original
            report["compilation"]=meta
            with ExitStack() as stack:
                libs={k:stack.enter_context(base.loaded(built[k][0]))[0] for k in base.COMPILERS}
                report["timing"]=timed(existing,packed,built,libs,opts.seed)
        print(json.dumps(report,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
