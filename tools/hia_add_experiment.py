"""Randomized paired holdout for a caller-selected, finite HIA optimization problem.

The advisory cache model consumes training medians only. It optimizes a
dispatch sequence over prebuilt objects. Cold compilation and packaging are
outside the measured warm execution window. No native NDU bridge is claimed.
"""
from __future__ import annotations

from ctypes import CDLL, c_void_p, c_size_t, c_uint8, c_uint64, cast, byref
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns
import argparse
import json
import platform
import subprocess

from tools.hia_add_kernel import CHOICES, SOURCE, can_execute
from tools.hia_add_kernel_check import check
from hepta.hia_ndu_dynamic import MODEL_SCHEMA, digest
from hepta.hia_ndu_policy import policy, select, validate_plan


BENCH = r"""
#include <stdint.h>
#include <stddef.h>
#include <time.h>
using fn = size_t (*)(const uint8_t*,const uint8_t*,uint8_t*,size_t);
extern "C" size_t add_cpp(const uint8_t *a,const uint8_t *b,uint8_t *__restrict out,size_t n) {
    for (size_t i=0;i<n;i++) out[i]=uint8_t(a[i]+b[i]);
    return n;
}
static uint64_t now() {
    timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts);
    return uint64_t(ts.tv_sec)*1000000000+ts.tv_nsec;
}
extern "C" uint64_t measure(fn f,const uint8_t *a,const uint8_t *b,uint8_t *out,size_t n,size_t repeat) {
    auto start=now();
    for (size_t r=0;r<repeat;r++) if (f(a,b,out,n)!=n) return 0;
    auto elapsed=now()-start;
    for (size_t k=0;k<n;k++) if (out[k]!=uint8_t(a[k]+b[k])) return 0;
    return elapsed;
}
"""
SIZES = (0, 1, 7, 15, 16, 17, 31, 63, 64, 255, 4096, 65536)
ROUNDS = 30


