"""Offline, fixed Linux x86-64 unsigned folds. Use --static-only before timing."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import contextmanager
import ctypes as C
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
from statistics import median
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
HELPER = "04e7850b5ff1c25da72f5425ec22dd85df154ae6b8eceda2ab09bd81ddd09edd"
if sha256((HERE/"typed_linux.py").read_bytes()).hexdigest() != HELPER:
    raise ValueError("unexpected typed_linux.py")
sys.path.insert(0, str(HERE))
from typed_linux import INDEX, FULL, code, expected_code, fixed, need, observe, pin, plans, sealed

COMPILERS = ("gxx","clangxx","rustc")
PANEL = ("hia", *COMPILERS, *(k+"_inline" for k in COMPILERS))
N = 32768
SEED = 97183831
TRIPLES = [(i,w,p) for i,p in enumerate(plans()) for w in (32,64)]
MODES = ("stream","chain")
CPP = ["-x","c++","-std=c++17","-O3","-march=x86-64","-mtune=generic","-fPIC",
       "-fno-exceptions","-fno-rtti","-c","compare.cc","-o","compare.o"]
RUST = ["--edition=2021","--crate-type=lib","--emit=obj","-Copt-level=3",
        "-Ctarget-cpu=x86-64","-Cpanic=abort","-Ccodegen-units=1","-Crelocation-model=pic",
        "compare.rs","-o","compare.o"]
LD = ["-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
      "--build-id=none","compare.o","-o","compare.so"]


def workloads():
    # Bit-identical unsigned arithmetic and memory access patterns. Inline
    # competitors own the whole loop. Every opaque leaf shares one driver.
    cpp = ["using u32=unsigned int; using u64=unsigned long long;",
           "static_assert(sizeof(u32)==4 && sizeof(u64)==8);"]
    rust = ["#![no_std]"]
    seen = set()
    for i,w,plan in TRIPLES:
        n = (len(plan)+1)//2
        typ, tag, shape = f"u{w}", f"{i}_{w}", f"{n}_{w}"
        names = "abcdef"[:n]
        ca = ",".join(typ+" "+c for c in names)
        ra = ",".join(c+":"+typ for c in names)
        ce = rexp = "a"
        for op,c in zip(plan[1::2], names[1:], strict=True):
            ce = "("+ce+op+c+")"
            rexp += ".wrapping_"+("add" if op=="+" else "sub")+"("+c+")"
        cpp.append(f'extern "C" {typ} leaf_{tag}({ca}){{return {ce};}}')
        rust.append(f'#[no_mangle] pub extern "C" fn leaf_{tag}({ra})->{typ}{{{rexp}}}')
        if shape not in seen:
            cpp.append(f"using ptr_{shape}={typ}(*)({ca});")
        for mode in MODES:
            chain = mode=="chain"
            first = 0x12345678 if chain else 0
            raw = [f"{typ}(p[6*i+{j}])" for j in range(n)]
            rr = [f"(*p.add(6*i+{j}) as {typ})" for j in range(n)]
            if chain:
                raw[0] = "(v^"+raw[0]+")"
                rr[0] = "(v^"+rr[0]+")"
            expr, rx = raw[0], rr[0]
            for j,op in enumerate(plan[1::2],1):
                expr = "("+expr+op+raw[j]+")"
                rx += ".wrapping_"+("add" if op=="+" else "sub")+"("+rr[j]+")"
            call = "fn("+",".join(raw)+")"
            for dynamic in (True,False):
                if dynamic and shape in seen:
                    continue
                name = mode+"_"+("dispatch_"+shape if dynamic else tag)
                arg = "ptr_"+shape+" fn" if dynamic else "const void*"
                term = call if dynamic else expr
                cpp.append(f'extern "C" u64 {name}({arg},const u64* p,u64 count){{'
                           f'{typ} v={first};for(u64 i=0;i<count;i++)'
                           f'{{v{("=" if chain else "+=")}{term};}}return v;}}')
            update = rx if chain else "v.wrapping_add("+rx+")"
            rust.append(f'#[no_mangle] pub unsafe extern "C" fn {mode}_{tag}'
                        f'(_unused:*const u8,p:*const u64,count:usize)->u64{{'
                        f'let mut v:{typ}={first};for i in 0..count{{v={update};}}v as u64}}')
        seen.add(shape)
    return {"cpp":"\n".join(cpp)+"\n","rust":"\n".join(rust)+"\n"}


def symbols(data, kind):
    """Read exact defined functions, excluding inter-function alignment."""
    need(data[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HHI",data,16)==(kind,62,1),"ELF target")
    table, = unpack_from("<Q",data,40)
    step,count = unpack_from("<HH",data,58)
    need(step==64 and table+step*count<=len(data),"ELF sections")
    sections = [unpack_from("<IIQQQQIIQQ",data,table+i*64) for i in range(count)]
    symbols, = [s for s in sections if s[1]==2]
    strings = sections[symbols[6]]
    names = data[strings[4]:strings[4]+strings[5]]
    entries = {}
    for at in range(symbols[4], symbols[4]+symbols[5],24):
        off,info,other,section,address,size = unpack_from("<IBBHQQ",data,at)
        if info!=0x12 or not section:
            continue
        name = names[off:names.index(b"\0",off)].decode("ascii")
        s = sections[section]
        pos = address - s[3]
        need(s[2]&4 and 0<=pos and 0<size<=s[5]-pos and name not in entries, "symbol extent "+name)
        entries[name] = (address, data[s[4]+pos:s[4]+pos+size])
    return entries


def affine(text, w, plan):
    """Interpret the actual integer leaf in Z/(2^w) on the declared arguments.

    The closed vocabulary has no writes to nonvolatile registers, memory or
    control flow, except the exact terminal RET. Arithmetic on a wider GPR
    also gives the same low w bits. No comparison of unspecified result bits.
    """
    n = (len(plan)+1)//2
    mask = (1<<w)-1
    zero = (0,)*6
    regs = {r:tuple(int(i==k) for i in range(6))
            for k,r in enumerate((7,6,2,1,8,9)[:n])}
    def setreg(reg,val):
        need(reg in {0,1,2,6,7,8,9,10,11},"nonvolatile or stack register")
        regs[reg] = val
    def add(x,y,scale=1):
        return tuple((a+scale*b)&mask for a,b in zip(x,y,strict=True))
    def get(r):
        need(r in regs,"uninitialized register")
        return regs[r]
    pos, ins = 0,0
    def take():
        nonlocal pos
        need(pos<len(text),"short function")
        pos += 1
        return text[pos-1]
    if text.startswith(bytes.fromhex("f30f1efa")):
        pos = 4
        ins += 1
    while pos<len(text):
        ins += 1
        op = take()
        if op==0xc3:
            expected = (1,)+tuple(1 if s=="+" else mask for s in plan[1::2])+(0,)*(6-n)
            need(pos==len(text) and get(0)==expected,"wrong low-bit function")
            return ins
        rex = 0
        if 0x40<=op<0x50:
            rex,op = op,take()
        bits = 64 if rex&8 else 32
        m = take()
        dst = ((m>>3)&7) + (8 if rex&4 else 0)
        src = (m&7) + (8 if rex&1 else 0)
        if op==0x8d:
            need(bits>=w and m>>6 in (0,1,2),"LEA width or form")
            index = zero
            if (m&7)==4:
                sib = take()
                src = (sib&7)+(8 if rex&1 else 0)
                idx = ((sib>>3)&7)+(8 if rex&2 else 0)
                if idx!=4:
                    index = add(zero,get(idx),1<<(sib>>6))
            need(not ((src&7)==5 and (m>>6)==0),"absolute or PC-relative LEA")
            for _ in range((0,1,4)[m>>6]):
                need(take()==0,"unexpected LEA displacement")
            setreg(dst,add(get(src),index))
            continue
        need(m>>6==3,"unexpected memory operand")
        if op in (0x31,0x33) and dst==src:
            setreg(dst,zero)
            continue
        need(bits>=w,"narrow arithmetic")
        if op in (0x89,0x01,0x29):
            dst,src=src,dst
        if op in (0x89,0x8b):
            setreg(dst,get(src))
        elif op in (1,3,0x29,0x2b):
            setreg(dst,add(get(dst),get(src),1 if op in (1,3) else -1))
        elif op==0xf7 and dst==3:
            setreg(src,add(zero,get(src),-1))
        else:
            raise ValueError("unsupported integer instruction")
    raise ValueError("missing RET")


def hia_products(root):
    rows = json.loads(fixed(root/"index.json",INDEX,1<<20))
    need(len(rows)==124,"typed index")
    result = {}
    for i,w,plan in TRIPLES:
        p,width,expected = rows[2*i+int(w==64)]
        need((p,width)==(plan,w),"product order")
        def load(key):
            n,identity = expected[key]
            raw = fixed(root/f"{i}-{w}-{key}",identity,32768)
            need(n==len(raw),"product extent")
            return raw
        x = expected_code(plan,w)[0]
        obj,lib = load("x86"),load("xlink")
        code(obj,62,False,x)
        code(lib,62,True,x)
        for raw,kind in ((obj,1),(lib,3)):
            need(symbols(raw,kind)["combine"][1]==x,"function identity")
        result[i,w]=(lib,x)
    return result


def tool_names(opts):
    paths = {}
    for key in (*COMPILERS,"ld","objdump"):
        found = shutil.which(getattr(opts,key))
        need(found is not None,"missing "+key)
        paths[key] = Path(found).resolve(strict=True)
    need(paths["rustc"].name!="rustup","supply rustup which rustc, resolved in advance")
    return paths


def build(paths,work):
    sources = workloads()
    env = dict(PATH=os.environ.get("PATH","/usr/bin:/bin"), LC_ALL="C",TMPDIR=str(work),
               SOURCE_DATE_EPOCH="1", HOME=str(work))
    def invoke(k,params,cwd=work):
        run = subprocess.run([paths[k],*params],cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                             capture_output=True,timeout=100)
        need(run.returncode==0,k+": "+run.stderr.decode("utf-8","replace")[:1200])
        return run.stdout
    tools = {k:dict(sha256=pin(p.read_bytes()),version=invoke(k,["--version"]).decode().splitlines()[0])
             for k,p in paths.items()}
    built,meta = {},{}
    for k in COMPILERS:
        d = work/k
        d.mkdir(mode=0o700)
        is_rust = k=="rustc"
        raw = sources["rust" if is_rust else "cpp"].encode("ascii")
        (d/("compare.rs" if is_rust else "compare.cc")).write_bytes(raw)
        invoke(k,RUST if is_rust else CPP,d)
        invoke("ld",LD,d)
        obj,library = (d/"compare.o").read_bytes(),(d/"compare.so").read_bytes()
        before,after = symbols(obj,1),symbols(library,3)
        dis = invoke("objdump",["-d","--no-show-raw-insn","compare.so"],d).decode("ascii","replace")
        calls = [int(addr,16) for addr in re.findall(r"^\s*([0-9a-fA-F]+):\s+callq?\s",dis,re.M)]
        inline,dispatch = 0,0
        for i,w,p in TRIPLES:
            tag = f"{i}_{w}"
            leaf = "leaf_"+tag
            need(before[leaf][1]==after[leaf][1],"linked leaf differs: "+k+leaf)
            for mode in MODES:
                start,text = after[mode+"_"+tag]
                need(not any(start<=pc<start+len(text) for pc in calls),"out-of-line call in inline context")
                inline+=1
        if k=="gxx":
            for n in range(2,7):
                for w in (32,64):
                    for mode in MODES:
                        addr,body = after[f"{mode}_dispatch_{n}_{w}"]
                        need(any(addr<=pc<addr+len(body) for pc in calls),"missing public-call boundary")
                        dispatch+=1
        built[k]=(library,after)
        meta[k]=dict(source=pin(raw),object=pin(obj),image=pin(library),linked_leaf_matches=124,
                     inline_loops_without_call=inline,checked_dispatch_loops=dispatch)
    return built,dict(tools=tools,builds=meta,cpp_flags=CPP,rust_flags=RUST,link_flags=LD)


def compare(hia,built):
    counts = {k:Counter() for k in COMPILERS}
    records = []
    for i,w,p in TRIPLES:
        x = hia[i,w][1]
        row = dict(plan=p,width=w,code={},instructions={},entry_mod64={"hia":0})
        for k in ("hia",*COMPILERS):
            offset,raw = (0,x) if k=="hia" else built[k][1][f"leaf_{i}_{w}"]
            try:
                count = affine(raw,w,p)
            except ValueError as err:
                raise ValueError(f"{k} u{w} {p} {raw.hex()} {err}") from err
            row["code"][k] = raw.hex()
            row["instructions"][k] = count
            row["entry_mod64"][k] = offset%64
            if k!="hia":
                c = counts[k]
                c["compared"]+=1
                c["same_bytes"]+=int(x==raw)
                c["same_instructions"]+=int(count==row["instructions"]["hia"])
                c["hia_shorter_bytes"]+=int(len(x)<len(raw))
                c["hia_longer_bytes"]+=int(len(x)>len(raw))
        records.append(row)
    return dict(comparisons=counts,linked_leaves=records,
                baseline="x86-64 generic, unsigned modulo 2^width, System V",
                all_identical=all(v["same_bytes"]==124 for v in counts.values()),
                affine_checks=len(records)*4)


@contextmanager
def loaded(blob):
    with sealed(blob) as (fd,path):
        lib=C.CDLL(path,mode=os.RTLD_LOCAL|os.RTLD_NOW)
        try:
            yield lib,fd
        finally:
            _ctypes.dlclose(lib._handle)


def pointer(lib,sym,text):
    addr=C.cast(getattr(lib,sym),C.c_void_p).value
    need(addr and C.string_at(addr,len(text))==text,"loaded bytes differ: "+sym)
    return addr


def data():
    raw=array("Q")
    state=0xa6c24795a4719d3e
    for _ in range(N*6):
        state^=state<<13 & FULL
        state^=state>>7
        state^=state<<17 & FULL
        raw.append(state)
    need(raw.itemsize==8,"64-bit input required")
    return raw


def expected(plan,w,raw):
    # Python computes both checksums from exactly the same table without
    # calling the compared code or using a wall-clock sample as an oracle.
    mask=(1<<w)-1
    signs=tuple(1 if c=="+" else -1 for c in plan[1::2])
    stream,chain=0,0x12345678
    for j in range(0,len(raw),6):
        delta=0
        for k,s in enumerate(signs,1):
            delta+=s*raw[j+k]
        stream=(stream+raw[j]+delta)&mask
        chain=((chain^raw[j])+delta)&mask
    return stream,chain


def orders(rng):
    # A balanced Williams design over seven alternatives and its reversal.
    panel=list(range(len(PANEL)))
    rng.shuffle(panel)
    base=[0,1,6,2,5,3,4]
    result=[]
    for t in range(7):
        row=[panel[(b+t)%7] for b in base]
        result.extend([row,row[::-1]])
    rng.shuffle(result)
    return result


def ratios(group,mode,k):
    other=PANEL.index(k)
    all_pairs=[]
    for row in group:
        rounds=row[mode]["ns"]
        all_pairs.append(median(times[0]/times[other] for times in rounds))
    return dict(hia_over_reference_median=median(all_pairs),profiles=len(group),
                below_one=sum(x<1 for x in all_pairs),above_one=sum(x>1 for x in all_pairs),
                in_two_percent_band=sum(0.98<=x<=1.02 for x in all_pairs))


def timed(hia,built,libs):
    raw=data()
    address=(C.c_uint64*len(raw)).from_buffer(raw)
    libc=C.CDLL(None)
    cpu=libc.sched_getcpu
    cpu.restype=C.c_int
    cpu.argtypes=[]
    rng=random.Random(SEED)
    sequence=TRIPLES.copy()
    rng.shuffle(sequence)
    records=[]
    driver=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.POINTER(C.c_uint64),C.c_uint64)
    def func(k,name):
        return pointer(libs[k],name,built[k][1][name][1])
    for i,w,plan in sequence:
        n=(len(plan)+1)//2
        tag=f"{i}_{w}"
        image,text=hia[i,w]
        stream,chain=expected(plan,w,raw)
        with loaded(image) as (lib,fd):
            leaf=pointer(lib,"combine",text)
            observe(fd,leaf,text)
            addresses=[leaf]+[func(k,"leaf_"+tag) for k in COMPILERS]
            # Direct typed ABI spot checks, outside all timed intervals.
            T=C.c_uint32 if w==32 else C.c_uint64
            for entry in addresses:
                f=C.CFUNCTYPE(T,*([T]*n))(entry)
                for j in range(0,192,6):
                    args=raw[j:j+n]
                    sol=args[0]+sum((1 if op=="+" else -1)*v
                                   for op,v in zip(plan[1::2],args[1:],strict=True))
                    need(f(*args)==sol&((1<<w)-1),"single-call mismatch "+tag)
            record=dict(plan=plan,width=w)
            modes=list(MODES)
            rng.shuffle(modes)
            for mode in modes:
                want=stream if mode=="stream" else chain
                dispatch=driver(func("gxx",f"{mode}_dispatch_{n}_{w}"))
                jobs=[(dispatch,ptr,address,N) for ptr in addresses]
                jobs.extend((driver(func(k,mode+"_"+tag)),None,address,N) for k in COMPILERS)
                trial=orders(rng)
                need(len(jobs)==len(PANEL)==7,"panel")
                for idx in trial[0]:
                    fn,*argv=jobs[idx]
                    need(fn(*argv)==want,"warmup mismatch "+PANEL[idx]+" "+tag+" "+mode)
                samples,cpus=[],[]
                for permutation in trial:
                    values=[None]*7
                    cores=[None]*7
                    for idx in permutation:
                        fn,*argv=jobs[idx]
                        first=cpu()
                        begin=perf_counter_ns()
                        value=fn(*argv)
                        dt=perf_counter_ns()-begin
                        last=cpu()
                        need(value==want and dt>0,"timing mismatch "+PANEL[idx]+" "+tag+" "+mode)
                        values[idx]=dt
                        cores[idx]=[first,last]
                    samples.append(values)
                    cpus.append(cores)
                record[mode]=dict(checksum=want,ns=samples,order=trial,cpus=cpus)
            observe(fd,leaf,text)
            records.append(record)
    summary={}
    for w in (32,64,None):
        selected=[r for r in records if not w or r["width"]==w]
        summary[str(w or "all")]={mode:{k:ratios(selected,mode,k) for k in PANEL[1:]} for mode in MODES}
    transitions=sum(a!=b for row in records for mode in MODES
                    for sample in row[mode]["cpus"] for a,b in sample)
    return dict(panel=PANEL,modeled_input_rows=N,row_words=6,table_sha256=pin(raw.tobytes()),
                timetable_seed=SEED,clock="perf_counter_ns",samples_per_cell=14,
                observed_cpu_changes=transitions,samples=len(records)*2*14*7,
                logical_fold_evaluations=len(records)*2*14*7*N,
                spot_checks=len(records)*4*32,warmups=len(records)*2*7,
                affinity_changed=False,summary=summary,observations=records,
                details=[
                    "The first four entries use the same compiled indirect-call loop.",
                    "The final three optimize whole expressions in their own loops without an ABI call.",
                    "stream sums independent outputs. chain XORs the previous return into argument zero.",
                    "One sample includes dispatch from Python, loop, loads and checksum. No compile time.",
                    "Samples and CPU pairs are in panel order. order records actual execution order.",
                    "Ratios use medians of paired per-round ratios, then the median over plans.",
                    "Raw wall time includes all scheduling interruptions and observed CPU changes.",
                    "Below one means a shorter HIA time here. No language-wide inference."])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--products",required=True,type=Path)
    cli.add_argument("--static-only",action="store_true")
    for key,name in zip((*COMPILERS,"ld","objdump"),("g++","clang++","rustc","ld","objdump"),strict=True):
        cli.add_argument("--"+key,default=name)
    opts=cli.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","native Linux x86-64")
    paths=tool_names(opts)
    hia=hia_products(opts.products.resolve(strict=True))
    with TemporaryDirectory(prefix="hia-compare-") as cwd:
        built,meta=build(paths,Path(cwd))
        static=compare(hia,built)
        report=dict(schema="hepta.hia.typed-x86-comparison.v1",status="PASS",input_index=INDEX,
                    driver=pin(Path(__file__).read_bytes()),helper=HELPER,compilation=meta,
                    static=static,static_only=opts.static_only,timing=None)
        if not opts.static_only and not static["all_identical"]:
            with loaded(built["gxx"][0]) as (g,_), loaded(built["clangxx"][0]) as (c,_), \
                 loaded(built["rustc"][0]) as (r,_):
                report["timing"]=timed(hia,built,dict(gxx=g,clangxx=c,rustc=r))
        print(json.dumps(report,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
