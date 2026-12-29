"""Grouped HIA folds versus fused HIA and native C++/Rust whole loops.

Train on a+b... and wide random inputs. Freeze all four choices per
(width, arity, alignment) before timing a-b... on a different input table.
"""
from __future__ import annotations

import argparse
from array import array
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fuse_stream as fusion
from fuse_stream import loop, packed, need
from packed_loop import base, pin, observe

SCHEMA = "hepta.hia.grouped-stream.v1"
EMITTER = "4ef5739c2b723fab4073694939509bd489d4a143d5af2d53f175ecac4577774b"
N = loop.N
PROFILES = [(i, w, p) for i, w, p in base.TRIPLES if len(p) >= 7]
PANEL = ["separate", "split", "packed"] + [
    k + "_" + method for k in base.COMPILERS for method in ("direct", "blocked")]
FAMILIES = ("hia", *base.COMPILERS)
CPP = [x for x in base.CPP if not x.startswith(("-march=", "-mtune="))] + ["-march=native"]
RUST = ["-Ctarget-cpu=native" if x.startswith("-Ctarget-cpu=") else x for x in base.RUST]


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def combine(values, signs, rust):
    result = values[0]
    for op, term in zip(signs[1:], values[1:], strict=True):
        if rust:
            name = "add" if op == "+" else "sub"
            result = f"{result}.wrapping_{name}({term})"
        else:
            result = f"({result}{op}{term})"
    return result


def controls(records, rust):
    """Both languages get a direct grouped expression and explicit tiling.

    The second loop uses one accumulator per column per row of a two-row
    block. Optimizers may pack adjacent loads and use all native CPU features.
    """
    code = ["#![no_std]"] if rust else [
        "using u32=unsigned int; using u64=unsigned long long;",
        "static_assert(sizeof(u32)==4 && sizeof(u64)==8);",
        "using fold=u64(*)(const void*,const u64*,u64);"]
    for (i, w, p), rec in zip(PROFILES, records, strict=True):
        t = f"u{w}"
        n = (len(p) + 1) // 2

        def function(kind, body):
            name = f"{kind}_{i}_{w}"
            if rust:
                code.append(f'#[no_mangle] pub unsafe extern "C" fn {name}'
                            f'(_ctx:*const u8,p:*const u64,count:usize)->u64{{'
                            f'if count!={N}{{return 0;}}{body}}}')
            else:
                code.append(f'extern "C" u64 {name}(const void* ctx,const u64* p,u64 count){{'
                            f'if(count!={N})return 0;{body}}}')

        def load(j):
            return f"(*p.add(6*i+{j}) as {t})" if rust else f"{t}(p[6*i+{j}])"

        def init(x):
            return f"let mut {x}:{t}=0;" if rust else f"{t} {x}=0;"

        def add(x, v):
            return f"{x}={x}.wrapping_add({v});" if rust else f"{x}+={v};"

        def ret(v):
            return f"({v}) as u64" if rust else f"return {v};"

        first, second = ("for i in 0..count{", "let mut i=0;while i<count{") if rust else (
            "for(u64 i=0;i<count;i++){", "for(u64 i=0;i<count;i+=2){")
        pieces, signs, calls = [], [], []
        for j, (op, at, plan, _) in enumerate(rec["inputs"]):
            vals = [load(at + k) for k in range((len(plan) + 1) // 2)]
            pieces.append(combine(vals, "+" + plan[1::2], rust))
            signs.append(op)
            calls.append(f"{t}(f[{j}](nullptr,p+{at},count))")
        if not rust:
            # A single Python call for all methods, including the multi-pass
            # baseline. The wrapper calls the actual checked HIA subloops.
            function("separate", "auto f=static_cast<const fold*>(ctx);" +
                     ret(combine(calls, signs, False)))
        function("direct", init("s") + first + add("s", combine(pieces, signs, rust)) + "}" + ret("s"))
        columns = [j + offset for offset in (0, 6) for j in range(n)]
        body = "".join(init(f"s{j}") for j in columns) + second
        body += "".join(add(f"s{j}", load(j)) for j in columns)
        body += "i+=2;}" if rust else "}"
        totals = [combine([f"s{j}", f"s{j + 6}"], "++", rust) for j in range(n)]
        function("blocked", body + ret(combine(totals, "+" + p[1::2], rust)))
    return ("\n".join(code) + "\n").encode("ascii")


def build(paths, work, records):
    env = dict(PATH=os.environ.get("PATH", "/usr/bin:/bin"), LC_ALL="C",
               TMPDIR=str(work), HOME=str(work), SOURCE_DATE_EPOCH="1")

    def run(k, flags, cwd):
        p = subprocess.run([paths[k], *flags], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=120)
        need(p.returncode == 0, k + ": " + p.stderr.decode("utf-8", "replace")[:2000])
        return p.stdout.decode("ascii", "replace")

    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0],
                    sha256=pin(path.read_bytes())) for k, path in paths.items()}
    built, metadata = {}, {}
    for k in base.COMPILERS:
        d = work / k
        d.mkdir(mode=0o700)
        rust = k == "rustc"
        src = controls(records, rust)
        (d / ("compare.rs" if rust else "compare.cc")).write_bytes(src)
        run(k, RUST if rust else CPP, d)
        run("ld", base.LD, d)
        image = (d / "compare.so").read_bytes()
        symbols = base.symbols(image, 3)
        dis = run("objdump", ["-d", "--no-show-raw-insn", "compare.so"], d)
        calls = [int(v, 16) for v in re.findall(r"^\s*([0-9a-fA-F]+):\s+callq?\s", dis, re.M)]
        for i, w, _ in PROFILES:
            for name in ("direct", "blocked"):
                addr, code = symbols[f"{name}_{i}_{w}"]
                need(not any(addr <= pc < addr + len(code) for pc in calls), "out-of-line native call")
        built[k] = image, symbols
        metadata[k] = dict(source=pin(src), image=pin(image), object=pin((d / "compare.o").read_bytes()),
                           loops_without_calls=2 * len(PROFILES))
    return built, dict(tools=info, builds=metadata, cpp=CPP, rust=RUST, link=base.LD)


