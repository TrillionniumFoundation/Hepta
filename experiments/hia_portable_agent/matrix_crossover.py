"""Balanced diagnostic for the observed Clang++/HIA reversal, fixed 711104 inputs.

Only the ordering changes. Common input and output memory is reused by both
implementations for every dataset. No claim about end-to-end dispatch cost.
"""
from __future__ import annotations

import argparse
from array import array
import asyncio
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
import os
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_matrix_subset as current
from time_matrix_subset import previous, live, trial, avx, prior, ref, ordered, fixed, wire, digest, need, ns, observe, CPU
from time_matrix_agent import address, U

SCHEMA = "hepta.hia.matrix-crossover.v1"
SEEDS = (711201, 711202)
SOURCE_SEED = 711104
OLD = "clangxx_avx2"
PINS = {"time_matrix_subset.py": "53d2a1e81720fa854a6359ea62d202646e03be7d",
        "subset-711104.json": "5b3b0c7e0f5d0b2c4be7b4d46b8c94932d674d9e",
        "MATRIX_CROSSOVER_PROTOCOL.md": "ac91886a4bccfa569be114541794ef5e3bb9b0d4"}


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "ordering seed")
    for name, oid in PINS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
    original = json.loads((HERE/"subset-711104.json").read_bytes())
    need(all(original[k] == v for k, v in current.identity(SOURCE_SEED).items()), "record identity")
    need(original["jobs"][6] == dict(incumbent=OLD, group=3), "prior observation")
    row = original["observations"][6][2]
    need(row["decision"]["selected"] == live.NEW and
         sum(a > b for a, b in row["timing"]["ns"]) == 441, "specific primary observation")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), pins=PINS,
                seed=seed, data_seeds=original["data_seeds"],
                inputs=[entry["mixed"] for entry in original["inputs"]],
                incumbent=OLD, controls=original["controls"], candidate=original["candidate"],
                contract=original["contract"], adapter_sha256=original["adapter_sha256"],
                clock="CLOCK_MONOTONIC_RAW", scope="Paired full-batch computation only, observed values fixed.")


def design(seed):
    rng = random.Random(seed)
    for square in range(2):
        # schedule checks the position counts and every directed adjacent pair.
        for index, row in enumerate(prior.schedule(rng, 4)):
            for slot, group in enumerate(row):
                yield dict(block=4*square+index, slot=slot, group=group, batch=128,
                           order=trial.order(rng, 2, 128))


async def qualify(report, incumbent, candidate, stack):
    from matrix_subset_client import session
    decisions = []
    loaded = None
    async with session("subset", os.getcwd()) as sdk:
        info = await sdk.initialize()
        need(info.protocolVersion == "2025-11-25", "limited revision")
        await live.discover(sdk)
        for _ in report["data_seeds"]:
            selected, loaded, decision = await previous.choose(
                sdk, 2, OLD, incumbent, stack, candidate, loaded, False, report["adapter_sha256"])
            decisions.append(decision)
            if selected is incumbent:
                break
    report["decisions"] = decisions
    return loaded


def recreate(report):
    values = []
    for data_seed, digests in zip(report["data_seeds"], report["inputs"], strict=True):
        data, computed = trial.ring(data_seed)
        need(computed == digests, "complete prior input and oracle")
        values.append(data)
    return values


def measure(seed, originals, expected, functions):
    arrays = [(array("Q", [0])*256, array("Q", [0])*65536) for _ in range(8)]
    buffers = [(address(h), address(w)) for h, w in arrays]
    out = (U*(128*1024))()
    args = []
    for k in range(128):
        h, w = buffers[k%8]
        args.append((h, 2048, w, 524288, C.cast(C.byref(out, k*8192), ref.PTR), 8192, 512))

    def locations():
        return [a.buffer_info()[0] for pair in arrays for a in pair]+[C.addressof(out)]
    before = locations()
    need(len(set(before)) == 17, "independent buffers")

    def check(digests):
        need(locations() == before, "fixed slots")
        for (h, w), (a, b, _) in zip(arrays, digests, strict=True):
            need(digest(h) == a and digest(w) == b, "input bytes")

    rows = []
    for row in design(seed):
        group = row["group"]
        data = originals[group]
        for (left, right), (h, w, _) in zip(arrays, data, strict=True):
            memoryview(left)[:] = h
            memoryview(right)[:] = w
        wanted = b"".join(x[2].tobytes() for x in data)*16
        check(expected[group])
        row.update(ns=[], kernel_ns=[], cpus=[])
        for order in row["order"]:
            times, kernels, cpus = [None]*2, [None]*2, [None]*2
            for j in order:
                fn = functions[j]
                first = CPU()
                start = ns()
                C.memset(out, 255, C.sizeof(out))
                status = 0
                begin = ns()
                for job in args:
                    status |= fn(*job)
                end = ns()
                need(status == 0 and bytes(out) == wanted, "exact full batch")
                elapsed = ns()-start
                last = CPU()
                need(first == last == 1, "pinned processor")
                times[j], kernels[j], cpus[j] = elapsed, end-begin, [first, last]
            row["ns"].append(times)
            row["kernel_ns"].append(kernels)
            row["cpus"].append(cpus)
        check(expected[group])
        rows.append(row)
    return rows, [n % 64 for n in before]


