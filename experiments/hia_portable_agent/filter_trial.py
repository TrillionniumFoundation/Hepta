"""Bitmap-filtered sums: fixed and per-block HIA, C++ and Rust schedules."""
from __future__ import annotations

import argparse
from array import array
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
from time_loop import orders, ROUNDS

SOURCE = "b12de7daf2707fe7b29948f49c023eabfdc7c73f7a66c1143a1c9a185af84d5e"
EMITTER = "f0f0b53ee9a89fe29146fdaa34b760d9f4d001ed3671bb2b4edbcab029ce5745"
SCHEMA = "hepta.hia.bitmap-sum.v1"
LIMIT = 131072
CUTS = (64, 0, 8)
METHODS = ("sparse", "masked", "adaptive")
FAMILIES = ("hia", *base.COMPILERS)
PANEL = [k+"_"+m for k in FAMILIES for m in METHODS]
SHAPES = ("rare", "sparse", "boundary", "dense", "bursts", "shuffled")
SIZES = (256, LIMIT)
FILTER = b"""hia-asm.v2 hepta.hia.program.v8 filtered
exports(combine)
fn combine(flag:u64,amount:u64) -> (u64) effects() entry(start)
block start(*)
  zero:u64 = const 0
  keep:bool = compare.ne(flag,zero)
  value:u64 = select(keep,amount,zero)
  ret(value)
end
"""


def request(core, cutoff, *, contract):
    """One flag bit per row, least significant bit first within each word."""
    checked = loop.proof.verify_program(core)
    need(checked.canonical_bytes == loop.assemble_program(FILTER).canonical_bytes, "filter Core")
    need(contract == "sum_u64_over_bitmap64" and type(cutoff) is int and 0 <= cutoff <= 64,
         "explicit filtered sum and cutoff")
    return bytes([cutoff]) + b"sum_flags"


def reference(cut):
    """Independent byte model. No addresses or instruction bytes from a caller."""
    # Reject zero or >131072 blocks before reading either array.
    q = bytearray.fromhex("31c0 4885d2 7409 4881fa00000200 7601 c3")
    if cut < 64:
        for r in range(4):
            q += bytes([0xc5, 0xf9-8*r, 0xef, 0xc0+9*r])
    start = len(q)
    q += bytes.fromhex("488b0f 4885c9 7400")
    empty = len(q)
    if 0 < cut < 64:
        q += bytes.fromhex("f34c0fb8c1 4183f8") + bytes([cut, 0x77, 0])
        to_dense = len(q)
    if cut:
        inner = len(q)
        q += bytes.fromhex("f34c0fbcc1 4a0304c6 c4e2f0f3c9 75")
        q += (inner-len(q)-1).to_bytes(1, "little", signed=True)
    if 0 < cut < 64:
        q += bytes.fromhex("eb00")
        to_next = len(q)
        q[to_dense-1] = len(q)-to_dense
    if cut < 64:
        for lane in range(8):
            r = lane % 4
            q += bytes.fromhex("c5f990") + (bytes([0x4f, lane]) if lane else b"\x0f")
            q += bytes([0x62, 0xf1, 0xfd-8*r, 0x49, 0xd4])
            q += bytes([0x46+8*r, lane]) if lane else b"\x06"
    need(len(q)-empty < 128, "short forward edges")
    q[empty-1] = len(q)-empty
    if 0 < cut < 64:
        q[to_next-1] = len(q)-to_next
    q += bytes.fromhex("4883c708 4881c600020000 48ffca 0f85")
    q += (start-len(q)-4).to_bytes(4, "little", signed=True)
    if cut < 64:
        q += bytes.fromhex("62f1fd48d4c1 62f1ed48d4d3 62f1fd48d4c2 62f3fd483bc101 "
                           "c5fdd4c1 c4e37d39c101 c5f9d4c1 c5f877 "
                           "66480f7ec1 4801c8 660f73d808 66480f7ec1 4801c8")
    return bytes(q)+b"\xc3"


