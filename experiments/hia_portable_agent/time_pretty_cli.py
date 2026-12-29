"""Time verified CLI action bodies and separate their JSON display stage. No publication."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_cli as p
from pretty_cli import need, digest, wire, CPU, ns, ARMS, ACTIONS, prior

SCHEMA = "hepta.hia.pretty-cli.session.v1"
QUALIFIED = "692f5ef0ebc8edc66cb2281f1d20b1bfb6bc16e1791220f6c892d9edcf21fac6"
SEEDS = (721301, 721302)
JOBS = {"same": ["source_fusion"]*10, "rotating": list(p.PINS)*5,
        "changes": [f"revision_{i:02}" for i in range(10)]}


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "declared seed")
    need(p.oid((HERE/"pretty_cli.py").read_bytes()) == "713d4cd2e2d348a50abff66ea16d303593f81842", "fixed helper")
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()),
                qualified=QUALIFIED, jobs=JOBS, actions=list(ACTIONS), arms=list(ARMS),
                clock="CLOCK_MONOTONIC_RAW",
                scope="The read, admission and UTF-8 stdout-payload action body. Argument parsing, "
                      "printing to terminals, Python startup, installation, qualification and model cost excluded. "
                      "Input and verification are repeated on every call including display reuse.")


def qualification():
    raw = (HERE/"pretty-qualified.json").read_bytes()
    proof = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(proof)+b"\n" == raw and
         all(proof[k] == v for k, v in p.identity().items()), "frozen CLI templates")
    return proof


def fixtures(host, work, proof):
    cases = {}
    for key in (*p.PINS, *JOBS["changes"]):
        module = key if key.startswith("revision_") else None
        name = "source_fusion" if module else key
        files, expected, info = p.prepare(host, name, work, module=module)
        if not module:
            need(info == proof["examples"][name], "qualified sample "+key)
        need(info["compact_bytes"] <= p.CAP and info["display_bytes"]+132 <= 1 << 20,
             "declared renderer domain")
        for action, path in files.items():
            need(p.actual_cli(host, action, path) == expected, "actual CLI "+key)
        cases[key] = files, expected, info
    need(len({x[2]["compact"] for x in cases.values()}) == len(cases), "distinct snapshots")
    return cases


def plans(seed):
    rng = random.Random(seed)
    groups = [(a, j) for a in ACTIONS for j in JOBS]
    rng.shuffle(groups)
    for action, job in groups:
        rows = [r for _ in range(len(JOBS[job])//10) for r in prior.schedule(rng, len(ARMS))]
        need(len(rows) == len(JOBS[job]), "complete balanced sequences")
        yield action, job, rows


def panel(host, invoke, cases, action, job, rows):
    sessions, values = {}, []
    for i, (key, order) in enumerate(zip(JOBS[job], rows, strict=True)):
        files, expected, info = cases[key]
        path = files[action]
        samples = []
        for pos in order:
            method = ARMS[pos]
            cpu = CPU()
            t0 = ns()
            if i == 0:
                sessions[method] = p.Formatter(method, invoke)
            checked = p.admit(host, action, path)
            t1 = ns()
            result, route = sessions[method].render(checked)
            t2 = ns()
            del checked
            if i+1 == len(rows):
                del sessions[method]
            total = ns()-t0
            moved = int(CPU() != 1 or cpu != 1)
            need(result == expected, "byte-for-byte output "+key+" "+method)
            del result
            samples.append([total, t2-t1, route, moved])
        values.append(samples)
    need(not sessions, "display state ended")
    return dict(action=action, job=job, order=rows, values=values)


def run(opts, host, work):
    report = identity(opts.seed)
    report["before"] = prior.host()
    with ExitStack() as stack:
        t = ns()
        proof = qualification()
        invoke = p.start(opts.compiler, work, stack)
        report["build_ns"] = ns()-t
        t = ns()
        cases = fixtures(host, work, proof)
        report["fixture_ns"] = ns()-t
        report["examples"] = {k: info for k, (_, _, info) in cases.items()}
        report["panels"] = [panel(host, invoke, cases, *plan) for plan in plans(opts.seed)]
        t = ns()
    report["close_ns"] = ns()-t
    report["after"] = prior.host()
    return report


def planned(method, row, prior_row):
    if method == "original":
        return "original"
    if method in ("context", "python_last") and prior_row and prior_row["compact"] == row["compact"]:
        return "equal"
    if method == "hia" or method == "context" and row["compact_bytes"] >= p.THRESHOLD:
        return "hia"
    return "python"


def score(report):
    need(all(report[k] == v for k, v in identity(report["seed"]).items()), "driver and seed")
    for phase in ("before", "after"):
        h = report[phase]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "fixed host")
    for k in ("build_ns", "close_ns", "fixture_ns", "experiment_ns"):
        need(type(report[k]) is int and 0 < report[k] < 2**52, "duration")
    setup = report["build_ns"]+report["close_ns"]
    moves = calls = size = 0
    charged = setup+report["fixture_ns"]
    results = {}
    for observed, (action, job, order) in zip(report["panels"], plans(report["seed"]), strict=True):
        need(observed["action"] == action and observed["job"] == job and observed["order"] == order, "panel order")
        total, display, first = Counter(), Counter(), {}
        routes = {m: Counter() for m in ARMS}
        previous = None
        for key, seq, row in zip(JOBS[job], order, observed["values"], strict=True):
            info = report["examples"][key]
            for position, (elapsed, render, route, moved) in zip(seq, row, strict=True):
                method = ARMS[position]
                need(type(elapsed) is int and type(render) is int and 0 < render <= elapsed < 2**52, "extent")
                need(type(moved) is int and moved in (0, 1), "CPU observations")
                need(route == planned(method, info, previous), "strategy "+method)
                total[method] += elapsed
                display[method] += render
                first.setdefault(method, elapsed)
                routes[method][route] += 1
                moves += moved
                calls += 1
                charged += elapsed
                size += info["display_bytes"]
            previous = info
        methods = {}
        for method in ("hia", "context"):
            fee = setup if routes[method]["hia"] else 0
            methods[method] = dict(fee_ns=fee,
                warm_ns={k: total[k]-total[method] for k in ARMS},
                cold_ns={k: total[k]-total[method]-fee for k in ARMS},
                display_net_ns={k: display[k]-display[method]-fee for k in ARMS},
                first_net_ns={k: first[k]-first[method]-fee for k in ARMS})
        results[action+"/"+job] = dict(action_ns=dict(total), display_ns=dict(display),
                first_ns=first, routes=routes, ledgers=methods)
    need(calls == 400 and charged <= report["experiment_ns"], "full measurement")
    comparison = [results[a+"/"+j]["ledgers"]["context"] for a in ACTIONS for j in ("changes", "rotating")]
    all_panels = list(results.values())
    shared = {name: sum(r["action_ns"][name]-r["action_ns"]["context"] for r in all_panels)-setup
              for name in ARMS[:3]}
    return dict(seed=report["seed"], cpu_changes=moves, calls=calls, display_bytes=size, setup_ns=setup,
                experiment_ns=report["experiment_ns"], panels=results, shared_net_ns=shared,
                display_pass=moves == 0 and all(c["display_net_ns"]["original"] > 0 for c in comparison),
                action_pass=moves == 0 and all(c["cold_ns"]["original"] > 0 for c in comparison),
                strong_pass=moves == 0 and all(c["cold_ns"][m] > 0 for c in comparison
                                                for m in ("no_sort", "python_last")))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    host = p.load(opts.source_root.resolve(strict=True))
    start = ns()
    with TemporaryDirectory(prefix="pretty-timing-") as directory:
        work = Path(directory)
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw, "canonical evidence")
            cases = fixtures(host, work, qualification())
            need(report["examples"] == {k: info for k, (_, _, info) in cases.items()}, "source snapshots")
            result = score(report)
            need(wire(result) == wire(report["score"]), "recomputed ledgers")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = run(opts, host, work)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
