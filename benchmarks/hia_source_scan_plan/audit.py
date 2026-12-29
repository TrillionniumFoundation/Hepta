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


HISTORICAL_DRIVER = "5b8522f5ef153fc3bae8c333e9ceb613b939ecce154a806ff989ff2c97eb38bf"
CURRENT_DRIVER = "6d986b6aeb66b2d2bd5576e3a3817d8e8dff369dcbabc9e63bb59181d8403cf9"
HEAD = "d3d94b3341bc342575154e42235e939b37a4210c"
TREE = "164d5bb4ea00f549f47ed8ca2e45bd202f2173c7"
OBSERVATIONS = {
    "a": "129732be9c256920c21c24d03ebb3c35bc8e47ceca85f96832766781fa99b42e",
    "b": "75263b0fc58404923795ea93aff09ab6b25273ff3379c63d6f83d3a399847d3b",
}


def validate(run):
    check(run["commit"] == "f94386a753e5812a18f73afab68d749010ac271d"
          and run["tree"] == "a7768d39cef0dbec630f9234afd56763db4b0ad9", "input tree")
    # The original CLI preceded the explicit --commit option. Freeze its
    # own bytes separately from the newer clean-checkout driver.
    raw = (HERE / "results.json").read_bytes()
    check(sha256(raw).hexdigest() == "7d79e79716e252e2bf2f195f12c63f8c865710eef4836a8956ba5eac2e8b4b20"
          and json.loads(raw) == run, "historical receipt")
    vectors = (HERE / "vectors.json").read_bytes()
    check(sha256(vectors).hexdigest() == "c32b41bfaadde2eb8e52e1d70c270a89fa69aea08b6b06afbc88f9c5037fe799",
          "historical vector pin")
    check_scan(run, HISTORICAL_DRIVER, json.loads(vectors), sha256(raw).hexdigest())


def check_scan(run, driver, vectors, original):
    check(run["schema"] == "hepta.scan.machine-plan.v1"
          and run["sources"] == {"choices.py": sha256((HERE / "choices.py").read_bytes()).hexdigest(),
                                "run_plan.py": driver}, "driver source")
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
    check(vectors["results_sha256"] == original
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


def verify_current(label, raw, private=None):
    check(sha256(raw).hexdigest() == OBSERVATIONS[label], "public receipt")
    item = json.loads(raw)
    run = item["results"]
    check(run["commit"] == HEAD and run["tree"] == TREE and run["files"] == 6719
          and run["source_checkout"] == {"commit": HEAD, "tree": TREE, "historical_profile": False}
          and run["cpu_affinity"] == [{"a": 29, "b": 19}[label]], "current checkout")
    check(sha256((HERE / "run_plan.py").read_bytes()).hexdigest() == CURRENT_DRIVER, "current CLI")
    if private is not None:
        source = Path(private).read_bytes()
        check(sha256(source).hexdigest() == item["private_results_sha256"], "original receipt")
        original = json.loads(source)
        check(Path(original["source_checkout"].pop("root")).is_absolute() and original == run,
              "unexpected redaction")
    check_scan(run, CURRENT_DRIVER, item["vectors"], item["private_results_sha256"])
    for kind, counts in {"hia": (507, 61921575, 1527746, 61921575),
                         "other_text": (5220, 73895263, 1311754, 73759861)}.items():
        c = run["corpora"][kind]
        check((c["files"], c["bytes"], c["count_lf"]["result"], c["count_starts"]["result"]) == counts,
              "corpus or reference count")
        for kernel in ("count_lf", "count_starts"):
            check(c[kernel]["chunks"] == (c["bytes"] + 1048575) // 1048576, "buffer boundaries")
    return run


def compare(first, second):
    check(first["order"] == second["order"] and first["sources"] == second["sources"],
          "timing order or source mismatch")
    for arm in ARMS - {"rust", "rust_native"}:
        check(first["builds"][arm] == second["builds"][arm], "machine image differs")
    for name in first["corpora"]:
        a, b = first["corpora"][name], second["corpora"][name]
        check(a["sha256"] == b["sha256"] and a["suffixes"] == b["suffixes"], "corpora differ")
        for kernel in ("count_lf", "count_starts"):
            check(a[kernel]["samples_ns"] != b[kernel]["samples_ns"], "duplicate sample stream")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, nargs=2, metavar=("HOST_A", "HOST_B"))
    parser.add_argument("--historical-driver", type=Path)
    args = parser.parse_args()
    if args.historical_driver:
        check(sha256(args.historical_driver.read_bytes()).hexdigest() == HISTORICAL_DRIVER, "historical CLI")
    validate(json.loads((HERE / "results.json").read_bytes()))
    compare(*(verify_current(k, (HERE / HEAD[:7] / (k + ".json")).read_bytes(), orig)
              for k, orig in zip(OBSERVATIONS, args.private or (None, None), strict=True)))
    print("Verified 3,584 historical timings and two independent sets of 3,584 on", HEAD)