def tables(seed):
    # Synthetic inventory movements per location in six unsigned counters:
    # receipts, shipments, returns, write-offs, transfers in and transfers out.
    rng = random.Random(seed ^ 0x354E1)
    inventory = array("Q")
    for _ in range(N):
        inventory.extend((rng.randrange(240), rng.randrange(220), rng.randrange(9),
                          rng.randrange(4), rng.randrange(40), rng.randrange(40)))
    return {"train": base.data(), "holdout": inventory}


def allocate(data, alignment):
    # Shifted subloops must also have an entire readable SPAN, including
    # on the final record. The extra row is padding, never a logical input.
    raw = data.tobytes() + bytes(48)
    backing = C.create_string_buffer(len(raw) + 63)
    index = (alignment - C.addressof(backing)) % 64
    arr = (C.c_uint64 * (len(data) + 6)).from_buffer(backing, index)
    need(len(raw) == loop.SPAN + 48 and C.addressof(arr) + len(raw) <= base.FULL and
         C.addressof(arr) % 64 == alignment, "alignment and nonwrapping extent")
    C.memmove(arr, raw, len(raw))
    return arr


def schedule(rng):
    # A nine-way Williams square and its reversal, balanced even for
    # immediate predecessor effects within rounds.
    perm = list(range(9))
    rng.shuffle(perm)
    rows = []
    for t in range(9):
        row = [perm[(t + i) % 9] for i in [0, 1, 8, 2, 7, 3, 6, 4, 5]]
        rows.extend([row, row[::-1]])
    rng.shuffle(rows)
    pos = Counter((j, t) for row in rows for j, t in enumerate(row))
    pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    need(len(pos) == 81 and len(pairs) == 72 and set(pos.values()) == set(pairs.values()) == {2},
         "balanced panel")
    return rows


def scenarios(phase, seed, raw):
    sign = "+" if phase == "train" else "-"
    rng = random.Random(seed + int(phase == "holdout"))
    cells = [(i, w, p, a) for i, w, p in PROFILES if p[1] == sign for a in (0, 8)]
    rng.shuffle(cells)
    # An independent exact-integer oracle. Reduce modulo 2**w only once.
    sums = [sum(raw[j::6]) for j in range(6)]
    for i, w, p, a in cells:
        want = sums[0] + sum((1 if op == "+" else -1) * sums[j]
                             for j, op in enumerate(p[1::2], 1))
        yield i, dict(width=w, plan=p, alignment=a, checksum=want % (1 << w), order=schedule(rng))


