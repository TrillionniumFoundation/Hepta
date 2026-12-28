"""Verify identical corpora, vendored controls and full-run counters."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
STREAM = HERE.parent / "hia_leaf_stream"
ORIGINAL = HERE.parent / "hia_state_workloads"
PIN = "bde94041eaf2a871e07f04d97fcc3e1ad1af0fb336a1a84259df25c74c9ad858"
PREVIOUS = "284f5e2024758307befb81f34e6b1fe19e748a2cc76586d73b9339c019784aad"
BASE = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"
ARMS = ["compact", "tables", "cpp", "rust", "cpp_matched", "rust_matched"]
TASKS = ["histogram", "json_marks", "ci_record"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError("matched comparison mismatch: " + label)


def verify(data, prior, initial):
    need(data["schema"] == "hepta.hia.leaf-matched.v1" and data["previous"] == PREVIOUS, "provenance")
    need(data["sources"] == {file: digest(HERE / file)
                             for file in ("measure.py", "matched.rs", "matched.cpp")}, "sources")
    need(digest(STREAM / "measure.py") == prior["driver_sha256"] and
         all(digest(ORIGINAL / f) == v for f, v in initial["sources"].items()), "drivers")
    for key in ("cpu", "kernel", "affinity", "nice", "datasets", "fields"):
        need(data[key] == prior[key], key)
    artifacts = {f: prior["artifacts"][f] for f in ("observe", "compact.so", "tables.so", "cpp.so", "rust.so")}
    artifacts["cpp_matched.so"] = "4704420b5bc4e501269beded2b3e0b3d81ab6ec824d5e9d259ba66fc9dc86a79"
    artifacts["rust_matched.so"] = "30a95f62e7c0624754354d87402c81b3db2242d3672840f3b81771bc1626e928"
    need(data["artifacts"] == artifacts, "fixed binaries")
    for lang, ext in (("cpp", "cpp"), ("rust", "rs")):
        command = initial["build"]["commands"][lang].copy()
        need(command[-3:] == ["tasks."+ext, "-o", lang+".so"], "ordinary command")
        command[-3:] = ["matched."+ext, "-o", lang+"_matched.so"]
        need(data["commands"][lang+"_matched"] == command, "matched command")
    need(data["arms"] == ARMS and data["failures"] == 0 and data["post_run_verified"] is True, "success")
    need(data["controls"] == {a: initial["controls"]["hia"] for a in ARMS}, "ABI controls")
    errors = [("histogram", 984, 0, 1), ("histogram", 2055, 1, 0),
              ("json_marks", 0, 122, 123), ("json_marks", 8, 1, 0)]
    need(data["negative_controls"] == [
        [task, arm, pos, 71, f"MISMATCH {pos} {bad} {good}"]
        for task, pos, bad, good in errors for arm in ARMS], "negative controls")
    rounds = data["rounds"]
    need(len(rounds) == 24 and all(sorted(r) == sorted(ARMS) for r in rounds), "rounds")
    need(all(Counter(col) == {a: 4 for a in ARMS} for col in zip(*rounds)), "positions")
    pairs = Counter((x, y) for r in rounds for x, y in zip(r, r[1:]))
    need(pairs == {p: 4 for p in permutations(ARMS, 2)}, "adjacent pair balance")
    expected = [(r, TASKS[(i+r) % 3], a) for r, order in enumerate([ARMS, *rounds], -1)
                for i in range(3) for a in order]
    measured = {task: {a: [] for a in ARMS} for task in TASKS}
    for key, row in zip(expected, data["samples"], strict=True):
        r, task, arm, fields = row
        need((r, task, arm) == key and type(fields) is list and
             all(type(x) is int and x >= 0 for x in fields), "process")
        stats = dict(zip(data["fields"], fields, strict=True))
        case = data["datasets"][task]
        need(stats["chunks"] == case["chunks"] and stats["checked_bytes"] == case["reference_bytes"] and
             stats["peak_hwm_kib"] >= stats["ready_hwm_kib"] > 0 and stats["elapsed_ns"] > 0,
             "coverage and counters")
        if r >= 0:
            measured[task][arm].append(stats)
    return measured


def controls(data, prior, initial):
    for key, path in (
        ("sample removed", ("samples",)), ("wrong compiler flags", ("commands", "rust_matched")),
        ("wrong image", ("artifacts", "cpp_matched.so")), ("different input", ("datasets", "ci_record", "bytes")),
        ("ABI", ("controls", "rust_matched", "calls")), ("position", ("rounds", 0, 0)),
        ("missing verification", ("samples", 20, 3, -1)), ("negative failure", ("negative_controls", 1, 3)),
    ):
        doc = deepcopy(data)
        ref = doc
        for field in path[:-1]:
            ref = ref[field]
        ref[path[-1]] = ref[path[-1]][:-1] if key == "sample removed" else 0
        try:
            verify(doc, prior, initial)
        except (ValueError, TypeError):
            continue
        raise ValueError("unexpected acceptance " + key)


if __name__ == "__main__":
    files = [f / "results.json" for f in (HERE, STREAM, ORIGINAL)]
    need([digest(f) for f in files] == [PIN, PREVIOUS, BASE], "published receipts")
    args = [json.loads(f.read_bytes()) for f in files]
    measured = verify(*args)
    controls(*args)
    for task, arms in measured.items():
        print(task, "median_ms and p95_ms")
        for arm, stats in arms.items():
            ns = [v["elapsed_ns"] for v in stats]
            pairs = [x["elapsed_ns"]/y for x, y in zip(arms["tables"], ns, strict=True)]
            print(arm, f"{median(ns)/1e6:.3f} {sorted(ns)[22]/1e6:.3f}",
                  f"paired HIA/arm {median(pairs):.4f}", "HIA faster", sum(p < 1 for p in pairs))
