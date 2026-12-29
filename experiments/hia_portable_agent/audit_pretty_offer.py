"""Reconstruct choices and complete wall charges without importing or running the products."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
QUALIFIED = "4fea8b09366bb7065c1bd7a2000956c19c017922cc8055784add21f857fcdc63"
PROFILE = "c7bf433ab94c0d9d7e9e476fe1acaa385e00cdf7f40739e6ee158d673f17ceee"
TIMING = "e75fd7263d6867ed7fbc2ff4a73fa6660ce3fac3"
ORDER = ("medium_source", "large_source", "medium_resident", "large_resident", "large_hia_only",
         "large_repeat", "large_native", "large_unknown", "large_short", "stress")
BUILD = ["gxx", "hia", "rustc", "clangxx", "gxx_simd", "rustc_simd", "clangxx_simd"]
STAGES = ("setup", "read", "decision", "install", "admit", "restore", "display", "release", "child")


def check(cond, note):
    if not cond:
        raise ValueError(note)


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read(name):
    raw = (HERE/name).read_bytes()
    item = json.loads(raw)
    check(wire(item)+b"\n" == raw, "canonical record")
    return item, sha256(raw).hexdigest()


def positive(t, zero=False):
    check(type(t) is int and int(not zero) <= t < 2**52, "clock")
    return t


def prices(fees):
    check(set(fees) == {"build", "bind", "close"}, "three charges")
    return sum(positive(t) for t in fees.values())


def reconstruct(name, profile, case):
    size, length, changed, initial, state, actual = case
    if changed is None:
        return dict(authority=False, decision="keep", reason="unknown_workload", target=None)
    choices = ["hia"] if name == "large_hia_only" else profile["engines"]
    options = []
    for key in choices:
        if initial == key:
            continue
        prep = profile["maximum_setup_ns"][key] if state == "source" else 0
        credit = profile["credit_ns"][size][initial][key]
        spare = max(2_000_000, -(-prep//8))
        gain = changed*credit-prep
        options.append(dict(target=key, eligible=gain > spare, per_change_ns=credit, setup_ns=prep,
                            reserve_ns=spare, projected_ns=gain))
    selected = max((o for o in options if o["eligible"]), key=lambda o: o["projected_ns"], default=None)
    return dict(incumbent=initial, profile=PROFILE, authority=False, options=options,
                target=selected and selected["target"], decision="switch" if selected else "keep",
                reason="projected_gain" if selected else "insufficient_gain")


def one(row, labels, proof, product, cold, advised):
    check(row["engine"] == product and type(row["moved"]) is int and row["moved"] in (0, 1), "engine")
    fees = prices(row["fees"]) if cold else 0
    choice = positive(row["decision_ns"], True)
    check((choice > 0) == advised and bool(row["fees"]) == cold, "billing obligations")
    stages, moves, changes = Counter(), row["moved"], 0
    last = None
    for label, sample in zip(labels, row["values"], strict=True):
        why, route, moved, elapsed, split = sample
        digest = proof["selection"]["fixtures"][label]["compact"]
        missed = digest != last
        last = digest
        changes += missed
        expected = "equal" if not missed else "python" if product == "python" else "child"
        check(why == proof["routes"][label] == "compact_object" and route == expected and
              type(moved) is int and moved in (0, 1), "selection and display")
        parts = {k: positive(v, True) for k, v in zip(STAGES, split, strict=True)}
        check(min(split[2:6]) > 0 and sum(split[:8]) == positive(elapsed) and
              split[8] <= split[6] and (split[8] > 0) == (expected == "child"), "stages")
        stages.update(parts)
        stages["action"] += elapsed
        moves += moved
    subtotal = stages["action"]+fees+choice
    full = positive(row["wall_ns"])
    check(changes == row["changes"] and full >= subtotal, "observed changes and overhead")
    return dict(stages=dict(stages), calls=len(labels), changes=changes, product=product,
                cpu_changes=moves, decision_ns=choice, setup_ns=fees, measured_ns=subtotal,
                wall_ns=full, outside_ns=full-subtotal)


def replay(seed, proof, profile, driver):
    raw, receipt = read(f"pretty-offer-{seed}.json")
    scored, summary = read(f"pretty-offer-{seed}.score.json")
    check(raw["schema"] == "hepta.hia.pretty-offer.session.v1" and raw["seed"] == seed and
          raw["driver"] == driver and raw["trial"] == QUALIFIED and raw["profile"] == PROFILE and
          raw["phases"] == list(STAGES) and raw["training_ns"] == profile["experiments_ns"] and
          raw["clock"] == "CLOCK_MONOTONIC_RAW" and len(raw["blocks"]) == 20, "record")
    check(raw["build_order"] == (BUILD if seed == 722101 else BUILD[::-1]) and
          set(raw["resident_fees"]) == set(BUILD), "resident products")
    for name in ("before", "after"):
        endpoint = raw[name]
        check(endpoint["processor"] == 1 and endpoint["affinity"] == profile["affinity"] and
              endpoint["model"] == profile["model"], "CPU")
    resident = {k: prices(v) for k, v in raw["resident_fees"].items()}
    rebuilding, module = positive(raw["rebuild_ns"]), positive(raw["import_ns"])
    preparation = sum(resident.values())+rebuilding
    wall = preparation+module
    rng = random.Random(seed)
    names = list(ORDER)
    rng.shuffle(names)
    sessions, totals = {}, {}
    valid, swaps, calls, moves = Counter(), [], 0, 0
    for j, name in enumerate(names):
        case, decision = proof["cases"][name], proof["decisions"][name]
        size, length, changed, initial, state, actual = case
        target = decision["target"]
        check(wire(reconstruct(name, profile, case)) == wire(decision), "reconstructed forecast")
        check((changed is not None and changed > actual) == (name == "stress"), "risk isolation")
        pool = [f"{size}_{i:02}" for i in range(10)]
        rng.shuffle(pool)
        labels = (pool*7)[:length] if actual == length else [pool[0]]*length
        order = ["incumbent", "advised"]
        rng.shuffle(order)
        sessions[name] = []
        sums = Counter()
        for k, sequence in enumerate([order, order[::-1]]):
            block = raw["blocks"][2*j+k]
            check(block["schedule"] == dict(case=name, labels=labels, order=sequence), "balanced order")
            arms = {}
            for label, row in zip(sequence, block["measurements"], strict=True):
                advised = label == "advised"
                select = advised and target is not None
                result = one(row, labels, proof, target if select else initial, select and state == "source",
                             advised)
                check(result["changes"] == actual, "misses")
                calls += length
                moves += result["cpu_changes"]
                arms[label] = result
                wall += result["wall_ns"]
            a, b = arms["incumbent"], arms["advised"]
            net = a["wall_ns"]-b["wall_ns"]-module
            direct = net-a["outside_ns"]+b["outside_ns"]
            sessions[name].append(dict(arms=arms, order=sequence, wall_net_ns=net, measured_net_ns=direct))
            sums.update(dict(wall_net_ns=net, measured_net_ns=direct, decision_ns=b["decision_ns"],
                             module_ns=module, setup_ns=b["setup_ns"], incumbent_ns=a["wall_ns"],
                             advised_ns=b["wall_ns"], display_net_ns=a["stages"]["display"]-b["stages"]["display"],
                             admission_net_ns=a["stages"]["admit"]-b["stages"]["admit"]))
        totals[name] = dict(sums, each_positive=min(v["wall_net_ns"] for v in sessions[name]) > 0, target=target)
        if name != "stress":
            valid.update(sums)
            if target:
                swaps.append(totals[name])
    check(wall <= positive(raw["experiment_ns"]) and calls == 2308 and len(swaps) == 4, "session counts")
    after = valid["wall_net_ns"]-preparation
    paid = after-profile["experiments_ns"]
    grade = dict(seed=seed, calls=calls, cpu_changes=moves, sessions=sessions, totals=totals, valid=dict(valid),
                 resident_ns=resident, profile_rebuild_ns=rebuilding, import_ns=module,
                 after_preparation_ns=after, after_training_ns=paid, experiment_ns=raw["experiment_ns"],
                 measured_wall_ns=wall, primary_pass=not moves and valid["wall_net_ns"] > 0 and
                 all(v["each_positive"] for v in swaps),
                 aggregate_switch_pass=not moves and min(v["wall_net_ns"] for v in swaps) > 0,
                 preparation_pass=not moves and after > 0, training_pass=not moves and paid > 0)
    check(wire(grade) == wire(raw["score"]) == wire(scored), "all score fields")
    return dict(raw=receipt, score=summary, calls=calls, cpu_changes=moves, primary_pass=grade["primary_pass"],
                valid_ns=valid["wall_net_ns"], after_preparation_ns=after, after_training_ns=paid,
                stress_ns=totals["stress"]["wall_net_ns"])


def main():
    proof, a = read("pretty-offer-qualified.json")
    profile, b = read("pretty-engine-profile.json")
    src = (HERE/"time_pretty_offer.py").read_bytes()
    check(a == QUALIFIED and b == PROFILE and
          sha1(b"blob "+str(len(src)).encode()+b"\0"+src).hexdigest() == TIMING, "frozen inputs")
    runs = {str(seed): replay(seed, proof, profile, sha256(src).hexdigest()) for seed in (722101, 722102)}
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-offer.audit.v1", runs=runs,
        scope="Recorded advice, orders, stages and costs. No execution. Rebuild profile separately."))+b"\n")


if __name__ == "__main__":
    main()
