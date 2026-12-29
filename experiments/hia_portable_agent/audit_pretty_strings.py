"""Portable independent reconstruction of all string-token timing and threshold fields."""
from collections import Counter
from hashlib import sha1, sha256
from itertools import permutations
import json
import random
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
QUALIFIED = "3a499b243dbae37edac13fb2910a765b4090560e8c5f98da3e2cae621fa02954"
TIMING = "36ce1b0df9fe62e0c991b98aceb3a30735c8827a"
COLUMNS = ["setup", "read", "decision", "install", "admit", "restore", "display", "release", "child"]
ARMS = ("reference", "prior", "single", "tokens")
ERRORS = ("late", "unpaired", "duplicate", "open", "long_open")


def need(value, label):
    if not value:
        raise ValueError(label)


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load(name):
    data = (HERE/name).read_bytes()
    doc = json.loads(data)
    need(data == wire(doc)+b"\n", "canonical "+name)
    return doc, sha256(data).hexdigest()


def compare(x, y, fee):
    deltas = [a-b for a, b in zip(x, y, strict=True)]
    return dict(faster=sum(k > 0 for k in deltas), n=len(x), saved_ns=sum(deltas),
                after_import_ns=sum(deltas)-fee, ratio=median(b/a for a, b in zip(x, y)))


