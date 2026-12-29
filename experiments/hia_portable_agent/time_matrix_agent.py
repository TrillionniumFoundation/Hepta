"""A measured AVX2 input-validation choice for the pinned four-column HIA matrix entry.

Setup includes the new candidate build and independent 384-column calibration.
All evaluation matrices are generated after the two volume decisions are frozen.
"""
from __future__ import annotations

import argparse
from array import array
from contextlib import ExitStack
import ctypes as C
from fractions import Fraction
from hashlib import sha1
import json
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matrix_avx2 as avx
from matrix_avx2 import four, ordered, prior, ref, fixed, observe, digest, wire, need
from time_four_columns import address, U, CPU, ns

SCHEMA = "hepta.hia.matrix-agent.v1"
PINS = {"matrix_avx2.py": "9e703d0afc143d56169817a2aedfbba4f98cfec6",
        "ordered-static.json": "c8d175c0af6135a9b2f411d73ac90bccbaa39a59",
        "AVX2_PROTOCOL.md": "4249f09056aad343ee6fd7ad7d1799d651b894ef"}
CERTIFIED = "3a2b89440c10a99398e2286c493993e9c34921417db9b111345aef1dec2f7db9"
SEEDS = (710603, 710604)
TRAIN = 620029
TRIALS = (16, 131072)
RESERVE = 1000000
PANEL = ("hia_avx2", "hia_sse2", *(k+"_sse2" for k in prior.COMPILERS),
         *(k+"_avx2" for k in prior.COMPILERS))
BILL = ("hia_sse2", "routed", "clangxx_avx2", "rustc_avx2")


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "predeclared seed")
    for name, oid in PINS.items():
        raw = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, name)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), seed=seed,
                train=TRAIN, sources=PINS, certificate=CERTIFIED, clock="CLOCK_MONOTONIC_RAW",
                volumes=list(TRIALS), panel=list(PANEL), billing=list(BILL),
                scope="Installed four-column entries. Long route charged for building HIA AVX2, "
                      "calibration and choice. Short route charged only for choice. Model cost unknown.")


def certificate():
    raw = fixed(HERE/"avx2-qualified.json", CERTIFIED, 1 << 19)
    obj = json.loads(raw)
    need(raw == wire(obj)+b"\n" and all(obj[k] == v for k, v in avx.identity(620019).items()),
         "candidate receipt and source")
    return obj


