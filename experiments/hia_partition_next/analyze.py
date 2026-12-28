"""Recompute both time series and paired comparisons. Does not launch any planner."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
STUDY = runpy.run_path(str(HERE / "study.py"))
require = STUDY["require"]
PINS = ("a64a17cc307c1535cb86796a05ab19d957904ac19a4ccd15cf2d263c4ef515fd",
        "ba495012c5576cea8907308a31cf12a9caeb89daf981f0cb0aa508d0dff914a0")


def validate_receipt(root, n, recorded):
    raw = (root / f"receipt-{n}.json").read_bytes()
    if recorded:
        require(sha256(raw).hexdigest() == PINS[n-1], "published receipt")
    r = json.loads(raw)
    require(r["schema"] == "hia.partition.backend-cost.v1" and r["trial"] == n and r["turns"] == 24
            and r["sources"] == STUDY["programs"](), "study inputs")
    require(r["controls_per_planner"] == {"valid": 333, "rejected": 182}
            and r["swap_per_compiler"] == {"valid": 4, "rejected": 1}, "controls")
    frames = r["frames"]
    require(len(frames) == len({f["name"] for f in frames}) == 62
            and sum(f["bytes"] for f in frames) == 8209971
            and sum(f["answer_bytes"] for f in frames) == 200888, "payloads")
    require(set(r["compiler"]) == set(STUDY["MODES"]), "compiler modes")
    for mode, item in r["compiler"].items():
        gens = item["generations"]
        require(len(gens) == 3 and gens[1] == gens[2] and 1 <= item["blocks"] <= 1536
                and all(x["static_exec"] for x in gens), "fixed point " + mode)
    images = r["images"]
    require(set(images) == set((*STUDY["PLANNERS"], *STUDY["PROBES"], "poison"))
            and all(x["static_exec"] for x in images.values())
            and images["fast"]["sha256"] == STUDY["BASE"]
            and images["hia"]["bytes"] == 64014 and images["empty"] == images["drain"]
            and r["generated"]["fused"] == STUDY["digest"](HERE / "fused.hepta"), "programs")
    return r


def expected_rows(keys, trial):
    for turn, rank, order in STUDY["schedule"](keys, trial):
        for slot, key in enumerate(order):
            yield (str(turn), str(rank), str(slot), key)


def read_rows(path, receipt, group):
    trial = receipt["trial"]
    keys = STUDY["PLANNERS"] if group == "plans" else STUDY["PROBES"]
    stream = receipt["streams"][group]
    require(stream["sha256"] == STUDY["digest"](path)
            and stream["samples"] == len(keys) * 62 * 24, "sample stream")
    slots = Counter()
    rows = []
    with path.open(newline="") as file:
        reader = csv.reader(file)
        require(tuple(next(reader)) == STUDY["HEADER"], "columns")
        for row, expected in zip_longest(reader, expected_rows(keys, trial)):
            require(row is not None and len(row) == len(STUDY["HEADER"]) and tuple(row[:4]) == expected,
                    "order, source or count")
            turn, rank, slot = map(int, row[:3])
            values = [int(v) for v in row[4:]]
            require(values[0] > 0 and min(values) >= 0, "counters")
            slots[rank, slot, row[3]] += 1
            rows.append((trial, turn, rank, row[3], values))
    require(len(slots) == 62 * len(keys)**2 and set(slots.values()) == {24 // len(keys)}, "slot balance")
    return rows


def summarize(rows):
    totals = defaultdict(lambda: defaultdict(lambda: [0] * len(STUDY["SAMPLES"])))
    per_source = defaultdict(lambda: defaultdict(list))
    for trial, turn, rank, key, values in rows:
        record = totals[key][trial, turn]
        for i, v in enumerate(values):
            record[i] += v
        per_source[key][rank].append(values[0])
    tools = {}
    for key, passes in totals.items():
        series = list(passes.values())
        tools[key] = {
            "wall_ms": round(median(r[0] for r in series) / 1e6, 3),
            "child_cpu_ms": round(median(r[1] + r[2] for r in series) / 1e3, 3),
            "child_user_ms": round(median(r[1] for r in series) / 1e3, 3),
            "child_system_ms": round(median(r[2] for r in series) / 1e3, 3),
            "minor_faults": median(r[5] for r in series),
            "major_faults_total": sum(r[6] for r in series),
            "involuntary": median(r[4] for r in series),
        }
    paired = {}
    for base, variant in (("hia", "fused"), ("fast", "edge"), ("fast", "memory"), ("edge", "full"),
                          ("full", "compact"), ("fast", "rows"), ("compact", "both"),
                          ("both", "fused"), ("fast", "fused_stock"), ("fused_stock", "fused"),
                          ("fast", "fused"), ("rust", "fused"), ("cpp", "fused"),
                          ("empty", "drain"), ("drain", "shape"), ("shape", "clear")):
        left, right = totals[base], totals[variant]
        paired[base + "_to_" + variant] = {
            "median_delta_ms": round(median(right[k][0] - left[k][0] for k in left) / 1e6, 3),
            "median_ratio": round(median(right[k][0] / left[k][0] for k in left), 4),
            "faster_passes": sum(right[k][0] < left[k][0] for k in left),
            "faster_sources": sum(median(per_source[variant][k]) < median(per_source[base][k]) for k in range(62)),
        }
    return {"passes_per_tool": len(totals["fused"]), "tools": tools, "paired": paired}


def verify(roots, recorded=True):
    receipts = [validate_receipt(root, n, recorded) for n, root in enumerate(roots, 1)]
    trial_keys = {"trial", "started", "finished", "streams"}
    first, second = receipts
    require(set(first) == set(second) and all(first[k] == second[k] for k in first if k not in trial_keys),
            "independent build or input mismatch")
    require(datetime.fromisoformat(first["finished"]) <= datetime.fromisoformat(second["started"]),
            "overlapping measurement")
    blocks = [[row for group in ("plans", "probes") for row in
               read_rows(root / f"{group}-{r['trial']}.csv", r, group)]
              for root, r in zip(roots, receipts)]
    return {"schema": "hia.partition.backend-cost-summary.v1",
            "planner_invocations": 2 * 24 * 62 * len(STUDY["PLANNERS"]),
            "diagnostic_invocations": 2 * 24 * 62 * len(STUDY["PROBES"]),
            "trials": [summarize(b) for b in blocks], "combined": summarize(blocks[0] + blocks[1])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", type=Path, nargs=2, metavar=("TRIAL1", "TRIAL2"))
    args = parser.parse_args()
    print(json.dumps(verify(args.fresh or [HERE, HERE], args.fresh is None), indent=2, sort_keys=True))