def decode(path, work, code, cut):
    raw = work / "arithmetic"
    raw.write_bytes(code)
    result = subprocess.run([path, "-D", "-b", "binary", "-m", "i386:x86-64", "-Mintel",
                             "--no-show-raw-insn", raw], cwd=work, check=True,
                            capture_output=True, timeout=10).stdout.decode("ascii", "replace")
    ops = [re.sub(r"\s+", "", s.lower()) for s in
           re.findall(r"^\s*[0-9a-f]+:\s+(.+)$", result, re.M)]
    need(not any("(bad)" in op for op in ops), "instruction decoding " + str(ops))
    if cut:
        need(all(item in ops for item in ("tzcntr8,rcx", "addrax,qwordptr[rsi+r8*8]", "blsrrcx,rcx")),
             "set-bit walk " + str(ops))
    if 0 < cut < 64:
        need("popcntr8,rcx" in ops and f"cmpr8d,0x{cut:x}" in ops, "cutoff " + str(ops))
    if cut < 64:
        for lane in range(8):
            mask = f"+0x{lane:x}" if lane else ""
            off = f"+0x{64*lane:x}" if lane else ""
            acc = lane % 4
            need(f"kmovbk1,byteptr[rdi{mask}]" in ops and
                 f"vpaddqzmm{acc}{{k1}},zmm{acc},zmmwordptr[rsi{off}]" in ops,
                 "mask or vector operand " + str(ops))
    return ops


def lemmas():
    proofs = []
    def prove(name, inputs, violation):
        lines = ["(set-logic QF_BV)"]
        lines.extend(f"(declare-fun {v.decl().name()} () (_ BitVec 64))" for v in inputs)
        lines.extend(["(assert " + violation.sexpr() + ")", "(check-sat)", ""])
        smt = "\n".join(lines)
        solver = z.SolverFor("QF_BV")
        solver.set(timeout=60000, random_seed=0)
        solver.from_string(smt)
        need(solver.check() == z.unsat, "counterexample or unresolved " + name)
        proofs.append(dict(name=name, sha256=pin(smt.encode("ascii")), result="unsat"))

    # A nonzero mask loses exactly the lowest selected bit at each BLSR.
    m, v, acc = z.BitVecs("mask amount acc", 64)
    low, rest = m & (-m), m & (m-1)
    prove("one_bit_removed", [m], z.And(m != 0, z.Or(
        low == 0, low & (low-1) != 0, low & rest != 0, low | rest != m,
        z.UGE(rest, m), low & m != low, m & (low-1) != 0)))
    # Under the TZCNT semantics, 1 << count is exactly this bit.
    lane = z.BitVec("lane", 64)
    bit = z.BitVecVal(1, 64) << lane
    pre = z.And(z.ULT(lane, 64), m & bit != 0, m & (bit-1) == 0)
    prove("lowest_bit_index", [m, lane], z.And(pre, z.Or(low != bit, z.UGT(8*lane+8, 512))))
    flag = z.LShR(m, lane) & 1
    contribution = z.If(flag != 0, v, z.BitVecVal(0, 64))
    masked = z.If(m & bit != 0, acc+v, acc)
    prove("masked_add_equals_select", [m, lane, v, acc],
          z.And(z.ULT(lane, 64), masked != acc+contribution))

    # Abstract deltas after masking. Pairwise folding of all 32 live lanes
    # commutes with incrementing any lane by the corresponding input.
    regs = [z.BitVec(f"r{i}", 64) for i in range(32)]
    deltas = [z.BitVec(f"d{i}", 64) for i in range(64)]
    state = regs[:]
    for j, d in enumerate(deltas):
        state[j % 32] += d
    def add(x, y):
        return [a+b for a, b in zip(x, y, strict=True)]
    result = add(add(state[:8], state[8:16]), add(state[16:24], state[24:32]))
    for half in (4, 2, 1):
        result = add(result[:half], result[half:])
    prove("projection", regs+deltas, result[0] != sum(regs)+sum(deltas))

    # A full-block contract. Check either array at the current cursor.
    ptr, n = z.BitVecs("ptr blocks", 64)
    for stride in (8, 512):
        fits = z.And(z.UGT(n, 0), z.ULE(n, LIMIT), z.ULE(ptr, base.FULL-n*stride))
        bound = ptr + n*stride
        prove(f"remaining_{stride}", [ptr, n], z.And(fits, z.Or(
            z.ULT(ptr+stride, ptr), z.UGT(ptr+stride, bound), z.UGE(n-1, n),
            ptr+stride + (n-1)*stride != bound, (n-1 == 0) != (n == 1))))
    return proofs


