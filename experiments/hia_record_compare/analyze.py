"""Audit the raw trace, batch identities and paired full-pass comparisons."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / "measure_records.py"))
P = runpy.run_path(str(HERE.parent / "hia_partition_compare/analyze.py"))
require, sha = M["require"], M["sha"]
PIN = "1c943d130055af499c9898d869a4cff18f620abaed54cc0c8184ffe1c4333e28"


def check(d, raw, source):
    require(d["schema"] == "hia.records.process.v1" and d["source"] == M["HEAD_ID"]
            and d["tree"] == M["TREE"] and d["files"] == M["local"]()
            and d["flags"] == P["MEASURE"]["FLAGS"] and d["compiler"] == P["MEASURE"]["SEED"],
            "compiler or inputs changed")
    require(d["reference"] == sha(source) == M["RESULTS"], "expected reference")
    original = json.loads(source)
    for name in ("hia", "reader"):
        require(d["binaries"][name]["sha256"] == original["batch" if name == "hia" else name], name)
    require(d["binaries"]["planner"]["sha256"] == P["MEASURE"]["IMAGE"]
            and set(d["binaries"]) == {"hia", "cpp", "rust", "planner", "reader"}
            and all(v["static_exec"] is True for v in d["binaries"].values()), "tools")
    controls = M["controls"]()
    transcript = sha256()
    for frame, reply in controls:
        transcript.update(sha256(frame).digest()+sha256(reply or b"").digest()+bytes([0 if reply else 2]))
    require(sum(y is None for _, y in controls) == 44 and len(controls) == 75 and
            transcript.hexdigest() == d["controls"] == M["TRANSCRIPT"], "controls")
    sizes, groups = [], defaultdict(list)
    for name, size, *record in d["inventory"]:
        require(64 <= size <= 900000 and record[0] == (groups[name][-1][1] if groups[name] else 0)
                and record[1] > record[0], "extent or cursor")
        groups[name].append(record)
        sizes.append(size)
    require(len(groups) == 62 and len(sizes) == 71 and list(groups) == list(original["rows"])
            and sum(rows[-1][1] for rows in groups.values()) == 2112, "coverage")
    for name, rows in groups.items():
        ref = original["rows"][name]
        require(sha(M["wire"](rows)) == ref["batch_sha256"] and rows[-1][1] == ref["functions"]
                and len(rows) == ref["batches"] and sum(r[-1] for r in rows) == ref["bytes"], name)
    require(len(d["blocks"]) == 2 and len(d["blocks"][1]["logical_cpus"]) == 2
            and set(d["blocks"][1]["logical_cpus"]) < set(d["blocks"][0]["logical_cpus"]), "affinity")
    series = P["read_samples"](raw, 71)
    require(sha(raw) == d["samples"], "sample hash")
    result = {"output_bytes": sum(r[-1] for rows in groups.values() for r in rows),
              "input_bytes": sum(sizes), "timed": sum(len(rows) for rows in series.values())}
    for label, block in (("original", [0]), ("pair", [1]), ("both", [0, 1])):
        section = P["section"](series, range(71), block, sizes)
        section["batches"] = section.pop("files")
        for v in section["ratios"].values():
            v["batches_hia_slower"] = v.pop("files_hia_slower")
        result[label] = section
    return result


def audit():
    meta = (HERE/"receipt.json").read_bytes()
    require(sha(meta) == PIN, "receipt pin")
    source = (HERE.parent/"hia_workspace_frontend/results.json").read_bytes()
    return check(json.loads(meta), (HERE/"samples.csv").read_bytes(), source)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
