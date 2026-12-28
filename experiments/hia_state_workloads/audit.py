"""Audit the immutable native observations. Optionally replay all data oracles."""
import argparse
from collections import Counter
from itertools import permutations
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import STRIDES, datasets, digest, require
from measure import ARMS, COMMANDS, COMMIT, FIELDS, HERE, TREE, order, snapshot, sources

RESULTS = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"
EXPECTED = {
    "histogram": (4644, 135051864, 129, "e9f87367151b725136958632681d072f1592ec58e1b7e009878eafa9bf73ea62",
                  "d3e269fa960e6e404b73c613eb38ff203a59237a8777bdf94e19859ff568c81d"),
    "json_marks": (979, 24884893, 3039, "26e8f3f6025efa64f34303e8c0e5cd037900a947dd5f05d0bede05b0e96d2217",
                   "e759cdf27fad23cf4a6879ba69fde46cb72ece3975928814cac2e2a514358bf1"),
}


def check_data(data):
    require(set(data) == set(STRIDES), "workload set")
    for task, row in data.items():
        n = row["chunks"]
        require(tuple(row[k] for k in ("files", "bytes", "chunks", "sha256", "reference_sha256"))
                == EXPECTED[task], "data receipt")
        require(row["chunk"] == STRIDES[task] and ceil(row["bytes"]/row["chunk"]) == n, "chunks")
        if task == "histogram":
            require(len(row["totals"]) == 256 and sum(row["totals"]) == row["bytes"] and
                    row["reference_bytes"] == 2056*n, "bins and complete outputs")
        else:
            stats = row["symbols"]
            require(sum(stats.values()) == row["bytes"] and stats["1"] == stats["2"] and
                    stats["91"] == stats["93"] and stats["123"] == stats["125"], "JSON positions")
            require(row["boundary_states"] == {"0": 997, "1": 2022, "2": 20} and
                    row["reference_bytes"] == row["bytes"] + 8*n, "cross-chunk states")


def audit(report):
    require(report["commit"] == COMMIT and report["tree"] == TREE and
            report["sources"] == sources(), "compiler, sources and workload")
    require(report["post_run_verified"] and report["failures"] == 0, "native failures or stale inputs")
    require(report["build"]["commands"] == COMMANDS and tuple(report["arms"]) == ARMS, "comparators")
    direct = report["build"]["direct"]
    require(direct["profile"] == "hepta.hia.program.direct-linux-x86_64-borrowed-bytes.v1" and
            direct["machine_plan_sha256"] is None and direct["exports"] == list(STRIDES) and
            direct["artifact_sha256"] == report["artifacts"]["hia.so"], "ordinary checked route")
    claims = direct["claims"]
    require(claims["standalone_core_reverified"] and claims["direct_machine_code"] and
            all(not claims[key] for key in ("fallback_used", "llvm_codegen_used", "rust_codegen_used",
                                            "c_codegen_used", "backend_refinement_proved")), "claim scope")
    for arm in ARMS:
        require(report["controls"][arm] == dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b"")),
                "boundary controls")
    require(report["negative_controls"] == [[task, arm, 71, expected] for task, expected in
            (("histogram", "MISMATCH 984 0 1"), ("json_marks", "MISMATCH 0 0 123")) for arm in ARMS],
            "incorrect references must fail")
    check_data(report["datasets"])
    require(tuple(report["fields"]) == FIELDS and report["order"] == order(), "columns and trial order")
    require(Counter(map(tuple, order())) == {row: 4 for row in permutations(ARMS)}, "balanced permutations")
    schedule = [(r, task, arm) for r, sequence in enumerate([list(ARMS), *order()], start=-1)
                for task in list(STRIDES)[::(-1 if r % 2 else 1)] for arm in sequence]
    records = {(task, arm): [] for task in STRIDES for arm in ARMS}
    for row, expected in zip(report["runs"], schedule, strict=True):
        r, task, arm, values = row
        require((r, task, arm) == expected and type(values) is list and
                all(type(number) is int and number >= 0 for number in values), "observed process")
        info = dict(zip(FIELDS, values, strict=True))
        data = report["datasets"][task]
        require(info["checked_bytes"] == data["reference_bytes"] and info["chunks"] == data["chunks"],
                "complete comparison")
        require(info["elapsed_ns"] > 0 and info["peak_hwm_kib"] >= info["ready_hwm_kib"] > 0 and
                info["user_us"] + info["system_us"] > 0, "time and resources")
        if r >= 0:
            records[task, arm].append(info)
    return records


def summarize(records):
    print("workload arm median_ms p95_ms median_cpu_ms max_hwm_KiB max_major_faults HIA_ratio")
    for (task, arm), rows in records.items():
        require(len(rows) == 24, "rounds")
        elapsed = sorted(row["elapsed_ns"] for row in rows)
        native = median(row["elapsed_ns"] for row in records[task, "hia"])
        print(task, arm, f"{median(elapsed)/1e6:.3f}", f"{elapsed[ceil(.95*len(rows))-1]/1e6:.3f}",
              f'{median(row["user_us"]+row["system_us"] for row in rows)/1e3:.3f}',
              max(row["peak_hwm_kib"] for row in rows), max(row["major_faults"] for row in rows),
              f"{native/median(elapsed):.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="optional clean checkout for complete data replay")
    args = parser.parse_args()
    raw = (HERE / "results.json").read_bytes()
    require(digest(raw) == RESULTS, "native run digest")
    report = json.loads(raw)
    summarize(audit(report))
    if args.source is not None:
        root = args.source.resolve()
        files = snapshot(root)
        with tempfile.TemporaryDirectory() as folder:
            require(datasets(root, files, Path(folder)) == report["datasets"], "fresh complete oracles")
        print("Verified both full inputs, states, all byte labels and all frequency bins")
