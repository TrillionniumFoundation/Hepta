"""Same intake on all display engines, with a separate three-way test of fallbacks."""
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
from profile_pretty_admission import ctl, plan, pd, p, prior, ns, CPU, need, wire, digest

SCHEMA = "hepta.hia.pretty-intake.session.v1"
QUALIFIED = "e18f304f87de6105ece69e328466b7d93df33b9dcd3f4e45adefb2ab07828a93"
SEEDS = (721901, 721902)
PINS = {"check_pretty_intake.py": "9f426f929ee53ef4847b73f43a1812d046c22f17",
        "pretty_intake_agent.py": "8fb2d84f95832b71b825291f4f3e0c48c64bca5e",
        "pretty_preflight.py": "d91e1516b22af17fd64691ee60b16c21bc131db9"}
ENGINES = ("hia", "gxx", "clangxx", "rustc", "gxx_simd", "clangxx_simd", "rustc_simd", "python")
MODES = ("original", "agent")
MAIN = tuple((engine, mode) for engine in ENGINES for mode in MODES)
FALLBACK = (("hia", "original"), ("hia", "previous"), ("hia", "agent"))
BUILD = ("gxx", "hia", "rustc", "clangxx", "gxx_simd", "rustc_simd", "clangxx_simd")
PHASES = ("setup", "read", "decision", "install", "admit", "restore", "display", "release", "child")


def identity(seed, check):
    need(type(seed) is int and seed in SEEDS, "timing seed")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), sources=PINS, seed=seed,
                qualified=QUALIFIED, phases=list(PHASES), main=[list(x) for x in MAIN],
                fallback=[list(x) for x in FALLBACK], cases=list(check.SCENARIOS), clock="CLOCK_MONOTONIC_RAW",
                build_order=list(BUILD if seed == SEEDS[0] else reversed(BUILD)),
                scope="Observed request edges, agent choice, temporary binding, complete ordinary checks, "
                      "display and release. The child interval is nested in display. No program execution "
                      "from the samples. Excludes offline qualification, model, process startup of the "
                      "Python driver, final terminal print and production deployment.")


def schedules(seed, scenarios):
    rng = random.Random(seed)
    # Five balanced 16-way panels cross four shuffled cycles of all 20 fresh cases.
    orders = [row for _ in range(5) for row in prior.schedule(rng, 16)]
    for cycle in range(4):
        keys = plan.NEW["medium"]+plan.NEW["large"]
        rng.shuffle(keys)
        yield "main", cycle, keys, orders[cycle*20:cycle*20+20]
    groups = list(scenarios)
    rng.shuffle(groups)
    for group in groups:
        keys = list(plan.NEW["small" if group == "small" else "medium"])
        rng.shuffle(keys)
        # All six orderings for each file, with six fresh display sessions.
        rows = [prior.schedule(rng, 3) for _ in keys]
        for cycle in range(6):
            yield group, cycle, keys, [seq[cycle] for seq in rows]


def sample(host, files, spec, child, states, first, last, agent, previous, errors):
    from hepta.hia_program import HIAProgramRejected
    engine, mode = spec
    path, action, expected, refusal = files
    cpu = CPU()
    a = ns()
    if first:
        states[spec] = p.Formatter("python_last" if engine == "python" else "context", plan.Child(child))
    fmt = states[spec]
    fmt.invoke.elapsed = 0
    b = ns()
    raw = host[1](path)
    c = ns()
    if mode == "agent":
        context = agent.observe(action, raw)
        decision = agent.choose(context)
        reason, attempt = decision.reason, decision.try_compact
        del context, decision
    else:
        reason, attempt = mode, mode == "previous"
    d = ns()
    if attempt:
        manager = (agent if mode == "agent" else previous).installed()
        manager.__enter__()
        e = ns()
    else:
        e = d
    try:
        failure = None
        try:
            checked = host[2](raw) if action == "import-assembly" else host[0]._admit_program_input(raw)
        except HIAProgramRejected as exc:
            failure = errors.rejection(exc)
            checked = None
        del raw
        f = ns()
    finally:
        if attempt:
            manager.__exit__(None, None, None)
            del manager
    g = ns() if attempt else f
    if checked is None:
        display, route = None, "refused"
    else:
        display, route = fmt.render(checked)
        if route == "hia":
            route = "child"
    h = ns()
    inner = fmt.invoke.elapsed
    del checked, fmt
    if last:
        del states[spec]
    i = ns()
    moved = int(cpu != 1 or CPU() != 1)
    need(display == expected and failure == refusal, "exact response or refusal")
    return [reason, route, moved, i-a, [b-a, c-b, d-c, e-d, f-e, g-f, h-g, i-h, inner]]


