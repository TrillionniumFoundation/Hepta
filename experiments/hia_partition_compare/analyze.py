"""Audit all 4,464 timed observations and recompute every public statistic offline."""
import argparse
import csv
import io
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
MEASURE = runpy.run_path(str(HERE / "measure.py"))
REF = MEASURE["REF"]
TOOLS = MEASURE["TOOLS"]
require = REF["require"]
digest = REF["digest"]
RECEIPT_SHA256 = "f2b493ea6a8a565243256edb3b3f933f74672fe79dbcf5a5e84036ab795432b2"
CSV_SHA256 = "575f87609893aa16f77da80a0e5220c5fbd355a14064e035bdcc671d14541d22"


def read_samples(raw, count):
    reader = csv.reader(io.StringIO(raw.decode("ascii")))
    require(tuple(next(reader)) == MEASURE["COLUMNS"], "changed columns")
    series = {name: {} for name in TOOLS}
    positions = {}
    for block in range(2):
        for turn, rank, order in MEASURE["schedule"](block, count):
            positions.setdefault((block, rank), []).append(order)
            for pos, tool in enumerate(order):
                line = next(reader, None)
                require(line and len(line) == len(MEASURE["COLUMNS"])
                        and line[:5] == [str(block), str(turn), str(rank), str(pos), tool],
                        "missing, duplicate, reordered or relabelled observation")
                require(all(s.isdecimal() for s in line[5:]), "invalid time or counter")
                values = list(map(int, line[5:]))
                require(values[0] > 0 and sum(values[1:3]) > 0, "unmeasured observation")
                series[tool][block, turn, rank] = dict(zip(MEASURE["COLUMNS"][5:], values),
                                                      cpu_us=sum(values[1:3]))
    require(next(reader, None) is None and len(positions) == count * 2
            and all(sorted(o) == sorted(MEASURE["ORDERS"] * 2) for o in positions.values()),
            "unbalanced schedule or extra rows")
    return series


def check_inputs(receipt, records, sources):
    require(receipt["sources"] == MEASURE["source_files"]() and receipt["flags"] == MEASURE["FLAGS"]
            and receipt["root_commit"] == MEASURE["ROOT_COMMIT"] and receipt["root_tree"] == MEASURE["ROOT_TREE"]
            and receipt["source_sha256"] == MEASURE["SOURCE"] and receipt["seed_sha256"] == MEASURE["SEED"],
            "changed program, producer, flags or input checkout")
    hia = receipt["binaries"]["hia"]
    require(hia["bytes"] == 64014 and hia["sha256"] == MEASURE["IMAGE"]
            and all(receipt["binaries"][tool]["static_exec"] for tool in TOOLS), "binary selection")
    require(receipt["input_order"] == sources and set(receipt["inventory"]) == set(records), "source set")
    require(len(receipt["blocks"]) == 2 and len(receipt["blocks"][1]["logical_cpus"]) == 2
            and set(receipt["blocks"][1]["logical_cpus"]) <= set(receipt["blocks"][0]["logical_cpus"])
            and receipt["rounds_per_block"] == 12, "block policy")
    require(receipt["controls_per_binary"] == {"cyclic": 110, "singletons": 79, "insufficient": 43, "refusal": 11},
            "missing controls")
    for name, facts in receipt["inventory"].items():
        n = records[name]["functions"]
        require(facts["functions"] == n and facts["components"] == records[name]["components"]
                and facts["output_bytes"] == 24 + n * 40 + n * n
                and 0 <= facts["edges"] <= facts["calls"] <= facts["operations"], "graph metadata")
    require([sum(x[key] for x in receipt["inventory"].values()) for key in
             ("functions", "components", "operations", "calls", "edges", "output_bytes")]
            == [2112, 2104, 148119, 23335, 5504, 200888], "changed answer totals")


def rounded(value):
    return round(value, 4)


