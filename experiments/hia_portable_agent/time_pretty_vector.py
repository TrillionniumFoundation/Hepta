"""Matched AVX-512 display, separate action stages and a fresh project sample."""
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
import pretty_vector as ctl
from pretty_vector import pd, p, prior, trial, wire, need, digest, CPU, ns, ENGINES
from time_pretty_controls import ARMS, BUILD_ORDER, TINY, accounting, tiny, tiny_order
from time_pretty_direct import diagnostics

SCHEMA = "hepta.hia.pretty-vector.session.v1"
QUALIFIED = "7e6285d75d3f0e478a9f3b1b5027aba988c3fbb1871a7797f41c93856b1b6817"
SEEDS = (721601, 721602)
PINS = {"time_pretty_controls.py": "0d2a0f58af65a052f951a55bd48f416d9a80340d",
        "time_pretty_direct.py": "a7653b97c78c33f38878a9e0248320b3010c2e3f",
        "pretty_vector.py": "6556455b263c7d767a849442fcc14ae070f2fe19",
        "pretty_loop.c": "cf5c34f6d1104df32adce91fa71dfbeb73f6b248"}
PRIMARY = ("medium", "large")
NEW = {k: [f"{k}_{i:02}" for i in range(10)] for k in ctl.BANDS}
MIXED = [name for i in range(5) for name in (NEW["small"][2*i], NEW["medium"][i],
                                             NEW["medium"][i], NEW["small"][2*i+1])]
JOBS = {**trial.JOBS, **{k: NEW[k] for k in PRIMARY}, "mixed": MIXED}
PHASES = ("setup", "read", "admit", "render", "release", "inside_child")


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "seed")
    for name, pin in PINS.items():
        need(p.oid((HERE/name).read_bytes()) == pin, "driver "+name)
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), qualified=QUALIFIED,
                pins=PINS, phases=list(PHASES), clock="CLOCK_MONOTONIC_RAW", arms=list(ARMS), jobs=JOBS,
                primary=list(PRIMARY), tree=ctl.TREE, tiny=TINY.hex(), loop_repeats=32,
                build_order=BUILD_ORDER if seed == SEEDS[0] else list(reversed(BUILD_ORDER)),
                scope="Read and admission through stdout bytes, including session state and release. "
                      "Child interval is nested in render. Imports, final terminal writes, offline qualification, "
                      "authoring, model and deployment excluded. Identical C adapters and SIMD algorithm.")


def receipt(opts):
    raw = (HERE/"pretty-vector-qualified.json").read_bytes()
    proof = json.loads(raw)
    need(digest(raw) == QUALIFIED and raw == wire(proof)+b"\n" and
         all(wire(proof[k]) == wire(v) for k, v in ctl.identity().items()), "qualification")
    bins, info = ctl.paths(opts)
    need(proof["tools"] == info, "toolchain")
    return proof, bins