def order(rng, size, count):
    need(count % size == 0 and size % 2 == 0, "balanced blocks")
    return [turn for _ in range(count//size) for turn in prior.schedule(rng, size)]


def training():
    rng = random.Random(TRAIN)
    for label, generate in (("spread", ref.matrix), ("bounded", prior.bounded)):
        values = generate(TRAIN, 384)
        row = dict(name=label, digests=[digest(x) for x in values], words=768, order=order(rng, 2, 16))
        yield values, row


def holdout(seed):
    rng = random.Random((seed << 10)+93)
    for _, values, row in ordered.fixtures(seed):
        row["order"] = order(rng, 8, 24)
        yield values, row


def measure(cases, functions, *, warm=False):
    result = []
    for (h, w, expected), row in cases:
        out = (U*len(expected))()
        args = (address(h), len(h)*8, address(w), len(w)*8, out, len(expected)*8, len(expected)//2)
        wanted = expected.tobytes()
        if warm:
            for fn in functions:
                C.memset(out, 255, C.sizeof(out))
                need(fn(*args) == 0 and bytes(out) == wanted, "training preflight")
        row["ns"], row["cpus"] = [], []
        for turn in row["order"]:
            times, cpus = [None]*len(turn), [None]*len(turn)
            for j in turn:
                fn = functions[j]
                C.memset(out, 255, C.sizeof(out))
                first = CPU()
                start = ns()
                status = fn(*args)
                elapsed = ns()-start
                last = CPU()
                need(status == 0 and bytes(out) == wanted, "matrix "+row["name"])
                times[j], cpus[j] = elapsed, [first, last]
            row["ns"].append(times)
            row["cpus"].append(cpus)
        need(row["digests"] == [digest(x) for x in (h, w, expected)], "immutable input")
        result.append(row)
    return result


def fit(rows):
    fits = {}
    for row in rows:
        credit = sorted(old-new for old, new in row["ns"])[2]
        ratio = median(Fraction(new, old) for old, new in row["ns"])
        fits[row["name"]] = dict(credit_ns=credit, median_ratio=float(ratio),
                                 qualifies=credit > 0 and ratio < Fraction(9, 10))
    need(set(fits) == {"bounded", "spread"}, "both training distributions")
    return dict(groups=fits, qualifies=all(item["qualifies"] for item in fits.values()),
                credit_ns=min(item["credit_ns"] for item in fits.values()))


def choose(calls, *, supported, model=None, cost=0):
    def result(name, reason):
        return dict(calls=calls, selected=name, reason=reason)
    if calls != TRIALS[1]:
        return result("hia_sse2", "outside_long_volume")
    if not supported:
        return result("hia_sse2", "avx2_unavailable")
    if not model or not model["qualifies"]:
        return result("hia_sse2", "insufficient_training")
    if calls*model["credit_ns"] <= 2*(cost+RESERVE):
        return result("hia_sse2", "cost")
    return result("hia_avx2", "training_and_cost")


def decide(calls, options, **kwargs):
    start = ns()
    decision = choose(calls, **kwargs)
    fn = options[decision["selected"]]
    decision["decision_ns"] = ns()-start
    return decision, fn


def activate(compiler, work, gemm, stack, base):
    start = ns()
    receipt = certificate()
    candidate, binding, info = avx.build(compiler, work, gemm, stack, expected=receipt["candidate"])
    build = ns()
    trained = measure(training(), (base, candidate[1]), warm=True)
    model = fit(trained)
    end = ns()
    setup = dict(build_ns=build-start, training_ns=end-build, total_ns=end-start,
                 candidate=info, training=trained, model=model)
    return candidate, binding, receipt, setup


def ring(seed):
    values = [(ref.matrix if i%2 == 0 else prior.bounded)(seed*16+i, 512) for i in range(8)]
    return values, [[digest(x) for x in triple] for triple in values]


def batches(seed, calls):
    width = 1 if calls == TRIALS[0] else 128
    return dict(calls=calls, batch=width, order=order(random.Random(seed+calls), 4, calls//width))


def trace(seed, calls, data, functions):
    """Each output gets its own slot and is verified before the next contender starts."""
    row = batches(seed, calls)
    width = row["batch"]
    out = (U*(1024*width))()
    inputs = [(address(h), address(w), y.tobytes()) for h, w, y in data]
    jobs = []
    for offset in range(8 if width == 1 else 1):
        args = []
        wanted = bytearray()
        for j in range(width):
            a, b, y = inputs[(offset+j)%8]
            p = C.cast(C.byref(out, 8192*j), ref.PTR)
            args.append((a, 2048, b, 512*1024, p, 8192, 512))
            wanted.extend(y)
        jobs.append((args, bytes(wanted)))
    row["ns"], row["cpus"] = [], []
    for i, turn in enumerate(row["order"]):
        times, cpus = [None]*4, [None]*4
        args, wanted = jobs[i%len(jobs)]
        for j in turn:
            fn = functions[j]
            C.memset(out, 255, C.sizeof(out))
            status = 0
            first = CPU()
            start = ns()
            for a in args:
                status |= fn(*a)
            elapsed = ns()-start
            last = CPU()
            need(status == 0 and bytes(out) == wanted, "batch "+BILL[j])
            times[j], cpus[j] = elapsed, [first, last]
        row["ns"].append(times)
        row["cpus"].append(cpus)
    return row


def positive(value):
    return type(value) is int and 0 < value < 1 << 63


def coverage(rows, width):
    samples = calls = words = changes = 0
    for row in rows:
        for times, cpus, turn in zip(row["ns"], row["cpus"], row["order"], strict=True):
            need(len(times) == len(cpus) == len(turn) == width and all(map(positive, times)),
                 "complete observations")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU")
                changes += a != b
                samples += 1
                calls += row.get("batch", 1)
                words += row.get("batch", 1)*row.get("words", 1024)
    return dict(samples=samples, calls=calls, words=words, cpu_changes=changes)


def totals(row, names):
    return dict(zip(names, map(sum, zip(*row["ns"], strict=True)), strict=True))


def installed(rows):
    cells = {}
    for row in rows:
        need(len(row["order"]) == 24, "rounds")
        cells[row["name"]] = dict(ns=totals(row, PANEL),
            hia_avx2_over={k: median(r[0]/r[j] for r in row["ns"]) for j, k in enumerate(PANEL) if j})
    need(len(cells) == 10, "complete panel")
    summary = {}
    for group in ("all", "bounded", "spread"):
        items = [r for key, r in cells.items() if group == "all" or key.startswith(group+"_")]
        sums = {k: sum(r["ns"][k] for r in items) for k in PANEL}
        summary[group] = dict(ns=sums, hia_avx2_over={k: sums[PANEL[0]]/sums[k] for k in PANEL[1:]},
            faster_2pct={k: sum(r["hia_avx2_over"][k] < 0.98 for r in items) for k in PANEL[1:]},
            slower_2pct={k: sum(r["hia_avx2_over"][k] > 1.02 for r in items) for k in PANEL[1:]})
    return dict(cells=cells, summary=summary)


def accounting(report):
    setup = report["setup"]
    decisions = report["decisions"]
    ledger = {}
    for calls, row, choice in zip(TRIALS, report["queries"], decisions, strict=True):
        sums = totals(row, BILL)
        controls = [k for k in BILL if k != "routed"]
        cold = setup["total_ns"] if calls == TRIALS[1] else 0
        charged = sums["routed"]+choice["decision_ns"]+cold
        ledger[str(calls)] = dict(decision=choice, build_and_train_ns=cold, raw_ns=sums, charged_ns=charged,
            charged_over={k: charged/sums[k] for k in controls},
            net_ns={k: sums[k]-charged for k in controls})
    return ledger


def decision_check(report):
    setup = report["setup"]
    cost = setup["total_ns"]
    need(positive(setup["build_ns"]) and positive(setup["training_ns"]) and
         setup["build_ns"]+setup["training_ns"] == cost and positive(cost), "setup clock")
    model = fit(setup["training"])
    need(model == setup["model"] and sum(sum(row) for item in setup["training"]
         for row in item["ns"]) <= setup["training_ns"], "calibration")
    for calls, decision in zip(TRIALS, report["decisions"], strict=True):
        expected = choose(calls, supported=True, model=model, cost=cost)
        d = decision["decision_ns"]
        need(positive(d) and dict(expected, decision_ns=d) == decision, "precommitted route")
    need(report["frozen"] == digest(wire([setup, report["decisions"]])), "frozen policy")


def metrics(report):
    setup = report["setup"]
    counts = dict(training=coverage(setup["training"], 2),
                  installed=coverage(report["observations"], 8), queries=coverage(report["queries"], 4))
    need(counts["training"]["samples"] == 64 and counts["training"]["words"] == 49152 and
         counts["installed"]["samples"] == 1920 and counts["installed"]["words"] == 507648 and
         counts["queries"]["samples"] == 4160 and counts["queries"]["calls"] == 524352 and
         counts["queries"]["words"] == 536936448, "sample counts")
    decision_check(report)
    need(positive(report["elapsed_ns"]) and report["elapsed_ns"] >= setup["total_ns"] and
         all(report[phase]["affinity"] == [1] for phase in ("before", "after")), "trial host")
    return dict(seed=report["seed"], coverage=counts, before=report["before"], after=report["after"],
                elapsed_ns=report["elapsed_ns"], build_ns=setup["build_ns"], training_ns=setup["training_ns"],
                train=setup["model"], installed=installed(report["observations"]),
                ledger=accounting(report), frozen=report["frozen"])


def products(report, receipt):
    need(report["setup"]["candidate"] == receipt["candidate"] and
         report["avx2_controls"] == receipt["controls"], "qualified AVX2 images")
    previous = json.loads((HERE/"ordered-static.json").read_bytes())["ordered"]
    need(report["incumbent"] == previous["4"] and previous["4"]["text"] == ordered.REFERENCE[4],
         "SSE2 image")
    need(report["sse2_controls"]["tools"] == receipt["controls"]["tools"], "same compilers")
    for key in prior.COMPILERS:
        file = HERE/("four_columns.rs" if key == "rustc" else "four_columns.cc")
        item = report["sse2_controls"]["products"][key]
        need(item["source"] == digest(file.read_bytes()) and len(item["image"]) == 64,
             "SSE2 source and image record")


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(raw == wire(report)+b"\n" and all(report[k] == v for k, v in identity(seed).items()),
         "trial identity")
    products(report, certificate())
    for rows, source in ((report["setup"]["training"], training()),
                         (report["observations"], holdout(seed))):
        for row, (_, expected) in zip(rows, source, strict=True):
            need(dict(expected, ns=row["ns"], cpus=row["cpus"]) == row, "input, oracle or order")
    need(report["ring"] == ring(seed)[1], "repeated query inputs and oracle")
    for calls, row in zip(TRIALS, report["queries"], strict=True):
        need(dict(batches(seed, calls), ns=row["ns"], cpus=row["cpus"]) == row, "batch design")
    result = metrics(report)
    need(result == report["metrics"], "replayed metrics")
    return result


def run(opts, work, stack):
    seed = opts.seed
    report = identity(seed)
    need(opts.compiler is not None and avx.available(), "AVX2 required for the complete panel")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    plans, mappings, info = ordered.build(compiler, work, gemm, stack)
    report["incumbent"] = info["4"]
    old, report["sse2_controls"] = four.controls(opts, work)
    advanced, report["avx2_controls"] = avx.controls(opts, work)
    base = plans[1][1]
    options = {"hia_sse2": base}
    report["before"] = prior.host()
    wall = ns()
    short, quick = decide(TRIALS[0], options, supported=True)
    candidate, mapping, receipt, setup = activate(compiler, work, gemm, stack, base)
    options["hia_avx2"] = candidate[1]
    long, bulk = decide(TRIALS[1], options, supported=True, model=setup["model"], cost=setup["total_ns"])
    report["setup"] = setup
    report["decisions"] = [short, long]
    report["frozen"] = digest(wire([setup, report["decisions"]]))
    products(report, receipt)
    panel = [candidate[1], base, *(fn for _, fn in old), *(fn for _, fn in advanced)]
    report["observations"] = measure(holdout(seed), panel)
    data, report["ring"] = ring(seed)
    report["queries"] = []
    for calls, chosen in zip(TRIALS, (quick, bulk), strict=True):
        functions = (base, chosen, advanced[1][1], advanced[2][1])
        report["queries"].append(trace(seed, calls, data, functions))
        need(report["ring"] == [[digest(x) for x in triple] for triple in data], "query inputs")
    report["elapsed_ns"] = ns()-wall
    report["after"] = prior.host()
    for item in (*mappings, mapping):
        observe(*item)
    report["metrics"] = metrics(report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, choices=SEEDS)
    avx.configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        result = replay(opts.replay)
    else:
        with TemporaryDirectory(prefix="validation-choice-") as directory, ExitStack() as stack:
            result = run(opts, Path(directory), stack)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
