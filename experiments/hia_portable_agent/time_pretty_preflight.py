"""Balanced full-action timing of the qualified compact preflight, with explicit miss cohorts."""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_pretty_admission as profile
from profile_pretty_admission import ctl, pd, plan, prior, p, CPU, ns, need, wire, digest

SCHEMA = "hepta.hia.compact-intake.session.v1"
QUALIFIED = "e33cea4daa634d16a8e6e990913aea42f026904ee604a40809bf22f11dfc70d5"
SEEDS = (721801, 721802)
PRIMARY = ("fresh_medium", "fresh_large")
GROUPS = ("fresh_small", *PRIMARY, "old_medium", "old_large", "spaces", "truncated", "assembly")
FIELDS = ("install", "setup", "read", "admit", "display", "release", "restore", "child")
FUNCTIONS = ("original", "candidate")
PINS = {"check_pretty_preflight.py": "b2f6708fd3e38c075a256a856b59354a45100517",
        "pretty_preflight.py": "d91e1516b22af17fd64691ee60b16c21bc131db9",
        "profile_pretty_admission.py": "056c95f60dbe3c828e525fa2b802fc125b36d5b9"}


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "intake seed")
    for name, oid in PINS.items():
        need(p.oid((HERE/name).read_bytes()) == oid, "source "+name)
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), sources=PINS,
                qualified=QUALIFIED, actions=list(FUNCTIONS), groups=list(GROUPS), primary=list(PRIMARY),
                fields=list(FIELDS), clock="CLOCK_MONOTONIC_RAW",
                scope="Uninstrumented full read, admission, rendering and release. Candidate installs and "
                      "restores the alternate reference on every call. Child clock nested inside display. "
                      "Both use the same previously qualified HIA display. No terminal publication or deployment.")


def subjects(group):
    if group in ("spaces", "truncated", "assembly"):
        band = "medium"
    else:
        band = group.split("_")[1]
    return [f"{band}_{i:02}" for i in range(10)]


def schedule(seed):
    rng = random.Random(seed)
    for pair in (0, 1):
        groups = list(GROUPS)
        rng.shuffle(groups)
        for group in groups:
            cases = subjects(group)
            rng.shuffle(cases)
            leaders = [0, 1]*5
            rng.shuffle(leaders)
            for flip in (0, 1):
                yield pair, group, flip, cases, [x ^ flip for x in leaders]


def fixtures(opts, host, work, proof, qualify, candidate):
    from hepta.hia_program import HIAProgramRejected
    raw = (HERE/"pretty-preflight-qualified.json").read_bytes()
    conf = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(conf)+b"\n" == raw and
         all(wire(conf[k]) == wire(v) for k, v in qualify.identity().items()), "fresh qualification")
    old, fresh, selected = qualify.inputs(opts.repo, host, work, proof)
    need(selected == conf["selection"], "fresh selection")
    all_cases, meta = {}, {}
    for group in GROUPS:
        all_cases[group], meta[group] = {}, {}
        for label in subjects(group):
            files, display, info = old[label] if group.startswith("old_") else fresh["fresh_"+label]
            action = "import-assembly" if group == "assembly" else "normalize"
            path = files[action]
            payload = path.read_bytes()
            if group in ("spaces", "truncated"):
                payload = payload+b" " if group == "spaces" else payload[:-1]
                path = work/(group+"-"+label)
                path.write_bytes(payload)
            error = None
            if group == "truncated":
                try:
                    p.admit(host, action, path)
                except HIAProgramRejected as exc:
                    error = rejection(exc)
                need(error is not None, "controlled refusal")
                display = None
            else:
                need(p.actual_cli(host, action, path) == display, "untouched CLI output")
            eligible = action == "normalize" and candidate.confirms(payload.decode(), 262144, 64)
            if group in ("spaces", "truncated"):
                need(not eligible, "declared miss")
            all_cases[group][label] = (path, display, error, action)
            route = "refused" if error else "child" if info["compact_bytes"] >= p.THRESHOLD else "python"
            meta[group][label] = dict(blob=info.get("blob"), compact=info["compact"], payload=digest(payload),
                                      output=None if display is None else digest(display), error=error,
                                      route=route, eligible=eligible)
    return all_cases, meta


def rejection(exc):
    return dict(kind=type(exc).__name__, code=exc.code, message=str(exc), location=exc.location,
                related=list(exc.related_values))


def session(order, cases, host, candidate, invoke):
    from hepta.hia_program import HIAProgramRejected
    _, group, _, labels, leaders = order
    sessions, observations = {}, []
    for i, (label, leader) in enumerate(zip(labels, leaders, strict=True)):
        path, expected, error, action = cases[group][label]
        line = []
        for arm in (leader, 1-leader):
            cpu = CPU()
            a = ns()
            if arm:
                handle = candidate.installed()
                handle.__enter__()
                b = ns()
            else:
                b = a
            try:
                if not i:
                    sessions[arm] = p.Formatter("context", plan.Child(invoke))
                fmt = sessions[arm]
                fmt.invoke.elapsed = 0
                c = ns()
                payload = host[1](path)
                d = ns()
                failure = None
                try:
                    checked = (host[2](payload) if action == "import-assembly"
                               else host[0]._admit_program_input(payload))
                except HIAProgramRejected as exc:
                    failure = rejection(exc)
                    checked = None
                del payload
                e = ns()
                if checked is not None:
                    result, route = fmt.render(checked)
                    if route == "hia":
                        route = "child"
                else:
                    result, route = None, "refused"
                f = ns()
                inner = fmt.invoke.elapsed
                del checked, fmt
                if i+1 == len(labels):
                    del sessions[arm]
                g = ns()
            finally:
                if arm:
                    handle.__exit__(None, None, None)
                    del handle
            h = ns() if arm else g
            moved = int(CPU() != 1 or cpu != 1)
            need(failure == error and result == expected, "exact output or original refusal")
            del result
            line.append([route, moved, h-a, [b-a, c-b, d-c, e-d, f-e, g-f, h-g, inner]])
        observations.append(line)
    need(not sessions, "fresh sessions")
    return dict(order=list(order), rows=observations)


