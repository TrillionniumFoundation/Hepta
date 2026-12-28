"""Audit the four-way timings and compare them within the same 24 complete passes."""
import argparse
import csv
import io
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
APP = runpy.run_path(str(HERE / "compare.py"))
require, digest = APP["require"], APP["digest"]
TOOLS = APP["TOOLS"]
PUBLISHED = {
    "receipt.json": "e4261847810e5e3c2fd0e7ec7aa978f3fc45334fc63774b83d929fbf460c13c7",
    "samples.csv": "d202b14a5864e6be9614d0d43e7fe8ef52b2b75ad7b16ed817387facf7f35d06",
    "workspaces.json": "0d7066362b1ae2bc45d2b052db52fad72e0b7f3b2d9ee69f66b2a3084c7ed3ab",
}


def read_samples(raw, columns):
    table = csv.reader(io.StringIO(raw.decode("ascii")))
    require(tuple(next(table)) == columns, "unexpected columns")
    samples = {tool: {} for tool in TOOLS}
    permutations = [set() for _ in range(62)]
    for turn, rank, order in APP["schedule"]():
        permutations[rank].add(order)
        for pos, name in enumerate(order):
            row = next(table, [])
            require(len(row) == len(columns) and row[:5] == ["0", str(turn), str(rank), str(pos), name]
                    and all(field.isdecimal() for field in row[5:]), "unexpected sample identity or metric")
            values = list(map(int, row[5:]))
            require(values[0] > 0 and sum(values[1:3]) > 0, "missing timing")
            samples[name][turn, rank] = (values[0] / 1e6, sum(values[1:3]) / 1e3)
    require(next(table, None) is None and all(len(p) == 24 for p in permutations), "unbalanced experiment")
    return samples


def distribution(values):
    values = sorted(values)
    return {"median": round(median(values), 5), "min": round(values[0], 5), "max": round(values[-1], 5),
            "p95": round(values[(95 * len(values) - 1) // 100], 5)}


def summarize(samples, ranks, sizes):
    result = {"files": len(ranks), "source_bytes": sum(sizes[r] for r in ranks)}
    for metric, label in enumerate(("wall", "cpu")):
        totals = {name: [sum(samples[name][turn, i][metric] for i in ranks) for turn in range(24)]
                  for name in TOOLS}
        result[label + "_ms"] = {key: distribution(value) for key, value in totals.items()}
        relations = {}
        for a, b in (("hia", "fast"), ("fast", "rust"), ("fast", "cpp")):
            ratios = [t / u for t, u in zip(totals[a], totals[b])]
            slower = sum(median(samples[a][t, i][metric] for t in range(24)) >
                         median(samples[b][t, i][metric] for t in range(24)) for i in ranks)
            relations[a + "_over_" + b] = {
                "ratio_of_medians": round(median(totals[a]) / median(totals[b]), 5),
                "paired_ratios": distribution(ratios), "files_above_one": slower,
                "passes_above_one": sum(p > 1 for p in ratios),
            }
        result[label + "_comparisons"] = relations
    return result


def review(folder, root, comparison, public):
    base = APP["load_base"](comparison)
    rows, records = base["REF"]["inventory"](root)
    names = [Path(r["path"]).stem for r in rows]
    files = {name: (folder / name).read_bytes() for name in PUBLISHED}
    receipt = json.loads(files["receipt.json"])
    if public:
        require(all(digest(data) == PUBLISHED[name] for name, data in files.items()), "published file changed")
        prior = (comparison / "receipt.json").read_bytes()
        require(digest(prior) == "f2b493ea6a8a565243256edb3b3f933f74672fe79dbcf5a5e84036ab795432b2"
                and all(receipt["images"][k] == v for k, v in json.loads(prior)["binaries"].items()),
                "comparison executables changed")
    require(receipt["samples_sha256"] == digest(files["samples.csv"])
            and receipt["input_order"] == names and receipt["base"] == APP["BASE"]
            and receipt["inputs"] == APP["sources"]() and receipt["inputs"]["partition.hepta"] == APP["SOURCE"]
            and receipt["root"] == base["ROOT_COMMIT"] and receipt["tree"] == base["ROOT_TREE"]
            and receipt["compiler_sha256"] == base["SEED"] and receipt["flags"] == base["FLAGS"],
            "different inputs or flags")
    require(receipt["images"]["fast"] == {"sha256": APP["IMAGE"], "bytes": 79367, "static_exec": True}
            and receipt["images"]["hia"]["sha256"] == base["IMAGE"]
            and len(set(receipt["logical_cpus"])) == len(set(receipt["siblings"])) == 2,
            "different image or affinity")
    require(receipt["controls"] == {"alignment": 128, "invalid_entry_call": 128, "long_line": 2,
            "dense_row": 14, "insufficient": 43, "refusal": 11, "cyclic": 110, "singletons": 79},
            "different control set")
    verified = json.loads(files["workspaces.json"])
    require(verified == dict(core_programs=62, matched_modules=248, planner_blocks=209,
                             planner_functions=11, planner_image=APP["IMAGE"], planner_source=APP["SOURCE"],
                             records_sha256=base["REF"]["RECORDS"], verified_workspaces=62),
            "workspace verification incomplete")
    samples = read_samples(files["samples.csv"], base["COLUMNS"])
    sizes = [records[name]["bytes"] for name in names]
    ranks = sorted(range(62), key=sizes.__getitem__)
    per_file = {names[i]: {tool: round(median(samples[tool][t, i][0] * 1e3 for t in range(24)), 4)
                           for tool in TOOLS} for i in ranks}
    return {"all": summarize(samples, ranks, sizes), "smallest_16": summarize(samples, ranks[:16], sizes),
            "largest_16": summarize(samples, ranks[-16:], sizes), "file_medians_us": per_file,
            "receipt_sha256": digest(files["receipt.json"]), "samples_sha256": receipt["samples_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, default=HERE.parent / "hia_partition_compare")
    parser.add_argument("--root", type=Path, default=HERE.parents[1])
    parser.add_argument("--fresh", type=Path)
    options = parser.parse_args()
    data = review(options.fresh or HERE, options.root.resolve(), options.comparison, options.fresh is None)
    if options.fresh:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        require(data == json.loads((HERE / "summary.json").read_bytes()), "statistics changed")
        print("All four images, 5,952 process samples, 62 workspaces and 248 modules verified.")
