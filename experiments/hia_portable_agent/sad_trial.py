"""Variable-length byte-image absolute differences on Linux x86-64 AVX-512BW."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes as C
import json
import os
from pathlib import Path
import platform
import random
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from time_fusion import base, loop, need, pin, wire, observe, CPP, RUST

SOURCE = "1964329a69d6e2c1b9e0efb3bd9338cc9ad605caf649bf486420f786a4ee555e"
EMITTER = "31a5689a99b96bc478643a60b7cfe5c5f2be417b25889f00756b643c74fae8d6"
LIMIT = 1 << 24
SCHEMA = "hepta.hia.image-sad.v1"
TRAIN = (49153, 65536, 98291, 131079, 262144, 393217, 786461, 1572864, 3145733)
SHAPES = ((240, 175), (257, 255), (352, 240), (512, 288), (641, 359), (800, 600),
          (1280, 720), (1920, 1080), (2049, 1537))
HOLDOUT = tuple(w*h for w, h in SHAPES)
ALIGNMENTS = ((0, 0), (3, 19))
FAMILIES = ("hia", *base.COMPILERS)
PANEL = ["hia_one", "hia_four"] + [k+"_"+method for k in base.COMPILERS
                                    for method in ("direct", "vector")]
PIXEL = b"""hia-asm.v2 hepta.hia.program.v8 pixel
exports(combine)
fn combine(a:u8,b:u8) -> (u64) effects() entry(start)
block start(*)
  less:bool = compare.lt(a,b)
  ab:u8 = int.sub.wrap(a,b)
  ba:u8 = int.sub.wrap(b,a)
  delta:u8 = select(less,ba,ab)
  value:u64 = int.cast(delta) {"mode":"wrap"}
  ret(value)