def run(opts, work, stack):
    report = identity(opts.seed)
    report["before"] = prior.host()
    need(report["before"] == live.CONTRACT["host"] and avx.available(), "measured target")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    receipt = trial.certificate()
    controls, info = avx.controls(opts, work)
    need(info == receipt["controls"] == report["controls"], "qualified comparison")
    original = controls[prior.COMPILERS.index("clangxx")][1]
    candidate = live.build_bytes(compiler, work, gemm, receipt)
    need(candidate[2] == report["candidate"], "prior candidate")
    loaded = asyncio.run(qualify(report, original, candidate, stack))
    if len(report["decisions"]) == 4 and all(d["selected"] == live.NEW for d in report["decisions"]):
        data = recreate(report)
        start = ns()
        report["rows"], report["alignment"] = measure(opts.seed, data, report["inputs"], (original, loaded[1]))
        report["wall_ns"] = ns()-start
        observe(*loaded[2])
    report["after"] = prior.host()
    return report


def summary(rows):
    direct = routed = c_raw = h_raw = wins = negative = 0
    strata = [0, 0]
    for row in rows:
        delta = 0
        for (a, b), (u, v), order, cpus in zip(row["ns"], row["kernel_ns"], row["order"],
                                                row["cpus"], strict=True):
            need(cpus == [[1, 1], [1, 1]] and all(map(trial.positive, (a, b, u, v))) and
                 u <= a and v <= b, "ordered batch clocks")
            direct += a
            routed += b
            c_raw += u
            h_raw += v
            wins += a > b
            delta += a-b
            strata[order[0]] += a-b
        negative += delta < 0
    need(sum(strata) == direct-routed, "both orders")
    return dict(clangxx_ns=direct, hia_ns=routed, difference_ns=direct-routed,
                hia_over_clangxx=routed/direct, kernel_difference_ns=c_raw-h_raw,
                kernel_ratio=h_raw/c_raw, paired_wins=wins, negative_slots=negative,
                clangxx_first_ns=strata[0], hia_first_ns=strata[1])


def score(report, *, replay=False):
    need(all(report[k] == v for k, v in identity(report["seed"]).items()), "trial identity")
    need(report["before"] == report["after"] == live.CONTRACT["host"], "constant target")
    mapped = False
    decisions = report["decisions"]
    need(0 < len(decisions) <= 4, "qualification count")
    for i, d in enumerate(decisions):
        use, new = current.decision(d, OLD, 2, False, mapped)
        mapped |= new
        if not use:
            need(i+1 == len(decisions) and "rows" not in report, "no work after refusal")
            return dict(seed=report["seed"], status="unmeasured", declined_group=i,
                        over_budget=d["over_budget"], completed=False, reproduced=None)
    need(len(decisions) == 4 and mapped, "all prior checks")
    if replay:
        recreate(report)
    rows = report["rows"]
    for row, expected in zip(rows, design(report["seed"]), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "balanced Williams design")
    need(len(report["alignment"]) == 17 and all(0 <= n < 64 for n in report["alignment"]), "slots")
    counts = trial.coverage(rows, 2)
    need(counts == dict(samples=8192, calls=1048576, words=1073741824, cpu_changes=0) and
         report["wall_ns"] >= sum(sum(batch) for row in rows for batch in row["ns"]), "coverage")
    groups = [summary([row for row in rows if row["group"] == j]) for j in range(4)]
    positions = [summary([row for row in rows if row["slot"] == j]) for j in range(4)]
    blocks = []
    for b in range(8):
        chunk = sorted((r for r in rows if r["block"] == b), key=lambda r: r["group"])
        items = [summary([row]) for row in chunk]
        ratios = [item["hia_over_clangxx"] for item in items]
        blocks.append(dict(group_order=[r["group"] for r in rows if r["block"] == b], ratios=ratios,
                           difference_ns=[item["difference_ns"] for item in items],
                           group3_minus_median=ratios[3]-median(ratios[:3])))
    reproduced = (groups[3]["difference_ns"] < 0 and groups[3]["negative_slots"] >= 6 and
                  all(x["difference_ns"] > 0 for x in groups[:3]))
    return dict(seed=report["seed"], completed=True, status="measured", reproduced=reproduced,
                coverage=counts, groups=groups, positions=positions, blocks=blocks,
                measurement_wall_ns=report["wall_ns"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source-root", type=Path)
    mode.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, choices=SEEDS)
    avx.configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        raw = opts.replay.read_bytes()
        record = json.loads(raw)
        need(raw == wire(record)+b"\n", "canonical data")
        result = score(record, replay=True)
        need(result == record["metrics"], "statistics")
    else:
        need(opts.compiler is not None and opts.seed in SEEDS, "fixed compiler and seed")
        with TemporaryDirectory(prefix="crossover-") as folder, ExitStack() as stack:
            result = run(opts, Path(folder), stack)
        result["metrics"] = score(result)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