def distribution(values):
    ordered = sorted(values)
    return {field: rounded(value) for field, value in (
        ("min", ordered[0]), ("median", median(ordered)),
        ("p95", ordered[(len(ordered) * 95 - 1) // 100]), ("max", ordered[-1]))}


def section(series, ranks, blocks, sizes):
    turns = [(b, t) for b in blocks for t in range(12)]
    sizes_bytes = sum(sizes[i] for i in ranks)
    answer = {"files": len(ranks), "source_bytes": sizes_bytes, "passes": len(turns), "timings": {}, "ratios": {}}
    medians = {}
    totals = {}
    for tool in TOOLS:
        rows = series[tool]
        values = [rows[b, t, i] for b, t in turns for i in ranks]
        medians[tool] = {i: median(rows[b, t, i]["wall_ns"] for b, t in turns) for i in ranks}
        totals[tool] = {}
        result = {}
        for field, divisor in (("wall_ns", 1e6), ("cpu_us", 1e3), ("user_us", 1e3), ("system_us", 1e3)):
            per_pass = [sum(rows[b, t, i][field] for i in ranks) / divisor for b, t in turns]
            totals[tool][field] = per_pass
            result[field.split("_")[0] + "_ms_per_pass"] = distribution(per_pass)
        result["source_mib_per_wall_second"] = rounded(sizes_bytes / 2**20 * 1e3 / median(totals[tool]["wall_ns"]))
        result["wall_us_per_process"] = distribution([row["wall_ns"] / 1e3 for row in values])
        result["counters"] = {field: sum(row[field] for row in values)
                              for field in ("voluntary", "involuntary", "minor_faults", "major_faults")}
        answer["timings"][tool] = result
    for baseline in ("rust", "cpp"):
        pair = {"files_hia_slower": sum(medians["hia"][i] > medians[baseline][i] for i in ranks)}
        for field, key in (("wall_ns", "wall"), ("cpu_us", "cpu")):
            hia, other = totals["hia"][field], totals[baseline][field]
            pair[key + "_ratio_of_medians"] = rounded(median(hia) / median(other))
            pair[key + "_paired_ratios"] = distribution([a / b for a, b in zip(hia, other)])
        answer["ratios"]["hia_over_" + baseline] = pair
    return answer


def summarize(root, folder, published):
    rows, records = REF["inventory"](root)
    sources = [Path(row["path"]).stem for row in rows]
    sizes = [records[name]["bytes"] for name in sources]
    envelope = (folder / "receipt.json").read_bytes()
    samples = (folder / "samples.csv").read_bytes()
    receipt = json.loads(envelope)
    if published:
        require(digest(envelope) == RECEIPT_SHA256 and digest(samples) == CSV_SHA256, "publication digest")
    require(digest(samples) == receipt["samples_sha256"], "observation table digest")
    check_inputs(receipt, records, sources)
    series = read_samples(samples, len(rows))
    ranks = sorted(range(len(rows)), key=sizes.__getitem__)
    per_source = {}
    for idx in ranks:
        per_source[sources[idx]] = {
            "bytes": sizes[idx],
            "median_wall_us": {tool: rounded(median(series[tool][b, t, idx]["wall_ns"]
                                                    for b in range(2) for t in range(12)) / 1e3)
                               for tool in TOOLS},
        }
    return {
        "receipt_sha256": digest(envelope), "samples_sha256": digest(samples),
        "processes_per_binary": 24 * len(rows),
        "all": section(series, ranks, [0, 1], sizes),
        "inherited_affinity": section(series, ranks, [0], sizes),
        "two_allowed_cpus": section(series, ranks, [1], sizes),
        "smallest_16": section(series, ranks[:16], [0, 1], sizes),
        "largest_16": section(series, ranks[-16:], [0, 1], sizes),
        "per_source": per_source,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[1])
    parser.add_argument("--fresh", type=Path, help="Print statistics from a new private run")
    args = parser.parse_args()
    result = summarize(args.root.resolve(), args.fresh or HERE, args.fresh is None)
    if args.fresh is None:
        require(result == json.loads((HERE / "summary.json").read_bytes()), "published statistics changed")
        print("Checked 62 sources, 24 passes per tool, all 4,464 samples and recomputed statistics.")
    else:
        print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
