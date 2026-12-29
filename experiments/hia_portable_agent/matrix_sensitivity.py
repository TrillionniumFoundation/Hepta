"""Exact post-hoc sensitivity arithmetic on four fixed mixed ledgers. No matrix or SDK calls."""
from __future__ import annotations

from hashlib import sha1
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "mixed-711003.json": "626696ecfe2cc26d717f546d5551eab0672dff51",
    "mixed-711004.json": "a3eca50b09fa590f221965594509df63d1d2cb06",
    "subset-711103.json": "26fc37598725bd03cc5b5a78dfdbe5d3837031e7",
    "subset-711104.json": "5b3b0c7e0f5d0b2c4be7b4d46b8c94932d674d9e",
}
OLD = ("gxx_avx2", "clangxx_avx2", "rustc_avx2")


def need(ok, label):
    if not ok:
        raise ValueError(label)


def load(name):
    data = (HERE/name).read_bytes()
    need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == PINS[name], name)
    return json.loads(data)


def one(record):
    timing = record["timing"]
    direct, offered = timing["prepare_ns"]
    first, wins = [0, 0], 0
    turns = timing["order"]
    need(len(turns) == len(timing["ns"]) == timing["calls"]//timing["batch"] and
         sorted(turns) == [[0, 1]]*(len(turns)//2)+[[1, 0]]*(len(turns)//2), "paired order")
    for turn, (a, b) in zip(turns, timing["ns"], strict=True):
        need(min(a, b) > 0, "durations")
        first[turn[0]] += a-b
        wins += a > b
    # Double each half's signed difference to recover the original workload scale.
    # Argument costs occur only once per contender and are not doubled.
    scaled = [2*v+direct-offered for v in first]
    gross = sum(first)+direct-offered
    need(sum(scaled) == 2*gross, "exact two-order split")
    return gross, scaled, wins


def assess(record):
    total = direct = fees = same = lower = 0
    sides, values = [0, 0], [0]*4
    negatives = []
    jobs = record["jobs"]
    need(sorted((x["group"], x["incumbent"]) for x in jobs) ==
         sorted(product(range(4), OLD)), "four complete matched groups")
    switched = negative_both = 0
    for job, requests in zip(jobs, record["observations"], strict=True):
        need(len(requests) == 5, "all requests")
        for stage, entry in zip(record["requests"], requests, strict=True):
            decision, timing = entry["decision"], entry["timing"]
            need(stage["calls"] == timing["calls"], "volume")
            gross, split, wins = one(entry)
            direct += timing["prepare_ns"][0]+sum(x[0] for x in timing["ns"])
            total += gross
            fees += decision["charge_ns"]
            values[job["group"]] += gross
            lower += min(split)
            for i in range(2):
                sides[i] += split[i]
            if decision["selected"] == job["incumbent"]:
                same += gross
            else:
                need(decision["selected"] == "hia_avx2", "candidate identity")
                if stage["name"] == "primary":
                    switched += 1
                    negative_both += max(split) < 0
                    if gross <= decision["charge_ns"] or min(split) < 0:
                        negatives.append(dict(job, gross_ns=gross, order_ns=split, wins=wins,
                                              local_net_ns=gross-decision["charge_ns"],
                                              batches=len(timing["ns"])))
    # Compute the residual directly, independently of the stored score.
    measured = record["process_ns"]-record["inputs_ns"]-record["control_prep_ns"]
    net = 2*direct-measured
    fixed = total-net
    need(net == record["metrics"]["net_ns"] and direct == record["metrics"]["direct_ns"] and
         fees+record["metrics"]["fixed_ns"] == fixed and sum(values) == total and
         sum(sides) == 2*total, "reconstruct original wall")
    # Only gross invocation differences vary. Hold the full remaining bill
    # fixed, including the costs of every lookup, fallback and the one mapping.
    balances = []
    counts = [0]*5
    worst_group = values.index(min(values))
    for indices in product(range(4), repeat=4):
        amount = sum(values[i] for i in indices)-fixed
        balances.append(amount)
        if amount <= 0:
            counts[indices.count(worst_group)] += 1
    need(len(balances) == 256 and sum(balances) == 256*net, "centered enumeration")
    return dict(original_net_ns=net, all_fees_ns=fixed, per_group_gross_ns=values,
                leave_one_out_ns=[net-x for x in values],
                first_direct_ns=sides[0]-fixed, first_offered_ns=sides[1]-fixed,
                worst_order_per_request_ns=lower-fixed, same_implementation_ns=same,
                without_same_implementation_differences_ns=net-same,
                switched_primary=switched, negative_both_orders=negative_both,
                weak_primary=negatives, recombinations=len(balances),
                nonpositive=sum(counts), nonpositive_by_worst_group_count=counts,
                worst_group=worst_group, minimum_ns=min(balances), maximum_ns=max(balances))


def main():
    runs = {name: assess(load(name)) for name in PINS}
    print(json.dumps(dict(schema="hepta.hia.matrix-sensitivity.v1", pins=PINS, runs=runs,
                          scope="Deterministic post-hoc perturbations, no confidence or failure probability."),
                     sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