def score(report):
    seed = report["seed"]
    need(all(wire(report[k]) == wire(v) for k, v in identity(seed).items()), "settings")
    for key in ("before", "after"):
        state = report[key]
        need(state["processor"] == 1 and state["affinity"] == [1] and
             "ryzen ai max+ 395" in state["model"].lower(), "host")
    costs = report["setup_ns"]
    need(all(type(t) is int and t >= 0 for t in costs.values()) and
         costs["candidate_import"] > 0, "costs")
    sums = {g: {k: Counter() for k in FUNCTIONS} for g in GROUPS}
    cases = {g: {k: [] for k in subjects(g)} for g in GROUPS}
    moves = calls = total_ns = 0
    for block, expected in zip(report["blocks"], schedule(seed), strict=True):
        need(block["order"] == list(expected), "crossover order")
        _, group, _, labels, leaders = expected
        for name, lead, pair in zip(labels, leaders, block["rows"], strict=True):
            both = {}
            for arm, (route, moved, elapsed, split) in zip((lead, 1-lead), pair, strict=True):
                need(route == report["examples"][group][name]["route"] and type(moved) is int and moved in (0, 1),
                     "same decision")
                row = dict(zip(FIELDS, split, strict=True))
                need(all(type(v) is int and 0 <= v < 2**52 for v in split) and
                     type(elapsed) is int and elapsed == sum(split[:-1]) and
                     row["child"] <= row["display"] and (row["child"] > 0) == (route == "child") and
                     row["admit"] > 0 and (row["install"] > 0) == (row["restore"] > 0) == bool(arm),
                     "nested costs")
                row["action"] = elapsed
                sums[group][FUNCTIONS[arm]].update(row)
                both[arm] = row
                moves += moved
                calls += 1
                total_ns += elapsed
            cases[group][name].append((both[0], both[1]))
    need(calls == 640 and total_ns+sum(costs.values()) <= report["experiment_ns"], "all clocks")
    out = {}
    for group, per_file in cases.items():
        result = {}
        must_pass = not moves
        for stage in ("admit", "action"):
            ratios, savings = [], []
            for pairs in per_file.values():
                need(len(pairs) == 4, "repetitions")
                ratios.extend(b[stage]/a[stage] for a, b in pairs)
                savings.extend(a[stage]-b[stage] for a, b in pairs)
            positive = sum(v > 0 for v in savings)
            ratio = median(ratios)
            net = sum(savings)
            result[stage] = dict(pairs=len(savings), positive=positive, median_ratio=ratio, saved_ns=net)
            must_pass &= ratio < .95 and positive >= 28 and net > 0
        residual = result["action"]["saved_ns"]-costs["candidate_import"]
        out[group] = dict(eligible=sum(x["eligible"] for x in report["examples"][group].values()),
                          totals_ns=sums[group], **result, after_import_ns=residual,
                          clears=bool(must_pass and residual > 0))
    return dict(seed=seed, calls=calls, cpu_changes=moves, groups=out, observed_ns=total_ns,
                setup_ns=costs, experiment_ns=report["experiment_ns"],
                primary_pass=all(out[g]["clears"] for g in PRIMARY))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    start = ns()
    proof, bins = plan.receipt(opts)
    need("pretty_preflight" not in sys.modules, "measure the first import")
    need(p.oid((HERE/"pretty_preflight.py").read_bytes()) == PINS["pretty_preflight.py"], "candidate source")
    t = ns()
    import pretty_preflight as candidate
    import_ns = ns()-t
    import check_pretty_preflight as qualify
    with TemporaryDirectory(prefix="pretty-intake-") as directory, ExitStack() as lifetime:
        work = Path(directory)
        cases, metadata = fixtures(opts, host, work, proof, qualify, candidate)
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw and report["product"] == proof["products"]["hia"] and
                 report["examples"] == metadata, "exact fixtures")
            result = score(report)
            need(wire(report["score"]) == wire(result), "score replay")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = identity(opts.seed)
        report["before"] = prior.host()
        t = ns()
        image, fees = ctl.build("hia", bins, work, compiler=opts.compiler.resolve(strict=True))
        b = ns()
        invoke, report["product"] = ctl.bind(image, work, lifetime, proof["products"]["hia"])
        fees["binding"] = ns()-b
        fees["boundary"] = b-t-sum(v for k, v in fees.items() if k != "binding")
        fees["candidate_import"] = import_ns
        report["examples"] = metadata
        report["blocks"] = [session(order, cases, host, candidate, invoke) for order in schedule(opts.seed)]
        t = ns()
        lifetime.close()
        fees["closing"] = ns()-t
        report["setup_ns"] = fees
        report["after"] = prior.host()
    report["experiment_ns"] = ns()-start
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
