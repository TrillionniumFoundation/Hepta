"""Recompute the five-process summary from JSON Lines using only the standard library."""
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
LABELS = ["source", "alternative", "same", "leaf8", "leaf3", "gcc", "clang", "rust"]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def summarize(path):
    results = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(len(results) == 5, "expected five process reports")
    require(all(r.get("schema") == "hia.live-objects.timing.v3" for r in results), "unbound report")
    require(len({bytes.fromhex(r["run_nonce"]) for r in results}) == 5
            and all(len(r["run_nonce"]) == 32 for r in results), "duplicate process observation")
    values = {k: [] for k in LABELS}
    for run in results:
        require(run["schema"] == "hia.live-objects.timing.v3" and run["distinct_fds"] == run["distinct_files"] == 27,
                "unbound report")
        for key in ("cpu_model", "pinned_cpu", "tools", "objects", "library"):
            require(run[key] == results[0][key], "host or build changed")
        for key, name in (("observation_sha256", "observation.json"), ("driver", "benchmark.py"),
                          ("measure", "measure.c")):
            require(run[key] == sha256((HERE / name).read_bytes()).hexdigest(), "driver changed")
        require(run["order_labels"] == LABELS and run["inputs"] == 65536 and run["repeat"] == 16
                and run["rounds"] == 24, "workload changed")
        require([t["seed"] for t in run["trials"]] == [40507, 40519, 40529], "seed inventory")
        for trial in run["trials"]:
            require(trial["before_and_after"] is True and trial["cross_label_refusals"] == 56,
                    "missing loader checks")
            bound = trial["bindings"]
            require(set(bound) == set(LABELS) | {"check_all", "measure"}
                    and bound == results[0]["trials"][0]["bindings"], "different mapped symbols")
            for k in LABELS:
                require(bound[k]["text_sha256"] == run["objects"][k]["text_sha256"]
                        and 0 < bound[k]["symbol_bytes"] <= run["objects"][k]["text_bytes"], "symbol binding")
            rng = random.Random(trial["seed"])
            for _ in range(65536 + 49152):
                rng.getrandbits(32)
            permutation = list(range(8))
            rng.shuffle(permutation)
            require(trial["loaded"] == permutation, "load order")
            order = trial["order"]
            for i, actual in enumerate(order):
                shift = i % 8
                if not shift:
                    rng.shuffle(permutation)
                require(actual == permutation[shift:] + permutation[:shift], "timing order")
            require(len(order) == 24 and all(sorted(row) == list(range(8)) for row in order), "order")
            require(all(sorted(col) == list(range(8)) for start in (0, 8, 16)
                        for col in zip(*order[start:start + 8], strict=True)), "position balance")
            require(set(trial["ns"]) == set(LABELS)
                    and all(len(xs) == 24 and all(type(x) is int and x > 0 for x in xs)
                            for xs in trial["ns"].values()), "timing sample")
        for k in LABELS:
            process = median(x for t in run["trials"] for x in t["ns"][k]) / (65536 * 16)
            require(abs(process - run["ns_per_indirect_call"][k]) <= 0.00000501, "reported median")
            values[k].append(process)
    objects = results[0]["objects"]
    require(len({objects[k]["text_sha256"] for k in ("leaf3", "rust", "clang")}) == 1,
            "the three small controls differ")
    return {k: {"median_ns": round(median(v), 5), "min_ns": round(min(v), 5), "max_ns": round(max(v), 5),
                "text_bytes": objects[k]["text_bytes"]} for k, v in values.items()}


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "timing.jsonl"
    print(json.dumps(summarize(path), sort_keys=True, indent=2))
