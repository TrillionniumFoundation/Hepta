"""Matched NDU ablation on a fixed HIA kernel with a changing packed data cache.

The quota covers only retained column data. Source matrices, per-call scratch
and the output are common to all arms. A trace discloses future input epochs,
never future timings. No optimization policy is activated by this experiment.
"""
from __future__ import annotations

import argparse
import ctypes as c
import json
from pathlib import Path
from random import Random
from statistics import median
from time import monotonic_ns as clock

from hepta.hia_ndu_dynamic import JsonProcess, MODEL_SCHEMA, digest, validate_model
from tools.hia_ndu_kernel_trial import pin, save
from tools.qualify_hia_ndu_dynamic import independent_exact_minimum

SEED = 2026121494
SIZES = (24576, 32768, 49152)
QUOTAS = (49152, 81920)
MODES = ("exact_dp", "beam", "beam_ndu")
ARMS = ("direct", "lru", *MODES)
FEE = ("startup_ns", "solve_ns", "transport_validation_ns", "gate_ns", "close_ns")


def schedules():
    rng = Random(SEED)
    rows = []
    for _ in range(48):
        targets = [0, 1, 2] + rng.choices(range(3), k=9)
        rng.shuffle(targets)
        # Each column changes once, at a different announced boundary.
        boundaries = rng.sample(range(2, 11), 3)
        rows.append({"targets": targets, "boundaries": boundaries,
                     "quota": QUOTAS[len(rows) % 2], "order": rng.sample(ARMS, len(ARMS))})
    return rows


def make_model(row, fits, source):
    targets = row["targets"]
    artifacts = [{"id": "column-" + str(i), "resident_bytes": size,
                  "epochs": [1 + int(t >= row["boundaries"][i]) for t in range(len(targets))],
                  "prepare_ns": fits[i][0], "retire_ns": 0} for i, size in enumerate(SIZES)]
    return validate_model({
        "schema": MODEL_SCHEMA, "generation": 1, "objective_digest": digest("u8-packed-cache"),
        "observation_digest": digest(fits), "workload_sha256": digest([source, row]),
        "targets": targets, "direct_ns": [sum(fits[i]) for i in targets],
        "packed_ns": [fits[i][1] for i in targets], "artifacts": artifacts,
        "ready_mask": 0, "ready_epochs": [0] * len(SIZES),
        "memory_quota_bytes": row["quota"], "budget_ns": 10**11,
        "completion_value_ns": 10**11, "sunk_cost_ns": 0, "session_ready": True,
        "decision": dict.fromkeys(FEE, 0)})


def baseline(model, mode):
    cache, steps = {}, []
    for t, i in enumerate(model["targets"]):
        epoch = [r["epochs"][t] for r in model["artifacts"]]
        cache = {k: v for k, v in cache.items() if v == epoch[k]}
        if mode == "lru":
            cache.pop(i, None)
            while sum(SIZES[k] for k in cache) + SIZES[i] > model["memory_quota_bytes"]:
                cache.pop(next(iter(cache)))
            cache[i] = epoch[i]
        steps.append([sum(1 << k for k in cache), i in cache])
    return steps


def assess(rows):
    rng = Random(SEED + 1)
    comparisons = {}
    for other in ARMS[:-1]:
        ratios = [r["arms"][other]["ns"] / r["arms"]["beam_ndu"]["ns"] for r in rows]
        draws = sorted(median(rng.choices(ratios, k=len(rows))) for _ in range(16000))
        comparisons[other] = [draws[100], median(ratios), draws[-101]]
    total = {arm: sum(r["arms"][arm]["ns"] for r in rows) for arm in ARMS}
    win = all(comparisons[k][0] > 1 and total[k] > total["beam_ndu"] for k in comparisons)
    return comparisons, total, win


