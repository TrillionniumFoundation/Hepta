"""Verify HIA records, all 46,008 observations, and paired effects on the same batches."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / "confirm_pack.py"))
P, require, digest, pin = (C[k] for k in ("P", "require", "digest", "pin"))
REPORT = "eadf6f7a693e2366393f309b8718539923ddc0e28f85be29b217de8040180779"
REFERENCE = "b28870ba7b589eeca136b4dc2cba64a84452c4794b3c8bd4e41d965e6dde11c4"
HEADER = ("block", "round", "source", "position", "tool", "wall_ns", "user_us", "system_us",
          "voluntary", "involuntary", "minor_faults", "major_faults")


def bindings(doc, prior):
    require(doc["schema"] == "hia.records.pack.v1" and doc["extra"] == P["EXTRA"]
            and doc["authors"] == P["inputs"]() and doc["rounds"] == 18, "study")
    for key in ("seed", "bulk", "files", "tree", "flags", "flat_image", "words", "controls",
                "swap_per_compiler", "candidate", "batch", "new_generations", "words_runner_sha256",
                "inventory", "source", "reference", "generations", "patch"):
        require(doc[key] == prior[key], "different " + key)
    programs, tools = doc["programs"], doc["binaries"]
    require(set(programs) == set(P["IMAGES"]) and set(tools) == {*P["TOOLS"], "reader", "planner"},
            "image inventory")
    require(all(d["static_exec"] is True and d["bytes"] > 0 for d in tools.values()), "static executables")
    for key in ("borrow_words", "planner", "reader"):
        require(tools[key] == prior["binaries"][key], "prior products")
    for key, (src, product) in P["IMAGES"].items():
        require(programs[key]["sha256"] == src and tools[key]["sha256"] == product, "generated images")
    for key in ("single", "literal"):
        require(len(pin(HERE / (key + ".hepta"), programs[key]["sha256"])) == programs[key]["bytes"], "assembly")
    a, b, c, d = doc["blocks"]
    require(a["logical_cpus"] == d["logical_cpus"] and b["logical_cpus"] == c["logical_cpus"]
            and len(b["logical_cpus"]) == len(set(doc["siblings"])) == 2
            and set(b["logical_cpus"]) < set(a["logical_cpus"]), "affinity")
    previous = None
    for k, block in enumerate(doc["blocks"]):
        start, end = (datetime.fromisoformat(block[x]) for x in ("start", "finish"))
        require(block["block"] == k and start < end and (previous is None or previous <= start), "block order")
        previous = end


def validate(v, doc, report_sha):
    require(v["report"] == report_sha and v["frames"] == 71 and v["agent"] == C["AGENT"]
            and v["compiler"] == doc["seed"] and v["candidate"] == doc["new_generations"][-1]["sha256"]
            and v["source"] == doc["source"] and v["tree"] == doc["tree"]
            and v["checker"] == digest((HERE / "confirm_pack.py").read_bytes())
            and all(v[k] == C[name] for k, name in (("measure", "MEASURE"), ("bulk", "BULK_CHECK"),
                                                      ("words", "WORD_CHECK"))), "validation tools")
    require(v["transcript"] == "4679be6e35678019ad763a018469724dae9a0124c124f9d1188e7e446320bc82"
            and sum(v["controls"].values()) == 4043 and v["controls"]["original"] == 75
            and v["controls"]["fallback"] + v["controls"]["late"] == 141, "control transcript")
    require(set(v["vm"]) == set(P["IMAGES"]) and set(v["vm"].values()) == {30}, "VM observations")
    for name, (src, image) in P["IMAGES"].items():
        normal, strict = v["images"][name]["normal"], v["images"][name]["specialized"]
        require(normal["source"] == src and normal["candidate"] == image and
                all(normal[k] != strict[k] for k in ("source", "original", "candidate")), "strict profile")
        if name in ("literal", "single"):
            data = (HERE / (name + ".hepta")).read_bytes()
            require(digest(C["strict"](name, data)) == strict["source"], "strict program")


def samples(folder, item):
    index = item["block"]
    path = folder / f"block-{index}.csv"
    pin(path, item["sha256"])
    data, slots, pairs = [], Counter(), Counter()
    with path.open() as stream:
        reader = csv.reader(stream)
        require(tuple(next(reader)) == HEADER, "columns")
        for turn, rank, order in P["schedule"](index):
            for slot, key in enumerate(order):
                row = next(reader, None)
                require(row and len(row) == 12 and row[:5] == list(map(str, (index, turn, rank, slot, key))),
                        "sample order")
                values = [int(v) for v in row[5:]]
                require(values[0] > 0 and min(values) >= 0, "sample resources")
                slots[rank, key, slot] += 1
                if slot:
                    pairs[rank, order[slot - 1], key] += 1
                data.append((index, turn, rank, key, values))
        require(next(reader, None) is None and len(data) == 11502, "sample count")
        require(len(slots) == 71 * 81 and len(pairs) == 71 * 72
                and set(slots.values()) == set(pairs.values()) == {2}, "order balance")
    return data


def summary(rows):
    groups = defaultdict(lambda: defaultdict(lambda: [0] * 7))
    per_batch = defaultdict(lambda: defaultdict(list))
    for i, turn, rank, key, values in rows:
        total = groups[key][i, turn]
        for k, val in enumerate(values):
            total[k] += val
        per_batch[key][rank].append(values[0])
    metrics = {}
    for key, times in groups.items():
        metrics[key] = dict(wall_ms=round(median(v[0] for v in times.values()) / 1e6, 3),
                            cpu_ms=round(median(v[1] + v[2] for v in times.values()) / 1000, 3),
                            system_ms=round(median(v[2] for v in times.values()) / 1000, 3),
                            minor_faults=median(v[5] for v in times.values()),
                            major_faults=sum(v[6] for v in times.values()))
    pairs = {}
    for x, y in (("stream", "borrow_words"), ("blocks", "stream"), ("scatter", "blocks"),
                 ("slim", "scatter"), ("single", "slim"), ("literal", "single"), ("single", "borrow_words"),
                 ("literal", "borrow_words"), ("single", "rust"), ("single", "cpp"),
                 ("literal", "rust"), ("literal", "cpp")):
        a, b = groups[x], groups[y]
        ratios = [v[0] / b[k][0] for k, v in a.items()]
        cpu = [(v[1] + v[2]) / (b[k][1] + b[k][2]) for k, v in a.items()]
        pairs[f"{x}/{y}"] = dict(wall_ratio=round(median(ratios), 5), cpu_ratio=round(median(cpu), 5),
                                 passes_faster=sum(r < 1 for r in ratios),
                                 batches_faster=sum(median(per_batch[x][i]) < median(per_batch[y][i]) for i in range(71)))
    return dict(passes=len(groups["single"]), invocations=len(rows), measured=metrics, paired=pairs)


def analyze(records, prior, validation):
    raw = (records / "report.json").read_bytes()
    require(records.resolve() != HERE or digest(raw) == REPORT, "study receipt")
    report = json.loads(raw)
    bindings(report, json.loads(pin(prior / "report.json", REFERENCE)))
    validate(json.loads(validation.read_bytes()), report, digest(raw))
    runs = [samples(records, e) for e in report["blocks"]]
    return dict(blocks=[summary(d) for d in runs], pooled=summary(sum(runs, [])),
                unrestricted=summary(runs[0] + runs[3]), bound=summary(runs[1] + runs[2]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=HERE)
    p.add_argument("--prior", type=Path, default=HERE.parent / "hia_records_words")
    p.add_argument("--validation", type=Path, default=HERE / "validation.json")
    print(json.dumps(analyze(**vars(p.parse_args())), indent=2, sort_keys=True))
