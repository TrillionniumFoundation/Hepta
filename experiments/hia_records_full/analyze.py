"""Verify and summarize the two balanced record-canonicalization studies."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
B = runpy.run_path(str(HERE / "bulk.py"))
M = B["M"]
require, digest, pinned = (M[k] for k in ("require", "digest", "pinned"))
MANIFEST = "7afd0493f5fcaa1d0b543279dda2a461b3a44b2b716a86ef0493a3dbba507601"
FLAGS = "62c297bbfc4d56ad8df483dd0980d399780c770149e2fe137b18dec68d11ec3f"
COMPILERS = {
    "hia": "918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135",
    "reader": "5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631",
    "planner": "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f",
    "full": M["FULL_IMAGE"],
}


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def verify(report, bulk):
    runners = B if bulk else M
    expected = COMPILERS.copy()
    if bulk:
        expected.update(bulk=B["OLD"], full_bulk=B["NEW"])
        require(report["bulk"] == B["BULK"] and
                report["bulk_runner_sha256"] == digest((HERE / "bulk.py").read_bytes()), "bulk source")
    require(report["schema"] == ("hia.records.bulk.v1" if bulk else "hia.records.backend.v1")
            and report["source"] == "d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9"
            and report["tree"] == "0d12ea4ccf46c7c3034001ca0c506814333580db"
            and report["runner_sha256"] == B["RUNNER"] and report["batch"] == M["BATCH"]
            and report["files"] == M["BASE"] and report["author"] == M["BACKEND"]
            and report["full_source"] == M["FULL_SOURCE"] and digest(wire(report["flags"])) == FLAGS
            and report["seed"] == "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
            "build bindings")
    generations = report["generations"]
    require(len(generations) == 3 and generations[0] != generations[1] == generations[2]
            and generations[2]["sha256"] == M["FULL_CLI"]
            and all(r["static_exec"] is True for r in generations), "compiler identity")
    inv = report["inventory"]
    require(digest(wire(inv)) == MANIFEST and len(inv) == 71 and len({i[0] for i in inv}) == 62
            and sum(i[3] - i[2] for i in inv) == 2112 and sum(i[1] for i in inv) == 20418048
            and sum(i[-1] for i in inv) == 20427125
            and report["controls"] == "8e28d62c4cea6c8f4a8aa3d9f97fe5ecf58da1655465a22d5e05a7b9a2c718a6"
            and report["reference"] == "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695",
            "coverage")
    binaries = report["binaries"]
    require(set(binaries) == set(runners["TOOLS"]) | {"reader", "planner"}
            and all(r["static_exec"] is True and r["bytes"] > 0 for r in binaries.values())
            and all(binaries[k]["sha256"] == v for k, v in expected.items()), "binary identity")
    a, b, c, d = report["blocks"]
    require(a["logical_cpus"] == d["logical_cpus"] and b["logical_cpus"] == c["logical_cpus"]
            and len(b["logical_cpus"]) == len(set(report["siblings"])) == 2
            and set(b["logical_cpus"]) < set(a["logical_cpus"]), "affinity")
    previous = None
    for i, entry in enumerate(report["blocks"]):
        start, finish = (datetime.fromisoformat(entry[k]) for k in ("start", "finish"))
        require(i == entry["block"] and start < finish and (previous is None or previous <= start), "order")
        previous = finish


def rows(folder, block, runner):
    n = block["block"]
    sample = folder / f"block-{n}.csv"
    pinned(sample, block["sha256"])
    data, slots, pairs = [], Counter(), Counter()
    with sample.open() as fp:
        reader = csv.reader(fp)
        require(tuple(next(reader)) == M["COLUMNS"], "columns")
        for turn, rank, order in runner["schedule"](n):
            for slot, tool in enumerate(order):
                row = next(reader, None)
                require(row and len(row) == 12 and row[:5] == list(map(str, (n, turn, rank, slot, tool))),
                        "sample order")
                counters = [int(x) for x in row[5:]]
                require(min(counters) >= 0 and counters[0] > 0, "resource counters")
                slots[rank, tool, slot] += 1
                if slot:
                    pairs[rank, order[slot - 1], tool] += 1
                data.append((n, turn, rank, tool, counters))
        k = len(runner["TOOLS"])
        require(next(reader, None) is None and len(data) == 71 * 12 * k, "sample count")
        require(len(slots) == 71 * k * k and len(pairs) == 71 * (k - 1) * k
                and set(slots.values()) == set(pairs.values()) == {12 // k}, "order balance")
    return data


def aggregate(data, best):
    passes = defaultdict(lambda: defaultdict(lambda: [0] * 7))
    sources = defaultdict(lambda: defaultdict(list))
    for n, turn, rank, tool, row in data:
        total = passes[tool][n, turn]
        for k, value in enumerate(row):
            total[k] += value
        sources[tool][rank].append(row[0])

    def paired(lhs, rhs):
        ratios = [row[0] / passes[rhs][key][0] for key, row in passes[lhs].items()]
        cpu = [(x[1] + x[2]) / (passes[rhs][k][1] + passes[rhs][k][2]) for k, x in passes[lhs].items()]
        return dict(wall_ratio=round(median(ratios), 5), cpu_ratio=round(median(cpu), 5),
                    passes_faster=sum(x < 1 for x in ratios),
                    batches_faster=sum(median(sources[lhs][i]) < median(sources[rhs][i]) for i in range(71)))

    result = {}
    for tool, values in passes.items():
        result[tool] = dict(wall_ms=round(median(r[0] for r in values.values()) / 1e6, 3),
                            cpu_ms=round(median(r[1] + r[2] for r in values.values()) / 1000, 3),
                            child_system_ms=round(median(r[2] for r in values.values()) / 1000, 3),
                            minor_faults=median(r[5] for r in values.values()),
                            major_faults=sum(r[6] for r in values.values()))
    ratios = {f"{best}/{key}": paired(best, key) for key in passes if key != best}
    if best == "full_bulk":
        ratios["bulk/hia"] = paired("bulk", "hia")
        ratios["full/hia"] = paired("full", "hia")
    return dict(measured=result, paired=ratios, invocations=len(data), passes=len(passes[best]))


def analyze(folder, bulk):
    report = json.loads((folder / "report.json").read_bytes())
    verify(report, bulk)
    runner = B if bulk else M
    best = "full_bulk" if bulk else "full"
    blocks = [rows(folder, item, runner) for item in report["blocks"]]
    return report, dict(blocks=[aggregate(d, best) for d in blocks],
                        unrestricted=aggregate(blocks[0] + blocks[3], best),
                        bound=aggregate(blocks[1] + blocks[2], best), pooled=aggregate(sum(blocks, []), best))


def summarize(first, second):
    a, small = analyze(first, False)
    b, large = analyze(second, True)
    for key in a.keys() - {"schema", "blocks", "binaries"}:
        require(a[key] == b[key], "different comparison environment " + key)
    for key in a["binaries"]:
        require(a["binaries"][key] == b["binaries"][key], "different comparison executable " + key)
    require(datetime.fromisoformat(a["blocks"][-1]["finish"]) <= datetime.fromisoformat(b["blocks"][0]["start"]),
            "overlapping trials")
    return {"original": small, "bulk": large}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=Path, default=HERE)
    parser.add_argument("--second", type=Path, default=HERE / "bulk")
    args = parser.parse_args()
    print(json.dumps(summarize(args.first, args.second), sort_keys=True, indent=2))
