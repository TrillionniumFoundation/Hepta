"""Audit the retained six-arm observations without loading any native code."""
from collections import Counter
from hashlib import sha256
import itertools
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "hia_state_workloads"
PIN = "29f682e7f3c78e679816b030ab0aa3a23c75ba62da7bdaa7e5658e04ca1fb732"
BASELINE = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def check(ok, key):
    if not ok:
        raise ValueError("leaf evidence mismatch: " + key)


def verify(data, before):
    check(data["baseline_sha256"] == BASELINE and data["build"] == before["build"] and
          data["datasets"] == before["datasets"], "ordinary artifacts and oracles")
    check(data["driver_sha256"] == digest(HERE / "measure_leaf.py"), "driver")
    for file, expected in data["sources"].items():
        check(expected == digest(HERE.parents[1] / "hepta" / file), file)
    for file, expected in before["sources"].items():
        check(expected == digest(PRIOR / file), file)
    check(data["post_run_verified"] is True and data["failures"] == 0, "run identity")
    for key in ("cpu", "kernel", "nice", "fields"):
        check(data[key] == before[key], key)
    check(data["affinity"] == before["cpu_affinity"], "CPU selection")
    for file, sha in before["artifacts"].items():
        check(data["artifacts"][file] == sha, "fixed control")
    arms = ["hia", "registers", "ranges", "compact", "cpp", "rust"]
    check(arms == data["arms"], "arms")
    for arm in arms:
        check(data["controls"][arm] == before["controls"]["hia"], "control result")
    reference = before["build"]["direct"]
    for mode in arms[1:4]:
        record = data["images"][mode]
        check(record["mode"] == mode and record["ordinary_object_sha256"] == reference["object_sha256"]
              and record["artifact_sha256"] == data["artifacts"][mode+".so"], "checked image")
        for key in ("target", "exports", "foreign_buffer_exports", "core_sha256"):
            check(record[key] == reference[key], "ABI or source")
        for task, count in (("histogram", 4), ("json_marks", 3)):
            fn = record["functions"][task]
            check(fn["frame"] <= reference["function_frames"][task] and
                  len(fn["elided"]) == (0 if mode == "registers" else count), "check inventory")
            if mode == "compact":
                check(fn["spill_words"] == 0 and fn["frame"] == 48, "spill-free workload")
            row, initial = data["counts"][mode][task], data["counts"]["hia"][task]
            check(0 < row["frame_references"] < initial["frame_references"] and
                  0 < row["instructions"] < initial["instructions"], "static counts")
    for task in ("histogram", "json_marks"):
        limits = [data["images"][mode]["functions"][task] for mode in arms[1:4]]
        check(limits[1]["elided"] == limits[2]["elided"] and
              limits[0]["entry"] == limits[1]["entry"] == limits[2]["entry"], "same range analysis")
    rounds = data["rounds"]
    check(len(rounds) == 24 and all(sorted(order) == sorted(arms) for order in rounds), "order")
    check(all(Counter(col) == {a: 4 for a in arms} for col in zip(*rounds)), "positions")
    pairs = Counter((a, b) for r in rounds for a, b in zip(r, r[1:]))
    check(pairs == {p: 4 for p in itertools.permutations(arms, 2)}, "adjacent pairs")
    expected = [(r, task, arm) for r, seq in enumerate([arms, *rounds], -1)
                for task in ["histogram", "json_marks"][::(-1 if r % 2 else 1)] for arm in seq]
    samples = {task: {arm: [] for arm in arms} for task in data["datasets"]}
    for row, group in zip(data["samples"], expected, strict=True):
        r, task, arm, values = row
        check((r, task, arm) == group and type(values) is list and
              all(type(v) is int and v >= 0 for v in values), "process")
        stats = dict(zip(data["fields"], values, strict=True))
        case = data["datasets"][task]
        check(stats["checked_bytes"] == case["reference_bytes"] and stats["chunks"] == case["chunks"]
              and stats["peak_hwm_kib"] >= stats["ready_hwm_kib"] > 0 and stats["elapsed_ns"] > 0,
              "output, time and memory")
        if r >= 0:
            samples[task][arm].append(stats)
    return samples


def summarize(samples):
    for task, rows in samples.items():
        print(task, "median_ms p95_ms peak_KiB ordinary/arm")
        median_hia = median(v["elapsed_ns"] for v in rows["hia"])
        for arm, stats in rows.items():
            check(len(stats) == 24, "round count")
            times = sorted(row["elapsed_ns"] for row in stats)
            print(arm, f"{median(times)/1e6:.3f} {times[22]/1e6:.3f}",
                  max(v["peak_hwm_kib"] for v in stats), f"{median_hia/median(times):.3f}")


if __name__ == "__main__":
    results, prior = HERE / "results.json", PRIOR / "results.json"
    check(digest(results) == PIN and digest(prior) == BASELINE, "published receipts")
    summarize(verify(json.loads(results.read_bytes()), json.loads(prior.read_bytes())))
