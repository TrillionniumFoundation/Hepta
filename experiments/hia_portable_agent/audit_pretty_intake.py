"""Reconstruct intake decisions, balanced positions, paired timings and cross-engine fees."""
from collections import Counter
from hashlib import sha1, sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
QUALIFIED = "e18f304f87de6105ece69e328466b7d93df33b9dcd3f4e45adefb2ab07828a93"
TIMING = "55123bb26edd7a4c5c33764f0a09ef8094ae30c3"
ENGINES = ("hia", "gxx", "clangxx", "rustc", "gxx_simd", "clangxx_simd", "rustc_simd", "python")
MAIN = [(k, m) for k in ENGINES for m in ("original", "agent")]
AUX = [("hia", m) for m in ("original", "previous", "agent")]
COLUMNS = ["setup", "read", "decision", "install", "admit", "restore", "display", "release", "child"]
FIELDS = ("display", "warm", "ready_images", "cold_both", "cold_hia_only")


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


def balance(rows):
    check(len(rows) == 80, "four 20-file panels")
    for i in range(0, 80, 16):
        block = rows[i:i+16]
        positions = Counter((j, v) for seq in block for j, v in enumerate(seq))
        adjacency = Counter((a, b) for seq in block for a, b in zip(seq, seq[1:]))
        check(len(positions) == 256 and len(adjacency) == 240 and
              set(positions.values()) == set(adjacency.values()) == {1}, "even crossover")


def paired(ordinary, trial, fee):
    check(len(ordinary) == len(trial), "pair count")
    deltas = [a-b for a, b in zip(ordinary, trial)]
    return dict(n=len(deltas), ratio=median(b/a for a, b in zip(ordinary, trial)),
                faster=sum(x > 0 for x in deltas), saved_ns=sum(deltas),
                after_import_ns=sum(deltas)-fee)


def tally_main(batch, fees, module):
    stages, policy = {}, {}
    passed = True
    for key in ENGINES:
        stages[key] = {}
        for mode in ("agent", "original"):
            total = Counter()
            for row in batch:
                total.update(row[key, mode])
            stages[key][mode] = +total
        policy[key] = {}
        for field in ("admit", "action"):
            original = [row[key, "original"][field] for row in batch]
            candidate = [row[key, "agent"][field] for row in batch]
            item = paired(original, candidate, module if field == "action" else 0)
            passed &= item["faster"] >= 28 and item["ratio"] < .95 and item["after_import_ns"] > 0
            policy[key][field] = item
    def charge(k, level):
        bill = fees.get(k, {})
        entry = stages[k]["agent"]
        if level == "display":
            return entry["display"]
        if level == "warm":
            return entry["action"]
        if level == "ready_images":
            return entry["action"]+bill.get("bind", 0)+bill.get("close", 0)
        if level == "cold_both":
            return entry["action"]+sum(bill.values())+module
        return entry["action"]+(sum(bill.values())+module if k == "hia" else 0)
    amounts = {key: {field: charge(key, field)-charge("hia", field) for field in FIELDS}
               for key in ENGINES[1:]}
    return dict(policy=policy, stages=stages, matched_ns=amounts, all_engines=passed)


