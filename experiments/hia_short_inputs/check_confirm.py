"""Regenerate the two input matrices and summarize selection, without loading native images."""
from collections import Counter
import json
from math import comb
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import confirm as c
from measure import require
import audit


def check(row):
    previous = json.loads((HERE/"results.json").read_bytes())
    audit.audit(previous)
    require(row["verified"] and row["frozen_sha256"] == c.pin() and
            tuple(row["arms"]) == c.ARMS and row["rounds"] == 18 and
            row["warmups_per_arm_and_case"] == 2, "confirmation manifest")
    require(row["host"]["model"] == c.old.CPU and row["private_frame"] == 48
            and row["extra_pages"] == 44, "eligibility")
    for key in ("objects", "images"):
        for arm in c.ARMS[:4]:
            require(previous["build"][key][arm] == row["build"][key][arm], "registration")
    require(all(row["build"]["preflight_calls"][arm] == 246608 for arm in c.ARMS[:-2]), "preflight")
    require([dict(c.m.Batch(*record).info, name=record[0]) for record in c.m.cases()]
            == previous["cases"], "first cases")
    data = c.setup(row["host"], c.old.fit(), previous)
    require([b.info for b,_,_ in data] == row["cases"], "confirmation cases")
    times, overhead = row["elapsed_ns"], row["choice_ns"]
    require(len(times) == len(overhead) == 18 and
            all(len(t) == len(h) == 15 for t,h in zip(times,overhead)), "rounds")
    position, adjacency = Counter(), Counter()
    for r, task, order in c.schedule(len(data)):
        t, h = times[r][task], overhead[r][task]
        require(len(t) == len(h) == 18 and all(type(a) is type(b) is int and a > b > 0
                                              for a,b in zip(t,h)), "clock samples")
        position.update((task, i, arm) for i,arm in enumerate(order))
        adjacency.update((task, i, j) for i,j in zip(order, order[1:]))
    require(len(position)==15*18*18 and len(adjacency)==15*17*18 and
            set(position.values()) == set(adjacency.values()) == {1}, "schedule")

    def compare(ids):
        times_by_arm = [[sum(day[i][j] for i in ids) for day in times] for j in range(18)]
        budgets = [sum(day[i][17] for i in ids) for day in overhead]
        out = {"choice_ns": median(budgets), "elapsed_ns": median(times_by_arm[17])}
        for tag, pool in (("prior", [16]), ("old_hia", range(3)), ("hia", range(4)),
                          ("cpp", [*range(4,8), *range(12,16)]), ("rust", range(8,12)),
                          ("static", range(16))):
            k = min(pool, key=lambda j: median(times_by_arm[j]))
            ratios = sorted(a / b for a,b in zip(times_by_arm[17], times_by_arm[k]))
            out[tag] = [c.ARMS[k], round(median(ratios),4), round(ratios[4],4),
                        round(ratios[13],4), sum(r<1 for r in ratios)]
        return out

    groups = {name:compare([i for i,b in enumerate(row["cases"]) if b["group"] in names])
              for name,names in [("regression", {"regression"}), ("short", {"short"}),
                                 ("long", {"long"}), ("fresh", {"short","long"})]}
    return dict(groups=groups, individual={b["name"]: compare([i]) for i,b in enumerate(row["cases"])},
                measured_batches=18*18*15, calls=sum(b.info["chunks"] for b,_,_ in data)*18*18,
                event_totals=[sum(e[j] for e in row["events"]) for j in range(3,7)],
                ordered_median_coverage=1-2*sum(comb(18,i) for i in range(5))/2**18,
                fields=["control","median_ratio","rank5","rank14","rounds_faster"])


if __name__ == "__main__":
    path = Path(sys.argv[2]) if len(sys.argv) == 3 else HERE/"confirmed.json"
    print(json.dumps(check(json.loads(path.read_bytes())), indent=2, sort_keys=True))
