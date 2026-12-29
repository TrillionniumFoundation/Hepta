"""Same-ABI scalar and strict GEMM measurements for pinned direct binary64 profiles."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
import ctypes as C
from hashlib import sha1
import json
import os
from pathlib import Path
import random
import re
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_binary64 as ref
from check_binary64 import wire, digest, need, U, PTR, GEMM, SCALAR, address, MXCSR, SHAPES

SCHEMA = "hepta.hia.binary64-speed.v1"
PINS = {"check_binary64.py": "d2c6cbc0749b8ce7081f3f9307074ccfd96769a2",
        "strict_binary64.cc": "dc1c05940864ee2c2ae027d8e110d73ba0c263cf",
        "strict_binary64.rs": "6b25928815e35b112600f5a766dbf811abacf422"}
COMPILERS = ("gxx", "clangxx", "rustc")
SCALARS = ("r50", "core", *COMPILERS)
MATRICES = ("r50", "core", *(k+"_"+name for k in COMPILERS for name in ("serial", "paired")))
CPP = ["-std=c++17", "-O3", "-march=x86-64", "-msse2", "-mno-avx", "-ffp-contract=off",
       "-fno-fast-math", "-frounding-math", "-fPIC", "-fno-exceptions", "-fno-rtti",
       "-c", "test.cc", "-o", "test.o"]
RUST = ["--edition=2021", "--crate-type=lib", "--emit=obj", "-Copt-level=3",
        "-Ctarget-cpu=x86-64", "-Ctarget-feature=+sse2", "-Cpanic=abort", "-Ccodegen-units=1",
        "-Crelocation-model=pic", "test.rs", "-o", "test.o"]
LD = ["-shared", "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
      "--build-id=none", "test.o", "-o", "test.so"]
OBSERVER = ref.PROBE+b"""
extern "C" void scalar_batch(Scalar fn,const u64* pairs,u64 count,u64* output){
    for(u64 i=0;i<count;++i)output[i]=fn(pairs[2*i],pairs[2*i+1]);
}
"""
CLOCK = time.CLOCK_MONOTONIC_RAW
CPU = C.CDLL(None).sched_getcpu
CPU.argtypes, CPU.restype = [], C.c_int


def ns():
    return time.clock_gettime_ns(CLOCK)


def identify(seed):
    sources = {}
    for name, oid in PINS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
        sources[name] = digest(data)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), translator=ref.identity(seed),
                controls=sources, observer=digest(OBSERVER), compiler_options=dict(cpp=CPP, rust=RUST, ld=LD),
                seed=seed, scalar=list(SCALARS), matrix=list(MATRICES),
                clock="CLOCK_MONOTONIC_RAW", scope="Installed images. Inputs prepared, output stores "
                "included. Matrix validation included. No compilation, generation, oracle or logging.")


def host():
    def read(path):
        p = Path(path)
        return p.read_text().strip() if p.is_file() else None
    i = CPU()
    return dict(processor=i, affinity=sorted(os.sched_getaffinity(0)),
        model=next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                   if line.startswith("model name")),
        clocksource=read("/sys/devices/system/clocksource/clocksource0/current_clocksource"),
        governor=read(f"/sys/devices/system/cpu/cpu{i}/cpufreq/scaling_governor"),
        resolution_seconds=time.clock_getres(CLOCK))


def controls(cli, work):
    def run(key, options, directory):
        p = subprocess.run([tools[key], *options], cwd=directory, capture_output=True, timeout=120)
        need(p.returncode == 0, key+" "+p.stderr.decode("utf-8", "replace")[:1500])
        return p.stdout.decode("ascii", "replace")
    tools = {k: Path(shutil.which(getattr(cli, k))).resolve(strict=True)
             for k in (*COMPILERS, "ld", "objdump")}
    need(tools["rustc"].name != "rustup", "use the actual rustc executable")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0], sha256=digest(p.read_bytes()))
            for k, p in tools.items()}
    images, libraries = {}, {}
    for key in ("host", *COMPILERS):
        directory = work/key
        directory.mkdir()
        is_rust = key == "rustc"
        ext = "rs" if is_rust else "cc"
        data = OBSERVER if key == "host" else (HERE/("strict_binary64."+ext)).read_bytes()
        (directory/("test."+ext)).write_bytes(data)
        run("gxx" if key == "host" else key, RUST if is_rust else CPP, directory)
        run("ld", LD, directory)
        path = directory/"test.so"
        asm = run("objdump", ["-d", "--no-show-raw-insn", "test.so"], directory)
        ops = Counter(re.findall(r"^\s*[0-9a-f]+:\s+([a-z0-9]+)", asm, re.M))
        need(not any(name.startswith("v") for name in ops), "unexpected vector ISA")
        if key != "host":
            need(all(ops[k] for k in ("addsd", "mulsd", "addpd", "mulpd", "ldmxcsr", "stmxcsr")),
                 "scalar, two-row and environment instructions "+key)
        images[key] = dict(sha256=digest(path.read_bytes()), instructions=dict(ops))
        libraries[key] = C.CDLL(str(path))
    observer = libraries["host"]
    observer.check_scalar.argtypes = [SCALAR, PTR, U, C.c_uint32, PTR]
    observer.check_scalar.restype = U
    observer.check_matrix.argtypes = [GEMM, PTR, U, PTR, U, PTR, U, U, C.c_uint32, PTR]
    observer.check_matrix.restype = U
    observer.scalar_batch.argtypes = [SCALAR, PTR, U, PTR]
    observer.scalar_batch.restype = None
    return libraries, dict(tools=info, products=images)


def load(backend, scalar, gemm, libraries, work):
    products = {}
    for tag, profile, software in (("r50", scalar, False), ("r50_matrix", gemm, False),
                                   ("core", scalar, True), ("core_matrix", gemm, True)):
        path, record = ref.build(backend, profile, work, tag, software=software)
        products[tag] = record
        libraries[tag] = C.CDLL(str(path))
    functions = {name: [SCALAR((name, libraries[k])) for k in SCALARS] for name in ("add64", "mul64")}
    matrix = [GEMM(("r17_gemm2x128", libraries[k+"_matrix"])) for k in ("r50", "core")]
    matrix += [GEMM((v, libraries[k])) for k in COMPILERS for v in ("serial", "paired")]
    return functions, matrix, products


def bounded(seed, n):
    rng = random.Random((seed << 18)+n)
    def draw():
        return ref.lift((rng.getrandbits(1) << 31) | (rng.randint(120, 129) << 23) | rng.getrandbits(23))
    h = array("Q", (draw() for _ in range(256)))
    w = array("Q", (draw() for _ in range(128*n)))
    result = array("Q")
    for row in range(2):
        for col in range(n):
            value = 0
            for k in range(128):
                p = ref.expected("mul64", h[row*128+k], w[col*128+k])
                value = ref.expected("add64", value, p)
            result.append(value)
    return h, w, result


def schedule(rng, width):
    # Williams design. For odd width, include reversed sequences as well.
    start = [0]
    for j in range(1, width):
        start.append((j+1)//2 if j % 2 else width-j//2)
    labels = list(range(width))
    rng.shuffle(labels)
    rows = [[labels[(a+j) % width] for a in start] for j in range(width)]
    if width % 2:
        rows += [list(reversed(s)) for s in rows]
    rng.shuffle(rows)
    positions = Counter((i, k) for row in rows for i, k in enumerate(row))
    pairs = Counter((x, y) for row in rows for x, y in zip(row, row[1:]))
    need(len(positions) == width*width and len(pairs) == width*(width-1) and
         set(positions.values()) == set(pairs.values()) == {len(rows)//width}, "balanced panel")
    return rows


def inputs(seed):
    rng = random.Random(seed)
    operations = ["add64", "mul64"] + [f"{name}_{n}" for n in SHAPES for name in ("spread", "bounded")]
    rng.shuffle(operations)
    for key in operations:
        if "_" not in key:
            raw = ref.scalar_table(seed, key)
            pairs = array("Q")
            for i in range(0, len(raw), 3):
                pairs.extend((raw[i], raw[i+1]))
            values, width = (pairs, raw[2::3]), len(SCALARS)
        else:
            family, size = key.split("_")
            values = (ref.matrix if family == "spread" else bounded)(seed, int(size))
            width = len(MATRICES)
        yield key, values, dict(name=key, digests=[digest(x) for x in values],
                                 order=schedule(rng, width), words=len(values[-1]))


def qualify(seed, libraries, matrix, observer):
    result = {}
    tables = {k: ref.scalar_table(seed, k) for k in ("add64", "mul64")}
    for k in SCALARS:
        try:
            result[k] = ref.scalar_check(observer, libraries[k], tables)
        except ValueError as exc:
            raise ValueError(k+" "+str(exc)) from exc
    seen = (U*1)()
    calls = refused = 0
    def run(fn, h, w, y, n, policy, status, label, trim=0):
        before = digest(h), digest(w), digest(y)
        result = observer.check_matrix(fn, address(h), len(h)*8, address(w), len(w)*8,
                                       address(y), len(y)*8-trim, n, policy, seen)
        need(result == status and seen[0] == policy,
             f"{label} returned {result} with MXCSR {seen[0]:#x}, expected {status} and {policy:#x}")
        need(before[:2] == (digest(h), digest(w)), "changed matrix inputs")
        if status:
            need(before[2] == digest(y), "rejection changed outputs")
    for key, values, _ in inputs(seed):
        if len(values) == 2:
            continue
        h, w, expected = values
        n = len(expected)//2
        for label, fn in zip(MATRICES, matrix, strict=True):
            for policy in MXCSR:
                y = array("Q", [ref.NAN])*len(expected)
                run(fn, h, w, y, n, policy, 0, label)
                need(y == expected, "matrix result "+label+" "+key+" "+str(policy))
                calls += 1
    h, w, y = ref.matrix(seed, 1)
    for label, fn in zip(MATRICES, matrix, strict=True):
        for n, trim in ((0, 0), (513, 0), (1, 1)):
            run(fn, h, w, y, n, MXCSR[-1], 1, label, trim)
            refused += 1
        for bad in (1, ref.ONE+1, ref.INF, ref.SIGN | ref.INF, ref.NAN, ref.INF+1, 873 << 52, 1151 << 52):
            a, b = h[:], w[:]
            a[-1] = b[-1] = bad
            run(fn, a, w, y, 1, MXCSR[-1], 2, label)
            run(fn, h, b, y, 1, MXCSR[-1], 2, label)
            refused += 2
        # The borrowed output must not overlap an input range.
        run(fn, h, w, h, 1, MXCSR[-1], 4 << 32, label, len(h)*8-16)
        refused += 1
    return dict(scalar_results=result, matrix_calls=calls, refused=refused)


def measure(seed, scalar, matrix, observer):
    observations = []
    for key, values, record in inputs(seed):
        scalar_case = len(values) == 2
        panel = scalar[key] if scalar_case else matrix
        expected = values[-1]
        out = array("Q", [ref.NAN])*len(expected)
        output = address(out)
        if scalar_case:
            args = (address(values[0]), len(expected), output)
            batch = observer.scalar_batch
        else:
            h, w, _ = values
            args = (address(h), len(h)*8, address(w), len(w)*8, output, len(out)*8, len(out)//2)
        record["ns"], record["cpus"] = [], []
        for sequence in record["order"]:
            times, edges = [None]*len(panel), [None]*len(panel)
            for j in sequence:
                fn = panel[j]
                C.memset(output, 255, C.sizeof(output))
                first = CPU()
                if scalar_case:
                    start = ns()
                    batch(fn, *args)
                    elapsed = ns()-start
                    status = 0
                else:
                    start = ns()
                    status = fn(*args)
                    elapsed = ns()-start
                last = CPU()
                need(status == 0 and out == expected, f"timed output {key} panel {j}")
                times[j], edges[j] = elapsed, [first, last]
            record["ns"].append(times)
            record["cpus"].append(edges)
        need(record["digests"] == [digest(x) for x in values], "input changed")
        observations.append(record)
    return observations


def metrics(report):
    count = changes = words = 0
    cells = {}
    total = {k: [0]*len(MATRICES) for k in ("spread", "bounded", "all")}
    for row in report["observations"]:
        key = row["name"]
        scalar = "_" not in key
        panel = SCALARS if scalar else MATRICES
        for times, cpus, order in zip(row["ns"], row["cpus"], row["order"], strict=True):
            need(len(times) == len(cpus) == len(order) == len(panel) and
                 all(type(n) is int and 0 < n < 1 << 63 for n in times), "timings")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU")
                changes += a != b
                count += 1
                words += row["words"]
        if not scalar:
            for name in ("all", key.split("_")[0]):
                for j, column in enumerate(zip(*row["ns"], strict=True)):
                    total[name][j] += sum(column)
        cells[key] = dict(median_ns={k: median(t[j] for t in row["ns"]) for j, k in enumerate(panel)},
                           r50_over={k: median(t[0]/t[j] for t in row["ns"])
                                     for j, k in enumerate(panel) if j})
    need(count == 740 and len(cells) == 12, "complete timing panel")
    summed = {name: dict(ns=dict(zip(MATRICES, times, strict=True)),
                r50_over={k: times[0]/times[j] for j, k in enumerate(MATRICES) if j})
              for name, times in total.items()}
    return dict(samples=count, results=words, cpu_changes=changes, cells=cells, matrix=summed,
                suite_elapsed_ns=report["elapsed_ns"], host_before=report["before"],
                host_after=report["after"])


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(type(seed) is int and 0 <= seed < 1 << 32 and raw == wire(report)+b"\n", "canonical report")
    need(all(report[k] == v for k, v in identify(seed).items()), "source identity")
    for row, (_, _, expected) in zip(report["observations"], inputs(seed), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "fixtures and order")
    n = len(ref.scalar_cases(seed))*len(MXCSR)*2
    need(report["qualification"] == dict(scalar_results={k: n for k in SCALARS},
         matrix_calls=480, refused=160), "qualification coverage")
    result = metrics(report)
    need(report["metrics"] == result, "score")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--qualify-only", action="store_true")
    cli.add_argument("--seed", type=int, default=710303)
    for key, value in zip((*COMPILERS, "ld", "objdump"), ("g++", "clang++", "rustc", "ld", "objdump"),
                          strict=True):
        cli.add_argument("--"+key, default=value)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(0 <= opts.seed < 1 << 32, "seed")
    report = identify(opts.seed)
    backend, scalar, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    with TemporaryDirectory(prefix="binary64-trial-") as directory:
        work = Path(directory)
        libraries, report["foreign"] = controls(opts, work)
        functions, matrix, report["direct"] = load(backend, scalar, gemm, libraries, work)
        observer = libraries["host"]
        report["qualification"] = qualify(opts.seed, libraries, matrix, observer)
        if not opts.qualify_only:
            report["before"] = host()
            start = ns()
            report["observations"] = measure(opts.seed, functions, matrix, observer)
            report["elapsed_ns"] = ns()-start
            report["after"] = host()
            report["metrics"] = metrics(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
