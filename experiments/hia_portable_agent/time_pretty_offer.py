"""Paired sessions on a fourth intake cohort, with fixed, independently trained display advice."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_pretty_intake as base
from time_pretty_intake import profile, ctl, pd, plan, p, prior, ns, CPU, need, wire, digest

SCHEMA = "hepta.hia.pretty-offer.session.v1"
SEEDS = (722101, 722102)
QUALIFIED = "4fea8b09366bb7065c1bd7a2000956c19c017922cc8055784add21f857fcdc63"
PINS = {"check_pretty_offer.py": "7ce4179e2faf632dfd0b23726ed3b3d042b5c396",
        "audit_pretty_intake.py": "7232ad5d4297fe017514b104e369cc758bf63ee5",
        "time_pretty_intake.py": "55123bb26edd7a4c5c33764f0a09ef8094ae30c3"}
COSTS = ("build", "bind", "close")
SWITCH = {"medium_resident": "clangxx", "large_resident": "gxx_simd", "large_source": "clangxx",
          "large_hia_only": "hia", "stress": "clangxx"}


def identity(seed, study, data):
    need(type(seed) is int and seed in SEEDS, "timing seed")
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), sources=PINS,
                trial=QUALIFIED, profile=study.offer.PROFILE, training_ns=data["experiments_ns"],
                phases=list(base.PHASES), clock="CLOCK_MONOTONIC_RAW",
                build_order=list(base.BUILD if seed == SEEDS[0] else reversed(base.BUILD)),
                scope="Prequalified local advice only. Cold builds do not reuse products, but page caches "
                      "are not flushed. Full wall includes instrumentation. Parent Python startup, offline "
                      "qualification, model and deployment costs and terminal writes are not measured.")


def schedules(seed, study):
    rng = random.Random(seed)
    cases = list(study.REQUESTS)
    rng.shuffle(cases)
    for name in cases:
        band, length, _, _, _, changes = study.REQUESTS[name]
        pool = plan.NEW[band][:]
        rng.shuffle(pool)
        labels = [pool[i % len(pool) if changes == length else 0] for i in range(length)]
        order = ["incumbent", "advised"]
        rng.shuffle(order)
        for sequence in (order, order[::-1]):
            yield dict(case=name, labels=labels, order=sequence)


def bind(key, env, directory, stack):
    t = ns()
    raw, _ = env.study.check.build(key, env.compiler, env.bins, directory)
    b = ns()
    child, _ = ctl.bind(raw, directory, stack, env.data["images"][key])
    del raw
    return child, dict(build=b-t, bind=ns()-b)


def run_arm(name, labels, arm, env, resident):
    study, proof = env.study, env.proof
    incumbent = study.REQUESTS[name][3]
    engine = incumbent
    selection = changes = 0
    startup = {}
    values, states = [], {}
    cpu = CPU()
    start = ns()
    cold = False
    if arm == "advised":
        # Charge the context construction, request, checked profile and response serializations.
        # Available product identities are registry metadata, not observations of the held-out input.
        context = json.loads(wire(study.request(name, study.offer.context, env.data)))
        verdict = json.loads(wire(study.offer.decide(context)))
        need(verdict == proof["decisions"][name] and not verdict["authority"], "qualified advice")
        if verdict["target"]:
            engine = verdict["target"]
            cold = context["available"][engine]["state"] == "source"
        del verdict, context
        selection = ns()-start
    with ExitStack() as lifetime:
        if cold:
            folder = Path(lifetime.enter_context(TemporaryDirectory(dir=env.work)))
            child, startup = bind(engine, env, folder, lifetime)
        else:
            child = resident.get(engine)
        need((child is None) == (engine == "python"), "available product")
        for i, key in enumerate(labels):
            row = base.sample(env.host, env.cases[key], (engine, "agent"), child, states,
                              i == 0, i+1 == len(labels), env.policy, None, study.check.session)
            changes += int(row[1] != "equal")
            values.append(row)
        need(not states, "released cache")
        if cold:
            close = ns()
    stop = ns()
    if cold:
        startup["close"] = stop-close
    return dict(engine=engine, decision_ns=selection, fees=startup, values=values,
                changes=changes, wall_ns=stop-start, moved=int(cpu != 1 or CPU() != 1))


def trial(env, report):
    resident, stacks, fees = {}, {}, {}
    with ExitStack() as lifetime:
        for key in report["build_order"]:
            stacks[key] = lifetime.enter_context(ExitStack())
            resident[key], fees[key] = bind(key, env, env.work, stacks[key])
        report["blocks"] = []
        for order in schedules(report["seed"], env.study):
            rows = [run_arm(order["case"], order["labels"], arm, env, resident) for arm in order["order"]]
            report["blocks"].append(dict(schedule=order, measurements=rows))
        for key in reversed(report["build_order"]):
            t = ns()
            stacks[key].close()
            fees[key]["close"] = ns()-t
    report["resident_fees"] = fees


def clock(value, positive=False):
    return type(value) is int and int(positive) <= value < 2**52


def price(fees):
    need(set(fees) == set(COSTS) and all(clock(v, True) for v in fees.values()), "build and close")
    return sum(fees.values())


def charge(row, schedule, arm, env):
    name, labels = schedule["case"], schedule["labels"]
    band, calls, guaranteed, current, state, realized = env.study.REQUESTS[name]
    advised = arm == "advised"
    target = SWITCH.get(name) if advised else None
    engine = target or current
    cold = target and state == "source"
    need(engine == row["engine"] and (bool(cold) == bool(row["fees"])), "engine and source charge")
    setup = price(row["fees"]) if cold else 0
    select = row["decision_ns"]
    need(clock(select) and (select > 0) == advised and clock(row["wall_ns"], True), "billing")
    need(clock(row["moved"]) and row["moved"] <= 1, "session CPU")
    stages, moves, changes = Counter(), row["moved"], 0
    for i, (key, sample) in enumerate(zip(labels, row["values"], strict=True)):
        reason, route, moved, duration, split = sample
        changed = not i or key != labels[i-1]
        expected = ("python" if engine == "python" else "child") if changed else "equal"
        need(reason == env.proof["routes"][key] == "compact_object" and route == expected, "render path")
        parts = dict(zip(base.PHASES, split, strict=True))
        need(all(clock(x) for x in split) and clock(duration, True) and duration == sum(split[:-1]) and
             min(parts[k] for k in ("decision", "install", "restore", "admit")) > 0 and
             (parts["child"] > 0) == (route == "child") and parts["child"] <= parts["display"] and
             clock(moved) and moved <= 1, "action clock")
        stages.update(parts)
        stages["action"] += duration
        moves += moved
        changes += changed
    need(changes == realized == row["changes"] and len(labels) == calls, "cache misses")
    need((name == "stress") == (guaranteed is not None and changes < guaranteed), "workload contract")
    observed = stages["action"]+setup+select
    need(observed <= row["wall_ns"], "complete wall")
    return dict(product=engine, calls=calls, changes=changes, stages=dict(stages), setup_ns=setup,
                decision_ns=select, measured_ns=observed, wall_ns=row["wall_ns"],
                outside_ns=row["wall_ns"]-observed, cpu_changes=moves)


def score(report, env):
    expected = identity(report["seed"], env.study, env.data)
    need(all(wire(report[k]) == wire(v) for k, v in expected.items()), "report identity")
    for key in ("before", "after"):
        h = report[key]
        need(h["processor"] == 1 and h["affinity"] == [1] and h["model"] == env.data["model"], "host")
    costs = report["resident_fees"]
    need(set(costs) == set(base.BUILD), "all resident products")
    fees = {key: price(v) for key, v in costs.items()}
    rebuild, module = report["rebuild_ns"], report["import_ns"]
    need(clock(module, True) and clock(rebuild, True), "profile and module")
    actual = sum(fees.values())+rebuild+module
    sessions = {key: [] for key in env.study.REQUESTS}
    moves = calls = 0
    for block, schedule in zip(report["blocks"], schedules(report["seed"], env.study), strict=True):
        need(schedule == block["schedule"], "declared order")
        name = schedule["case"]
        arms = {}
        for arm, raw in zip(schedule["order"], block["measurements"], strict=True):
            row = charge(raw, schedule, arm, env)
            actual += row["wall_ns"]
            calls += row["calls"]
            moves += row["cpu_changes"]
            arms[arm] = row
        a, b = arms["incumbent"], arms["advised"]
        full = a["wall_ns"]-b["wall_ns"]-module
        measured = a["measured_ns"]-b["measured_ns"]-module
        sessions[name].append(dict(order=schedule["order"], wall_net_ns=full, measured_net_ns=measured,
                                   arms=arms))
    need(clock(report["experiment_ns"], True) and actual <= report["experiment_ns"] and calls == 2308,
         "session totals")
    totals, valid = {}, Counter()
    for name, rows in sessions.items():
        need(len(rows) == 2 and rows[0]["order"] == rows[1]["order"][::-1], "both orientations")
        one = Counter()
        for item in rows:
            a, b = (item["arms"][key] for key in ("incumbent", "advised"))
            one.update(dict(wall_net_ns=item["wall_net_ns"], measured_net_ns=item["measured_net_ns"],
                            decision_ns=b["decision_ns"], module_ns=module, setup_ns=b["setup_ns"],
                            incumbent_ns=a["wall_ns"], advised_ns=b["wall_ns"],
                            display_net_ns=a["stages"]["display"]-b["stages"]["display"],
                            admission_net_ns=a["stages"]["admit"]-b["stages"]["admit"]))
        if name != "stress":
            valid.update(one)
        totals[name] = dict(one, target=SWITCH.get(name),
                            each_positive=all(row["wall_net_ns"] > 0 for row in rows))
    after_preparation = valid["wall_net_ns"]-sum(fees.values())-rebuild
    after_training = after_preparation-report["training_ns"]
    switched = [row for name, row in totals.items() if name in SWITCH and name != "stress"]
    clean = moves == 0
    return dict(seed=report["seed"], calls=calls, cpu_changes=moves, sessions=sessions, totals=totals,
                valid=dict(valid), resident_ns=fees, profile_rebuild_ns=rebuild, import_ns=module,
                after_preparation_ns=after_preparation, after_training_ns=after_training,
                experiment_ns=report["experiment_ns"], measured_wall_ns=actual,
                primary_pass=clean and valid["wall_net_ns"] > 0 and all(x["each_positive"] for x in switched),
                aggregate_switch_pass=clean and all(x["wall_net_ns"] > 0 for x in switched),
                preparation_pass=clean and after_preparation > 0, training_pass=clean and after_training > 0)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    start = ns()
    for key, value in PINS.items():
        need(p.oid((HERE/key).read_bytes()) == value, key)
    need("pretty_offer" not in sys.modules, "fresh advisor")
    t = ns()
    import pretty_offer as offer
    module = ns()-t
    import check_pretty_offer as study
    raw = (HERE/"pretty-offer-qualified.json").read_bytes()
    proof, data = json.loads(raw), offer.load()
    need(digest(raw) == QUALIFIED and wire(proof)+b"\n" == raw and
         all(wire(proof[k]) == wire(v) for k, v in study.identity().items()), "qualification")
    for name in study.REQUESTS:
        verdict = offer.decide(study.request(name, offer.context, data))
        need(verdict == proof["decisions"][name] and verdict["target"] == SWITCH.get(name) and
             not verdict["authority"], "locked decisions")
    vector, bins = plan.receipt(opts)
    need(study.check.images(vector) == data["images"], "image identities")
    with TemporaryDirectory(prefix="pretty-offer-") as directory:
        work = Path(directory)
        cases, selection, routes = study.fixtures(opts, host, work, vector)
        need(selection == proof["selection"] and routes == proof["routes"], "held-out data")
        policy = SimpleNamespace(observe=study.agent.observe, choose=study.agent.choose,
                                 installed=study.single.installed)
        examples = {key: (paths["normalize"], "normalize", output, None)
                    for key, (paths, output, _) in cases.items()}
        env = SimpleNamespace(study=study, cases=examples, host=host, proof=proof,
                              data=data, policy=policy, bins=bins, work=work)
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw, "canonical recording")
            result = score(report, env)
            need(wire(result) == wire(report["score"]), "replayed accounting")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        env.compiler = opts.compiler.resolve(strict=True)
        report = identity(opts.seed, study, data)
        report.update(before=prior.host(), import_ns=module)
        t = ns()
        trained = subprocess.check_output([sys.executable, "-IB", HERE/"make_pretty_offer.py"])
        need(trained == wire(data)+b"\n", "rebuild historical profile using both recorded sessions")
        report["rebuild_ns"] = ns()-t
        trial(env, report)
        report["after"] = prior.host()
    report["experiment_ns"] = ns()-start
    report["score"] = score(report, env)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
