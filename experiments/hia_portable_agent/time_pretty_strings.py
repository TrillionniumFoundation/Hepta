"""String-token preflight, controlling for ordinary, previous and single-pass scanners."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_pretty_intake as previous
from time_pretty_intake import profile, ctl, pd, plan, need, digest, wire, p, prior, ns, PHASES

SCHEMA = "hepta.hia.pretty-strings.session.v1"
QUALIFIED = "3a499b243dbae37edac13fb2910a765b4090560e8c5f98da3e2cae621fa02954"
SEEDS = (722201, 722202)
ARMS = ("reference", "prior", "single", "tokens")
PINS = {"check_pretty_strings.py": "2441c246efcb4719ea437ae2c988d5e1dfa4fe86",
        "pretty_intake_strings.py": "9f33797f4041d9c8599a0beb8cc98161a48b505e",
        "time_pretty_intake.py": "55123bb26edd7a4c5c33764f0a09ef8094ae30c3",
        "pretty_intake_single.py": "45e17de71ffc2c70028e608ceff3598555e44a95",
        "pretty_intake_agent.py": "8fb2d84f95832b71b825291f4f3e0c48c64bca5e"}


def identity(seed, check):
    need(type(seed) is int and seed in SEEDS, "declared seed")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), sources=PINS, seed=seed,
                qualified=QUALIFIED, groups=list(check.GROUPS), phases=list(PHASES), arms=list(ARMS),
                clock="CLOCK_MONOTONIC_RAW", scope="One fixed HIA renderer for accepted calls. Agent and "
                 "both new scanners use identical selection. First import costs reported "
                "separately. No terminal display, production deployment, offline qualification or model cost.")


def balanced(rng):
    keys = list(range(4))
    rng.shuffle(keys)
    rows = [[keys[(idx+r) % 4] for idx in (0, 1, 3, 2)] for r in range(4)]
    rng.shuffle(rows)
    return rows


def order(seed, cases):
    rng = random.Random(seed)
    groups = sorted(cases)
    rng.shuffle(groups)
    for group in groups:
        names = sorted(cases[group])
        rng.shuffle(names)
        perms = [balanced(rng) for _ in names]
        for turn in range(4):
            yield group, turn, names, [item[turn] for item in perms]


def session(schedule, cases, host, invoke, check):
    group, _, names, rows = schedule
    agent = check.agent
    policies = [None, agent]
    for parser in (check.single, check.tokens):
        policies.append(SimpleNamespace(observe=agent.observe, choose=agent.choose, installed=parser.installed))
    states = [{} for _ in policies]
    samples = []
    for i, (name, row) in enumerate(zip(names, rows, strict=True)):
        line = []
        for k in row:
            arm = ("hia", "agent" if k else "original")
            line.append(previous.sample(host, cases[group][name], arm, invoke, states[k],
                        i == 0, i+1 == len(names), policies[k], None, check.session))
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
         min(fees[k] for k in ("selector", "scanner", "tokens", "bind", "build", "close")) > 0, "setup")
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
                attempt = bool(k)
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
    need(calls == 2240 and total+sum(fees.values()) <= report["experiment_ns"], "complete sample")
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
            extra = fees["tokens"] if phase == "action" else 0
            charges = dict(reference=selector+scanner+extra, prior=scanner+extra, single=extra)
            ledger[phase] = {"vs_"+k: previous.comparisons(clocks[k], clocks["tokens"], fee)
                             for k, fee in charges.items()}
        comparisons[group] = ledger
    def faster(group, arm, threshold):
        item = comparisons[group]["action"][arm]
        return (item["ratio"] < threshold and item["faster"]*3 >= item["n"]*2
                and item["after_import_ns"] > 0)
    def recovered(group):
        return faster(group, "vs_prior", .90) and faster(group, "vs_reference", .95)
    clean = all(faster(g, "vs_reference", .95) and faster(g, "vs_single", .975)
                for g in check.ORDINARY)
    within = all(comparisons[g]["action"]["vs_prior"]["ratio"] <= 1.05 for g in check.ORDINARY)
    late = recovered("late")
    errors = all(recovered(g) for g in check.ERRORS)
    limited = all(comparisons[g]["action"]["vs_single"]["ratio"] <= 1.05 for g in check.ERRORS)
    return dict(seed=seed, calls=calls, cpu_changes=moves, totals_ns=total, costs=fees,
                experiment_ns=report["experiment_ns"], groups=comparisons,
                primary_pass=not moves and clean and within and late, clean_gain=not moves and clean,
                within_five=not moves and within, late_pass=not moves and late,
                errors_pass=not moves and errors, errors_within_five=not moves and limited)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    start = ns()
    need(not any(k.startswith("pretty_intake_") for k in sys.modules), "fresh import")
    for name, pin in PINS.items():
        need(p.oid((HERE/name).read_bytes()) == pin, name)
    t = ns()
    import pretty_intake_agent
    b = ns()
    import pretty_intake_single
    c = ns()
    import pretty_intake_strings
    fees = dict(selector=b-t, scanner=c-b, tokens=ns()-c)
    import check_pretty_strings as check
    raw = (HERE/"pretty-strings-qualified.json").read_bytes()
    qualified = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(qualified)+b"\n" == raw and
         all(wire(qualified[k]) == wire(v) for k, v in check.identity().items()), "qualification")
    proof, bins = plan.receipt(opts)
    with TemporaryDirectory(prefix="pretty-strings-") as directory, ExitStack() as lifetime:
        work = Path(directory)
        cases, chosen, metadata = check.fixtures(opts, host, work)
        need(chosen == qualified["selection"] and digest(wire(metadata)) == qualified["inputs"],
             "exact examples")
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
        report["blocks"] = [session(row, cases, host, invoke, check) for row in order(opts.seed, cases)]
        t = ns()
        lifetime.close()
        fees["close"] = ns()-t
        report.update(after=prior.host(), costs=fees)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report, check)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
