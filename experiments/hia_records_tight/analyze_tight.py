"""Verify HIA records, all 110,192 observations, and paired effects on the same batches."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / "confirm_tight.py"))
P, require, digest, pin = (C[k] for k in ("P", "require", "digest", "pin"))
REPORT = "4b8f0c1766f1582c79b9a5f7a97fd12334277eeb4b23400bca6ea5970eb74061"
PACK_REPORT = "eadf6f7a693e2366393f309b8718539923ddc0e28f85be29b217de8040180779"
REFERENCE = PACK_REPORT
REPEAT = runpy.run_path(str(HERE / "repeat_tight.py"))
HEADER = ("block", "round", "source", "position", "tool", "wall_ns", "user_us", "system_us",
          "voluntary", "involuntary", "minor_faults", "major_faults")


def bindings(doc, prior):
    require(doc["schema"] == "hia.records.tight.v1" and doc["extra"] == P["EXTRA"]
            and doc["authors"] == P["inputs"]() and doc["rounds"] == 24 and doc["pack"] == P["PACK"], "study")
    for key in ("seed", "bulk", "files", "tree", "flags", "flat_image", "words", "controls",
                "swap_per_compiler", "candidate", "batch", "new_generations", "words_runner_sha256",
                "inventory", "source", "reference", "generations", "patch"):
        require(doc[key] == prior[key], "different " + key)
    programs, tools = doc["programs"], doc["binaries"]
    require(set(programs) == set(P["IMAGES"]) and set(tools) == {*P["TOOLS"], "reader", "planner"},
            "image inventory")
    require(all(d["static_exec"] is True and type(d["bytes"]) is int and d["bytes"] > 0 for d in tools.values()), "static executables")
    for key in ("single", "planner", "reader"):
        require(tools[key] == prior["binaries"][key], "prior products")
    for key, (src, product) in P["IMAGES"].items():
        require(programs[key]["sha256"] == src and tools[key]["sha256"] == product, "generated images")
    for key in ("short", "aggr", "loads"):
        require(len(pin(HERE / (key + ".hepta"), programs[key]["sha256"])) == programs[key]["bytes"], "assembly")
        strict = C["strict"](key, (HERE / (key + ".hepta")).read_bytes())
        require(strict != (HERE / (key + ".hepta")).read_bytes(), "strict command")
    for kind, (source, cli, image) in P["COMPILERS"].items():
        q = doc["copy_compilers"][kind]
        chain = q["generations"]
        require(q["source"] == source and q["flat"] == image and len(chain) == 3
                and chain[0] != chain[1] == chain[2] and chain[2]["sha256"] == cli, "compiler chain")
        for profile in ("loads", "aggr", "short"):
            r = programs[kind+"_"+profile]
            require(r == dict(programs[profile], compiler=kind) and programs[profile]["compiler"] == "borrow",
                    "shared assembly")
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
            and v["checker"] == digest((HERE / "confirm_tight.py").read_bytes())
            and all(v[k] == C[name] for k, name in (("measure", "MEASURE"), ("bulk", "BULK_CHECK"),
                                                      ("words", "WORD_CHECK"))), "validation tools")
    require(v["transcript"] == "4679be6e35678019ad763a018469724dae9a0124c124f9d1188e7e446320bc82"
            and sum(v["controls"].values()) == 4043 and v["controls"]["original"] == 75
            and v["controls"]["fallback"] + v["controls"]["late"] == 141, "control transcript")
    require(v["lexical"] == {"accepted": 543, "rejected": 825} and
            v["lexical_sha256"] == "a0526462066808d0c28ba8c9494a05ddae5fcc4a3bd4e1bbf709456605b2884e",
            "extra lexical cases")
    require(set(v["vm"]) == set(P["IMAGES"]) and set(v["vm"].values()) == {30}, "VM observations")
    for name, (src, image) in P["IMAGES"].items():
        normal, strict = v["images"][name]["normal"], v["images"][name]["specialized"]
        require(normal["source"] == src and normal["candidate"] == image and
                all(normal[k] != strict[k] for k in ("source", "original", "candidate")), "strict profile")
        if name in ("loads", "short", "aggr"):
            data = (HERE / (name + ".hepta")).read_bytes()
            require(digest(C["strict"](name, data)) == strict["source"], "strict program")


def samples(folder, item, repeated=False):
    index = item["block"]
    prefix, size, rounds, times, schedule = (("repeat", 5, 20, 4, REPEAT["order"]) if repeated else
                                               ("block", 12, 24, 2, P["schedule"]))
    path = folder / f"{prefix}-{index}.csv"
    pin(path, item["sha256"])
    data, slots, pairs = [], Counter(), Counter()
    with path.open() as stream:
        reader = csv.reader(stream)
        require(tuple(next(reader)) == HEADER, "columns")
        for turn, rank, order in schedule(index):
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
        require(next(reader, None) is None and len(data) == 71*size*rounds, "sample count")
        require(len(slots) == 71*size*size and len(pairs) == 71*size*(size-1)
                and set(slots.values()) == set(pairs.values()) == {times}, "order balance")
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
    contrast = [(key, ref) for key in P["IMAGES"] for ref in ("single", "rust", "cpp") if key != ref]
    contrast += [(kind+"_"+name, name) for kind in P["COMPILERS"] for name in ("loads", "short", "aggr")]
    contrast += [("short", "loads"), ("aggr", "short")]
    for x, y in contrast:
        if x not in groups or y not in groups:
            continue
        a, b = groups[x], groups[y]
        ratios = [v[0] / b[k][0] for k, v in a.items()]
        cpu = [(v[1] + v[2]) / (b[k][1] + b[k][2]) for k, v in a.items()]
        pairs[f"{x}/{y}"] = dict(wall_ratio=round(median(ratios), 5), cpu_ratio=round(median(cpu), 5),
                                 passes_faster=sum(r < 1 for r in ratios),
                                 batches_faster=sum(median(per_batch[x][i]) < median(per_batch[y][i]) for i in range(71)))
    return dict(passes=len(groups["single"]), invocations=len(rows), measured=metrics, paired=pairs)


def qualify(q, doc):
    study = runpy.run_path(str(HERE / "qualify.py"))
    require(q["base"] == doc["source"] and q["tree"] == doc["tree"] and q["authors"] == doc["authors"]
            and q["verifier"] == digest((HERE / "qualify.py").read_bytes()), "cold verifier")
    require(q["stock"]["tests"] == 26 and sum(q["counts"].values()) == 681, "reference controller")
    for kind, (source, cli, flat) in P["COMPILERS"].items():
        profile = q["profiles"][kind]
        cold = profile["cold"]
        require(cold["generations"] == [flat]*3 and cold["cold_checks"] == 11 and cold["checks"] == 5157
                and cold["sources"] == 2110 and 0 < cold["elapsed_ns"] <= 180000000000, "fixed Core")
        require(profile["cli"] == cli and profile["changes"]["examples/hia_bootstrap/selfhost.hepta"] == source
                and profile["changes"]["tools/generate_hia_selfhost.py"] == study["PIN"][kind][0]
                and profile["changes"]["docs/HIA_SELFHOST_CORE_SUPPORT.json"] == study["PIN"][kind][1],
                "candidate source")
        require(profile["stdio"]["tests"] == 26 and len(profile["stdio"]["products"]) == 7 and
                profile["stdio"]["pending"] == q["stock"]["pending"] and len(q["stock"]["pending"]) == 3 and
                all(profile["compared"][k]["pairs"] == 1206 for k in ("input", "output")), "stdio")
        require(profile["cases"] == {"accepted": 1232, "refusals": 79} and profile["payload"] ==
                digest(bytes.fromhex(study["EMIT"]["PAYLOADS"][kind])) and profile["transcript"] ==
                "598641dced0d841e848200b4d6fe33913a95987e79e3cec5398d59658c9f27f5", "copy checks")
    require(q["profiles"]["pair"]["compared"] == q["profiles"]["lanes"]["compared"], "same outputs")


def verify_repeat(folder, prior, pin_sha):
    data = json.loads((folder / "repeat.json").read_bytes())
    require(data["schema"] == "hia.records.tight-repeat.v1" and data["parent"] == pin_sha
            and data["source"] == prior["source"] and data["controls"] == prior["controls"]
            and data["extra"] == prior["extra"] and data["runner"] == digest((HERE / "repeat_tight.py").read_bytes())
            and data["images"] == {k: prior["binaries"][k] for k in REPEAT["TOOLS"]}, "repeat inputs")
    require(len(data["blocks"]) == 4, "repeat blocks")
    end = datetime.fromisoformat(prior["blocks"][-1]["finish"])
    runs = []
    for k, block in enumerate(data["blocks"]):
        start, finish = (datetime.fromisoformat(block[f]) for f in ("start", "finish"))
        require(block["block"] == k and block["slot"] == 3-k and end <= start < finish
                and block["logical_cpus"] == prior["blocks"][k]["logical_cpus"], "repeat order")
        end = finish
        runs.append(samples(folder, block, True))
    return view(runs)


def view(runs):
    return dict(blocks=[summary(d) for d in runs], pooled=summary(sum(runs, [])),
                unrestricted=summary(runs[0] + runs[3]), bound=summary(runs[1] + runs[2]))


def analyze(records, prior, validation, qualification, repeat):
    raw = (records / "report.json").read_bytes()
    require(records.resolve() != HERE or digest(raw) == REPORT, "study receipt")
    report = json.loads(raw)
    bindings(report, json.loads(pin(prior / "report.json", REFERENCE)))
    validate(json.loads(validation.read_bytes()), report, digest(raw))
    qualify(json.loads(qualification.read_bytes()), report)
    runs = [samples(records, e) for e in report["blocks"]]
    return dict(initial=view(runs), repeat=verify_repeat(repeat, report, digest(raw)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=HERE)
    p.add_argument("--prior", type=Path, default=HERE.parent / "hia_records_pack")
    p.add_argument("--validation", type=Path, default=HERE / "validation.json")
    p.add_argument("--qualification", type=Path, default=HERE / "qualification.json")
    p.add_argument("--repeat", type=Path, default=HERE)
    print(json.dumps(analyze(**vars(p.parse_args())), indent=2, sort_keys=True))
