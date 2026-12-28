"""Offline checks for the eight-arm source scan results."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
ARMS = {"batch64", "plan64", "batch128", "plan128",
        "cpp", "rust", "cpp_native", "rust_native"}


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def validate(run):
    check(run["commit"] == "f94386a753e5812a18f73afab68d749010ac271d"
          and run["tree"] == "a7768d39cef0dbec630f9234afd56763db4b0ad9", "input tree")
    check(run["sources"] == {p: sha256((HERE / p).read_bytes()).hexdigest()
                             for p in ("choices.py", "run_plan.py")}, "driver source")
    check(run["control_calls"] == 128 and run["extra_buffers_per_arm"] == 98945, "controls")
    check(run["warmups_per_arm"] == 1, "warmup count")
    orders = run["order"]
    check(len(orders) == 112 and all(len(row) == 8 and set(row) == ARMS for row in orders),
          "arm completeness")
    for position in zip(*orders):
        check(Counter(position) == {a: 14 for a in ARMS}, "position imbalance")
    pairs = Counter((a, b) for row in orders for a, b in zip(row, row[1:]))
    check(pairs == {(a, b): 14 for a in ARMS for b in ARMS if a != b}, "adjacency imbalance")
    builds = run["builds"]
    check(set(builds) == ARMS, "missing library")
    for batch_bytes in (64, 128):
        baseline, tuned = [builds[f"{kind}{batch_bytes}"] for kind in ("batch", "plan")]
        for key in ("core_sha256", "source_sha256"):
            check(baseline[key] == tuned[key], "changed Core or source")
        check(baseline["plan_sha256"] is None and baseline["object_sha256"] != tuned["object_sha256"],
              "invalid comparison")
        plan = json.loads((HERE / f"plan{batch_bytes}.json").read_bytes())
        raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
        check(sha256(raw).hexdigest() == tuned["plan_sha256"] and
              plan["core_sha256"] == tuned["core_sha256"], "unbound machine plan")
    check(builds["plan128"]["source_sha256"] == sha256((HERE / "scan128.hepta").read_bytes()).hexdigest(),
          "retained HIA source")
    vectors = json.loads((HERE / "vectors.json").read_bytes())
    check(vectors["results_sha256"] == sha256((HERE / "results.json").read_bytes()).hexdigest()
          and set(vectors["static_operand_references"]) == ARMS, "vector report binding")
    for name, flag, level in [("rust", "-Ctarget-cpu=native", "-Copt-level=3"),
                               ("cpp", "-march=native", "-O3")]:
        normal, native = builds[name]["command"], builds[name + "_native"]["command"]
        check(flag in native and flag not in normal and level in normal and level in native,
              "control flags")
    check(set(run["corpora"]) == {"hia", "other_text"}, "input inventories")
    for name, corpus in run["corpora"].items():
        for kernel in ("count_lf", "count_starts"):
            row = corpus[kernel]
            check(set(row["samples_ns"]) == ARMS == set(row["summary"]), "incomplete timing group")
            for arm, samples in row["samples_ns"].items():
                check(len(samples) == 112 and all(type(v) is int and v > 0 for v in samples), "samples")
                ordered = sorted(samples)
                expected = dict(median_ns=median(ordered), p95_ns=ordered[106], p99_ns=ordered[110])
                check(row["summary"][arm] == expected, "incorrect sample summary")
            times = {arm: summary["median_ns"] for arm, summary in row["summary"].items()}
            print(name, kernel, "ms", {a: round(t / 1e6, 3) for a, t in times.items()})


if __name__ == "__main__":
    raw = (HERE / "results.json").read_bytes()
    check(sha256(raw).hexdigest() == "7d79e79716e252e2bf2f195f12c63f8c865710eef4836a8956ba5eac2e8b4b20", "receipt digest")
    validate(json.loads(raw))
    print("Verified 3,584 full-scan timings")