def measure(phase, seed, raw, stress, compiled, libs, scalar, vector, groups):
    cpu = C.CDLL(None).sched_getcpu
    cpu.restype, cpu.argtypes = C.c_int, []
    driver = C.CFUNCTYPE(C.c_uint64, C.c_void_p, C.POINTER(C.c_uint64), C.c_uint64)
    inputs = {a: allocate(raw, a) for a in (0, 8)}
    expected_bytes = raw.tobytes() + bytes(48)
    stress_data = allocate(stress, 0)
    stress_want = {(r["plan"], r["width"]): r["checksum"]
                   for _, r in scenarios(phase, seed, stress)}
    result = []

    def native(k, name):
        return driver(base.pointer(libs[k], name, compiled[k][1][name][1]))

    for i, row in scenarios(phase, seed, raw):
        w, p = row["width"], row["plan"]
        table = inputs[row["alignment"]]
        with ExitStack() as stack:
            mapped = []

            def entry(product):
                image, text = product
                dl, fd = stack.enter_context(base.loaded(image))
                ptr = base.pointer(dl, "fold_loop", text)
                observe(fd, ptr, text)
                mapped.append((fd, ptr, text))
                return ptr

            rec = groups[p, w]
            need(rec["requests"]["split"] == loop.packet(p, w, "stream", "split").hex() and
                 rec["requests"]["packed"] == packed.packet(p, w).hex(), "request binding")
            ptrs = [entry(scalar[fusion.PLANS.index(local), w, "stream", "split"])
                    for _, _, local, _ in rec["inputs"]]
            ctx = (C.c_void_p * len(ptrs))(*ptrs)
            jobs = [(native("gxx", f"separate_{i}_{w}"), ctx),
                    (driver(entry(scalar[i, w, "stream", "split"])), None),
                    (driver(entry(vector[i, w])), None)]
            jobs.extend((native(k, f"{kind}_{i}_{w}"), None)
                        for k in base.COMPILERS for kind in ("direct", "blocked"))
            need(len(jobs) == len(PANEL) == 9, "panel")
            row["entry_mod64"] = [C.cast(fn, C.c_void_p).value % 64 for fn, _ in jobs]
            for j in row["order"][0]:
                fn, arg = jobs[j]
                for bad in (0, N - 1, N + 1):
                    need(fn(arg, table, bad) == 0, "count guard")
                need(fn(arg, stress_data, N) == stress_want[p, w], "wide arithmetic " + PANEL[j])
                need(fn(arg, table, N) == row["checksum"], "warmup " + PANEL[j])
            row["ns"], row["cpus"] = [], []
            for sequence in row["order"]:
                elapsed, cpus = [None] * 9, [None] * 9
                for j in sequence:
                    fn, arg = jobs[j]
                    start_cpu = cpu()
                    start = perf_counter_ns()
                    value = fn(arg, table, N)
                    dt = perf_counter_ns() - start
                    end_cpu = cpu()
                    need(dt > 0 and min(start_cpu, end_cpu) >= 0 and value == row["checksum"],
                         "timing or checksum " + PANEL[j])
                    elapsed[j], cpus[j] = dt, [start_cpu, end_cpu]
                row["ns"].append(elapsed)
                row["cpus"].append(cpus)
            for triple in mapped:
                observe(*triple)
            need(bytes(table) == expected_bytes, "changed input")
            result.append(row)
    need(bytes(stress_data) == stress.tobytes() + bytes(48), "changed stress input")
    return result


def key(row):
    return f"u{row['width']}_n{(len(row['plan']) + 1) // 2}_mod{row['alignment']}"


def ratio(row, i, j):
    return median(ns[i] / ns[j] for ns in row["ns"])


def fit(rows):
    """Same threshold and training budget for each of the four families."""
    need(len(rows) == 112 and all(r["plan"][1] == "+" for r in rows), "training partition")
    choices = {}
    for context in sorted({key(r) for r in rows}):
        subset = [r for r in rows if key(r) == context]
        choices[context] = {}
        for family, first in zip(FAMILIES, (1, 3, 5, 7), strict=True):
            gain = median(ratio(r, first + 1, first) for r in subset)
            choices[context][family] = dict(choice=PANEL[first + int(gain < 0.98)],
                                            alternative_over_default=gain)
    need(len(choices) == 12, "contexts")
    return choices


def score(rows, choices):
    need(len(rows) == 112 and all(r["plan"][1] == "-" for r in rows), "holdout partition")

    def selected(r, name):
        return PANEL.index(choices[key(r)][name]["choice"] if name in FAMILIES else name)

    def summary(group):
        result = {}
        for name in (*PANEL, *base.COMPILERS):
            ratios = [ratio(r, selected(r, "hia"), selected(r, name)) for r in group]
            result[name] = dict(median=median(ratios), cells=len(ratios),
                                faster_2pct=sum(v < 0.98 for v in ratios),
                                slower_2pct=sum(v > 1.02 for v in ratios))
        return result

    ledger = [r for r in rows if r["plan"] == "a-b+c-d+e-f"]
    need(len(ledger) == 4, "inventory projection")
    return dict(all=summary(rows), aligned=summary([r for r in rows if r["alignment"] == 0]),
                shifted=summary([r for r in rows if r["alignment"] == 8]), inventory=summary(ledger),
                choices={family: dict(Counter(PANEL[selected(r, family)] for r in rows))
                         for family in FAMILIES})


