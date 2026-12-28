"""Verify both full planner trial streams, then compute paired pass and source medians."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
RUNNER = runpy.run_path(str(HERE / "timing.py"))
GROUP = RUNNER["GROUP"]
require, digest, pinned = (RUNNER[k] for k in ("require", "digest", "pinned"))


def process(trial, root, study):
    expected = trial["stream_sha256"]
    n = trial["trial"]
    file = root / f"timing-{n}.csv"
    pinned(file, expected)
    data = []
    positions = Counter()
    with file.open() as stream:
        reader = csv.reader(stream)
        require(tuple(next(reader)) == study["HEADER"], "column names")
        for turn, rank, players in study["schedule"](GROUP, n):
            for slot, key in enumerate(players):
                row = next(reader, None)
                require(row and row[:4] == [str(turn), str(rank), str(slot), key] and len(row) == 11, "order")
                counters = [int(x) for x in row[4:]]
                require(counters[0] > 0 and min(counters) >= 0, "resource counters")
                data.append((n, turn, rank, key, counters))
                positions[rank, key, slot] += 1
        require(next(reader, None) is None and len(data) == 8928, "extra reading or wrong count")
    require(len(positions) == 62 * len(GROUP)**2 and set(positions.values()) == {4}, "slot balance")
    return data


def summary(data):
    passes = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    ranks = defaultdict(lambda: defaultdict(list))
    for n, turn, rank, key, row in data:
        part = passes[key][n, turn]
        part[0] += row[0]
        part[1] += row[1] + row[2]
        part[2] += row[5]
        ranks[key][rank].append(row[0])
    result = {}
    for key in GROUP:
        rows = passes[key]
        measured = {"wall_ms": round(median(v[0] for v in rows.values()) / 1e6, 3),
                    "cpu_ms": round(median(v[1] for v in rows.values()) / 1000, 3),
                    "minor_faults": median(v[2] for v in rows.values())}
        if key != "full":
            full = passes["full"]
            measured.update({
                "full_to_this_wall_ratio": round(median(full[k][0] / row[0] for k, row in rows.items()), 4),
                "passes_full_faster": sum(full[k][0] < row[0] for k, row in rows.items()),
                "sources_full_faster": sum(median(ranks["full"][i]) < median(ranks[key][i]) for i in range(62)),
            })
        result[key] = measured
    return {"passes": len(passes["full"]), "invocations": len(data), "measured": result}


def verify(root, backend):
    pinned(backend / "study.py", RUNNER["STUDY"])
    study = runpy.run_path(str(backend / "study.py"))
    report = json.loads((root / "timing.json").read_bytes())
    require(report["runner_sha256"] == digest((HERE / "timing.py").read_bytes())
            and report["source"] == RUNNER["OWNERS"]["PLANNER"], "timing inputs")
    a, b = report["trials"]
    changed = {"trial", "started", "finished", "stream_sha256"}
    require([a["trial"], b["trial"]] == [1, 2]
            and datetime.fromisoformat(a["finished"]) <= datetime.fromisoformat(b["started"])
            and set(a) == set(b) and all(a[k] == b[k] for k in a.keys() - changed), "two matched trials")
    require(set(a["images"]) == set(GROUP)
            and a["images"]["full"]["sha256"] == RUNNER["OWNERS"]["PROGRAM"]
            and a["images"]["fast"]["sha256"] == study["BASE"] and a["images"]["hia"]["bytes"] == 64014
            and all(t["static_exec"] for t in a["images"].values())
            and len(set(a["names"])) == 62 and a["valid_per_tool"] == 333
            and a["rejected_per_tool"] == 182 and a["trials_per_source"] == 24, "trial coverage")
    runs = [process(r, root, study) for r in (a, b)]
    return {"trials": [summary(d) for d in runs], "combined": summary(runs[0] + runs[1])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, default=HERE.parent / "hia_partition_next")
    parser.add_argument("--records", type=Path, default=HERE)
    args = parser.parse_args()
    print(json.dumps(verify(args.records, args.backend), sort_keys=True, indent=2))
