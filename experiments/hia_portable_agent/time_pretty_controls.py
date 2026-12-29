"""Compare qualified static subprocess renderers at matched admission and reuse boundaries."""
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
import pretty_controls as ctl
from pretty_controls import p, prior, trial, wire, need, digest, CPU, ns, ENGINES

SCHEMA = "hepta.hia.pretty-control.session.v1"
QUALIFIED = "65bb4d28500ff13be7ae0eea7e8ebe925200265507dec0843d4929a54604de25"
SEEDS = (721401, 721402)
ARMS = ("original", "python_last", *(k+suffix for k in ENGINES for suffix in ("", "_context")))
BUILD_ORDER = ["gxx", "hia", "rustc", "clangxx"]
TINY = b'{"table":[]}'


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "seed")
    need(p.oid((HERE/"pretty_controls.py").read_bytes()) == "2b54f5c57d43a6e93dfd9cf7806b8d10b5fde406", "controls")
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), qualified=QUALIFIED,
                clock="CLOCK_MONOTONIC_RAW", arms=list(ARMS), jobs=trial.JOBS, tiny=TINY.hex(),
                build_order=BUILD_ORDER if seed == SEEDS[0] else list(reversed(BUILD_ORDER)),
                scope="Fresh full CLI action admission per call. Static processes, pipes, display reuse "
                      "and billing rules matched. C stdio and the HIA adapter differ. Python imports, "
                      "qualification, prior authoring, model and publication not charged.")


def receipt(opts):
    raw = (HERE/"pretty-control-qualified.json").read_bytes()
    doc = json.loads(raw)
    need(digest(raw) == QUALIFIED and raw == wire(doc)+b"\n" and
         all(wire(doc[k]) == wire(v) for k, v in ctl.identity().items()), "controls receipt")
    bins, info = ctl.paths(opts)
    need(doc["tools"] == info, "toolchain")
    return doc, bins


