"""Replay two retained equal-work benchmark passes through an advisory HIA function."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from benchmarks.hia_scalar_comparison import compare as bench
from experiments.hia_plan_selection.verify import native, require
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program

UNKNOWN = 2**64 - 1
PLANS = ("direct", "v5", "leaf_v2")
FIRST = ("cpu7-seed617.json", "b7575453d615bd4962cc947d656a179f9816ee9fa2122fe211f1f3f38dcd5349", 7, 617)
SECOND = ("cpu6-seed1617.json", "8d993eb8a907596853430f6a5bd6db5121f677f7a77eee38574bdd9c8e196b90", 6, 1617)


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def oracle(args):
    """Exact-integer reference. No host-word subtraction, wrap or saturation."""
    require(len(args) == 6 and all(type(x) is int and 0 <= x <= UNKNOWN for x in args),
            "six exact unsigned words required")
    direct, planned, leaf, p_charge, l_charge, min_gain = args
    if direct in (0, UNKNOWN) or min_gain in (0, UNKNOWN):
        return 0
    options = [(base + fee, index) for index, base, fee in
               ((1, planned, p_charge), (2, leaf, l_charge))
               if 0 < base < UNKNOWN and fee != UNKNOWN]
    if not options:
        return 0
    lowest, action = min(options)
    if lowest + min_gain > direct or sum(value == lowest for value, _ in options) != 1:
        return 0
    return action


def observe(program, fn, args):
    expected = oracle(args)
    vm = execute_program(program, "choose", list(args), max_steps=64)
    action = fn(*args)
    require(vm["status"] == "returned" and vm["values"] == [expected] and action == expected,
            "HIA VM, loaded selector and integer objective disagree")
    return action


def controls():
    # Exact thresholds, missing observations, no change, regression, carry and borrow.
    m = UNKNOWN
    yield from (
        (100, 90, 95, 0, 0, 10), (100, 91, 95, 0, 0, 10),
        (100, 90, 90, 0, 0, 1), (100, 100, 100, 0, 0, 1),
        (100, 101, 102, 0, 0, 1), (100, 10, 15, 6, 0, 1),
        (100, 0, 25, 0, 0, 1), (100, 25, 0, 0, 0, 1),
        (100, 0, 0, 0, 0, 1), (100, 1, 2, m, m, 1),
        (100, 1, 2, 0, 0, 0), (100, 1, 2, 0, 0, 101),
        (m, 1, 2, 0, 0, 1), (0, 1, 2, 0, 0, 1),
        (100, m - 3, 90, 6, 0, 1), (100, 90, m - 3, 0, 6, 1),
        (m - 1, m - 3, m - 2, 0, 0, 2), (m - 1, 1, 2, m - 4, m - 3, 2),
    )
    rng = random.Random(617)
    for _ in range(64):
        yield tuple(rng.choice((0, 1, 2**63, m, rng.getrandbits(64))) for _ in range(6))
        yield tuple(rng.randrange(limit) for limit in (200, 150, 150, 30, 30, 20))


def costs(samples):
    """Nearest ranks 8, 15 and 23 out of 30. Require at least 1% separation."""
    require(len(samples) == 30, "exact 30-round observation required")
    values = {m: sorted(s["ns"][m] for s in samples) for m in PLANS}
    require(all(type(t) is int and 0 < t < UNKNOWN for v in values.values() for t in v),
            "positive measured durations required")
    base, p, l = (values[m] for m in PLANS)
    return (base[7], p[14], l[14], p[22] - p[14], l[22] - l[14], (base[7] + 99) // 100)


def read_record(pin):
    name, expected, cpu, seed = pin
    raw = (bench.HERE / "observations" / name).read_bytes()
    require(digest(raw) == expected, "retained record digest mismatch")
    report = json.loads(raw)
    require(report["schema"] == "hia.scalar-comparison.v1" and report["rounds"] == 30
            and report["calls_per_batch"] == 2097152 and (report["cpu"], report["seed"]) == (cpu, seed)
            and set(report["cases"]) == set(bench.CASES), "unexpected benchmark shape")
    names = ("compare.py", "runner.c", "kernel.cpp", "kernel.rs", *(c + ".hepta" for c in bench.CASES))
    require(report["sources"] == {n: digest((bench.HERE / n).read_bytes()) for n in names},
            "benchmark sources differ from recorded inputs")
    for row in report["cases"].values():
        require(row["checks_per_image"] == 1024 and set(row["images"]) == set(bench.METHODS),
                "incomplete candidate comparison")
        for index, (sample, order) in enumerate(zip(row["samples"], bench.orders(30, seed), strict=True)):
            ns = sample["ns"]
            require(sample["order"] == order and sample["salt"] == (index * 71 + seed) & 255
                    and set(ns) == set(bench.METHODS)
                    and all(type(t) is int and 0 < t < UNKNOWN for t in ns.values()),
                    "invalid paired sample")
    return report


def recheck_images(case, row):
    """Only local HIA builds enter this process. Retained JSON cannot supply executable bytes."""
    program = assemble_program((bench.HERE / (case + ".hepta")).read_bytes())
    expected = [execute_program(program, "calculate", [i])["result"] for i in range(256)]
    require(program.sha256 == row["core_sha256"]
            and sum(expected) * (2097152 // 256) == row["batch_checksum"],
            "benchmark Core or workload checksum mismatch")
    for method, plan in bench.plans(program).items():
        with TemporaryDirectory() as folder, ExitStack() as stack:
            fn, observation = bench.load(method, case, Path(folder).resolve(), program, plan, stack)
            require(all(fn(i) == y for i, y in enumerate(expected)), "candidate differs from Core")
        require(wire(observation) == wire(row["images"][method]),
                "recreated HIA plan, proof profile, mapping or image identity differs")


def freeze(first, program, fn):
    decisions = {}
    for case in bench.CASES:
        row = first["cases"][case]
        recheck_images(case, row)
        args = costs(row["samples"])
        warm = PLANS[observe(program, fn, args)]
        # Counterfactual eligibility control. Do not use it for the holdout primary score.
        no_leaf = PLANS[observe(program, fn, (args[0], args[1], 0, args[3], UNKNOWN, args[5]))]
        # The archive excludes setup, build and deployment. Do not assume they cost zero.
        unknown = (*args[:3], UNKNOWN, UNKNOWN, args[5])
        lifecycle = PLANS[observe(program, fn, unknown)]
        require(lifecycle == "direct", "missing lifecycle costs must retain the incumbent")
        decisions[case] = {"warm_arguments_ns": list(args), "warm_selection": warm,
                           "selected_image_sha256": row["images"][warm]["image_sha256"],
                           "without_leaf_control": no_leaf, "lifecycle_selection": lifecycle}
    return wire(decisions)


def totals(report):
    return {method: sum(s["ns"][method] for row in report["cases"].values() for s in row["samples"])
            for method in bench.METHODS}


def evaluate(first, frozen, second):
    for field in ("sources", "tools", "flags", "cpu_model", "calls_per_batch", "rounds"):
        require(first[field] == second[field], "incompatible holdout workload or toolchain")
    require(first["cpu"] != second["cpu"] and first["seed"] != second["seed"],
            "holdout repeats training conditions")
    decisions = json.loads(frozen)
    rows = {}
    for case in bench.CASES:
        old, new = first["cases"][case], second["cases"][case]
        for field in ("core_sha256", "images", "batch_checksum", "checks_per_image"):
            require(wire(old[field]) == wire(new[field]), "holdout candidate identity changed")
        choice = decisions[case]["warm_selection"]
        require(choice in PLANS and decisions[case]["selected_image_sha256"]
                == new["images"][choice]["image_sha256"], "wrong frozen plan")
        elapsed = {m: sum(s["ns"][m] for s in new["samples"]) for m in bench.METHODS}
        rows[case] = {"selection": choice, "total_ns": elapsed, "selected_ns": elapsed[choice],
                      "slower_than_direct": elapsed[choice] > elapsed["direct"]}
    training, holdout = totals(first), totals(second)
    fixed = min(PLANS, key=training.get)
    selected = sum(row["selected_ns"] for row in rows.values())
    return {"cases": rows, "fixed_plan_from_first_pass": fixed,
            "best_fixed_hia_on_second_pass": min(PLANS, key=holdout.get),
            "total_ns": holdout, "selected_total_ns": selected,
            "selected_minus_fixed_ns": selected - holdout[fixed],
            "selected_over_reference": {k: selected / v for k, v in holdout.items()}}


def run():
    require((platform.system(), platform.machine()) == ("Linux", "x86_64"),
            "native Linux x86-64 required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
                    for k, v in os.environ.items()), "explicit hosted profiles only")
    source = (HERE / "choose.hepta").read_bytes()
    program = assemble_program(source)
    first = read_record(FIRST)
    with native(program) as (fn, receipt):
        groups = {name: 0 for name in PLANS}
        for args in controls():
            groups[PLANS[observe(program, fn, args)]] += 1
        frozen = freeze(first, program, fn)
    # All native decisions have been serialized and the selector unloaded.
    # Only now may this run inspect the second pass.
    evaluation = evaluate(first, frozen, read_record(SECOND))
    return {"schema": "hia.measured-plan-selection.v1", "status": "PASS",
            "decision_calls": sum(groups.values()) + 3 * len(bench.CASES),
            "selector_source_sha256": digest(source), "selector": receipt,
            "decision_controls": groups, "frozen_decisions_sha256": digest(frozen),
            "first_sha256": FIRST[1], "second_sha256": SECOND[1],
            "first_pass_decisions": json.loads(frozen), "second_pass": evaluation,
            "rechecked_hia_images": 9, "rechecked_calls_per_image": 256,
            "retrospective_replay": True, "estimate_excludes_build_and_dispatch": True,
            "lifecycle_costs_observed": False, "adoption_authorized": False,
            "production_policy_changed": False, "general_speedup_established": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    options = parser.parse_args()
    data = json.dumps(run(), sort_keys=True, indent=2, allow_nan=False)
    if options.output:
        with options.output.open("x", encoding="utf-8") as stream:
            stream.write(data + "\n")
    else:
        print(data)