def order(seed):
    rng = random.Random(seed)
    groups = [(a, j) for a in p.ACTIONS for j in JOBS]
    rng.shuffle(groups)
    for action, job in groups:
        rows = [r for _ in range(len(JOBS[job])//10) for r in prior.schedule(rng, len(ARMS))]
        yield action, job, rows


class Child:
    def __init__(self, invoke):
        self.invoke = invoke
        self.elapsed = 0

    def __call__(self, raw):
        start = ns()
        out = self.invoke(raw)
        self.elapsed = ns()-start
        return out


def strategy(method):
    if method in ("original", "python_last"):
        return method
    return "context" if method.endswith("_context") else "hia"


def panel(host, bound, fixtures, action, job, rows):
    cli, read, assemble = host
    sessions, values, stages = {}, [], []
    for i, (key, seq) in enumerate(zip(JOBS[job], rows, strict=True)):
        files, expected, _ = fixtures[key]
        path = files[action]
        line, split = [], []
        for k in seq:
            method = ARMS[k]
            cpu = CPU()
            a = ns()
            if i == 0:
                child = Child(bound.get(method.removesuffix("_context")))
                sessions[method] = p.Formatter(strategy(method), child)
                del child
            fmt = sessions[method]
            fmt.invoke.elapsed = 0
            b = ns()
            raw = read(path)
            c = ns()
            checked = assemble(raw) if action == "import-assembly" else cli._admit_program_input(raw)
            del raw
            d = ns()
            displayed, route = fmt.render(checked)
            e = ns()
            inner = fmt.invoke.elapsed
            del checked, fmt
            if i+1 == len(rows):
                del sessions[method]
            f = ns()
            moved = int(CPU() != 1 or cpu != 1)
            need(displayed == expected, "exact output "+method+" "+key)
            del displayed
            line.append([f-a, e-d, "child" if route == "hia" else route, moved])
            split.append([b-a, c-b, d-c, e-d, f-e, inner])
        values.append(line)
        stages.append(split)
    need(not sessions, "closed display sessions")
    return dict(action=action, job=job, rows=rows, values=values, stages=stages)


def diagnostic_order(seed):
    rng = random.Random(seed+40)
    names = list(p.PINS)+[name for group in NEW.values() for name in group]
    rng.shuffle(names)
    for name in names:
        rows = [r for _ in range(2) for r in prior.schedule(rng, len(ENGINES))]
        yield name, rows


def timed_diagnostics(seed, work, bins, fixtures):
    images, proof = diagnostics(work, bins)
    observations = []
    with ExitStack() as lifetime:
        functions = {k: ctl.bind(v, work, lifetime)[0] for k, v in images.items()}
        for name, rows in diagnostic_order(seed):
            docs, expected, facts = fixtures[name]
            raw = docs["normalize"].read_bytes()
            need(digest(raw) == facts["compact"], "qualified input")
            values = []
            for row in rows:
                line = []
                for i in row:
                    cpu = CPU()
                    t = ns()
                    result = functions[ENGINES[i]](raw)
                    wall = ns()-t
                    end = CPU()
                    head, display = result.split(b"\n", 1)
                    elapsed, first, last = map(int, head.split())
                    need(display == expected and 0 < elapsed < wall, "diagnostic output and interval")
                    moved = int(any(x != 1 for x in (cpu, first, last, end)))
                    line.append([elapsed, wall, moved])
                values.append(line)
            observations.append(dict(name=name, rows=rows, values=values))
    return dict(proof=proof, groups=observations)


def check_diagnostics(report):
    observations = report["loop"]["groups"]
    out, moves, count, wall = {}, 0, 0, 0
    for group, (name, rows) in zip(observations, diagnostic_order(report["seed"]), strict=True):
        need(group["name"] == name and group["rows"] == rows, "diagnostic schedule")
        times = {k: [] for k in ENGINES}
        for seq, samples in zip(rows, group["values"], strict=True):
            for i, (t, outer, moved) in zip(seq, samples, strict=True):
                need(type(t) is int and type(outer) is int and 0 < t < outer < 2**52 and
                     type(moved) is int and moved in (0, 1), "diagnostic interval")
                times[ENGINES[i]].append(t)
                wall += outer
                moves += moved
                count += 1
        medians = {k: prior.median(ts) for k, ts in times.items()}
        diff = {c: medians[c]-medians["hia"] for c in prior.COMPILERS}
        out[name] = dict(median_32_ns=medians, saved_32_ns=diff)
    need(count == 1088 and wall <= report["loop_ns"], "supplementary diagnostic count and cost")
    summary = {}
    for label, names in (("old", p.PINS), ("small", NEW["small"]), ("primary", NEW["medium"]+NEW["large"])):
        pairs = [(out[n]["median_32_ns"]["hia"], out[n]["median_32_ns"][c])
                 for n in names for c in prior.COMPILERS]
        summary[label] = dict(pairs=len(pairs), positive=sum(h < c for h, c in pairs),
                              faster2=sum(100*h < 98*c for h, c in pairs),
                              slower2=sum(100*h > 102*c for h, c in pairs),
                              passed=not moves and all(h < c for h, c in pairs))
    return dict(fixtures=out, batches=count, outer_ns=wall, procedure_ns=report["loop_ns"],
                cpu_changes=moves, summary=summary)


def run(opts, host, work):
    report = identity(opts.seed)
    report["before"] = prior.host()
    t = ns()
    proof, bins = receipt(opts)
    compiler = opts.compiler.resolve(strict=True)
    report["inventory_ns"] = ns()-t
    starts, bound, stacks = {}, {}, {}
    report["build_stages"] = {}
    with ExitStack() as lifetime:
        for name in report["build_order"]:
            t = ns()
            image, split = ctl.build(name, bins, work, compiler=compiler)
            built = ns()
            stacks[name] = lifetime.enter_context(ExitStack())
            bound[name], _ = ctl.bind(image, work, stacks[name], proof["products"][name])
            starts[name] = dict(build_ns=built-t, bind_ns=ns()-built)
            split["boundary"] = built-t-sum(split.values())
            report["build_stages"][name] = split
            del image
        t = ns()
        fixtures = ctl.timing_inputs(opts.repo, host, work, proof)
        report["fixture_ns"] = ns()-t
        report["examples"] = {k: info for k, (_, _, info) in fixtures.items()}
        report["tiny_panel"] = tiny(opts.seed, bound)
        report["panels"] = [panel(host, bound, fixtures, *plan) for plan in order(opts.seed)]
        for name in reversed(report["build_order"]):
            t = ns()
            stacks[name].close()
            starts[name]["close_ns"] = ns()-t
    report["costs"] = starts
    t = ns()
    report["loop"] = timed_diagnostics(opts.seed, work, bins, fixtures)
    report["loop_ns"] = ns()-t
    need(report["loop"]["proof"]["objects"] == proof["objects"], "same renderer objects")
    pd.require_cpu()
    report["after"] = prior.host()
    return report


def score(report):
    seed = report["seed"]
    need(all(report[k] == v for k, v in identity(seed).items()), "protocol")
    for phase in ("before", "after"):
        h = report[phase]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "fixed host")
    costs = report["costs"]
    need(set(costs) == set(ENGINES) == set(report["build_stages"]), "cost inventory")
    for name, row in costs.items():
        need(set(row) == {"build_ns", "bind_ns", "close_ns"} and
             all(type(t) is int and 0 < t < 2**52 for t in row.values()), "costs")
        parts = report["build_stages"][name]
        zero = {"control"} if name == "hia" else {"generate", "emit"}
        need(set(parts) == set(ctl.STAGES) | {"boundary"} and sum(parts.values()) == row["build_ns"]
             and all(type(t) is int and t >= 0 and (k == "boundary" or (t == 0) == (k in zero))
                     for k, t in parts.items()), "build stages")
    loop = check_diagnostics(report)
    need(all(type(report[k]) is int and 0 < report[k] < 2**52 for k in
             ("inventory_ns", "fixture_ns", "loop_ns", "experiment_ns")), "bounded charges")
    charged = (report["loop_ns"]+sum(sum(c.values()) for c in costs.values())
               +report["inventory_ns"]+report["fixture_ns"])
    moves = loop["cpu_changes"]
    calls = byte_count = diagnostic_calls = 0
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
    panels, phases = {}, {}
    shared = {k: Counter() for k in ("old", "primary", "mixed", "all")}
    groups = {k: [] for k in ("old", "primary")}
    for obs, (action, job, rows) in zip(report["panels"], order(seed), strict=True):
        need([obs[k] for k in ("action", "job", "rows")] == [action, job, rows], "panel")
        times, display, first = Counter(), Counter(), {}
        routes = {k: Counter() for k in ARMS}
        parts = {k: Counter() for k in ARMS}
        previous = None
        for key, seq, line, steps in zip(JOBS[job], rows, obs["values"], obs["stages"], strict=True):
            item = report["examples"][key]
            for i, (elapsed, part, route, moved), split in zip(seq, line, steps, strict=True):
                name = ARMS[i]
                wanted = trial.planned(strategy(name), item, previous)
                need(route == ("child" if wanted == "hia" else wanted), "policy "+name)
                need(type(elapsed) is int and type(part) is int and 0 < part <= elapsed < 2**52 and
                     type(moved) is int and moved in (0, 1), "timing")
                need(len(split) == len(PHASES) and all(type(t) is int and t >= 0 for t in split)
                     and sum(split[:5]) == elapsed and split[3] == part and split[5] <= part
                     and (split[5] > 0) == (route == "child"), "sample split")
                parts[name].update(dict(zip(PHASES, split, strict=True)))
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
        key = action+"/"+job
        panels[key] = dict(action_ns=dict(times), display_ns=dict(display), first_ns=first,
                           routes=routes, matches=matched, cold_vs_python_ns=python)
        phases[key] = parts
        group = "primary" if job in PRIMARY else "mixed" if job == "mixed" else "old"
        if group in groups and job != "same":
            groups[group].append(matched["context"])
        shared[group].update(times)
        shared["all"].update(times)
    need(calls == 1600 and diagnostic_calls == 128 and charged <= report["experiment_ns"], "all samples")
    criteria = {}
    for group, items in groups.items():
        need(len(items) == 4, "contrasts")
        criteria[group] = {}
        for label, stage, ledger in (("warm_display", "display", "warm"), ("warm_action", "action", "warm"),
                                     ("source_cold", "action", "cold_both"),
                                     ("installed", "action", "cold_hia_only")):
            positive = sum(item[stage][c][ledger] > 0 for item in items for c in prior.COMPILERS)
            criteria[group][label] = dict(positive=positive, passed=moves == 0 and positive == 12)
    return dict(seed=seed, loop=loop, cpu_changes=moves, calls=calls, display_bytes=byte_count, costs=costs,
                build_stages=report["build_stages"], phase_ns=phases, criteria=criteria,
                tiny_median_ns={c: prior.median(samples) for c, samples in tiny_times.items()},
                experiment_ns=report["experiment_ns"], panels=panels,
                shared_context_ns={g: accounting(total, costs, "_context") for g, total in shared.items()})


def replay(opts, host, work):
    proof, bins = receipt(opts)
    raw = opts.replay.read_bytes()
    report = json.loads(raw)
    need(wire(report)+b"\n" == raw, "canonical record")
    fixtures = trial.fixtures(host, work, trial.qualification())
    chosen, result = ctl.select(opts.repo, host, work, fixtures)
    need(result == proof["selection"], "unseen selection")
    fixtures.update(chosen)
    need(report["examples"] == {k: info for k, (_, _, info) in fixtures.items()}, "all samples")
    obj, _, core = pd.reference_object(host, work)
    need(core == ctl.previous()["core"], "same emitter")
    for key in ENGINES:
        image, _ = ctl.build(key, bins, work, reference=obj)
        need(ctl.base.inspect(image) == proof["products"][key], "independent rebuild")
    check = diagnostics(work, bins)[1]
    need(check == report["loop"]["proof"] and check["objects"] == proof["objects"], "diagnostic rebuild")
    result = score(report)
    need(wire(report["score"]) == wire(result), "reconstructed scores")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = p.load(opts.source_root.resolve(strict=True))
    start = ns()
    with TemporaryDirectory(prefix="pretty-vector-") as directory:
        work = Path(directory)
        if opts.replay:
            sys.stdout.buffer.write(wire(replay(opts, host, work))+b"\n")
            return
        report = run(opts, host, work)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