def panel(host, bound, fixtures, schedule, agent, previous, errors):
    group, cycle, keys, rows = schedule
    arms = MAIN if group == "main" else FALLBACK
    sessions, values = {}, []
    for i, (key, order) in enumerate(zip(keys, rows, strict=True)):
        line = []
        for k in order:
            arm = arms[k]
            line.append(sample(host, fixtures[group][key], arm, bound.get(arm[0]), sessions,
                               i == 0, i+1 == len(keys), agent, previous, errors))
        values.append(line)
    need(not sessions, "release")
    return dict(schedule=list(schedule), values=values)


def comparisons(first, second, import_fee=0):
    pairs = list(zip(first, second, strict=True))
    diffs = [a-b for a, b in pairs]
    return dict(n=len(pairs), ratio=median([b/a for a, b in pairs]), faster=sum(t > 0 for t in diffs),
                saved_ns=sum(diffs), after_import_ns=sum(diffs)-import_fee)


def fixed_costs(total, fees, module):
    def image(key):
        return sum(fees.get(key, {}).values())
    def binding(key):
        return image(key)-fees.get(key, {}).get("build", 0)
    hia = total["hia"]["agent"]["action"]
    result = {}
    for c in ENGINES[1:]:
        delta = total[c]["agent"]["action"]-hia
        result[c] = dict(warm=delta, ready_images=delta+binding(c)-binding("hia"),
                         cold_both=delta+image(c)-image("hia"),
                         cold_hia_only=delta-image("hia")-module,
                         display=total[c]["agent"]["display"]-total["hia"]["agent"]["display"])
    return result


def intake_pass(row):
    return row["ratio"] < .95 and row["faster"] >= 28 and row["after_import_ns"] > 0


def summarize_main(rows, costs, module):
    stages, effects = {}, {}
    for engine in ENGINES:
        stages[engine], effects[engine] = {}, {}
        for mode in MODES:
            key = engine, mode
            stages[engine][mode] = dict(sum((Counter(v[key]) for v in rows), Counter()))
        for phase in ("admit", "action"):
            times = [[v[engine, m][phase] for v in rows] for m in MODES]
            effects[engine][phase] = comparisons(*times, import_fee=module if phase == "action" else 0)
    passed = all(intake_pass(row) for item in effects.values() for row in item.values())
    return dict(stages=stages, policy=effects, all_engines=passed,
                matched_ns=fixed_costs(stages, costs, module))


def summarize_fallback(rows, module, previous):
    def times(mode):
        return [v["hia", mode]["action"] for v in rows]
    original, old, agent = map(times, ("original", "previous", "agent"))
    return dict(old=comparisons(original, old, previous),
                agent=comparisons(original, agent, module),
                agent_over_old=comparisons(old, agent, module-previous))


