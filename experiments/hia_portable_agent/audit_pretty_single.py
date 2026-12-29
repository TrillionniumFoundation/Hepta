"""Portable independent reconstruction of all single-pass timing and threshold fields."""
from collections import Counter
from hashlib import sha1, sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
QUALIFIED = "4c74c6d8a66a08cea6924ef4f857c19c7410f8ddf9c16c37723389fbacc45996"
TIMING = "ad0bf3bd4dee04c97c5c63cb508d7800f137f61e"
COLUMNS = ["setup", "read", "decision", "install", "admit", "restore", "display", "release", "child"]
ARMS = ("reference", "prior", "single")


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
    report, raw = load(f"pretty-single-{seed}.json")
    score, summary = load(f"pretty-single-{seed}.score.json")
    need(report["seed"] == seed and report["qualified"] == QUALIFIED and report["driver"] == driver and
         report["phases"] == COLUMNS and report["arms"] == list(ARMS) and report["groups"] == proof["groups"]
         and sha256(wire(report["inputs"])).hexdigest() == proof["input_sha256"] and
         wire(report["score"]) == wire(score), "identities")
    for phase in ("before", "after"):
        need(report[phase]["processor"] == 1 and report[phase]["affinity"] == [1], "CPU")
    headers, orders, samples = set(), {}, {key: [] for key in proof["groups"]}
    costs = report["costs"]
    need(set(costs) == {"build", "bind", "close", "selector", "scanner"} and
         all(type(t) is int and t > 0 for t in costs.values()), "setup")
    count = total = 0
    for block in report["blocks"]:
        group, turn, labels, sequences = block["schedule"]
        need((group, turn) not in headers and 0 <= turn < 6 and
             sorted(labels) == sorted(report["inputs"][group]), "unique schedule")
        headers.add((group, turn))
        for label, seq, row in zip(labels, sequences, block["samples"], strict=True):
            orders.setdefault((group, label), []).append(tuple(seq))
            info = report["inputs"][group][label]
            if group in proof["errors"] or group == "late":
                need(info["attempt"] and info["diagnostic"][0] in ("ValueError", "OverflowError")
                     and info["refusal"], "late diagnostic")
            times = {}
            for k, (reason, route, moved, duration, split) in zip(seq, row, strict=True):
                active = k != 0 and info["attempt"]
                item = dict(zip(COLUMNS, split, strict=True))
                need((item["install"] > 0) == (item["restore"] > 0) == active and
                     item["child"] <= item["display"] and (item["child"] > 0) == (route == "child") and
                     reason == (info["reason"] if k else "original") and
                     route == ("refused" if info["refusal"] else "child") and moved == 0 and
                     all(type(t) is int and t >= 0 for t in split) and
                     type(duration) is int and sum(split[:-1]) == duration, "actions")
                item["action"] = duration
                times[ARMS[k]] = item
                count += 1
                total += duration
            samples[group].append(times)
    need(len(headers) == 108 and len(orders) == 280 and
         all(sorted(v) == list(permutations(range(3))) for v in orders.values()), "all permutations")
    need(count == 5040 and total+sum(costs.values()) <= report["experiment_ns"], "observations")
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
            reference, prior, single = [[row[k][part] for row in rows] for k in ARMS]
            a, b = (costs["selector"], costs["scanner"]) if part == "action" else (0, 0)
            ledger[part] = dict(vs_reference=compare(reference, single, a+b),
                                vs_prior=compare(prior, single, b),
                                prior_vs_reference=compare(reference, prior, a))
        results[group] = ledger
    def beats(g, arm, margin):
        result = results[g]["action"][arm]
        return result["ratio"] < margin and result["after_import_ns"] > 0 and result["faster"] >= 2*result["n"]//3
    def passes(g):
        return beats(g, "vs_prior", .90) and beats(g, "vs_reference", .95)
    clean = ("medium", "large")
    expected = dict(seed=seed, costs=costs, cpu_changes=0, calls=count, totals_ns=total, groups=results,
                    experiment_ns=report["experiment_ns"], late_pass=passes("late"),
                    new_errors_pass=all(passes(g) for g in proof["errors"]),
                    clean_gain=all(beats(g, "vs_reference", .95) for g in clean),
                    within_five=all(results[g]["action"]["vs_prior"]["ratio"] <= 1.05 for g in clean))
    need(wire(expected) == wire(score), "complete recomputation")
    return dict(raw=raw, score=summary, recorded_ns=total, calls=count, late=passes("late"),
                errors_passed=sum(passes(g) for g in proof["errors"]), gain=expected["clean_gain"],
                within_five=expected["within_five"])


def main():
    proof, pin = load("pretty-single-qualified.json")
    payload = (HERE/"time_pretty_single.py").read_bytes()
    need(pin == QUALIFIED and sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest() == TIMING,
         "inputs")
    runs = {str(seed): audit(seed, sha256(payload).hexdigest(), proof) for seed in (722001, 722002)}
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-single.audit.v1", runs=runs,
        scope="Independent check of the frozen observations. No resampling or execution of products."))+b"\n")


if __name__ == "__main__":
    main()