def verify(seed, proof, driver):
    report, raw = read(f"pretty-intake-{seed}.json")
    score, result = read(f"pretty-intake-{seed}.score.json")
    check(seed == report["seed"] and report["driver"] == driver and report["qualified"] == QUALIFIED and
          report["images"] == proof["images"] and report["cases"] == proof["scenarios"] and
          report["phases"] == COLUMNS and wire(report["main"]) == wire(MAIN) and
          wire(report["fallback"]) == wire(AUX) and wire(report["score"]) == wire(score), "identities")
    check(sha256(wire(report["examples"])).hexdigest() == proof["input_sha256"], "decisions")
    for phase in ("before", "after"):
        check(report[phase]["affinity"] == [1] and report[phase]["processor"] == 1, "affinity")
    fees, imports = report["costs"], report["import_ns"]
    check(set(fees) == set(ENGINES[:-1]) and set(imports) == {"agent", "previous"}
          and all(set(bill) == {"build", "bind", "close"} for bill in fees.values()) and
          all(type(t) is int and t > 0 for bill in [*fees.values(), imports] for t in bill.values()), "fees")
    buckets = {k: [] for k in ("medium", "large", *proof["scenarios"])}
    main_orders, fallback_orders, groups = [], {}, set()
    count = total = 0
    for block in report["blocks"]:
        group, cycle, names, schedule = block["schedule"]
        meta = report["examples"][group]
        check(sorted(meta) == sorted(names) and (group, cycle) not in groups, "file coverage")
        groups.add((group, cycle))
        arms = MAIN if group == "main" else AUX
        for key, row, samples in zip(names, schedule, block["values"], strict=True):
            expected = meta[key]
            check(sorted(row) == list(range(len(arms))), "order")
            if group == "main":
                main_orders.append(row)
                check(expected["blob"] == proof["selection"]["fixtures"][key]["blob"], "fresh main")
            else:
                fallback_orders.setdefault((group, key), []).append(tuple(row))
            session = {}
            for idx, (reason, route, moved, duration, split) in zip(row, samples, strict=True):
                engine, policy = arms[idx]
                decision = expected["decision"] if policy == "agent" else policy
                enabled = policy == "previous" or (policy == "agent" and expected["attempt"])
                check(decision == reason and route == ("python" if engine == "python" else expected["route"])
                      and moved == 0 and type(duration) is int and sum(split[:-1]) == duration and
                      all(type(t) is int and t >= 0 for t in split), "selection and action")
                parts = dict(zip(COLUMNS, split, strict=True))
                check((parts["install"] > 0) == (parts["restore"] > 0) == enabled and
                      parts["child"] <= parts["display"] and (parts["child"] > 0) == (route == "child"),
                      "nested child or binding")
                parts["action"] = duration
                session[engine, policy] = parts
                total += duration
                count += 1
            buckets[key.partition("_")[0] if group == "main" else group].append(session)
    balance(main_orders)
    check(len(groups) == 64 and len(fallback_orders) == 100 and
          all(sorted(v) == list(permutations(range(3))) for v in fallback_orders.values()), "all permutations")
    check(count == 3080 and total+sum(imports.values())+sum(sum(x.values()) for x in fees.values()) <=
          report["experiment_ns"], "total charges")
    primary = {g: tally_main(buckets[g], fees, imports["agent"]) for g in ("medium", "large")}
    fallback = {}
    for name in proof["scenarios"]:
        a, b, c = [[row[method]["action"] for row in buckets[name]] for method in AUX]
        check(len(a) == 60, "fallback set")
        fallback[name] = dict(old=paired(a, b, imports["previous"]), agent=paired(a, c, imports["agent"]),
                              agent_over_old=paired(b, c, imports["agent"]-imports["previous"]))
    cuts = all(fallback[g]["agent"]["ratio"] <= 1.05 and fallback[g]["agent_over_old"]["ratio"] < .95
               and fallback[g]["agent_over_old"]["after_import_ns"] > 0 for g in ("cut", "old_cut"))
    spaces = all(fallback[g]["agent"]["ratio"] < .95 and fallback[g]["agent"]["after_import_ns"] > 0
                 for g in ("spaces", "old_spaces", "framed"))
    wins = {name: sum(v["matched_ns"][k][name] > 0 for v in primary.values() for k in ENGINES[1:-1])
            for name in FIELDS}
    policy = all(v["all_engines"] for v in primary.values())
    expected = dict(seed=seed, calls=count, cpu_changes=0, action_ns=total, primary=primary,
                    policy_pass=policy, spaces_pass=spaces, cut_pass=cuts, fallback=fallback,
                    costs=fees, import_ns=imports, experiment_ns=report["experiment_ns"],
                    cross_engine={k: n == 12 for k, n in wins.items()})
    check(wire(expected) == wire(score), "full receipt")
    return dict(raw=raw, score=result, recorded_action_ns=total, positive_of_12=wins,
                agent_all_engines=policy, cut=cuts, spaces=spaces)


def main():
    proof, pin = read("pretty-intake-qualified.json")
    source = (HERE/"time_pretty_intake.py").read_bytes()
    check(pin == QUALIFIED and sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest() == TIMING,
          "receipts")
    runs = {str(s): verify(s, proof, sha256(source).hexdigest()) for s in (721901, 721902)}
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-intake.audit.v1", runs=runs,
        scope="Frozen decisions, clocks, positions, adjacency, permutations and pricing. No regenerated "
              "CLI values or native execution in this audit."))+b"\n")


if __name__ == "__main__":
    main()