def score(report, check):
    seed = report["seed"]
    need(all(wire(report[k]) == wire(v) for k, v in identity(seed, check).items()), "settings")
    for name in ("before", "after"):
        h = report[name]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "host")
    fees = report["costs"]
    need(set(fees) == set(BUILD) and all(set(item) == {"build", "bind", "close"} and
         all(type(v) is int and 0 < v < 2**52 for v in item.values()) for item in fees.values()), "fees")
    imports = report["import_ns"]
    need(set(imports) == {"agent", "previous"} and all(type(x) is int and x > 0 for x in imports.values()),
         "module import costs")
    calls = moves = total = 0
    collected = {g: [] for g in ("medium", "large", *check.SCENARIOS)}
    for block, wanted in zip(report["blocks"], schedules(seed, check.SCENARIOS), strict=True):
        need(block["schedule"] == list(wanted), "balanced order")
        group, _, keys, rows = wanted
        arms = MAIN if group == "main" else FALLBACK
        for name, seq, line in zip(keys, rows, block["values"], strict=True):
            received = {}
            entry = report["examples"][group][name]
            for index, (reason, route, moved, elapsed, split) in zip(seq, line, strict=True):
                engine, mode = arms[index]
                decision = entry["decision"] if mode == "agent" else mode
                attempt = entry["attempt"] if mode == "agent" else mode == "previous"
                need(reason == decision and route == ("python" if engine == "python" else entry["route"]),
                     "same selection")
                fields = dict(zip(PHASES, split, strict=True))
                need(type(elapsed) is int and elapsed == sum(split[:-1]) and
                     all(type(t) is int and 0 <= t < 2**52 for t in split) and fields["admit"] > 0 and
                     (fields["install"] > 0) == (fields["restore"] > 0) == attempt and
                     fields["child"] <= fields["display"] and (fields["child"] > 0) == (route == "child")
                     and type(moved) is int and moved in (0, 1), "intervals")
                fields["action"] = elapsed
                received[engine, mode] = fields
                total += elapsed
                moves += moved
                calls += 1
            bucket = name.partition("_")[0] if group == "main" else group
            collected[bucket].append(received)
    billed = total+sum(imports.values())+sum(sum(item.values()) for item in fees.values())
    need(calls == 3080 and billed <= report["experiment_ns"], "samples and charges")
    primary = {band: summarize_main(collected[band], fees, imports["agent"]) for band in plan.PRIMARY}
    fallback = {g: summarize_fallback(collected[g], imports["agent"], imports["previous"])
                for g in check.SCENARIOS}
    compact = all(fallback[g]["agent"]["ratio"] < .95 and fallback[g]["agent"]["after_import_ns"] > 0
                  for g in ("old_spaces", "spaces", "framed"))
    cut = all(fallback[g]["agent"]["ratio"] <= 1.05 and fallback[g]["agent_over_old"]["ratio"] < .95
              and fallback[g]["agent_over_old"]["after_import_ns"] > 0 for g in ("old_cut", "cut"))
    matched = {field: moves == 0 and all(primary[g]["matched_ns"][c][field] > 0
               for g in plan.PRIMARY for c in ENGINES[1:-1])
               for field in ("display", "warm", "ready_images", "cold_both", "cold_hia_only")}
    return dict(seed=seed, calls=calls, cpu_changes=moves, action_ns=total, primary=primary,
                policy_pass=moves == 0 and all(item["all_engines"] for item in primary.values()),
                fallback=fallback, spaces_pass=moves == 0 and compact, cut_pass=moves == 0 and cut,
                cross_engine=matched, costs=fees, import_ns=imports, experiment_ns=report["experiment_ns"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    start = ns()
    for key, pin in PINS.items():
        need(p.oid((HERE/key).read_bytes()) == pin, key)
    need("pretty_intake_agent" not in sys.modules and "pretty_preflight" not in sys.modules, "fresh modules")
    t = ns()
    import pretty_intake_agent as agent
    b = ns()
    import pretty_preflight as previous
    imports = dict(agent=b-t, previous=ns()-b)
    import check_pretty_intake as check
    raw = (HERE/"pretty-intake-qualified.json").read_bytes()
    proof = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(proof)+b"\n" == raw and
         all(wire(proof[k]) == wire(v) for k, v in check.identity().items()), "qualification")
    vector, bins = plan.receipt(opts)
    with TemporaryDirectory(prefix="pretty-intake-") as directory, ExitStack() as lifetime:
        work = Path(directory)
        cases, info, selection = check.examples(opts.repo, host, work, vector)
        need(selection == proof["selection"] and digest(wire(info)) == proof["input_sha256"] and
             check.images(vector) == proof["images"], "new cohorts and previous images")
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw and info == report["examples"] and
                 report["images"] == proof["images"], "fixtures")
            result = score(report, check)
            need(wire(report["score"]) == wire(result), "independent accounting replay")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = identity(opts.seed, check)
        report.update(import_ns=imports, images=proof["images"], examples=info, before=prior.host())
        bound, fees, stacks = {}, {}, {}
        compiler = opts.compiler.resolve(strict=True)
        for key in report["build_order"]:
            t = ns()
            image, _ = check.build(key, compiler, bins, work)
            b = ns()
            stacks[key] = lifetime.enter_context(ExitStack())
            bound[key], _ = ctl.bind(image, work, stacks[key], proof["images"][key])
            fees[key] = dict(build=b-t, bind=ns()-b)
            del image
        report["blocks"] = [panel(host, bound, cases, order, agent, previous, check.session)
                            for order in schedules(opts.seed, check.SCENARIOS)]
        for key in reversed(report["build_order"]):
            t = ns()
            stacks[key].close()
            fees[key]["close"] = ns()-t
        report.update(after=prior.host(), costs=fees)
    report["experiment_ns"] = ns()-start
    report["score"] = score(report, check)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
