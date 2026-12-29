"""Single-traversal preflight under the previous observation and selection rule."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_pretty_intake as previous
from time_pretty_intake import profile, ctl, pd, plan, need, digest, wire, p, prior, ns, PHASES

SCHEMA = "hepta.hia.pretty-single.session.v1"
QUALIFIED = "4c74c6d8a66a08cea6924ef4f857c19c7410f8ddf9c16c37723389fbacc45996"
SEEDS = (722001, 722002)
ARMS = ("reference", "prior", "single")
PINS = {"check_pretty_single.py": "d22116a0a16c7392eaf6e3bfea422630e93c8863",
        "pretty_intake_single.py": "45e17de71ffc2c70028e608ceff3598555e44a95",
        "pretty_intake_agent.py": "8fb2d84f95832b71b825291f4f3e0c48c64bca5e"}


def identity(seed, check):
    need(type(seed) is int and seed in SEEDS, "declared seed")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), sources=PINS, seed=seed,
                qualified=QUALIFIED, groups=list(check.GROUPS), phases=list(PHASES), arms=list(ARMS),
                clock="CLOCK_MONOTONIC_RAW", scope="One fixed HIA renderer for accepted calls. Agent and "
                "single use the same observation and decision functions. First import costs reported "
                "separately. No terminal display, production deployment, offline qualification or model cost.")


def order(seed, cases):
    rng = random.Random(seed)
    groups = sorted(cases)
    rng.shuffle(groups)
    for group in groups:
        names = sorted(cases[group])
        rng.shuffle(names)
        perms = [prior.schedule(rng, 3) for _ in names]
        for turn in range(6):
            yield group, turn, names, [item[turn] for item in perms]


def session(schedule, cases, host, invoke, check, single):
    group, _, names, rows = schedule
    agent = check.agent
    new = SimpleNamespace(observe=agent.observe, choose=agent.choose, installed=single.installed)
    states = [{}, {}, {}]
    samples = []
    for i, (name, row) in enumerate(zip(names, rows, strict=True)):
        line = []
        for k in row:
            arm = ("hia", "agent" if k else "original")
            line.append(previous.sample(host, cases[group][name], arm, invoke, states[k],
                        i == 0, i+1 == len(names), new if k == 2 else agent, None, check.session))
        samples.append(line)
    need(not any(states), "state released")
    return dict(schedule=list(schedule), samples=samples)


def score(report, check):
    seed = report["seed"]
    need(all(wire(report[k]) == wire(v) for k, v in identity(seed, check).items()), "protocol")
    for key in ("before", "after"):
        h = report[key]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "host")
    fees = report["costs"]
    need(all(type(t) is int and 0 <= t < 2**52 for t in fees.values()) and
         min(fees[k] for k in ("selector", "scanner", "bind", "build", "close")) > 0, "setup")
    rows = {g: [] for g in check.GROUPS}
    total = moves = calls = 0
    for block, schedule in zip(report["blocks"], order(seed, report["inputs"]), strict=True):
        group, _, names, sequences = schedule
        need(block["schedule"] == list(schedule), "paired schedule")
        for label, seq, samples in zip(names, sequences, block["samples"], strict=True):
            meta = report["inputs"][group][label]
            entries = {}
            for k, (why, route, moved, elapsed, split) in zip(seq, samples, strict=True):
                fields = dict(zip(PHASES, split, strict=True))
                attempt = bool(k) and meta["attempt"]
                need(why == (meta["reason"] if k else "original") and
                     route == ("refused" if meta["refusal"] else "child"), "agent observation")
                need(type(elapsed) is int and elapsed == sum(split[:-1]) and
                     all(type(t) is int and 0 <= t < 2**52 for t in split) and fields["admit"] > 0 and
                     (fields["install"] > 0) == (fields["restore"] > 0) == attempt and
                     fields["child"] <= fields["display"] and (fields["child"] > 0) == (route == "child")
                     and type(moved) is int and moved in (0, 1), "stage costs")
                fields["action"] = elapsed
                entries[ARMS[k]] = fields
                total += elapsed
                calls += 1
                moves += moved
            rows[group].append(entries)
    need(calls == 5040 and total+sum(fees.values()) <= report["experiment_ns"], "complete sample")
    comparisons = {}
    for group, items in rows.items():
        stages = {}
        for k in ARMS:
            cents = Counter()
            for item in items:
                cents.update(item[k])
            stages[k] = dict(cents)
        ledger = dict(stages=stages)
        for phase in ("admit", "action"):
            clocks = {k: [entry[k][phase] for entry in items] for k in ARMS}
            scanner = fees["scanner"] if phase == "action" else 0
            selector = fees["selector"] if phase == "action" else 0
            ledger[phase] = dict(vs_reference=previous.comparisons(clocks["reference"], clocks["single"],
                                                                  scanner+selector),
                                 vs_prior=previous.comparisons(clocks["prior"], clocks["single"], scanner),
                                 prior_vs_reference=previous.comparisons(clocks["reference"], clocks["prior"],
                                                                        selector))
        comparisons[group] = ledger
    def faster(group, arm, threshold):
        item = comparisons[group]["action"][arm]
        return (item["ratio"] < threshold and item["faster"]*3 >= item["n"]*2
                and item["after_import_ns"] > 0)
    def recovered(group):
        return faster(group, "vs_prior", .90) and faster(group, "vs_reference", .95)
    clean = all(faster(g, "vs_reference", .95) for g in check.ORDINARY)
    within = all(comparisons[g]["action"]["vs_prior"]["ratio"] <= 1.05 for g in check.ORDINARY)
    return dict(seed=seed, calls=calls, cpu_changes=moves, totals_ns=total, costs=fees,
                experiment_ns=report["experiment_ns"], groups=comparisons,
                late_pass=not moves and recovered("late"),
                new_errors_pass=not moves and all(recovered(g) for g in check.ERRORS),
                clean_gain=not moves and clean, within_five=not moves and within)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    start = ns()
    need("pretty_intake_agent" not in sys.modules and "pretty_intake_single" not in sys.modules, "fresh import")
    for name, pin in PINS.items():
        need(p.oid((HERE/name).read_bytes()) == pin, name)
    t = ns()
    import pretty_intake_agent
    b = ns()
    import pretty_intake_single as single
    fees = dict(selector=b-t, scanner=ns()-b)
    import check_pretty_single as check
    raw = (HERE/"pretty-single-qualified.json").read_bytes()
    qualified = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(qualified)+b"\n" == raw and
         all(wire(qualified[k]) == wire(v) for k, v in check.identity().items()), "qualification")
    proof, bins = plan.receipt(opts)
    with TemporaryDirectory(prefix="pretty-single-") as directory, ExitStack() as lifetime:
        work = Path(directory)
        cases, metadata = check.fixtures(opts, host, work, proof)
        need(digest(wire(metadata)) == qualified["input_sha256"], "exact examples")
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw and report["product"] == proof["products"]["hia"] and
                 report["inputs"] == metadata, "pinned data")
            result = score(report, check)
            need(wire(report["score"]) == wire(result), "score replay")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = identity(opts.seed, check)
        report.update(before=prior.host(), inputs=metadata)
        compiler = opts.compiler.resolve(strict=True)
        t = ns()
        image, _ = ctl.build("hia", bins, work, compiler=compiler)
        b = ns()
        invoke, report["product"] = ctl.bind(image, work, lifetime, proof["products"]["hia"])
        fees.update(build=b-t, bind=ns()-b)
        report["blocks"] = [session(row, cases, host, invoke, check, single) for row in order(opts.seed, cases)]
        t = ns()
        lifetime.close()
        fees["close"] = ns()-t
        report.update(after=prior.host(), costs=fees)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report, check)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
