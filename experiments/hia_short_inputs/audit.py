"""Recompute every round-paired comparison. No native code is executed."""
from hashlib import sha256
import json
from math import comb
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
STUDIES = ("prior", "same_size", "new_size", "outside")
ARMS = ("hia_table", "hia_pair", "hia_store16", "hia_short",
        "cpp_table", "cpp_pair", "cpp_loop", "cpp_short",
        "rust_table", "rust_pair", "rust_loop", "rust_short")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def paired(trial, reference):
    ratios = sorted(a / b for a, b in zip(trial, reference, strict=True))
    return (round(median(ratios), 4), round(ratios[6], 4), round(ratios[17], 4),
            sum(r < 1 for r in ratios))


def audit(record):
    pin = (HERE / "frozen.sha256").read_bytes()
    require(record["frozen_sha256"] == sha256(pin).hexdigest(), "freeze mismatch")
    for line in pin.decode().splitlines():
        sha, name = line.split("  ")
        if "/" not in name:
            require(sha256((HERE/name).read_bytes()).hexdigest() == sha, ("changed local file", name))
    times, cases = record["elapsed_ns"], record["cases"]
    require(record["verified"] and tuple(record["arms"]) == ARMS and len(cases) == 20 and
            len(times) == record["rounds"] == 24 and record["warmups_per_arm_and_case"] == 2,
            "shape")
    require(all(len(day) == 20 and all(len(row) == 12 and all(type(n) is int and n > 0 for n in row)
                                        for row in day) for day in times), "unmeasured case")
    require(len({c["source"] for c in cases}) == 20 and
            all(sum(c["states"]) == c["chunks"] for c in cases), "input drift")
    require(all(record["build"]["preflight_calls"][arm] == 3*(65536+65*256)+80 for arm in ARMS),
            "ABI")
    require([sum(c["group"] == key for c in cases) for key in STUDIES] == [3,3,12,2], "scope")

    def compare(ids):
        totals = [[sum(day[i][j] for i in ids) for day in times] for j in range(len(ARMS))]
        out = {"median_ns": round(median(totals[3]))}
        for tag, eligible in (("old", range(3)), ("cpp", range(4,8)), ("rust", range(8,12))):
            best = min(eligible, key=lambda j: median(totals[j]))
            out[tag] = [ARMS[best], *paired(totals[3], totals[best])]
        out["store16"] = paired(totals[3], totals[2])
        return out

    groups = {group: compare([i for i,c in enumerate(cases) if c["group"] == group])
              for group in STUDIES}
    individual = {c["name"]: compare([i]) for i,c in enumerate(cases)}
    return dict(groups=groups, individual=individual, measured_batches=24*20*12,
                ordered_median_coverage=1-2*sum(comb(24, i) for i in range(7))/2**24,
                event_totals=[sum(line[j] for line in record["events"]) for j in range(3,7)],
                fields=["best_static_arm","median_ratio","rank7","rank18","rounds_faster"])


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "results.json"
    print(json.dumps(audit(json.loads(path.read_bytes())), indent=2, sort_keys=True))
