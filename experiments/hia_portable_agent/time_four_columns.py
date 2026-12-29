"""Fresh, equal four-column SSE2 GEMM comparison with the original checked ABI."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
from pathlib import Path
import random
import re
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_ordered_gemm as ordered
from time_ordered_gemm import prior, ref, U, GEMM, CPU, ns, fixed, observe, digest, wire, need, address

SCHEMA = "hepta.hia.four-columns.v1"
PANEL = ("hia", *prior.COMPILERS)
ROUNDS = 24
SOURCES = {"time_ordered_gemm.py": "a7792be20848b6126d09baf29a395f3165b5d2d0",
           "four_columns.cc": "fe09f822465ed743ae0cb59c2457686c7f3660c8",
           "four_columns.rs": "f2d0824d8192aed2d57a818089f7eb9b4eb8a03a"}


def identity(seed):
    for name, refid in SOURCES.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == refid, name)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), seed=seed,
                prior=ordered.identity(seed), controls=SOURCES, panel=list(PANEL), rounds=ROUNDS,
                scope="Two rows and four columns with an ordered single-column tail. "
                      "Installed SSE2 matrix entry, full ABI and domain checks, no setup costs.")


def controls(opts, work):
    tools = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True)
             for k in (*prior.COMPILERS, "ld", "objdump")}
    need(tools["rustc"].name != "rustup", "real rustc required")
    def run(k, flags, directory):
        result = subprocess.run([tools[k], *flags], cwd=directory, capture_output=True, timeout=90)
        need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[:1600])
        return result.stdout.decode("ascii", "replace")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0], sha256=digest(path.read_bytes()))
            for k, path in tools.items()}
    products, targets = {}, []
    for key in prior.COMPILERS:
        folder = work/key
        folder.mkdir()
        rust = key == "rustc"
        ext = "rs" if rust else "cc"
        src = (HERE/("four_columns."+ext)).read_bytes()
        (folder/("test."+ext)).write_bytes(src)
        run(key, prior.RUST if rust else prior.CPP, folder)
        run("ld", prior.LD, folder)
        path = folder/"test.so"
        disassembly = run("objdump", ["-d", "--no-show-raw-insn", "test.so"], folder)
        ops = Counter(re.findall(r"^\s*[0-9a-f]+:\s+([a-z0-9]+)", disassembly, re.M))
        need(not any(k.startswith("v") for k in ops) and min(ops["addpd"], ops["mulpd"]) >= 4
             and ops["stmxcsr"] and ops["ldmxcsr"], "four SSE2 lanes of work "+key)
        lib = C.CDLL(str(path))
        targets.append((lib, GEMM((ordered.NAME, lib))))
        products[key] = dict(source=digest(src), image=digest(path.read_bytes()), instructions=dict(ops))
    return targets, dict(tools=info, products=products)


def qualify(seed, panel, observer):
    details = {}
    spread = {n: ref.matrix(seed, n) for n in (*ref.SHAPES, 4, 5, 6, 7, 509, 510, 511)}
    bounded = {n: prior.bounded(seed, n) for n in ref.SHAPES}
    for label, (lib, fn) in zip(PANEL, panel, strict=True):
        try:
            row = dict(spread=ref.matrix_check(observer, lib, spread),
                       bounded=ref.matrix_check(observer, lib, bounded), domain=ordered.domain(fn))
            h, w, _ = spread[1]
            p, q = address(h), address(w)
            before = digest(h), digest(w)
            for output in (p, q):
                need(fn(p, 2048, q, 1024, output, 16, 1) == 4 << 32 and
                     before == (digest(h), digest(w)), "exclusive result")
            for n, (a, b, c) in spread.items():
                raw = [C.create_string_buffer(b"x"+a.tobytes()),
                       C.create_string_buffer(b"xx"+b.tobytes()), C.create_string_buffer(3+len(c)*8)]
                left, right, out = [C.cast(C.byref(buf, i+1), ref.PTR) for i, buf in enumerate(raw)]
                need(fn(left, len(a)*8, right, len(b)*8, out, len(c)*8, n) == 0 and
                     raw[2].raw[3:] == c.tobytes(), "byte alignment")
            details[label] = dict(**row, alias=2, unaligned=len(spread))
        except ValueError as exc:
            raise ValueError(label+" "+str(exc)) from exc
    need(all(row == details["hia"] for row in details.values()), "same preflight")
    return details


def fixtures(seed):
    rng = random.Random((seed << 10)+123)
    for key, (h, w, expected), row in ordered.fixtures(seed):
        row["order"] = [turn for _ in range(ROUNDS//4) for turn in prior.schedule(rng, 4)]
        yield key, (h, w, expected), row


def measure(seed, functions):
    result = []
    for key, (h, w, expected), row in fixtures(seed):
        out = (U*len(expected))()
        args = (address(h), len(h)*8, address(w), len(w)*8, out, len(expected)*8, len(expected)//2)
        wanted = list(expected)
        row["ns"], row["cpus"] = [], []
        for turn in row["order"]:
            times, cpus = [None]*4, [None]*4
            for j in turn:
                fn = functions[j]
                C.memset(out, 255, C.sizeof(out))
                first = CPU()
                start = ns()
                status = fn(*args)
                elapsed = ns()-start
                last = CPU()
                need(status == 0 and list(out) == wanted, "complete output "+key+" "+PANEL[j])
                times[j], cpus[j] = elapsed, [first, last]
            row["ns"].append(times)
            row["cpus"].append(cpus)
        need(row["digests"] == [digest(x) for x in (h, w, expected)], "immutable input")
        result.append(row)
    return result


def metrics(report):
    counts = words = changes = 0
    cells = {}
    sums = {name: [0]*4 for name in ("all", "bounded", "spread")}
    for row in report["observations"]:
        key = row["name"]
        need(len(row["ns"]) == ROUNDS, "repetitions")
        for times, cpus, seq in zip(row["ns"], row["cpus"], row["order"], strict=True):
            need(len(times) == len(cpus) == len(seq) == 4 and
                 all(type(dt) is int and 0 < dt < 1 << 63 for dt in times), "sample times")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU")
                changes += a != b
                counts += 1
                words += row["words"]
        totals = [sum(series) for series in zip(*row["ns"], strict=True)]
        for group in ("all", key.split("_")[0]):
            for j, v in enumerate(totals):
                sums[group][j] += v
        cells[key] = dict(ns=dict(zip(PANEL, totals, strict=True)),
            median_ns={k: median(r[j] for r in row["ns"]) for j, k in enumerate(PANEL)},
            hia_over={k: median(r[0]/r[j] for r in row["ns"]) for j, k in enumerate(PANEL) if j})
    need(counts == 960 and words == 253824 and len(cells) == 10, "panel coverage")
    summary = {}
    for group, values in sums.items():
        items = [r for key, r in cells.items() if group == "all" or key.startswith(group+"_")]
        summary[group] = dict(ns=dict(zip(PANEL, values, strict=True)),
            hia_over={k: values[0]/values[j] for j, k in enumerate(PANEL) if j},
            faster_2pct={k: sum(r["hia_over"][k] < 0.98 for r in items) for k in PANEL[1:]},
            slower_2pct={k: sum(r["hia_over"][k] > 1.02 for r in items) for k in PANEL[1:]})
    return dict(samples=counts, results=words, cpu_changes=changes, cells=cells, summary=summary,
                elapsed_ns=report["elapsed_ns"], before=report["before"], after=report["after"])


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(type(seed) is int and 0 <= seed < 1 << 32 and raw == wire(report)+b"\n", "canonical record")
    need(all(report[k] == v for k, v in identity(seed).items()), "run identity")
    need(report["products"]["4"]["text"] == ordered.REFERENCE[4], "four-column product")
    for key in PANEL:
        q = report["checks"][key]
        need(q["spread"] == dict(valid_calls=72, result_words=26556, rejected=19) and
             q["bounded"] == dict(valid_calls=30, result_words=7932, rejected=19) and
             q["alias"] == 2 and q["unaligned"] == 12 and
             q["domain"] == dict(finite=6373, rejected=102171), "qualification")
    for row, (_, _, expected) in zip(report["observations"], fixtures(seed), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "inputs, oracle or order")
    result = metrics(report)
    need(result == report["metrics"], "statistics")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--compiler", type=Path)
    cli.add_argument("--seed", type=int, default=710503)
    for key, value in zip((*prior.COMPILERS, "ld", "objdump"), ("g++", "clang++", "rustc", "ld", "objdump"),
                          strict=True):
        cli.add_argument("--"+key, default=value)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(opts.compiler is not None and 0 <= opts.seed < 1 << 32, "fixed compiler and seed")
    report = identity(opts.seed)
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    with TemporaryDirectory(prefix="four-column-") as directory, ExitStack() as stack:
        work = Path(directory)
        plans, mappings, report["products"] = ordered.build(compiler, work, gemm, stack)
        other, report["foreign"] = controls(opts, work)
        panel = [plans[1], *other]
        observer, report["observer"] = ref.build_probe(work, opts.gxx)
        report["checks"] = qualify(opts.seed, panel, observer)
        functions = [fn for _, fn in panel]
        report["before"] = prior.host()
        start = ns()
        report["observations"] = measure(opts.seed, functions)
        report["elapsed_ns"] = ns()-start
        report["after"] = prior.host()
        report["metrics"] = metrics(report)
        for item in mappings:
            observe(*item)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