def generate(compiler, work, paths, core):
    tools = []
    for path, source, target in (
        (HERE/"filter_loop.hepta", SOURCE, EMITTER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, source, 1 << 17)
        parsed = loop.assemble_program(raw)
        normal = loop.render_assembly(parsed).encode()
        need(loop.assemble_program(normal).canonical_bytes == parsed.canonical_bytes, "Core")
        tool = loop.invoke(compiler, raw, work)
        need(pin(tool) == target and tool == loop.invoke(compiler, normal, work), "producer identity")
        tools.append(tool)
    emit, link = tools
    invalid = [bytes([k])+b"sum_flags" for k in range(65, 256)]
    sample = b"\x08sum_flags"
    invalid.extend([sample[:-1], sample+b"\0"]+
                   [sample[:j]+b"!"+sample[j+1:] for j in range(1, len(sample))])
    for bad in invalid:
        loop.invoke(emit, bad, work, True)
    products, records, disassembly = {}, [], {}
    for cut in range(65):
        packet = request(core, cut, contract="sum_u64_over_bitmap64")
        obj = loop.invoke(emit, packet, work)
        lib = loop.invoke(link, obj, work)
        bound = loop.bind_scalar_leaf_artifact(obj, lib, "sum_flags")
        code = bound["text"]
        symbol = {"name": "sum_flags", "offset": 0, "size": len(code), "global": True}
        need(code == reference(cut) and bound["entry"] == 0 and bound["text_vaddr"] == 4096 and
             loop._reference_write_elf_object(code, [symbol], []) == obj, "bitmap function")
        records.append([cut, packet.hex(), pin(obj), pin(lib), pin(code), len(code)])
        if cut in CUTS:
            disassembly[str(cut)] = decode(paths["objdump"], work, code, cut)
        products[cut] = (lib, code)
    need(len(invalid) == 202 and len({r[4] for r in records}) == 65, "threshold coverage")
    return products, dict(records=records, disassembly=disassembly, refused=len(invalid))


def controls(rust):
    """Give all native compilers the same set-bit walk and masked algorithm."""
    if rust:
        text = """#![no_std]
use core::arch::x86_64::*;
#[inline(always)]
unsafe fn sum<const CUT:u32>(m:*const u64, values:*const u64, blocks:usize)->u64{
    if blocks==0 || blocks>131072{return 0;}
    let mut scalar=0u64;
    let mut v0=_mm512_setzero_si512();
    let (mut v1,mut v2,mut v3)=(v0,v0,v0);
    for i in 0..blocks{
        let mut bits=*m.add(i);
        if bits==0{continue;}
        let p=values.add(64*i);
        if CUT==64 || (CUT!=0 && bits.count_ones()<=CUT){
            while bits!=0{
                scalar=scalar.wrapping_add(*p.add(bits.trailing_zeros() as usize));
                bits&=bits-1;
            }
        }else{
"""
        for j in range(8):
            v = f"v{j%4}"
            text += (f"            {v}=_mm512_mask_add_epi64({v},(bits>>{8*j}) as u8,{v},"
                     f"_mm512_loadu_si512(p.add({8*j}).cast()));\n")
        text += """        }
    }
    let both=_mm512_add_epi64(_mm512_add_epi64(v0,v1),_mm512_add_epi64(v2,v3));
    let mut lanes=[0u64;8];
    _mm512_storeu_si512(lanes.as_mut_ptr().cast(),both);
    for x in lanes{scalar=scalar.wrapping_add(x);}
    scalar
}
"""
        for name, cut in zip(METHODS, CUTS, strict=True):
            text += (f'#[no_mangle] pub unsafe extern "C" fn {name}(m:*const u64,p:*const u64,n:usize)'
                     f'->u64{{sum::<{cut}>(m,p,n)}}\n')
    else:
        text = """#include <immintrin.h>
using u64=unsigned long long;
template<unsigned CUT> static inline __attribute__((always_inline))
u64 fold(const u64* m,const u64* values,u64 blocks){
    if(blocks==0 || blocks>131072)return 0;
    u64 scalar=0;
    __m512i v0=_mm512_setzero_si512(),v1=v0,v2=v0,v3=v0;
    for(u64 i=0;i<blocks;++i){
        u64 bits=m[i];
        if(!bits)continue;
        const u64* p=values+64*i;
        if(CUT==64 || (CUT!=0 && __builtin_popcountll(bits)<=CUT)){
            while(bits){
                scalar+=p[__builtin_ctzll(bits)];
                bits&=bits-1;
            }
        }else{
"""
        for j in range(8):
            v = f"v{j%4}"
            text += (f"            {v}=_mm512_mask_add_epi64({v},__mmask8(bits>>{8*j}),{v},"
                     f"_mm512_loadu_si512(p+{8*j}));\n")
        text += """        }
    }
    auto both=_mm512_add_epi64(_mm512_add_epi64(v0,v1),_mm512_add_epi64(v2,v3));
    u64 lanes[8];
    _mm512_storeu_si512(lanes,both);
    for(auto x:lanes)scalar+=x;
    return scalar;
}
"""
        for name, cut in zip(METHODS, CUTS, strict=True):
            text += (f'extern "C" u64 {name}(const u64* m,const u64* p,u64 n)'
                     f'{{return fold<{cut}>(m,p,n);}}\n')
    return text.encode("ascii")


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
        src = controls(rust)
        (d/("compare.rs" if rust else "compare.cc")).write_bytes(src)
        run(k, RUST if rust else CPP, d)
        run("ld", base.LD, d)
        image = (d/"compare.so").read_bytes()
        symbols = base.symbols(image, 3)
        assembly = run("objdump", ["-d", "--no-show-raw-insn", "compare.so"], d)
        calls = [int(v, 16) for v in re.findall(r"^\s*([0-9a-fA-F]+):\s+callq?\s", assembly, re.M)]
        sizes = {}
        for method in METHODS:
            addr, text = symbols[method]
            need(not any(addr <= pc < addr+len(text) for pc in calls), "out-of-line native call")
            sizes[method] = len(text)
        built[k] = image, symbols
        meta[k] = dict(source=pin(src), image=pin(image), sizes=sizes)
    return built, dict(tools=info, builds=meta, cpp=CPP, rust=RUST, link=base.LD)


# A separate oracle iterates selected indices from a 256-entry byte table.
SELECTED = [[i for i in range(8) if mask >> i & 1] for mask in range(256)]


def expected(masks, amounts):
    need(len(amounts) == 64*len(masks), "logical extent")
    return sum(amounts[8*j+i] for j, mask in enumerate(masks.tobytes())
               for i in SELECTED[mask]) & base.FULL


def masks_for(seed, n, shape):
    key = "bursts" if shape == "shuffled" else shape
    rng = random.Random((seed << 24) + 16*n + SHAPES.index(key))
    def word(j):
        if key == "rare":
            return 1 << rng.randrange(64) if j % 16 == 0 else 0
        if key in ("sparse", "boundary"):
            count = rng.randint(1, 4) if key == "sparse" else rng.randint(7, 9)
            return sum(1 << b for b in rng.sample(range(64), count))
        if key == "dense":
            return rng.getrandbits(64)
        # Alternate 4096-row regions. The shuffled cell uses the very same
        # multiset of words, but changes which positions see them.
        if (j//64) & 1:
            return 1 << rng.randrange(64)
        return rng.getrandbits(64) | rng.getrandbits(64)
    masks = array("Q", (word(j) for j in range(n)))
    if shape == "shuffled":
        rng.shuffle(masks)
    return masks


def cases(seed):
    rng = random.Random(seed)
    sizes = list(SIZES)
    rng.shuffle(sizes)
    for n in sizes:
        # Synthetic transaction values, zero-extended from 16 bits. Edge
        # checks separately exercise arbitrary u64 values and overflow.
        data = random.Random((seed << 24) + 32*n)
        amounts = array("Q", (int(v) for v in array("H", data.randbytes(n*128))))
        amount_id = pin(amounts)
        shapes = list(SHAPES)
        rng.shuffle(shapes)
        for shape in shapes:
            masks = masks_for(seed, n, shape)
            counts = [v.bit_count() for v in masks]
            yield masks, amounts, dict(shape=shape, blocks=n, rows=64*n, amount_bytes=n*512,
                                       mask_bytes=n*8, selected=sum(counts), skipped=counts.count(0),
                                       walked=sum(0 < c <= 8 for c in counts),
                                       vectorized=sum(c > 8 for c in counts), masks=pin(masks),
                                       amounts=amount_id, answer=expected(masks, amounts),
                                       order=orders(rng))


def allocate(values, residue=0):
    nbytes = len(values)*8
    storage = C.create_string_buffer(nbytes+63)
    array_type = C.c_uint64*len(values)
    view = array_type.from_buffer(storage, (residue-C.addressof(storage)) % 64)
    need(C.addressof(view) % 64 == residue and C.addressof(view)+nbytes <= base.FULL, "input span")
    C.memmove(view, array_type.from_buffer(values), nbytes)
    return view


def edges(jobs):
    rng = random.Random(849238)
    masks = array("Q", [0, base.FULL] + [1 << j for j in range(64)] +
                  [base.FULL ^ (1 << j) for j in range(64)] + [(1 << j)-1 for j in range(65)])
    raw = array("Q", rng.randbytes(len(masks)*512))
    raw[64:128] = array("Q", [base.FULL]*64)
    total = expected(masks, raw)
    checks = 0
    for mod in (0, 8):
        m, p = allocate(masks, mod), allocate(raw, mod)
        for fn in jobs:
            for bad in (0, LIMIT+1, base.FULL):
                need(fn(m, p, bad) == 0, "count guard")
                checks += 1
            need(fn(m, p, len(masks)) == total, "all threshold edges")
            checks += 1
        for j, mask in enumerate(masks):
            one = allocate(array("Q", [mask]), mod)
            row = raw[64*j:64*(j+1)]
            vals = allocate(row, mod)
            want = sum(x for k, x in enumerate(row) if mask >> k & 1) & base.FULL
            for fn in jobs:
                need(fn(one, vals, 1) == want, "single-block mask")
                checks += 1
    return checks


def measure(jobs, seed):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    records = []
    for masks, amounts, row in cases(seed):
        m, p = allocate(masks), allocate(amounts)
        n, want = row["blocks"], row["answer"]
        for j in row["order"][0]:
            need(jobs[j](m, p, n) == want, "warmup " + PANEL[j])
        row["ns"], row["cpus"] = [], []
        for seq in row["order"]:
            times, cpus = [None]*12, [None]*12
            for j in seq:
                fn = jobs[j]
                first = cpu()
                start = perf_counter_ns()
                answer = fn(m, p, n)
                elapsed = perf_counter_ns()-start
                last = cpu()
                need(answer == want and elapsed > 0 and min(first, last) >= 0, "timing " + PANEL[j])
                times[j] = elapsed
                cpus[j] = [first, last]
            row["ns"].append(times)
            row["cpus"].append(cpus)
        need(pin(m) == row["masks"] and pin(p) == row["amounts"], "input mutation")
        records.append(row)
    return records


def score(report):
    rows = report["observations"]
    samples, changes = 0, 0
    for r in rows:
        need(len(r["ns"]) == ROUNDS == 24 and r["vectorized"]+r["walked"]+r["skipped"] == r["blocks"],
             "cell coverage")
        for ns, cpus in zip(r["ns"], r["cpus"], strict=True):
            need(len(ns) == len(cpus) == 12 and all(type(dt) is int and 0 < dt < 1 << 63 for dt in ns),
                 "elapsed times")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU number")
                changes += a != b
                samples += 1
    need(len(rows) == 12 and samples == 3456 and report["edge_checks"] == 4776, "complete panel")
    def ratios(group):
        result = {}
        for i in (*range(2), *range(3, len(PANEL))):
            values = [median(ns[2]/ns[i] for ns in r["ns"]) for r in group]
            result[PANEL[i]] = dict(median=median(values), cells=len(values),
                                    faster_2pct=sum(x < 0.98 for x in values),
                                    slower_2pct=sum(x > 1.02 for x in values))
        return result
    cells = {}
    for r in rows:
        pair = ratios([r])
        cells[f"{r['blocks']}_{r['shape']}"] = dict(
            selected=r["selected"], hia_adaptive_ns=median(x[2] for x in r["ns"]),
            ratios={k: v["median"] for k, v in pair.items()})
    return dict(samples=samples, observed_cpu_changes=changes, edge_checks=report["edge_checks"],
                all=ratios(rows), by_size={str(n): ratios([r for r in rows if r["blocks"] == n])
                                          for n in SIZES}, cells=cells)


def identity(core):
    return dict(schema=SCHEMA, source=SOURCE, emitter=EMITTER, compiler=loop.COMPILER,
                linker=loop.LINKER, driver=pin(Path(__file__).read_bytes()),
                helpers={name: pin((HERE/name).read_bytes()) for name in
                         ("time_fusion.py", "time_loop.py", "check_loop.py", "compare_typed.py")},
                core=core.sha256, solver=z.get_version_string(), lemmas=lemmas(),
                panel=PANEL, cutoffs=list(CUTS), repetitions=ROUNDS,
                scope="One FFI call per complete bitmap sum. Inputs ready. No predicate construction "
                      "or build cost. Fixed threshold 8, no fitting. Medians of paired round ratios.")


def replay(path, core):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report size")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and
         0 <= report["seed"] < 1 << 32, "canonical report")
    need(all(report[k] == v for k, v in identity(core).items()), "identity")
    need(report["checked"]["refused"] == 202, "request checks")
    for cut, row in zip(range(65), report["checked"]["records"], strict=True):
        code = reference(cut)
        symbol = {"name": "sum_flags", "offset": 0, "size": len(code), "global": True}
        obj = loop._reference_write_elf_object(code, [symbol], [])
        packet = request(core, cut, contract="sum_u64_over_bitmap64")
        need(row[:3] == [cut, packet.hex(), pin(obj)] and row[4:] == [pin(code), len(code)], "bitmap code")
    build_info = report["compilation"]
    need([build_info[k] for k in ("cpp", "rust", "link")] == [CPP, RUST, base.LD], "compiler options")
    for k in base.COMPILERS:
        need(build_info["builds"][k]["source"] == pin(controls(k == "rustc")), "native source")
    for row, (_, _, expected_row) in zip(report["observations"], cases(report["seed"]), strict=True):
        need(all(row[k] == v for k, v in expected_row.items()), "case, answer or order")
    result = score(report)
    need(result == report["metrics"], "statistics")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, default=481603)
    cli.add_argument("--static-only", action="store_true")
    for k, name in zip((*base.COMPILERS, "ld", "objdump"),
                       ("g++", "clang++", "rustc", "ld", "objdump"), strict=True):
        cli.add_argument("--"+k, default=name)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8 and array("H").itemsize == 2,
         "little-endian values")
    core = loop.assemble_program(FILTER)
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay, core))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32, "seed")
    report = identity(core)
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = base.tool_names(opts)
    with TemporaryDirectory(prefix="hia-bitmap-") as cwd:
        work = Path(cwd)
        products, report["checked"] = generate(compiler, work, paths, core)
        if opts.static_only:
            sys.stdout.buffer.write(wire(report)+b"\n")
            return
        flags = [set(line.split(":", 1)[1].split()) for line in
                 Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
        need(flags and all({"bmi1", "popcnt", "avx2", "avx512f", "avx512dq"} <= f for f in flags),
             "BMI1, POPCNT, AVX2, AVX-512F and AVX-512DQ required")
        built, report["compilation"] = build(paths, work)
        with ExitStack() as stack:
            driver = C.CFUNCTYPE(C.c_uint64, C.POINTER(C.c_uint64), C.POINTER(C.c_uint64), C.c_uint64)
            jobs, mapped = [], []
            for cut in CUTS:
                image, text = products[cut]
                lib, fd = stack.enter_context(base.loaded(image))
                ptr = base.pointer(lib, "sum_flags", text)
                observe(fd, ptr, text)
                mapped.append((fd, ptr, text))
                jobs.append(driver(ptr))
            for k in base.COMPILERS:
                lib, _ = stack.enter_context(base.loaded(built[k][0]))
                for name in METHODS:
                    jobs.append(driver(base.pointer(lib, name, built[k][1][name][1])))
            need(len(jobs) == len(PANEL), "complete panel")
            report["edge_checks"] = edges(jobs)
            report["seed"] = opts.seed
            report["observations"] = measure(jobs, opts.seed)
            for binding in mapped:
                observe(*binding)
    report["metrics"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