def order(seed):
    rng = random.Random(seed)
    groups = [(action, job) for action in p.ACTIONS for job in trial.JOBS]
    rng.shuffle(groups)
    for action, job in groups:
        rows = [row for _ in range(len(trial.JOBS[job])//10) for row in prior.schedule(rng, len(ARMS))]
        need(len(rows) == len(trial.JOBS[job]), "balance")
        yield action, job, rows


def tiny_order(seed):
    rng = random.Random(seed+20)
    return [row for _ in range(8) for row in prior.schedule(rng, len(ENGINES))]


def tiny(seed, bound):
    rows, times = tiny_order(seed), []
    expected = p.reference({"table": []})
    for seq in rows:
        values = []
        for i in seq:
            fn = bound[ENGINES[i]]
            cpu = CPU()
            t = ns()
            actual = fn(TINY)
            elapsed = ns()-t
            moved = int(CPU() != 1 or cpu != 1)
            need(actual == expected, "tiny output")
            values.append([elapsed, moved])
        times.append(values)
    return dict(rows=rows, values=times)


def session(method, bound):
    if method in ("original", "python_last"):
        return p.Formatter(method, None)
    name = method.removesuffix("_context")
    return p.Formatter("context" if name != method else "hia", bound[name])


def panel(host, bound, fixtures, action, job, rows):
    sessions, samples = {}, []
    for i, (name, seq) in enumerate(zip(trial.JOBS[job], rows, strict=True)):
        files, expected, info = fixtures[name]
        path = files[action]
        line = []
        for k in seq:
            method = ARMS[k]
            cpu = CPU()
            begin = ns()
            if i == 0:
                sessions[method] = session(method, bound)
            checked = p.admit(host, action, path)
            start = ns()
            payload, route = sessions[method].render(checked)
            end = ns()
            del checked
            if i+1 == len(rows):
                del sessions[method]
            elapsed = ns()-begin
            moved = int(CPU() != 1 or cpu != 1)
            need(payload == expected, "exact CLI bytes "+name+" "+method)
            del payload
            line.append([elapsed, end-start, "child" if route == "hia" else route, moved])
        samples.append(line)
    return dict(action=action, job=job, rows=rows, values=samples)


def run(opts, host, work):
    report = identity(opts.seed)
    report["before"] = prior.host()
    t = ns()
    proof, bins = receipt(opts)
    templates = trial.qualification()
    compiler = opts.compiler.resolve(strict=True)
    report["inventory_ns"] = ns()-t
    starts, bound, stacks = {}, {}, {}
    with ExitStack() as lifetime:
        for name in report["build_order"]:
            checked = proof["products"][name]
            t = ns()
            image = ctl.compile_image(name, compiler, bins, work)
            built = ns()
            stacks[name] = lifetime.enter_context(ExitStack())
            bound[name], _ = ctl.bind(image, work, stacks[name], checked)
            starts[name] = dict(build_ns=built-t, bind_ns=ns()-built)
            del image
        t = ns()
        fixtures = trial.fixtures(host, work, templates)
        report["fixture_ns"] = ns()-t
        report["examples"] = {k: item for k, (_, _, item) in fixtures.items()}
        report["tiny_panel"] = tiny(opts.seed, bound)
        report["panels"] = [panel(host, bound, fixtures, *plan) for plan in order(opts.seed)]
        for name in reversed(report["build_order"]):
            t = ns()
            stacks[name].close()
            starts[name]["close_ns"] = ns()-t
    report["costs"] = starts
    report["after"] = prior.host()
    return report


def accounting(times, costs, suffix):
    h = times["hia"+suffix]
    build = sum(costs["hia"].values())
    bind = build-costs["hia"]["build_ns"]
    result = {}
    for c in prior.COMPILERS:
        warm = times[c+suffix]-h
        setup = sum(costs[c].values())
        result[c] = dict(warm=warm, ready_images=warm+setup-costs[c]["build_ns"]-bind,
                         cold_both=warm+setup-build, cold_hia_only=warm-build)
    return result


def score(report):
    seed = report["seed"]
    need(all(report[k] == v for k, v in identity(seed).items()), "protocol")
    for phase in ("before", "after"):
        h = report[phase]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "fixed host")
    costs = report["costs"]
    need(set(costs) == set(ENGINES) and all(set(row) == {"build_ns", "bind_ns", "close_ns"} and
         all(type(t) is int and 0 < t < 2**52 for t in row.values()) for row in costs.values()), "costs")
    charged = sum(sum(c.values()) for c in costs.values())+report["inventory_ns"]+report["fixture_ns"]
    moves = calls = byte_count = diagnostic_calls = 0
    launch = report["tiny_panel"]
    need(launch["rows"] == tiny_order(seed), "diagnostic sequence")
    tiny_times = {c: [] for c in ENGINES}
    for seq, row in zip(launch["rows"], launch["values"], strict=True):
        for i, (elapsed, moved) in zip(seq, row, strict=True):
            need(type(elapsed) is int and 0 < elapsed < 2**52 and type(moved) is int and moved in (0, 1), "tiny")
            tiny_times[ENGINES[i]].append(elapsed)
            moves += moved
            charged += elapsed
            diagnostic_calls += 1
    panels, shared, criteria = {}, Counter(), []
    for obs, (action, job, rows) in zip(report["panels"], order(seed), strict=True):
        need([obs[k] for k in ("action", "job", "rows")] == [action, job, rows], "panel")
        times, display, first = Counter(), Counter(), {}
        routes = {k: Counter() for k in ARMS}
        previous = None
        for key, seq, line in zip(trial.JOBS[job], rows, obs["values"], strict=True):
            item = report["examples"][key]
            for i, (elapsed, part, route, moved) in zip(seq, line, strict=True):
                name = ARMS[i]
                method = name if name in ("original", "python_last") else "context" if name.endswith("_context") else "hia"
                wanted = trial.planned(method, item, previous)
                need(route == ("child" if wanted == "hia" else wanted), "policy "+name)
                need(type(elapsed) is int and type(part) is int and 0 < part <= elapsed < 2**52 and
                     type(moved) is int and moved in (0, 1), "timing")
                display[name] += part
                times[name] += elapsed
                first.setdefault(name, elapsed)
                routes[name][route] += 1
                moves += moved
                calls += 1
                charged += elapsed
                byte_count += item["display_bytes"]
            previous = item
        need(all(routes[c+"_context"] == routes["hia_context"] for c in prior.COMPILERS) and
             routes["hia_context"]["child"] > 0, "same child launches")
        matched = {}
        for kind, suffix in (("context", "_context"), ("always", "")):
            matched[kind] = {field: accounting(values, costs, suffix)
                             for field, values in (("action", times), ("display", display), ("first", first))}
        hia = times["hia_context"]
        python = {k: times[k]-hia-sum(costs["hia"].values()) for k in ("original", "python_last")}
        panels[action+"/"+job] = dict(action_ns=dict(times), display_ns=dict(display), first_ns=first,
                                      routes=routes, matches=matched, cold_vs_python_ns=python)
        if job != "same":
            criteria.append(matched["context"])
        shared.update(times)
    need(calls == 800 and diagnostic_calls == 128 and charged <= report["experiment_ns"], "all samples")
    def passed(phase, ledger):
        return moves == 0 and all(item[phase][c][ledger] > 0 for item in criteria for c in prior.COMPILERS)
    return dict(seed=seed, cpu_changes=moves, calls=calls, display_bytes=byte_count, costs=costs,
                tiny_median_ns={c: prior.median(samples) for c, samples in tiny_times.items()},
                experiment_ns=report["experiment_ns"], panels=panels,
                shared_context_ns=accounting(shared, costs, "_context"),
                warm_display_pass=passed("display", "warm"), warm_action_pass=passed("action", "warm"),
                source_cold_pass=passed("action", "cold_both"), installed_pass=passed("action", "cold_hia_only"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    host = p.load(opts.source_root.resolve(strict=True))
    start = ns()
    with TemporaryDirectory(prefix="pretty-match-") as directory:
        work = Path(directory)
        if opts.replay:
            receipt(opts)
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw, "canonical record")
            fixtures = trial.fixtures(host, work, trial.qualification())
            need(report["examples"] == {k: info for k, (_, _, info) in fixtures.items()}, "CLI examples")
            result = score(report)
            need(wire(report["score"]) == wire(result), "reconstructed scores")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = run(opts, host, work)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
