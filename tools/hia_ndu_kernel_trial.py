"""Compare fixed, lookup, DP, beam and NDU schedules for resident add kernels.

Run only with a trusted measurement driver and a qualified experiment bundle.
Caches last one trial process. No schedule is deployed by this experiment.
"""
from __future__ import annotations

import argparse
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
from time import monotonic_ns as clock

from hepta.hia_ndu_dynamic import JsonProcess, MODEL_SCHEMA, digest

TRAIN = (0, 1, 7, 15, 16, 17, 31, 63, 64, 255, 4096, 65536)
TEST = (4, 11, 21, 34, 46, 69, 117, 132, 397, 612, 7361, 30671)
ARMS = ("fixed", "lookup", "exact_dp", "beam", "beam_ndu", "memo_beam", "memo_beam_ndu")
CANDIDATES = ("inline", "sse2", "avx2", "avx2x4", "overlap")
SEED = 2026121407


def save(path, value):
    with path.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def predictor(order, fit, fixed, alternate, observation, size):
    predicted = [fit[min(TRAIN, key=lambda k: (abs(n - k), k))] for n in order]
    return {
        "schema": MODEL_SCHEMA, "generation": 1, "objective_digest": digest("kernel-latency"),
        "observation_digest": observation, "workload_sha256": digest(order),
        "targets": [0] * len(order), "direct_ns": [row[fixed] for row in predicted],
        "packed_ns": [row[alternate] for row in predicted],
        "artifacts": [{"id": alternate, "resident_bytes": size, "epochs": [1] * len(order),
                       "prepare_ns": 0, "retire_ns": 0}],
        "ready_mask": 1, "ready_epochs": [1], "memory_quota_bytes": 65536,
        "budget_ns": 10**11, "completion_value_ns": 10**11, "sunk_cost_ns": 0,
        "session_ready": True, "decision": dict.fromkeys(
            ("startup_ns", "solve_ns", "transport_validation_ns", "gate_ns", "close_ns"), 0),
    }


def recommend(session, model, mode):
    reply, _ = session.evaluate(model, mode)
    if (reply.get("ndu_evaluation") is not None) != (mode == "beam_ndu"):
        raise ValueError("NDU receipt differs from selected mode")
    winner = reply["pareto_candidate_ids"][0]
    actions = reply["bundle"]["plans"][winner]["actions"]
    oracle = sum(map(min, model["direct_ns"], model["packed_ns"]))
    if mode == "exact_dp" and sum(s["total_ns"] for s in actions) != oracle:
        raise ValueError("DP differs from the separable resident optimum")
    return tuple(int(s["dispatch"] == "packed") for s in actions)


def paired(rows, name, baseline, seed):
    rng = Random(seed)
    ratios = [row["arms"][baseline][0] / row["arms"][name][0] for row in rows]
    boots = sorted(median(rng.choices(ratios, k=len(rows))) for _ in range(8000))
    return [boots[100], median(ratios), boots[-101]]


