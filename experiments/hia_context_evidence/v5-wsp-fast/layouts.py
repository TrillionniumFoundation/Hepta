"""Cross-check all saved measurements and summarize every sample across layouts."""

import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timing as t  # noqa:E402

NAMES = ("measurements", "reversed", "aligned")


def bodies(dest):
    symbols = (dest / "symbols.txt").read_text()
    base, text = t.old.disassembled_text(
        gzip.decompress((dest / "disassembly.txt.gz").read_bytes()).decode()
    )
    result = {}
    for method in ("rust", "cpp", "fast"):
        for gate in t.RULES:
            name = method + "_" + gate
            (match,) = re.findall(
                r"^([0-9a-f]+) ([0-9a-f]+) T " + name + "$", symbols, re.M
            )
            addr, size = map(lambda x: int(x, 16), match)
            blob = text[addr - base : addr - base + size]
            t.guard(len(blob) == size, "symbol bounds")
            result[name] = {
                "sha256": t.sha(blob),
                "bytes": size,
                "start": addr,
                "mod32": addr % 32,
            }
    return result


def main():
    files = t.unpack()
    data = [t.prepare(files, s) for s in t.SEEDS]
    t.guard([meta["sha256"] for _, meta in data] == t.STREAMS, "input digest")
    records = {}
    results = []
    layouts = {}
    expected = ["cpp.o", "rust.o"] + [
        m + "_" + k + ".o"
        for k in t.RULES
        for m in ("baseline", "stack", "placed", "fast")
    ]
    for i, name in enumerate(NAMES):
        dest = HERE / name
        meta = json.loads((dest / "build.json").read_text())
        (cmd,) = [c for c in meta["commands"] if "-no-pie" in c]
        t.guard(
            cmd[6:] == (list(reversed(expected)) if i == 1 else expected), "link order"
        )
        report = t.verify(dest, data, files)
        t.guard(
            t.dump(report).encode()
            == gzip.decompress((dest / "observed.json.gz").read_bytes()),
            "replay",
        )
        raw = gzip.decompress((dest / "raw.csv.gz").read_bytes()).decode()
        blocks, _ = t.validate(raw, data)
        for (trial, r, task, m), row in blocks.items():
            records[i * 2 + trial, r, task, m] = row
        result = bodies(dest)
        for k, v in result.items():
            if i == 0:
                continue
            t.guard(
                v["sha256"] == layouts[NAMES[0]]["functions"][k]["sha256"],
                "function bytes changed",
            )
            t.guard(i != 2 or v["mod32"] == 0, "aligned layout")
        layouts[name] = {
            "functions": result,
            "executable": meta["linked"]["sha256"],
            "build": report["build"],
            "noise_blocks": report["wall_gt_110pct_cpu"],
        }
        results.append(report)
    pooled = t.report(records, data[0][1], range(6))
    rows = []
    for i, task in enumerate(pooled):
        ratios = {}
        for m in t.MODES[:5]:
            key = "fast_over_" + m
            combined = task["paired_ratios"][key]
            ratios[m] = {
                "wall": combined["wall"],
                "cpu": combined["cpu"]["median"],
                "by_layout": [
                    r["pooled"][i]["paired_ratios"][key]["wall"]["median"]
                    for r in results
                ],
                "by_process": [
                    trial[i]["paired_ratios"][key]["wall"]["median"]
                    for r in results
                    for trial in r["by_trial"]
                ],
            }
        rows.append(
            {
                "task": i,
                "profile": task["profile"],
                "rule": task["rule"],
                "fast_over": ratios,
                "wall_ns_per_call": {
                    n: task["ns_per_call"][n]["wall"]["median"] for n in t.MODES
                },
            }
        )
    total = {
        k: sum(r[k] for r in results)
        for k in ("blocks", "calls", "preflight_calls", "wall_gt_110pct_cpu")
    }
    t.guard(total["blocks"] == len(records) == 5832, "sample count")
    print(t.dump({"totals": total, "layouts": layouts, "tasks": rows}), end="")


if __name__ == "__main__":
    main()