end
"""


def request(core, unroll, *, reduction, limit):
    """Bind this exact scalar Core to an explicit unsigned sum over two spans."""
    checked = loop.proof.verify_program(core)
    need(checked.canonical_bytes == loop.assemble_program(PIXEL).canonical_bytes, "pixel Core")
    need(type(unroll) is int and unroll in (1, 4) and reduction == "sum_u64" and
         type(limit) is int and limit == LIMIT, "explicit SAD reduction")
    return bytes([unroll]) + b"sad_bytes"


def reference(unroll):
    """Construct the only two allowed functions, resolving all relative branches."""
    q = bytearray.fromhex("31c0 4881fa00000001 7601 c3 c5f9efc0")
    if unroll == 4:
        q += bytes.fromhex("c5f1efc9 c5e9efd2 c5e1efdb")
    for blocks in ((4, 1) if unroll == 4 else (1,)):
        def immediate(reg):
            length = blocks * 64
            size = 1 if length < 128 else 4
            return bytes([0x48, 0x83 if size == 1 else 0x81, reg]) + length.to_bytes(size, "little")
        q += immediate(0xfa) + b"\x72\0"
        start = len(q)
        for r in range(blocks):
            # VMOVDQU64 left, VPSADBW right, VPADDQ. disp8 scales by 64.
            q += bytes.fromhex("62f1fe486f") + (bytes([0x67, r]) if r else b"\x27")
            q += bytes.fromhex("62f15d48f6") + (bytes([0x66, r]) if r else b"\x26")
            q += bytes([0x62, 0xf1, 0xfd-8*r, 0x48, 0xd4, 0xc4+8*r])
        for reg in (0xc7, 0xc6, 0xea, 0xfa):
            q += immediate(reg)
        q += b"\x73"
        q += (start - len(q) - 1).to_bytes(1, "little", signed=True)
        if blocks == 4:
            q += bytes.fromhex("62f1fd48d4c1 62f1ed48d4d3 62f1fd48d4c2")
        need(len(q)-start < 128, "short forward edge")
        q[start-1] = len(q)-start
    q += bytes.fromhex("4885d2 7400")
    start = len(q)
    # RDX now lies in [0,63]. Only nonzero remainders reach the mask.
    q += bytes.fromhex("89d1 b801000000 48d3e0 48ffc8 c4e1fb92c8 "
                       "62f17fc96f27 62f17fc96f2e 62f15d48f6e5 62f1fd48d4c4")
    q[start-1] = len(q)-start
    q += bytes.fromhex("62f3fd483bc101 c5fdd4c1 c4e37d39c101 c5f9d4c1 c5f877 "
                       "66480f7ec0 660f73d808 66480f7ec1 4801c8 c3")
    return bytes(q)


def arithmetic():
    obligations = []
    def prove(name, bad, regs):
        obligations.append(loop.proof.obligation(name, bad, regs))

    x, y = z.BitVecs("x y", 64)
    a, b = z.Extract(7, 0, x), z.Extract(7, 0, y)
    lhs = z.ZeroExt(56, z.If(z.ULT(a, b), b-a, a-b))
    aa, bb = x & 255, y & 255
    rhs = z.If(z.UGE(aa, bb), aa-bb, bb-aa)
    prove("pixel_abs", lhs != rhs, [x, y])
    n, rem, ptr, lane = z.BitVecs("n rem ptr lane", 64)
    pre = z.And(z.ULE(n, LIMIT), z.ULE(rem, n), z.ULE(ptr, base.FULL-n))
    at = ptr + (n-rem)
    for step in (256, 64):
        bad = z.Or(z.ULT(at, ptr), z.ULT(at+step, at), z.UGT(at+step, ptr+n),
                   z.UGE(rem-step, rem), at+step != ptr + (n-(rem-step)))
        prove(f"step_{step}", z.And(pre, z.UGE(rem, step), bad), [n, rem, ptr])
    mask = (z.BitVecVal(1, 64) << rem) - 1
    enabled = z.LShR(mask, lane) & 1 == 1
    bad = z.Or(enabled != z.ULT(lane, rem),
               z.And(enabled, z.Or(z.ULT(at+lane, ptr), z.UGE(at+lane, ptr+n))))
    prove("masked_byte", z.And(pre, z.ULT(rem, 64), z.ULT(lane, 64), bad), [n, rem, ptr, lane])
    prove("exact_maximum", z.And(z.ULE(n, LIMIT), z.UGT(n*255, (1 << 32)-1)), [n])
    regs = [z.BitVec(f"p{i}", 64) for i in range(32)]
    def add(p, q):
        return [a+b for a, b in zip(p, q, strict=True)]
    def horizontal(v):
        for half in (4, 2, 1):
            v = add(v[:half], v[half:])
        return v[0]
    combined = add(add(regs[:8], regs[8:16]), add(regs[16:24], regs[24:32]))
    prove("four_accumulators", horizontal(combined) != sum(regs), regs)
    return obligations


def inspect_vectors(path, code, work, unroll):
    target = work / f"sad-{unroll}"
    target.write_bytes(code)
    plain = subprocess.run([path, "-D", "-b", "binary", "-m", "i386:x86-64", "-Mintel",
                            "--no-show-raw-insn", target], cwd=work, capture_output=True,
                           check=True, timeout=10).stdout.decode("ascii", "replace")
    actual = [re.sub(r"\s+", "", s.lower()) for s in
              re.findall(r"^\s*[0-9a-f]+:\s+(.+)$", plain, re.M)]
    expected = [f"vpxorxmm{r},xmm{r},xmm{r}" for r in range(unroll)]
    for count in ((4, 1) if unroll == 4 else (1,)):
        for r in range(count):
            off = f"+0x{64*r:x}" if r else ""
            expected += [f"vmovdqu64zmm4,zmmwordptr[rdi{off}]",
                         f"vpsadbwzmm4,zmm4,zmmwordptr[rsi{off}]",
                         f"vpaddqzmm{r},zmm{r},zmm4"]
        if count == 4:
            expected += ["vpaddqzmm0,zmm0,zmm1", "vpaddqzmm2,zmm2,zmm3", "vpaddqzmm0,zmm0,zmm2"]
    expected += ["kmovqk1,rax", "vmovdqu8zmm4{k1}{z},zmmwordptr[rdi]",
                 "vmovdqu8zmm5{k1}{z},zmmwordptr[rsi]", "vpsadbwzmm4,zmm4,zmm5", "vpaddqzmm0,zmm0,zmm4",
                 "vextracti64x4ymm1,zmm0,0x1", "vpaddqymm0,ymm0,ymm1", "vextracti128xmm1,ymm0,0x1",
                 "vpaddqxmm0,xmm0,xmm1", "vzeroupper"]
    need(not any("(bad)" in op for op in actual) and
         [op for op in actual if op.startswith(("v", "k"))] == expected, "decoded operands " + str(actual))
    return actual


def generate(compiler, paths, work):
    programs = []
    for path, source, target in (
        (HERE/"sad_loop.hepta", SOURCE, EMITTER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, source, 1 << 17)
        parsed = loop.assemble_program(raw)
        canonical = loop.render_assembly(parsed).encode()
        need(loop.assemble_program(canonical).canonical_bytes == parsed.canonical_bytes, "Core")
        exe = loop.invoke(compiler, raw, work)
        need(pin(exe) == target and exe == loop.invoke(compiler, canonical, work), "producer")
        programs.append(exe)
    emit, link = programs
    products, records = [], []
    core = loop.assemble_program(PIXEL)
    for k in (1, 4):
        packet = request(core, k, reduction="sum_u64", limit=LIMIT)
        for invalid in [packet[:-1], packet+b"\0", *[
                packet[:j]+bytes([packet[j] ^ 128])+packet[j+1:] for j in range(10)]]:
            loop.invoke(emit, invalid, work, True)
        obj = loop.invoke(emit, packet, work)
        lib = loop.invoke(link, obj, work)
        bound = loop.bind_scalar_leaf_artifact(obj, lib, "sad_bytes")
        code = bound["text"]
        symbol = {"name": "sad_bytes", "offset": 0, "size": len(code), "global": True}
        need(bound["entry"] == 0 and bound["text_vaddr"] == 4096 and
             code == reference(k) and loop._reference_write_elf_object(code, [symbol], []) == obj,
             "whole SAD object")
        decoded = inspect_vectors(paths["objdump"], code, work, k)
        records.append(dict(unroll=k, packet=packet.hex(), object=pin(obj), image=pin(lib),
                            text=pin(code), size=len(code), decoded=decoded))
        products.append((lib, code))
    return products, records


CPP_SRC = b"""#include <immintrin.h>
using u8=unsigned char;
using u64=unsigned long long;
extern "C" u64 direct(const u8* a,const u8* b,u64 n){
    if(n>16777216)return 0;
    u64 sum=0;
    for(u64 i=0;i<n;i++){
        int d=int(a[i])-int(b[i]);
        sum+=d<0?-d:d;
    }
    return sum;
}
static inline __m512i term(const u8* a,const u8* b){
    return _mm512_sad_epu8(_mm512_loadu_si512(a),_mm512_loadu_si512(b));
}
extern "C" u64 vector(const u8* a,const u8* b,u64 n){
    if(n>16777216)return 0;
    __m512i x=_mm512_setzero_si512(),y=x,z=x,w=x;
    while(n>=256){
        x=_mm512_add_epi64(x,term(a,b));
        y=_mm512_add_epi64(y,term(a+64,b+64));
        z=_mm512_add_epi64(z,term(a+128,b+128));
        w=_mm512_add_epi64(w,term(a+192,b+192));
        a+=256; b+=256; n-=256;
    }
    x=_mm512_add_epi64(_mm512_add_epi64(x,y),_mm512_add_epi64(z,w));
    while(n>=64){
        x=_mm512_add_epi64(x,term(a,b));
        a+=64; b+=64; n-=64;
    }
    if(n){
        const __mmask64 m=(1ULL<<n)-1;
        x=_mm512_add_epi64(x,_mm512_sad_epu8(_mm512_maskz_loadu_epi8(m,a),
                                             _mm512_maskz_loadu_epi8(m,b)));
    }
    return _mm512_reduce_add_epi64(x);
}
"""

RUST_SRC = b"""#![no_std]
use core::arch::x86_64::*;
#[no_mangle]
pub unsafe extern "C" fn direct(a:*const u8,b:*const u8,n:usize)->u64{
    if n>16777216{return 0;}
    let mut sum=0u64;
    for i in 0..n{
        sum+=(*a.add(i)).abs_diff(*b.add(i)) as u64;
    }
    sum
}
#[inline(always)]
unsafe fn term(a:*const u8,b:*const u8)->__m512i{
    _mm512_sad_epu8(_mm512_loadu_si512(a.cast()),_mm512_loadu_si512(b.cast()))
}
#[no_mangle]
pub unsafe extern "C" fn vector(mut a:*const u8,mut b:*const u8,mut n:usize)->u64{
    if n>16777216{return 0;}
    let mut x=_mm512_setzero_si512();
    let (mut y,mut z,mut w)=(x,x,x);
    while n>=256{
        x=_mm512_add_epi64(x,term(a,b));
        y=_mm512_add_epi64(y,term(a.add(64),b.add(64)));
        z=_mm512_add_epi64(z,term(a.add(128),b.add(128)));
        w=_mm512_add_epi64(w,term(a.add(192),b.add(192)));
        a=a.add(256); b=b.add(256); n-=256;
    }
    x=_mm512_add_epi64(_mm512_add_epi64(x,y),_mm512_add_epi64(z,w));
    while n>=64{
        x=_mm512_add_epi64(x,term(a,b));
        a=a.add(64); b=b.add(64); n-=64;
    }
    if n!=0{
        let m=(1u64<<n)-1;
        x=_mm512_add_epi64(x,_mm512_sad_epu8(_mm512_maskz_loadu_epi8(m,a.cast()),
                                             _mm512_maskz_loadu_epi8(m,b.cast())));
    }
    _mm512_reduce_add_epi64(x) as u64
}
"""


def build(paths, work):
    env = dict(PATH=os.environ.get("PATH", "/usr/bin:/bin"), LC_ALL="C",
               TMPDIR=str(work), HOME=str(work), SOURCE_DATE_EPOCH="1")
    def run(k, flags, cwd):
        p = subprocess.run([paths[k], *flags], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=100)
        need(p.returncode == 0, k + ": " + p.stderr.decode("utf-8", "replace")[:2000])
        return p.stdout.decode("ascii", "replace")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0],
                    sha256=pin(path.read_bytes())) for k, path in paths.items()}
    built, meta = {}, {}
    for k in base.COMPILERS:
        d = work / k
        d.mkdir(mode=0o700)
        rust = k == "rustc"
        source = RUST_SRC if rust else CPP_SRC
        (d / ("compare.rs" if rust else "compare.cc")).write_bytes(source)
        run(k, RUST if rust else CPP, d)
        run("ld", base.LD, d)
        image = (d/"compare.so").read_bytes()
        symbols = base.symbols(image, 3)
        dis = run("objdump", ["-d", "--no-show-raw-insn", "compare.so"], d)
        calls = [int(v, 16) for v in re.findall(r"^\s*([0-9a-fA-F]+):\s+callq?\s", dis, re.M)]
        sizes = {}
        for name in ("direct", "vector"):
            addr, text = symbols[name]
            need(not any(addr <= pc < addr+len(text) for pc in calls), "out-of-line call")
            sizes[name] = len(text)
        built[k] = image, symbols
        meta[k] = dict(source=pin(source), image=pin(image), sizes=sizes)
    return built, dict(tools=info, builds=meta, cpp=CPP, rust=RUST, link=base.LD)


def order(rng):
    rows = []
    for _ in range(3):
        perm = list(range(8))
        rng.shuffle(perm)
        for t in range(8):
            rows.append([perm[(t+j) % 8] for j in (0, 1, 7, 2, 6, 3, 5, 4)])
    rng.shuffle(rows)
    slots = Counter((j, k) for row in rows for j, k in enumerate(row))
    pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    need(len(slots) == 64 and len(pairs) == 56 and set(slots.values()) == set(pairs.values()) == {3},
         "balanced orders")
    return rows


def cases(phase, seed):
    test = phase == "holdout"
    lengths = HOLDOUT if test else TRAIN
    rng = random.Random(seed + int(test))
    seq = [(n, pos) for n in lengths for pos in ALIGNMENTS]
    rng.shuffle(seq)
    cache = {}
    for n, pos in seq:
        if n not in cache:
            data = random.Random((seed if test else 97031) * LIMIT + n)
            a = data.randbytes(n)
            b = data.randbytes(n)
            if test:
                b = bytes(max(0, min(255, x+(y & 15)-8)) for x, y in zip(a, b, strict=True))
            answer = sum(abs(x-y) for x, y in zip(a, b, strict=True))
            cache[n] = a, b, answer, [pin(a), pin(b)]
        a, b, answer, digests = cache[n]
        yield a, b, dict(n=n, mod64=list(pos), inputs=digests, answer=answer, order=order(rng))


def address(data, pos):
    storage = C.create_string_buffer(len(data)+63)
    offset = (pos-C.addressof(storage)) % 64
    view = (C.c_uint8*len(data)).from_buffer(storage, offset)
    need(C.addressof(view) % 64 == pos and C.addressof(view)+len(data) <= base.FULL,
         "image extent")
    C.memmove(view, data, len(data))
    return view


def edges(jobs):
    # Include every ordered byte pair, every tail and both sides of the
    # unroll threshold. The theoretical maximum fits in an unsigned u32.
    raw = bytes(range(256))
    a, b = b"".join(bytes([i])*256 for i in range(256)), raw*256
    count = 0
    for lpos, rpos in ALIGNMENTS:
        left, right = address(a, lpos), address(b, rpos)
        for n in (*range(514), 1023, 4095, 65535, 65536):
            want = sum(abs(x-y) for x, y in zip(a[:n], b[:n], strict=True))
            for fn in jobs:
                need(fn(left, right, n) == want, "length edge")
                count += 1
    left, right = address(bytes(LIMIT), 3), address(b"\xff"*LIMIT, 19)
    for fn in jobs:
        need(fn(left, right, LIMIT) == LIMIT*255, "upper length")
        for n in (LIMIT+1, base.FULL):
            need(fn(left, right, n) == 0, "invalid length")
        count += 3
    return count


def measure(jobs, phase, seed):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    records = []
    for a, b, row in cases(phase, seed):
        left, right = (address(raw, pos) for raw, pos in zip((a, b), row["mod64"], strict=True))
        n, want = row["n"], row["answer"]
        for j in row["order"][0]:
            need(jobs[j](left, right, n) == want, "warmup " + PANEL[j])
        row["ns"], row["cpus"] = [], []
        for seq in row["order"]:
            times, cpus = [None]*8, [None]*8
            for j in seq:
                fn = jobs[j]
                first = cpu()
                start = perf_counter_ns()
                answer = fn(left, right, n)
                elapsed = perf_counter_ns()-start
                last = cpu()
                need(answer == want and elapsed > 0 and min(first, last) >= 0, "timing " + PANEL[j])
                times[j], cpus[j] = elapsed, [first, last]
            row["ns"].append(times)
            row["cpus"].append(cpus)
        need(bytes(left) == a and bytes(right) == b, "unexpected writes")
        records.append(row)
    return records


def context(row):
    n = row["n"]
    group = "small" if n < 1 << 17 else "middle" if n < 1 << 19 else "large"
    return group + ("_shifted" if row["mod64"][0] else "_aligned")


def ratio(row, left, right):
    return median(ns[left]/ns[right] for ns in row["ns"])


def fit(rows):
    need(len(rows) == 18 and all(r["n"] in TRAIN for r in rows), "training only")
    result = {}
    for key in sorted({context(r) for r in rows}):
        group = [r for r in rows if context(r) == key]
        need(len(group) == 3, "three training lengths")
        result[key] = {}
        for j, family in enumerate(FAMILIES):
            first = 2*j
            gain = median(ratio(r, first+1, first) for r in group)
            result[key][family] = dict(choice=PANEL[first+int(gain < 0.98)], alternative_over_default=gain)
    return result


def score(rows, policy):
    def index(row, k):
        return PANEL.index(policy[context(row)][k]["choice"] if k in FAMILIES else k)
    def summary(group):
        result = {}
        for name in (*PANEL, *base.COMPILERS):
            values = [ratio(r, index(r, "hia"), index(r, name)) for r in group]
            result[name] = dict(cells=len(values), median=median(values),
                                faster_2pct=sum(v < 0.98 for v in values),
                                slower_2pct=sum(v > 1.02 for v in values))
        return result
    return dict(all=summary(rows), aligned=summary([r for r in rows if r["mod64"][0] == 0]),
                shifted=summary([r for r in rows if r["mod64"][0] != 0]),
                choices={k: dict(Counter(PANEL[index(r, k)] for r in rows)) for k in FAMILIES})


def metrics(report, replay=False):
    changes, samples = 0, 0
    for phase in ("train", "holdout"):
        if replay:
            for row, (_, _, exp) in zip(report[phase], cases(phase, report["seed"]), strict=True):
                need(all(row[k] == v for k, v in exp.items()), "input, answer or order")
        for row in report[phase]:
            need(len(row["ns"]) == 24, "round count")
            for ns, cpus in zip(row["ns"], row["cpus"], strict=True):
                need(len(ns) == len(cpus) == 8 and all(type(dt) is int and 0 < dt < 1 << 63 for dt in ns),
                     "elapsed times")
                for a, b in cpus:
                    need(type(a) is type(b) is int and min(a, b) >= 0, "CPU number")
                    changes += a != b
                    samples += 1
    need(samples == 6912 and report["edge_checks"] == 8312, "sample count")
    policy = fit(report["train"])
    need(policy == report["policy"], "changed policy")
    return dict(samples=samples, observed_cpu_changes=changes, edge_checks=report["edge_checks"],
                holdout=score(report["holdout"], policy))


def metadata():
    return dict(schema=SCHEMA, source=SOURCE, emitter=EMITTER, driver=pin(Path(__file__).read_bytes()),
                compiler=loop.COMPILER, linker=loop.LINKER, pixel=loop.assemble_program(PIXEL).sha256,
                proof=arithmetic(), solver=z.get_version_string(), invalid_packets=24, panel=PANEL,
                holdout_shapes=[list(shape) for shape in SHAPES], cpp=pin(CPP_SRC), rust=pin(RUST_SRC),
                scope="One FFI call per sample. No policy overhead. Raw CPU changes and all times kept.")


def replay(path):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report length")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and 0 <= report["seed"] < 1 << 32,
         "canonical report or seed")
    need(all(report[k] == v for k, v in metadata().items()), "identity")
    for k, row in zip((1, 4), report["products"], strict=True):
        code = reference(k)
        symbol = {"name": "sad_bytes", "offset": 0, "size": len(code), "global": True}
        obj = loop._reference_write_elf_object(code, [symbol], [])
        need(row["unroll"] == k and pin(code) == row["text"] and pin(obj) == row["object"],
             "reference function")
    controls = report["compilation"]
    need([controls[k] for k in ("cpp", "rust", "link")] == [CPP, RUST, base.LD], "compiler options")
    for k in base.COMPILERS:
        need(controls["builds"][k]["source"] == report["rust" if k == "rustc" else "cpp"],
             "native source")
    result = metrics(report, True)
    need(result == report["metrics"], "derived scores")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=738401)
    for k, name in zip((*base.COMPILERS, "ld", "objdump"),
                       ("g++", "clang++", "rustc", "ld", "objdump"), strict=True):
        cli.add_argument("--"+k, default=name)
    opts = cli.parse_args()
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32 and set(TRAIN).isdisjoint(HOLDOUT), "seed or overlap")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = base.tool_names(opts)
    report = metadata()
    with TemporaryDirectory(prefix="hia-sad-") as cwd:
        work = Path(cwd)
        products, report["products"] = generate(compiler, paths, work)
        if opts.static_only:
            sys.stdout.buffer.write(wire(report)+b"\n")
            return
        flags = [set(line.split(":", 1)[1].split()) for line in
                 Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
        need(flags and all({"avx2", "avx512f", "avx512bw"} <= f for f in flags), "AVX-512BW required")
        built, report["compilation"] = build(paths, work)
        with ExitStack() as stack:
            driver = C.CFUNCTYPE(C.c_uint64, C.POINTER(C.c_uint8), C.POINTER(C.c_uint8), C.c_uint64)
            jobs, mapped = [], []
            for image, text in products:
                lib, fd = stack.enter_context(base.loaded(image))
                ptr = base.pointer(lib, "sad_bytes", text)
                observe(fd, ptr, text)
                mapped.append((fd, ptr, text))
                jobs.append(driver(ptr))
            for k in base.COMPILERS:
                lib, _ = stack.enter_context(base.loaded(built[k][0]))
                for name in ("direct", "vector"):
                    jobs.append(driver(base.pointer(lib, name, built[k][1][name][1])))
            need(len(jobs) == len(PANEL), "complete panel")
            report["edge_checks"] = edges(jobs)
            report["seed"] = opts.seed
            report["train"] = measure(jobs, "train", opts.seed)
            report["policy"] = fit(report["train"])
            report["holdout"] = measure(jobs, "holdout", opts.seed)
            for binding in mapped:
                observe(*binding)
    report["metrics"] = metrics(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