def trial(root, manifest, output):
    package = json.loads(manifest.read_bytes())
    binary = Path(package["binary"])
    files = json.loads((root / "binaries.json").read_bytes())
    flags = [set(line.split()) for line in Path("/proc/cpuinfo").read_text().splitlines()
             if line.startswith("flags")]
    if not flags or any("avx2" not in f or "avx" not in f for f in flags):
        raise RuntimeError("trial requires AVX2")
    for name in CANDIDATES:
        file = root / (name + ".so")
        if pin(file) != files[file.name]:
            raise ValueError("kernel byte identity differs")
    output.mkdir(mode=0o700)
    rng = Random(SEED)
    # Six request sequences recur six times. No elapsed time from the test
    # cohort is available to the cost model, even on the later repetitions.
    orders = []
    while len(orders) < 6:
        seq = tuple(rng.sample(TEST, len(TEST)))
        if seq not in orders:
            orders.append(seq)
    schedule = orders * 6
    rng.shuffle(schedule)
    frozen = {"seed": SEED, "source": pin(Path(__file__)), "train": TRAIN, "test": TEST,
              "order": schedule, "arms": ARMS, "candidates": CANDIDATES,
              "kernel_digests": files, "driver": pin(root / "measure.so"),
              "bridge": pin(binary), "upstream": package["upstream"]["commit"],
              "primary": "memo_beam_ndu versus memo_beam and fixed. Both paired median "
                         "97.5% interval lower bounds and both ratios of total times must exceed 1.",
              "scope": "One process, one resident device, two fastest training choices. "
                       "Timing intervals are conditional on the six fixed request sequences.",
              "adoption_authorized": False}
    save(output / "plan.json", frozen)
    driver = c.CDLL(str(root / "measure.so"))
    driver.measure.argtypes = [c.c_void_p]*4 + [c.c_size_t]*2
    driver.measure.restype = c.c_uint64
    functions = {k: c.CDLL(str(root / (k + ".so"))).add_bytes for k in CANDIDATES}
    arrays = [(c.c_uint8*65536).from_buffer_copy(rng.randbytes(65536)) for _ in range(3)]

    def bench(n, key):
        elapsed = driver.measure(c.cast(functions[key], c.c_void_p), *arrays, n,
                                 max(8, 524288 // max(8, n)))
        if not elapsed:
            raise ValueError("native observation failed")
        return elapsed

    start = clock()
    fit = {}
    for n in TRAIN:
        times = {name: [] for name in functions}
        for i in range(8):
            for key in rng.sample(CANDIDATES, len(CANDIDATES)):
                t = bench(n, key)
                if i:
                    times[key].append(t)
        fit[n] = {name: int(median(v)) for name, v in times.items()}
    fixed, alternate = sorted(CANDIDATES, key=lambda k: sum(t[k] for t in fit.values()))[:2]
    size = (root / (alternate + ".so")).stat().st_size
    obs = digest({"fit": {str(n): row for n, row in fit.items()}, "files": files,
                  "direct": fixed, "packed": alternate})
    training = clock() - start
    save(output / "fit.json", {"fit": fit, "fixed": fixed, "alternate": alternate,
                               "observation": obs, "common_training_ns": training})
    sessions, caches, lifecycle = {}, {}, {}
    rows = []
    try:
        for mode in ARMS[2:]:
            sessions[mode] = JsonProcess(binary, manifest, role="--planner-stream",
                                         log=output / (mode + ".jsonl"))
            caches[mode] = {}
        for order in schedule:
            totals = {}
            for arm in rng.sample(ARMS, len(ARMS)):
                start = clock()
                if arm == "fixed":
                    choices = (0,) * len(order)
                elif arm == "lookup":
                    choices = tuple(int(x[alternate] < x[fixed]) for x in
                                    (fit[min(TRAIN, key=lambda k: (abs(n-k), k))] for n in order))
                else:
                    key = (obs, order)
                    result = caches[arm].get(key)
                    if result is None:
                        model = predictor(order, fit, fixed, alternate, obs, size)
                        result = recommend(sessions[arm], model, arm.removeprefix("memo_"))
                        if arm.startswith("memo_"):
                            caches[arm][key] = result
                    choices = result
                advised = clock()
                native = sum(bench(n, (fixed, alternate)[idx])
                             for n, idx in zip(order, choices, strict=True))
                totals[arm] = [clock() - start, advised - start, native, "".join(map(str, choices))]
            for base in ("beam", "beam_ndu"):
                if totals[base][3] != totals["memo_" + base][3]:
                    raise ValueError("memoized decisions do not reproduce fresh decisions")
            rows.append({"order": order, "arm_order": list(totals), "arms": totals})
    finally:
        for name, session in sessions.items():
            closed = session.close()
            lifecycle[name] = [session.startup_ns, closed, session.calls, session.returncode]
    for name, (start_ns, end_ns, calls, rc) in lifecycle.items():
        if rc or calls != (6 if name.startswith("memo_") else 36):
            raise ValueError("incomplete evaluation or unexpected bridge activity")
        rows[0]["arms"][name][0] += start_ns
        rows[-1]["arms"][name][0] += end_ns
    total = {k: sum(r["arms"][k][0] for r in rows) for k in ARMS}
    ratios = {name: paired(rows, "memo_beam_ndu", name, 94+i) for i, name in enumerate(ARMS)}
    passed = all(ratios[k][0] > 1 and total[k] > total["memo_beam_ndu"]
                 for k in ("memo_beam", "fixed"))
    result = {"plan_sha256": pin(output / "plan.json"), "fit_sha256": pin(output / "fit.json"),
              "fixed": fixed, "alternate": alternate, "lifecycle": lifecycle,
              "memo_steps_match_fresh": True, "speedup": ratios, "total_ns": total,
              "training_extra_common_ns": training, "primary_pass": passed,
              "native_ndu_evaluations": lifecycle["beam_ndu"][2]+lifecycle["memo_beam_ndu"][2],
              "fields": ["charged_ns", "decision_ns", "native_ns", "alternate_mask"],
              "logs": {p.name: pin(p) for p in output.glob("*.jsonl")}, "rows": rows}
    save(output / "result.json", result)
    print(json.dumps({k: v for k, v in result.items() if k in
                      ("fixed", "alternate", "primary_pass", "speedup", "total_ns")}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("assets", type=Path)
    p.add_argument("build_receipt", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    trial(a.assets.resolve(), a.build_receipt.resolve(), a.output.absolute())
