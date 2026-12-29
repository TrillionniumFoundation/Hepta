"""Measure four render objects under identical adapters, with a separate loop diagnostic."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import sys
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_direct as ctl
from pretty_direct import p, prior, trial, wire, need, digest, CPU, ns, ENGINES
from time_pretty_controls import ARMS, BUILD_ORDER, TINY, accounting, order, panel, tiny, tiny_order

SCHEMA = "hepta.hia.pretty-direct.session.v1"
QUALIFIED = "446ea9af85e4f0ff4adf1bbb4983ffc0de0f328e2ee4b33985d40ac2f45de5ac"
SEEDS = (721501, 721502)
LOOP = "cf5c34f6d1104df32adce91fa71dfbeb73f6b248"
DRIVERS = {"time_pretty_controls.py": "0d2a0f58af65a052f951a55bd48f416d9a80340d",
           "pretty_direct.py": "1f7f6f44c5dae7e52ce86fc558522b3e1c61e1a4",
           "pretty_loop.c": LOOP}


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "seed")
    for name, pin in DRIVERS.items():
        need(p.oid((HERE/name).read_bytes()) == pin, "pinned "+name)
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), qualified=QUALIFIED,
                scripts=DRIVERS, loop_repeats=32,
                clock="CLOCK_MONOTONIC_RAW", arms=list(ARMS), jobs=trial.JOBS, tiny=TINY.hex(),
                build_order=BUILD_ORDER if seed == SEEDS[0] else list(reversed(BUILD_ORDER)),
                scope="Fresh full CLI action admission per call. Static processes, pipes, display reuse "
                      "and billing rules matched with one C adapter. Diagnostic loops are separate. Python imports, "
                      "qualification, prior authoring, model and publication not charged.")


def receipt(opts):
    raw = (HERE/"pretty-direct-qualified.json").read_bytes()
    doc = json.loads(raw)
    need(digest(raw) == QUALIFIED and raw == wire(doc)+b"\n" and
         all(wire(doc[k]) == wire(v) for k, v in ctl.identity().items()), "controls receipt")
    bins, info = ctl.paths(opts)
    need(doc["tools"] == info, "toolchain")
    return doc, bins


def diagnostics(work, bins):
    raw = (HERE/"pretty_loop.c").read_bytes()
    need(p.oid(raw) == LOOP, "diagnostic adapter")
    images, objects = {}, {}
    for key in ENGINES:
        source = (work/key/"test.o").read_bytes()
        objects[key] = digest(source)
        if key == "hia":
            need(objects[key] == ctl.OBJECT, "same HIA code")
        folder = work/("loop-"+key)
        folder.mkdir()
        (folder/"main.c").write_bytes(raw)
        (folder/"test.o").write_bytes(source)
        for args in (ctl.base.MAIN, ctl.base.LINK):
            subprocess.run([bins["gcc"], *args], cwd=folder, check=True, timeout=90, capture_output=True)
        images[key] = (folder/"out").read_bytes()
    return images, dict(objects=objects, programs={k: ctl.base.inspect(v) for k, v in images.items()})


def diagnostic_order(seed):
    rng = random.Random(seed+40)
    names = list(p.PINS)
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
    need(count == 128 and wall <= report["loop_ns"], "supplementary diagnostic count and cost")
    return dict(fixtures=out, batches=count, outer_ns=wall, procedure_ns=report["loop_ns"],
                cpu_changes=moves, all_positive=not moves and all(
                    min(x["saved_32_ns"].values()) > 0 for x in out.values()))


def verify_images(host, work, bins, proof, report):
    obj, _, core = ctl.reference_object(host, work)
    need(core == proof["core"], "emitter Core identity")
    for key in ENGINES:
        image = ctl.link(obj, bins, work) if key == "hia" else ctl.compile_image(key, None, bins, work)
        need(ctl.base.inspect(image) == proof["products"][key], "independent rebuild")
    need(diagnostics(work, bins)[1] == report["loop"]["proof"], "diagnostic objects and images")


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
    t = ns()
    report["loop"] = timed_diagnostics(opts.seed, work, bins, fixtures)
    report["loop_ns"] = ns()-t
    ctl.require_cpu()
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
    need(set(costs) == set(ENGINES) and all(set(row) == {"build_ns", "bind_ns", "close_ns"} and
         all(type(t) is int and 0 < t < 2**52 for t in row.values()) for row in costs.values()), "costs")
    loop = check_diagnostics(report)
    need(all(type(report[k]) is int and 0 < report[k] < 2**52 for k in
             ('inventory_ns', 'fixture_ns', 'loop_ns', 'experiment_ns')), 'bounded charges')
    charged = report['loop_ns']+sum(sum(c.values()) for c in costs.values())+report["inventory_ns"]+report["fixture_ns"]
    moves = loop['cpu_changes']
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
    return dict(seed=seed, loop=loop, cpu_changes=moves, calls=calls, display_bytes=byte_count, costs=costs,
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
    ctl.require_cpu()
    host = p.load(opts.source_root.resolve(strict=True))
    start = ns()
    with TemporaryDirectory(prefix="pretty-direct-") as directory:
        work = Path(directory)
        if opts.replay:
            proof, bins = receipt(opts)
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw, "canonical record")
            fixtures = trial.fixtures(host, work, trial.qualification())
            need(report["examples"] == {k: info for k, (_, _, info) in fixtures.items()}, "CLI examples")
            verify_images(host, work, bins, proof, report)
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