def metadata(checks, data, seed):
    sources = {name: pin((HERE / name).read_bytes()) for name in
               ("fuse_stream.py", "time_fusion.py", "packed_loop.py", "time_loop.py",
                "trial_core_loop.py", "check_loop.py", "compare_typed.py", "typed_proof.py",
                "typed_linux.py")}
    return dict(schema=SCHEMA, seed=seed, sources=sources, panel=PANEL, count=N, checks=checks,
                tables={name: pin(raw.tobytes()) for name, raw in data.items()},
                compiler=loop.COMPILER, packed_emitter=EMITTER, scalar=loop.CORPUS, vector=packed.CORPUS,
                rule="Second option if median paired ratio <0.98 per width, arity and alignment",
                timing="One perf_counter_ns interval per FFI call. All samples kept. No build or lookup.")


def metrics(report, data):
    """Reconstruct design, checksums, policy and all published statistics."""
    changes, samples = 0, 0
    for phase, raw in data.items():
        for row, (_, exp) in zip(report[phase], scenarios(phase, report["seed"], raw), strict=True):
            need(all(row[k] == v for k, v in exp.items()), "design or oracle")
            mods = row["entry_mod64"]
            need(len(mods) == 9 and mods[1:3] == [0, 0] and
                 all(type(v) is int and 0 <= v < 64 for v in mods), "entry alignment")
            need(len(row["ns"]) == 18, "round count")
            for times, cpus in zip(row["ns"], row["cpus"], strict=True):
                need(len(times) == len(cpus) == 9 and
                     all(type(x) is int and 0 < x < 1 << 63 for x in times), "elapsed times")
                for a, b in cpus:
                    need(type(a) is type(b) is int and min(a, b) >= 0, "CPU number")
                    changes += a != b
                    samples += 1
    need(fit(report["train"]) == report["policy"], "policy does not match training")
    need(samples == 36288, "full panel")
    return dict(samples=samples, observed_cpu_changes=changes, wrong_counts=224 * 9 * 3,
                wide_checks=224 * 9, warmups=224 * 9,
                holdout=score(report["holdout"], report["policy"]))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, default=738401)
    for key_name, name in zip((*base.COMPILERS, "ld", "objdump"),
                              ("g++", "clang++", "rustc", "ld", "objdump"), strict=True):
        cli.add_argument("--" + key_name, default=name)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and N == 32768 and loop.SPAN == 48 * N, "fixed layout")
    checks = fusion.check()
    if opts.replay:
        with opts.replay.open("rb") as f:
            raw = f.read((8 << 20) + 1)
        need(0 < len(raw) <= 8 << 20, "report size")
        report = json.loads(raw)
        need(raw == wire(report) + b"\n", "canonical report")
        seed = report["seed"]
        need(type(seed) is int and 0 <= seed < 1 << 32, "seed")
        data = tables(seed)
        expected = metadata(checks, data, seed)
        need(all(report[k] == v for k, v in expected.items()), "metadata")
        build_info = report["compilation"]
        need([build_info[k] for k in ("cpp", "rust", "link")] == [CPP, RUST, base.LD],
             "native options")
        for k in base.COMPILERS:
            digest = pin(controls(checks["groups"], k == "rustc"))
            need(build_info["builds"][k]["source"] == digest, "native source")
        result = metrics(report, data)
        need(result == report["metrics"], "score")
        sys.stdout.buffer.write(wire(result) + b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32, "seed")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    data = tables(opts.seed)
    report = metadata(checks, data, opts.seed)
    groups = {(r["plan"], r["width"]): r for r in checks["groups"]}
    with TemporaryDirectory(prefix="hia-fusion-") as cwd:
        work = Path(cwd)
        scalar, scalar_checks = loop.generate(compiler, work)
        vector, vector_checks = packed.generate(compiler, work, EMITTER)
        need(scalar_checks["corpus_order"] == report["scalar"] and
             vector_checks["ordered_records_sha256"] == report["vector"], "native corpus")
        compiled, report["compilation"] = build(base.tool_names(opts), work, checks["groups"])
        with ExitStack() as stack:
            libs = {k: stack.enter_context(base.loaded(v[0]))[0] for k, v in compiled.items()}
            args = (data["train"], compiled, libs, scalar, vector, groups)
            report["train"] = measure("train", opts.seed, data["train"], *args)
            report["policy"] = fit(report["train"])
            frozen = wire(report["policy"])
            report["holdout"] = measure("holdout", opts.seed, data["holdout"], *args)
            need(frozen == wire(report["policy"]), "changed policy")
    report["metrics"] = metrics(report, data)
    sys.stdout.buffer.write(wire(report) + b"\n")


if __name__ == "__main__":
    main()
