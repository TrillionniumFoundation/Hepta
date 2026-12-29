"""Measure a preregistered workload shift on fresh independent bitmap streams."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
from math import comb
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bitmap_compare as app
from bitmap_compare import prior, policy, native, loop, need, pin, wire, observe, ADAPTIVE

SCHEMA = "hepta.hia.bitmap-shift.v1"
INPUTS = {"bitmap_compare.py": "e65e43fe42f4e43a75ec19dd01261152b8a5747c",
          "app-mix.json": "fc199ac817b9a165945fb473a4dca820d7f022ec"}
SEEDS = tuple(range(482101, 482109))
VOLUME = 256
VARIANTS = ("original", "shifted")
FAMILIES = ("hia", "clangxx")
PANEL = ("hia_routed", "clangxx_routed", "hia_adaptive", "clangxx_adaptive")
WEIGHTS = "22121212110100001201"
SECOND = 1000003
MIN_LOSSES = 7


def verify():
    app.verify()
    for name, ref in INPUTS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == ref, "source identity")
    study = json.loads((HERE/"app-mix.json").read_bytes())["volume"]["256"]
    path = study["against"]["clangxx_routed"]["unrestricted"]["trajectory"][6]
    need(path["k"] == 6 and path["train_first_weights"] == WEIGHTS and
         [tuple(p) for p in study["order"]] == sorted(native.CASES), "declared shift")


def identity():
    return dict(schema=SCHEMA, inputs=INPUTS, driver=pin(Path(__file__).read_bytes()),
                prior=app.identity(), panel=list(PANEL), volume=VOLUME, seeds=list(SEEDS),
                order=[list(row) for row in sorted(native.CASES)], weights=WEIGHTS,
                second_seed_offset=SECOND, minimum_losses=MIN_LOSSES,
                scope="Same installed native application and observed selection cost per portfolio. "
                      "Share 14 unchanged cohorts. Two reverse orders. No external model cost.")


def layout(seed):
    """Randomize the union, with exactly balanced first-order panels in both portfolios."""
    weights = dict(zip(sorted(native.CASES), map(int, WEIGHTS), strict=True))
    rows = [(seed, entry) for entry in native.layouts(seed, VOLUME)]
    rows.extend((seed+SECOND, entry) for entry in native.layouts(seed+SECOND, VOLUME)
                if weights[entry[:2]] == 2)
    rng = random.Random(seed ^ 0x83235)
    rng.shuffle(rows)
    tail = policy.schedule(rng.getrandbits(48), 4)
    slots = {"shared": policy.schedule(rng.getrandbits(48), 12)+tail[:2],
             **{v: policy.schedule(rng.getrandbits(48), 4)+tail[2:] for v in VARIANTS}}
    for labels in slots.values():
        rng.shuffle(labels)
    result = []
    for key, entry in rows:
        group = "shifted" if key != seed else "original" if not weights[entry[:2]] else "shared"
        result.append((key, entry, group, slots[group].pop()))
    need(len(result) == 26 and not any(slots.values()), "26 cohorts")
    for name in VARIANTS:
        seq = [p for _, _, group, p in result if group in (name, "shared")]
        positions = Counter((i, j) for p in seq for i, j in enumerate(p))
        pairs = Counter((a, b) for p in seq for a, b in zip(p, p[1:]))
        need(len(seq) == 20 and len(positions) == 16 and len(pairs) == 12 and
             set(positions.values()) == set(pairs.values()) == {5}, "balanced portfolio")
    selection = [(name, k) for name in VARIANTS for k in FAMILIES]
    rng.shuffle(selection)
    return result, selection


def subset(data, name):
    return [(i, entry) for i, (_, entry, group, _) in enumerate(data) if group in ("shared", name)]


def stream(data):
    for key, entry, group, order in data:
        inputs = native.inputs((key << 16)+VOLUME, VOLUME, [entry])
        masks, amounts, expected, meta = next(inputs)
        meta.pop("schedule_seed")
        meta.update(input_seed=key, group=group, first_order=order)
        yield masks, amounts, expected, meta


def measure(data, functions, host):
    results = []
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    output = (C.c_uint64*VOLUME)()
    for i, (masks, amounts, expected, record) in enumerate(stream(data)):
        m, p = prior.allocate(masks), prior.allocate(amounts)
        n, order = record["blocks"], record["first_order"]
        record["ns"], record["cpus"] = [], []
        for sequence in (order, list(reversed(order))):
            times, cpus = [None]*4, [None]*4
            for j in sequence:
                fn = functions[i][j]
                C.memset(output, 255, C.sizeof(output))
                first = cpu()
                start = clock()
                completed = host(fn, m, p, n, VOLUME, output)
                elapsed = clock()-start
                last = cpu()
                need(completed == VOLUME and list(output) == expected, "complete answers")
                times[j], cpus[j] = elapsed, [first, last]
            record["ns"].append(times)
            record["cpus"].append(cpus)
        need(pin(m) == record["masks"] and pin(p) == record["amounts"], "unchanged inputs")
        results.append(record)
    return results


def experiment(paths, compiler, seed, work, stack):
    report = identity()
    report["seed"] = seed
    report["tools"] = {k: dict(sha256=pin(path.read_bytes()), version=app.run(
        path, ["--version"], work).decode("ascii", "replace").splitlines()[0])
        for k, path in paths.items()}
    host, report["host"] = app.package(paths, work, stack, "host")
    clang, report["clangxx"] = app.package(paths, work, stack, "clangxx")
    sparse, bindings = policy.prepare(compiler, work, stack, [64])
    adaptive, binding = native.activate(compiler, work, stack, ADAPTIVE)
    hia = dict(sparse=sparse[0], adaptive=adaptive, select_masks=native.build(compiler, work))
    installed = dict(hia=hia, clangxx=clang)
    data, order = layout(seed)
    report["selection_order"] = [list(item) for item in order]
    results = {v: {} for v in VARIANTS}
    routes = {k: {} for k in FAMILIES}
    for name, k in order:
        indices, batch = zip(*subset(data, name), strict=True)
        selectors = installed[k]["select_masks"]
        requests, charges = app.select(k, selectors, batch, VOLUME, work)
        bound = app.bind(installed[k], requests, charges)
        for idx, (_, _, fn) in zip(indices, bound, strict=True):
            need(routes[k].setdefault(idx, fn) is fn, "same route for unchanged cohorts")
        results[name][k] = charges
    for row in results.values():
        need(row["hia"]["response_hex"] == row["clangxx"]["response_hex"], "matched decisions")
    report["selection"] = results
    functions = [[routes["hia"][i], routes["clangxx"][i], adaptive, clang["adaptive"]]
                 for i in range(len(data))]
    report["observations"] = measure(data, functions, host["run_queries"])
    for item in [*bindings, binding]:
        observe(*item)
    return report


def balance(report):
    rows = report["observations"]
    changes = 0
    need(len(rows) == 26, "complete batches")
    for row in rows:
        need(len(row["ns"]) == len(row["cpus"]) == 2, "passes")
        for ns, cpus in zip(row["ns"], row["cpus"], strict=True):
            need(len(ns) == len(cpus) == 4 and
                 all(type(t) is int and 0 < t < 1 << 63 for t in ns), "timings")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU")
                changes += a != b
    result = dict(application_samples=208, checked_results=53248, observed_cpu_changes=changes)
    for name, recorded in report["selection"].items():
        cases = [row for row in rows if row["group"] in ("shared", name)]
        need(len(cases) == 20 and set(recorded) == set(FAMILIES), "portfolio")
        fees, charged, separate = {}, {}, []
        response = bytes.fromhex(recorded["hia"]["response_hex"])
        for k, record in recorded.items():
            keys = ("sample_ns", "choose_ns", "bind_ns")
            need(all(type(record[t]) is int and record[t] >= 0 for t in keys), "setup")
            fees[k+"_routed"] = sum(record[t] for t in keys)
        for j, variant in enumerate(PANEL):
            charged[variant] = fees.get(variant, 0)+sum((r["ns"][0][j]+r["ns"][1][j]+1)//2
                                                       for r in cases)
        for i in (0, 1):
            separate.append(sum(r["ns"][i][1]-r["ns"][i][0] for r in cases)
                            + fees["clangxx_routed"]-fees["hia_routed"])
        h = charged["hia_routed"]
        result[name] = dict(activated=sum(t > 2 for t in response[::11]),
            selection_ns=fees, charged_ns=charged, first_and_second_net_ns=separate,
            against={k: dict(net_saving_ns=value-h, ratio=h/value)
                     for k, value in charged.items() if k != "hia_routed"})
    result["shift_minus_original_ns"] = (margin(result, "shifted")-margin(result, "original"))
    return result


def margin(scores, name):
    return scores[name]["against"]["clangxx_routed"]["net_saving_ns"]


def replay(path, seed):
    with path.open("rb") as f:
        raw = f.read((1 << 20)+1)
    need(0 < len(raw) <= 1 << 20, "report length")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int
         and report["seed"] == seed, "canonical record")
    need(all(report[k] == v for k, v in identity().items()), "experiment identity")
    data, order = layout(seed)
    need(report["selection_order"] == [list(p) for p in order] and
         set(report["selection"]) == set(VARIANTS), "selector sequence")
    for name in VARIANTS:
        contexts = [native.sample(n, VOLUME, masks) for _, (n, _, masks, _) in subset(data, name)]
        digest = pin(native.encode(contexts))
        for item in report["selection"][name].values():
            need(item["request_sha256"] == digest, "input hash")
            native.audit(contexts, bytes.fromhex(item["response_hex"]))
    for row, (_, _, _, expected) in zip(report["observations"], stream(data), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "reference, group or order")
    metric = balance(report)
    need(metric == report["metrics"], "balance")
    return metric


def suite(folder):
    runs = {str(s): replay(folder/f"shift-{s}.json", s) for s in SEEDS}
    summary = {}
    for name in VARIANTS:
        values = [margin(r, name) for r in runs.values()]
        negatives = sum(x < 0 for x in values)
        summary[name] = dict(net_median_ns=median(values), net_sum_ns=sum(values),
            losses=negatives, ties=values.count(0),
            fair_sign_tail=sum(comb(len(values), k) for k in range(negatives, len(values)+1))
                           / (1 << len(values)),
            both_orders_negative=sum(max(r[name]["first_and_second_net_ns"]) < 0 for r in runs.values()))
    differences = [r["shift_minus_original_ns"] for r in runs.values()]
    return dict(schema=SCHEMA, runs=runs, summary=summary, minimum_losses=MIN_LOSSES,
                prediction_met=summary["shifted"]["losses"] >= MIN_LOSSES,
                median_shift_minus_original_ns=median(differences),
                smaller_margin_after_shift=sum(x < 0 for x in differences),
                application_samples=sum(r["application_samples"] for r in runs.values()),
                checked_results=sum(r["checked_results"] for r in runs.values()),
                cpu_changes=sum(r["observed_cpu_changes"] for r in runs.values()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path, help="folder containing all eight raw records")
    cli.add_argument("--seed", type=int, choices=SEEDS, default=SEEDS[0])
    cli.add_argument("--gxx", default="g++")
    cli.add_argument("--clangxx", default="clang++")
    cli.add_argument("--ld", default="ld")
    opts = cli.parse_args()
    need(sys.byteorder == "little" and C.sizeof(C.c_uint64) == 8, "word layout")
    verify()
    if opts.replay:
        sys.stdout.buffer.write(wire(suite(opts.replay))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    flags = [set(line.split(":", 1)[1].split()) for line in
             Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
    need(flags and all({"bmi1", "popcnt", "avx2", "avx512f", "avx512dq"} <= f for f in flags),
         "CPU capabilities")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = {}
    for k in ("gxx", "clangxx", "ld"):
        path = shutil.which(getattr(opts, k))
        need(path is not None, "missing "+k)
        paths[k] = Path(path).resolve(strict=True)
    with TemporaryDirectory(prefix="hia-shift-") as cwd, ExitStack() as stack:
        report = experiment(paths, compiler, opts.seed, Path(cwd), stack)
    report["metrics"] = balance(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