def samples(root):
    rng = Random(20261214)
    driver = root / "measure.so"
    subprocess.run(["c++", "-std=c++17", "-O3", "-march=native", "-fPIC", "-shared",
                    "-x", "c++", "-", "-o", driver], input=BENCH.encode(), check=True)
    lib = CDLL(str(driver))
    lib.measure.argtypes = [c_void_p]*4 + [c_size_t]*2
    lib.measure.restype = c_uint64
    kernels = {"cpp": lib.add_cpp}
    checks = {}
    for name in CHOICES:
        elf = root / (name + ".so")
        checks[name] = check(SOURCE.read_bytes(), (root/(name + ".o")).read_bytes(), elf.read_bytes(), name)
        if not can_execute(name):
            continue
        kernels[name] = CDLL(str(elf)).add_bytes
    length = max(SIZES) + 64
    arrays = [(c_uint8 * length).from_buffer_copy(rng.randbytes(length)) for _ in range(3)]
    trials = 0
    for f in kernels.values():
        f.argtypes = [c_void_p]*3 + [c_size_t]
        f.restype = c_size_t
        for same in (False, True):
            a, b, out = arrays
            b = a if same else b
            for n in (*range(80), 127, 128, 129, 1023, 8191, 65536):
                start = 1 + n % 15
                before = bytes(out)
                if f(byref(a, start), byref(b, start), byref(out, start), n) != n:
                    raise RuntimeError("wrong length")
                expected = bytes((a[i]+b[i]) & 255 for i in range(start, start+n))
                if bytes(out) != before[:start] + expected + before[start+n:]:
                    raise RuntimeError("output or sentinel mismatch")
                trials += 1
    def one(n, name):
        repeat = max(8, 524288 // max(8, n))
        elapsed = lib.measure(cast(kernels[name], c_void_p), *arrays, n, repeat)
        if not elapsed:
            raise RuntimeError("native workload failed")
        return elapsed
    train = {}
    for n in SIZES:
        for key in kernels:
            one(n, key)
        train[n] = {k: int(median(one(n, k) for _ in range(7))) for k in kernels}
    # The action set and all per-size priors are frozen before holdout.
    vector = min((k for k in ("sse2","avx2","avx2x4","overlap") if k in kernels),
                 key=lambda k: sum(row[k] for row in train.values()))

    def decision(order, width):
        model = {"schema": MODEL_SCHEMA, "generation": 1, "objective_digest": digest("min-time"),
            "observation_digest": digest({str(n): row for n, row in train.items()}),
            "workload_sha256": digest(order), "targets": [0]*len(order),
            "direct_ns": [train[n]["inline"] for n in order],
            "packed_ns": [train[n][vector] for n in order],
            "artifacts": [{"id":vector, "resident_bytes":checks[vector]["size"],
                "epochs":[1]*len(order), "prepare_ns":0, "retire_ns":0}],
            "ready_mask":1, "ready_epochs":[1], "memory_quota_bytes":65536,
            "budget_ns":10**11, "completion_value_ns":10**11, "sunk_cost_ns":0,
            "session_ready":True, "decision":dict.fromkeys(("startup_ns","solve_ns",
                "transport_validation_ns","gate_ns","close_ns"), 0)}
        result = select(model, policy(width=width))
        if not result["plan"] or (width == 2 and not result["search_complete"]):
            raise RuntimeError("advisory search incomplete")
        plan = result["plan"]
        validate_plan(model, plan)
        return [vector if a["dispatch"] == "packed" else "inline" for a in plan["actions"]]
    best = min(("inline",vector), key=lambda k: sum(row[k] for row in train.values()))
    # All artifacts are already resident, with zero switching cost and no
    # invalidations. Thus a complete decision for these exact lengths factors
    # into a lookup. Charge its initial solve on the first measured round.
    prepared = perf_counter_ns()
    schedule_by_length = dict(zip(SIZES, decision(list(SIZES), 2)))
    preparation = perf_counter_ns() - prepared
    rows = []
    for trial in range(ROUNDS):
        order = list(SIZES)
        rng.shuffle(order)
        measurements = {}
        arms = [*kernels, "ndu_policy", "greedy", "table", "cached_policy"]
        rng.shuffle(arms)
        for arm in arms:
            start = perf_counter_ns()
            if arm in ("ndu_policy", "greedy"):
                schedule = decision(order, 2 if arm == "ndu_policy" else 1)
            elif arm == "cached_policy":
                schedule = [schedule_by_length[n] for n in order]
            elif arm == "table":
                schedule = [min(("inline",vector), key=lambda k: train[n][k]) for n in order]
            else:
                schedule = [arm]*len(order)
            cost = perf_counter_ns() - start
            if not trial and arm == "cached_policy":
                cost += preparation
            elapsed = [one(n, key) for n, key in zip(order, schedule)]
            measurements[arm] = {"timing_ns": elapsed, "advice_ns": cost,
                                 "schedule": schedule, "total_ns": sum(elapsed)+cost}
        if measurements["ndu_policy"]["schedule"] != measurements["cached_policy"]["schedule"]:
            raise RuntimeError("amortized schedule diverged")
        rows.append({"order": order, "arms": measurements})
    summary = {}
    for key in rows[0]["arms"]:
        def times(name):
            return [r["arms"][name]["total_ns"] for r in rows]
        ratios = [b/a for b, a in zip(times(best),times(key))]
        bootstrap = sorted(median(rng.choices(ratios,k=len(rows))) for _ in range(4000))
        summary[key] = {"median_ns":median(times(key)), "speedup_vs_fixed":median(ratios),
                        "paired_median_ci95":[bootstrap[100],bootstrap[3899]],
                        "advice_median_ns":median(r["arms"][key]["advice_ns"] for r in rows)}
    return {"scope":"warm prebuilt, 12 known sizes per round, held-out timing repetitions",
            "machine":platform.machine(), "cpp":subprocess.check_output(["c++","--version"],text=True).splitlines()[0],
            "trials":trials, "cache_build_ns":preparation, "vector":vector,"fixed_training_winner":best, "seed":20261214, "summary":summary,
            "total_ns":{k:sum(row["arms"][k]["total_ns"] for row in rows) for k in kernels.keys() | {"ndu_policy","greedy","table","cached_policy"}},
            "native_ndu_evaluated":False, "adoption_authorized":False,
            "driver_sha256":sha256(BENCH.encode()).hexdigest(), "training":train, "rows":rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory.resolve()
    data = samples(root)
    (root / "results.json").write_text(json.dumps(data, indent=2)+"\n")
    print(json.dumps(data["summary"],indent=2))
