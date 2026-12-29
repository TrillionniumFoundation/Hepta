"""Independent accounting and identical-entry sensitivity, with no native execution."""
from __future__ import annotations

from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER_BLOB = "5d84dbe37b8ca4917e9f3258504091fd4d4e5810"
QUALIFICATION = "938202858515968033ae112972ebcc95b5b5927df23737f1125ce0053bb01183"
TREE = "23b69e6a46105c3ea88e4c7c2d635ca41656e84c"
ENTRIES = ["hia_paired", "hia_fused", "gxx_paired", "gxx_fused",
           "clangxx_paired", "clangxx_fused", "rustc_paired", "rustc_fused"]
ARMS = ENTRIES+["route_"+s for s in ENTRIES]
JOBS = {"tests_short": (16, 724), "json_short": (16, 1998),
        "tests_long": (448, 724), "json_long": (112, 1998)}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    raw = (HERE/name).read_bytes()
    obj = json.loads(raw)
    need(raw == canonical(obj), "canonical "+name)
    return obj, sha256(raw).hexdigest()


def check_panel(panel):
    n, _ = JOBS[panel["job"]]
    order = panel["order"]
    need(len(order) == len(panel["values"]) == n, "complete panel")
    for start in range(0, n, 16):
        block = order[start:start+16]
        positions = Counter((i, x) for row in block for i, x in enumerate(row))
        pairs = Counter((x, y) for row in block for x, y in zip(row, row[1:]))
        need(all(sorted(row) == list(range(16)) for row in block), "row permutations")
        need(len(positions) == 256 and len(pairs) == 240 and
             set(positions.values()) == set(pairs.values()) == {1}, "balanced block")
    sums = Counter()
    for seq, samples in zip(order, panel["values"], strict=True):
        for arm, (elapsed, moved) in zip(seq, samples, strict=True):
            need(type(elapsed) is int and elapsed > 0 and type(moved) is int and moved == 0, "timing evidence")
            sums[ARMS[arm]] += elapsed
    return sums


def audit(seed, driver):
    name = f"source-fusion-{seed}"
    record, raw_id = read(name+".json")
    score, score_id = read(name+".score.json")
    need(record["driver"] == driver and record["seed"] == score["seed"] == seed and
         record["tree"] == TREE and record["qualified"] == QUALIFICATION and
         record["minimum_bytes"] == 4*1024**3 and record["arms"] == ARMS, "experiment pins")
    need(canonical(record["score"]) == canonical(score), "standalone score")
    need(sorted(p["job"] for p in record["panels"]) == sorted(JOBS), "exactly four panels")
    need(len(record["choices"]) == len(score["ledgers"]) == 32, "complete decisions")
    for field in ("build_ns", "postcheck_ns", "experiment_ns"):
        need(record[field] == score[field] and type(score[field]) is int and score[field] > 0, field)
    setup = record["build_ns"]+record["postcheck_ns"]
    total = setup+record["controls_fixture_ns"]+record["inputs_fixture_ns"]
    measured, sensitivity, guards = {}, {}, {}
    own, auto, matched = [], [], []
    for panel in record["panels"]:
        job = panel["job"]
        long = job.endswith("_long")
        times = check_panel(panel)
        measured[job] = dict(times)
        total += sum(times.values())
        guards[job] = 0
        if long:
            same = [times["hia_fused"], times["route_hia_fused"]]
            same += [times["route_"+name] for name in ENTRIES[::2]]
        for entry in ENTRIES:
            key = job+"/"+entry
            choices = record["choices"][key]
            selected = long and entry in ENTRIES[::2]
            need(len(choices) == (1 if long else 16) and all(
                decision is selected and type(t) is int and t > 0 for decision, t in choices), "decision")
            fee = sum(t for _, t in choices)
            total += fee
            guards[job] += fee
            route = times["route_"+entry]
            charge = fee+int(selected)*setup
            original = times[entry]
            other = times[entry.split("_")[0]+"_fused"]
            actual = original-(charge+route)
            vs = other-(charge+route)
            expected = dict(incumbent_ns=original, route_ns=route, guard_ns=fee,
                            charge_ns=charge, selected=selected, net_ns=actual,
                            net_same_retention_ns=actual if selected else -fee,
                            forced_net_ns=original-times["hia_fused"]-setup*len(choices),
                            vs_fused_ns=vs)
            need(canonical(score["ledgers"][key]) == canonical(expected) and
                 score["installed_ratios"][job][entry] == times["hia_fused"]/original, "ledger "+key)
            if selected:
                (own if entry == "hia_paired" else auto).append(actual)
                if entry != "hia_paired":
                    matched.append(vs)
                sensitivity[key] = dict(paired_ns=[original-charge-max(same), original-charge-min(same)],
                    fused_ns=[other-charge-max(same), other-charge-min(same)])
    predicates = dict(same_hia_pass=min(own) > 0, auto_pass=min(auto) > 0, matched_pass=min(matched) > 0)
    need(all(score[k] is v for k, v in predicates.items()), "all three predicates")
    need(score["cpu_changes"] == 0 and score["scans"] == sum(r*16 for r, n in JOBS.values()) and
         score["file_calls"] == sum(r*n*16 for r, n in JOBS.values()) and
         record["experiment_ns"] >= total, "timed extent")
    return dict(raw=raw_id, score=score_id, joint_setup_ns=setup, measured_ns=measured, guards_ns=guards,
                unassigned_experiment_ns=record["experiment_ns"]-total, same_entry_range=sensitivity,
                predicates=predicates)


def main():
    code = (HERE/"time_source_fusion.py").read_bytes()
    need(sha1(b"blob "+str(len(code)).encode()+b"\0"+code).hexdigest() == DRIVER_BLOB, "driver")
    _, proof = read("fusion-qualified.json")
    need(proof == QUALIFICATION, "qualification")
    runs = {str(seed): audit(seed, sha256(code).hexdigest()) for seed in (721101, 721102)}
    result = dict(schema="hepta.hia.source-fusion.ledger-audit.v1", runs=runs,
                  scope="Independent arithmetic audit only. Post hoc sensitivity replaces each selected "
                        "elapsed total with six observations of the same fused HIA entry on the same "
                        "long panel. Not a confidence interval or a change to the frozen criteria.")
    print(canonical(result).decode(), end="")


if __name__ == "__main__":
    main()