def trial(assets, receipt, output):
    flags = [set(s.split()) for s in Path("/proc/cpuinfo").read_text().splitlines()
             if s.startswith("flags")]
    if not flags or any("avx2" not in f for f in flags):
        raise RuntimeError("AVX2 is required")
    package = json.loads(receipt.read_bytes())
    binary = Path(package["binary"])
    kernel, driver = assets / "overlap.so", assets / "measure.so"
    if (pin(kernel) != json.loads((assets / "binaries.json").read_text())["overlap.so"]
            or pin(binary) != package["binary_sha256"]):
        raise ValueError("experiment input identity changed")
    output.mkdir(mode=0o700)
    orders = schedules()
    plan = {"seed": SEED, "source": pin(Path(__file__)), "driver": pin(driver),
            "kernel": pin(kernel), "upstream": package["upstream"]["commit"],
            "bridge": pin(binary), "sizes": SIZES, "traces": orders, "arms": ARMS,
            "primary": "beam_ndu must beat all four comparator totals and paired medians. "
                       "Use 98.75% marginal percentile intervals on 48 independent traces.",
            "scope": "one device, resident HIA add-bytes, known future targets and epochs, "
                     "quota on retained packed columns only, cold empty cache per trace",
            "adoption_authorized": False}
    save(output / "plan.json", plan)
    lib = c.CDLL(str(driver))
    lib.measure.argtypes = [c.c_void_p] * 4 + [c.c_size_t] * 2
    lib.measure.restype = c.c_uint64
    fn = c.cast(c.CDLL(str(kernel)).add_bytes, c.c_void_p)
    rng = Random(SEED + 2)
    left = rng.randbytes(max(SIZES))
    out = c.create_string_buffer(max(SIZES))
    def execute(i, column):
        elapsed = lib.measure(fn, left, column, out, SIZES[i], 1)
        if not elapsed:
            raise ValueError("native output differs")
        return elapsed

    start = clock()
    fit = []
    for i, size in enumerate(SIZES):
        data = rng.randbytes(size * 8)
        times = []
        for _ in range(27):
            before = clock()
            packed = data[::8]
            cost = clock() - before
            times.append((cost, execute(i, packed)))
        fit.append([int(median(v)) for v in zip(*times[2:])])
    training = clock() - start
    save(output / "fit.json", {"packing_and_call_ns": fit, "common_training_ns": training})
    sessions, lifecycle, rows = {}, {}, []
    try:
        for mode in MODES:
            sessions[mode] = JsonProcess(binary, receipt, role="--planner-stream",
                                         log=output / (mode + ".jsonl"))
        for index, row in enumerate(orders):
            inputs = [{ep: rng.randbytes(n * 8) for ep in (1, 2)} for n in SIZES]
            source = digest([SEED + 2, index])
            model = make_model(row, fit, source)
            arms = {}
            for mode in row["order"]:
                start = clock()
                predicted = None
                if mode in MODES:
                    reply, _ = sessions[mode].evaluate(model, mode)
                    if (reply["ndu_evaluation"] is not None) != (mode == "beam_ndu"):
                        raise ValueError("NDU mode mismatch")
                    winner = reply["pareto_candidate_ids"][0]
                    selected = reply["bundle"]["plans"][winner]
                    predicted = selected["total_ns"]
                    steps = [[x["ready_after"], x["dispatch"] == "packed"]
                             for x in selected["actions"]]
                else:
                    steps = baseline(model, mode)
                decided = clock()
                cache = {}
                counts = {"loaded": 0, "invalidated": 0, "evicted": 0, "hits": 0}
                observed = []
                for t, (target, (mask, use)) in enumerate(zip(row["targets"], steps, strict=True)):
                    epochs = [a["epochs"][t] for a in model["artifacts"]]
                    for k in tuple(cache):
                        if cache[k][0] != epochs[k]:
                            del cache[k]
                            counts["invalidated"] += 1
                        elif not (mask & (1 << k)):
                            del cache[k]
                            counts["evicted"] += 1
                    counts["hits"] += int(use and target in cache)
                    for k, ep in enumerate(epochs):
                        if mask & (1 << k) and k not in cache:
                            cache[k] = (ep, inputs[k][ep][::8])
                            counts["loaded"] += 1
                    if sum(len(x[1]) for x in cache.values()) > row["quota"]:
                        raise ValueError("retained column quota exceeded")
                    if use:
                        if cache[target][0] != epochs[target]:
                            raise ValueError("stale packed input")
                        column = cache[target][1]
                    else:
                        column = inputs[target][epochs[target]][::8]
                    execute(target, column)
                    observed.append(out.raw[:SIZES[target]])
                    del column
                cache.clear()
                duration = clock() - start
                # Independent check on uncompressed source data, outside the timer.
                for t, i in enumerate(row["targets"]):
                    ep = model["artifacts"][i]["epochs"][t]
                    if observed[t] != bytes((a+b) & 255 for a, b in zip(left, inputs[i][ep][::8])):
                        raise ValueError("output differs from the specific source epoch")
                arms[mode] = {"ns": duration, "decision_ns": decided - start, "predicted": predicted,
                              "steps": steps, **counts}
            minimum = independent_exact_minimum(model)
            if minimum != arms["exact_dp"]["predicted"]:
                raise ValueError("exact-DP and independent optimum differ")
            rows.append({"model": model, "arms": arms, "minimum": minimum})
    finally:
        for name, session in sessions.items():
            end = session.close()
            lifecycle[name] = [session.startup_ns, end, session.calls, session.returncode]
    for name, (startup, end, calls, rc) in lifecycle.items():
        if rc or calls != len(rows):
            raise ValueError("incomplete bridge history")
        rows[0]["arms"][name]["ns"] += startup
        rows[-1]["arms"][name]["ns"] += end
    intervals, total, win = assess(rows)
    same = sum(r["arms"]["beam"]["steps"] == r["arms"]["beam_ndu"]["steps"] for r in rows)
    summary = {"plan": pin(output / "plan.json"), "fit": pin(output / "fit.json"),
               "lifecycle": lifecycle, "same_schedule": same, "total_ns": total,
               "ratios": intervals, "primary_pass": win,
               "logs": {p.name: pin(p) for p in output.glob("*.jsonl")}}
    save(output / "result.json", dict(summary, rows=rows))
    print(json.dumps(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("assets", type=Path)
    p.add_argument("receipt", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    trial(args.assets.resolve(), args.receipt.resolve(), args.output.absolute())