def audit(seed, driver, proof):
    report, raw = load(f"pretty-strings-{seed}.json")
    score, summary = load(f"pretty-strings-{seed}.score.json")
    need(report["seed"] == seed and report["qualified"] == QUALIFIED and report["driver"] == driver and
         report["phases"] == COLUMNS and report["arms"] == list(ARMS) and report["groups"] == proof["groups"]
         and sha256(wire(report["inputs"])).hexdigest() == proof["inputs"] and
         wire(report["score"]) == wire(score), "identities")
    for phase in ("before", "after"):
        need(report[phase]["processor"] == 1 and report[phase]["affinity"] == [1], "CPU")
    headers, orders, samples = set(), {}, {key: [] for key in proof["groups"]}
    costs = report["costs"]
    need(set(costs) == {"build", "bind", "close", "selector", "scanner", "tokens"} and
         all(type(t) is int and t > 0 for t in costs.values()), "setup")
    count = total = moves = 0
    followup = {}
    rng = random.Random(seed)
    layout = []
    sequence = sorted(report["inputs"])
    rng.shuffle(sequence)
    for key in sequence:
        names = sorted(report["inputs"][key])
        rng.shuffle(names)
        square = []
        for _ in names:
            options = list(range(4))
            rng.shuffle(options)
            rows = [[options[k], options[(k+1) % 4], options[(k-1) % 4], options[(k+2) % 4]] for k in range(4)]
            rng.shuffle(rows)
            square.append(rows)
        for turn in range(4):
            layout.append([key, turn, names, [v[turn] for v in square]])
    for block, intended in zip(report["blocks"], layout, strict=True):
        need(block["schedule"] == intended, "schedule reconstruction")
        group, turn, labels, sequences = block["schedule"]
        need((group, turn) not in headers and 0 <= turn < 4 and
             sorted(labels) == sorted(report["inputs"][group]), "unique schedule")
        headers.add((group, turn))
        for label, seq, row in zip(labels, sequences, block["samples"], strict=True):
            orders.setdefault((group, label), []).append(tuple(seq))
            info = report["inputs"][group][label]
            need(info["reason"] == "compact_object" and bool(info["refusal"]) == (group in ERRORS) and
                 bool(info["output"]) != (group in ERRORS) and
                 info["diagnostic"][0] == ("ValueError" if group in ERRORS else "ok"), "diagnostic")
            fixture = proof["selection"]["fixtures"][label]
            if group not in ERRORS:
                need(info["output"] == fixture["output"], "unchanged output")
                if group != "escaped":
                    need(info["payload"] == fixture["compact"], "original wire")
            times = {}
            for k, (reason, route, moved, duration, split) in zip(seq, row, strict=True):
                active = k != 0
                item = dict(zip(COLUMNS, split, strict=True))
                need((item["install"] > 0) == (item["restore"] > 0) == active and
                     item["child"] <= item["display"] and (item["child"] > 0) == (route == "child") and
                     reason == (info["reason"] if k else "original") and
                     route == ("refused" if info["refusal"] else "child") and
                     type(moved) is int and moved in (0, 1) and
                     all(type(t) is int and t >= 0 for t in split) and
                     type(duration) is int and sum(split[:-1]) == duration, "actions")
                item["action"] = duration
                times[ARMS[k]] = item
                count += 1
                total += duration
                moves += moved
            samples[group].append(times)
            if group in ("medium", "large"):
                candidate = times["tokens"]["action"]
                values = followup.setdefault(label, {"prior": [], "single": []})
                for name, receipts in values.items():
                    receipts.append(candidate/times[name]["action"])
    need(len(headers) == 32 and len(orders) == 140, "all groups")
    for rows in orders.values():
        cols = list(zip(*rows, strict=True))
        need(len(rows) == len(cols) == 4 and all(sorted(x) == list(range(4)) for x in rows+cols),
             "Latin square")
        adj = [pair for x in rows for pair in zip(x, x[1:])]
        need(sorted(adj) == list(permutations(range(4), 2)), "adjacent pairs")
    need(count == 2240 and total+sum(costs.values()) <= report["experiment_ns"], "observations")
    results = {}
    for group, rows in samples.items():
        stages = {}
        for arm in ARMS:
            totals = Counter()
            for row in rows:
                totals.update(row[arm])
            stages[arm] = totals
        ledger = dict(stages=stages)
        for part in ("admit", "action"):
            reference, prior, single, tokens = [[row[k][part] for row in rows] for k in ARMS]
            a, b, c = (costs["selector"], costs["scanner"], costs["tokens"]) if part == "action" else (0, 0, 0)
            ledger[part] = dict(vs_reference=compare(reference, tokens, a+b+c),
                                vs_prior=compare(prior, tokens, b+c),
                                vs_single=compare(single, tokens, c))
        results[group] = ledger
    def beats(g, arm, margin):
        result = results[g]["action"][arm]
        return result["ratio"] < margin and result["after_import_ns"] > 0 and 3*result["faster"] >= 2*result["n"]
    def passes(g):
        return beats(g, "vs_prior", .90) and beats(g, "vs_reference", .95)
    clean = ("medium", "large")
    gain = all(beats(g, "vs_reference", .95) and beats(g, "vs_single", .975) for g in clean)
    within = all(results[g]["action"]["vs_prior"]["ratio"] <= 1.05 for g in clean)
    expected = dict(seed=seed, costs=costs, cpu_changes=moves, calls=count, totals_ns=total, groups=results,
                    experiment_ns=report["experiment_ns"], late_pass=not moves and passes("late"),
                    errors_pass=not moves and all(passes(g) for g in ERRORS),
                    clean_gain=not moves and gain, within_five=not moves and within,
                    primary_pass=not moves and gain and within and passes("late"),
                    errors_within_five=not moves and all(results[g]["action"]["vs_single"]["ratio"] <= 1.05 for g in ERRORS))
    need(wire(expected) == wire(score), "complete recomputation")
    exploratory = {k: {ref: median(row) for ref, row in pairs.items()} for k, pairs in followup.items()}
    return dict(raw=raw, score=summary, recorded_ns=total, calls=count, late=expected["late_pass"],
                exploratory_by_file=exploratory, cpu_changes=moves,
                errors_passed=sum(passes(g) for g in ERRORS), gain=gain, within_five=within,
                primary=expected["primary_pass"], errors_within_five=expected["errors_within_five"])


def main():
    proof, pin = load("pretty-strings-qualified.json")
    payload = (HERE/"time_pretty_strings.py").read_bytes()
    need(pin == QUALIFIED and sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest() == TIMING,
         "inputs")
    runs = {str(seed): audit(seed, sha256(payload).hexdigest(), proof) for seed in (722201, 722202)}
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-strings.audit.v1", runs=runs,
        scope="Independent check of the frozen observations. No resampling or execution of products."))+b"\n")


if __name__ == "__main__":
    main()
