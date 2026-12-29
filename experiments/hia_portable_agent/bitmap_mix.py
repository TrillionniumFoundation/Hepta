"""Exact fixed-demand sensitivity of the two installed application observations.

No new timings. All amounts are integer nanoseconds. Context selection costs
are held fixed at their measured per-portfolio values, even after a shift.
"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha1
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCORES = {482011: "d967bbec98f36b44c01c26e81dde59132713a7cc",
          482012: "f0d4afb95b4547215406ed8942034649b372283c"}
PANEL = [k+"_"+p for k in ("hia", "gxx", "clangxx", "rustc")
         for p in ("sparse", "adaptive", "routed")]
INCUMBENT = "hia_routed"
N = 20


def need(test, message):
    if not test:
        raise ValueError(message)


def load(seed):
    data = (HERE/f"app-{seed}.score.json").read_bytes()
    identity = sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    need(identity == SCORES[seed], "application score Git object")
    score = json.loads(data)
    need(score["checked_results"] == 190080 and score["observed_cpu_changes"] == 0,
         "measurement identity")
    return score["volume"]


def cost(volume, key):
    # Match cells by size and shape. Experiment order is randomized by seed.
    timing = {(r["blocks"], r["shape"]): r["application"] for r in volume["cells"]}
    need(len(timing) == N and all(len(v) == len(PANEL) for v in timing.values()), "panel")
    setup = volume["setup_ns"]["installed"]
    reference = volume["modes"]["application"]["comparisons"]["installed"]
    index, original = PANEL.index(key), PANEL.index(INCUMBENT)
    cells = {s: row[index]-row[original] for s, row in timing.items()}
    fee = setup[key]-setup[INCUMBENT]
    need(sum(cells.values())+fee == reference["against"][key]["net_saving_ns"], "starting balance")
    return cells, fee


def ledger(weights, cells, fees):
    return tuple(sum(n*value[j] for n, value in zip(weights, cells, strict=True))+fees[j]
                 for j in range(2))


def nondominated(candidates):
    best = None
    result = []
    for a, b, vector in sorted(candidates):
        if best is None or b < best:
            best = b
            result.append((a, b, vector))
    return result


def frontier(cells, fees, groups):
    """Retain all jointly minimal pairs at each prefix and (removed, doubled) count.

    A dominated prefix has no better completion because every allowed suffix
    contributes the same two addends to either prefix. Group totals are fixed
    by eliminating imbalance at each boundary.
    """
    states = {(0, 0): [(fees[0], fees[1], ())]}
    multiplicity = {(0, 0): 1}
    for i, (first, second) in enumerate(cells):
        boundary = i+1 == N or groups[i+1] != groups[i]
        candidates = defaultdict(list)
        counts = defaultdict(int)
        for (removed, doubled), choices in states.items():
            for amount in (0, 1, 2):
                a, b = removed+(amount == 0), doubled+(amount == 2)
                if max(a, b) > N//2 or abs(a-b) > N-i-1 or (boundary and a != b):
                    continue
                candidates[a, b].extend((x+amount*first, y+amount*second, v+(amount,))
                                        for x, y, v in choices)
                counts[a, b] += multiplicity[removed, doubled]
        states = {key: nondominated(rows) for key, rows in candidates.items()}
        multiplicity = counts
    need(set(states) == {(k, k) for k in range(11)}, "attainable substitutions")
    return [(states[k, k], multiplicity[k, k]) for k in range(11)]


def independent(cells, groups, seed_index):
    """One-seed optimum by ranked exchanges within each group."""
    pairs = []
    for group in sorted(set(groups)):
        positions = sorted((cells[i][seed_index], i) for i in range(N) if groups[i] == group)
        for j in range(len(positions)//2):
            small, recipient = positions[j]
            large, donor = positions[-1-j]
            pairs.append((small-large, group, j, recipient, donor))
    vector = [1]*N
    yield tuple(vector)
    for _, _, _, recipient, donor in sorted(pairs):
        need(vector[recipient] == vector[donor] == 1, "distinct changes")
        vector[recipient], vector[donor] = 2, 0
        yield tuple(vector)


def count_vectors(groups):
    # Choose the k dropped cells, then the k doubled cells. Convolve groups.
    counts = [1]
    for group in sorted(set(groups)):
        n = groups.count(group)
        out = [0]*(len(counts)+n//2)
        for i, prior in enumerate(counts):
            for k in range(n//2+1):
                out[i+k] += prior*comb(n, k)*comb(n-k, k)
        counts = out
    return counts


def stress(cells, fees, groups):
    ranked = [list(independent(cells, groups, j)) for j in range(2)]
    profiles = frontier(cells, fees, groups)
    need(count_vectors(groups) == [count for _, count in profiles], "count agreement")
    records = []
    for k, (pairs, count) in enumerate(profiles):
        single = [min(row[j] for row in pairs) for j in range(2)]
        for j in range(2):
            need(single[j] == ledger(ranked[j][k], cells, fees)[j], "ranked optimum")
        a, b, common = min(pairs, key=lambda row: (max(row[:2]), row))
        need((a, b) == ledger(common, cells, fees), "common witness")
        for vector in (common, ranked[0][k]):
            need(vector.count(0) == vector.count(2) == k and all(
                 sum(vector[i] for i in range(N) if groups[i] == g) == groups.count(g)
                 for g in set(groups)), "portfolio constraint")
        records.append(dict(k=k, vectors=count, minimum_by_seed_ns=single,
            common_ns=[a, b], common_weights="".join(map(str, common)),
            train_first_ns=ledger(ranked[0][k], cells, fees),
            train_first_weights="".join(map(str, ranked[0][k]))))
    def threshold(predicate):
        return next((r["k"] for r in records if predicate(r)), None)
    return dict(first_by_seed=[threshold(lambda r: r["minimum_by_seed_ns"][j] <= 0) for j in range(2)],
                first_both=threshold(lambda r: max(r["common_ns"]) <= 0),
                first_transfer=threshold(lambda r: max(r["train_first_ns"]) <= 0),
                trajectory=records)


def main():
    scores = [load(s) for s in SCORES]
    result = dict(schema="hepta.hia.bitmap-mix.v1", seeds=list(SCORES), inputs=SCORES,
                  target=INCUMBENT, mode="application", ledger="installed", volume={},
                  scope="Conditional reweighting only. Hold full measured selection cost constant. "
                        "A nonpositive margin erases the advantage. Null means unattained.")
    for volume in ("8", "256"):
        comparisons = {}
        for key in PANEL[3:]:
            (a, x), (b, y) = (cost(score[volume], key) for score in scores)
            order = sorted(a)
            need(order == sorted(b), "matched workloads")
            cells = [(a[s], b[s]) for s in order]
            fees = [x, y]
            comparisons[key] = dict(fixed_difference_ns=fees, unrestricted=stress(cells, fees, [0]*N),
                                    same_sizes=stress(cells, fees, [n for n, _ in order]))
        result["volume"][volume] = dict(order=order, against=comparisons)
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
