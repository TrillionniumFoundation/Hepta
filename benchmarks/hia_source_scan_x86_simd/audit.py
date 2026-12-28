"""Check the two retained x86 SIMD studies and cross-reference prior controls."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import emit
from emit import digest, require


PINS = {
    "zen5.json": "1537843cb2ab759e4e865f7513bb4cb42fd97485e05600e5af975fc9097fe5ad",
    "ivy.json": "6f83cabdfbfc9c35d2cc90da2f7d37fdd7c689f772fc9ca4eee5239bf4490948",
    "../hia_source_scan_plan/results.json": "7d79e79716e252e2bf2f195f12c63f8c865710eef4836a8956ba5eac2e8b4b20",
    "../hia_source_scan_plan/ivy_bridge/results.json": "248e77e73469c6ff86a1b4d986003ac646b8f2ff89c9d38644fea9180f63fc4c",
}


def read(name):
    data = (HERE / name).read_bytes()
    require(digest(data) == PINS[name], "receipt " + name)
    return json.loads(data)


def check(record, prior, targets):
    require(record["sources"] == run.sources(), "producer and controls")
    for key in ("commit", "tree", "files", "versions", "platform", "warmups_per_arm"):
        require(record[key] == prior[key], key)
    hardware = record["hardware"]
    require(hardware["targets"] == targets == run.choose(hardware["enabled"]), "CPU target set")
    require(prior["cpu_affinity"] == [hardware["affinity"]], "CPU affinity")
    require(record["loaded_simd_text_checked_before_and_after"] is True, "loaded bytes")
    arms = set(run.BASE)
    builds = record["builds"]
    for name in run.BASE:
        require(all(builds[name][k] == prior["builds"][name][k] for k in ("command", "sha256")), "baseline " + name)
    for key in ("source_sha256", "core_sha256", "object_sha256", "plan_sha256"):
        require(builds["plan128"][key] == prior["builds"]["plan128"][key], "scalar " + key)
    for target in targets:
        arms.update([target, "cpp_" + target, "rust_" + target])
        require(builds[target]["core_sha256"] == emit.CORE and
                builds[target]["source_sha256"] == builds["plan128"]["source_sha256"], "identical program")
        require(set(builds[target]["text"]) == set(emit.KERNELS), "kernel set")
        cpp = builds["cpp_" + target]["command"]
        rust = builds["rust_" + target]["command"]
        require("-O3" in cpp and "simd.cpp" in cpp and set(run.FLAGS[target][0]) <= set(cpp), "C++ control")
        require("-Copt-level=3" in rust and "simd.rs" in rust and
                "-Ctarget-feature=" + run.FLAGS[target][1] in rust, "Rust control")
    require(arms == set(builds), "arm set")
    require(record["control_calls"] == 16*len(arms) and record["extra_buffers_per_arm"] == 98945,
            "basic controls")
    guard = record["guard"]
    require(len(guard["lengths"]) == 306 and guard["calls"] == 1226*len(arms), "guard controls")
    order = record["order"]
    require(len(order) == 112 and all(len(row) == len(arms) and set(row) == arms for row in order), "rounds")
    multiplicity = 112//len(arms)
    for column in zip(*order):
        require(Counter(column) == {k: multiplicity for k in arms}, "positions")
    pairs = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(pairs == {(a, b): multiplicity for a in arms for b in arms if a != b}, "ordered pairs")
    require(set(record["corpora"]) == set(prior["corpora"]), "inputs")
    for label, data in record["corpora"].items():
        old = prior["corpora"][label]
        for field in ("files", "bytes", "suffixes", "sha256"):
            require(old[field] == data[field], "input " + field)
        for task in emit.KERNELS:
            group = data[task]
            for field in ("chunks", "result"):
                require(group[field] == old[task][field], "answer " + field)
            require(set(group["summary"]) == set(group["samples_ns"]) == arms, "complete measurements")
            for arm, samples in group["samples_ns"].items():
                require(len(samples) == 112 and all(type(x) is int and x > 0 for x in samples), "samples")
                ordered = sorted(samples)
                expected = dict(median_ns=median(samples), p95_ns=ordered[106], p99_ns=ordered[110])
                require(expected == group["summary"][arm], "quantiles")


def selectors():
    for values in product((False, True), repeat=5):
        enabled = dict(zip(run.FEATURES, values))
        try:
            chosen = run.choose(enabled)
        except ValueError:
            require(not enabled["sse2"], "rejected supported SSE2")
            continue
        require(enabled["sse2"] and "sse2" in chosen, "SSE2")
        require(("avx2" in chosen) == enabled["avx2"], "AVX2")
        require(("avx512" in chosen) == all(values), "AVX-512")


def reproduce(root, builds):
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    from hepta.hia_agent_assembly import assemble_program
    require(base.HERE == root / "benchmarks/hia_source_scan", "source")
    before = base.snapshot(root, run.run_plan.ROOT)
    source = (run.PLAN / "scan128.hepta").read_bytes()
    raw = json.dumps(assemble_program(source.decode(), source_name="scan.hepta").as_dict(),
                     sort_keys=True, separators=(",", ":")).encode()
    for target in emit.TARGETS:
        _, _, info = emit.build(source, target)
        require(all(builds[target][k] == v for k, v in info.items()), "object " + target)
        for changed in (raw.replace(b'"value":10}', b'"value":11}', 1),
                        raw.replace(b'"value":128}', b'"value":127}', 1),
                        raw.replace(b"buffer.load.u64.le", b"buffer.load.u64.be", 1)):
            require(changed != raw, "negative case")
            try:
                emit.lower(changed, target)
            except ValueError:
                continue
            raise ValueError("accepted altered Core")
    require(before == base.snapshot(root, run.run_plan.ROOT), "source changed")
    print("Rebuilt three ELF objects and rejected nine altered programs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    selectors()
    zen, ivy = read("zen5.json"), read("ivy.json")
    check(zen, read("../hia_source_scan_plan/results.json"), list(emit.TARGETS))
    check(ivy, read("../hia_source_scan_plan/ivy_bridge/results.json"), ["sse2"])
    for key in ("object_sha256", "text"):
        require(zen["builds"]["sse2"][key] == ivy["builds"]["sse2"][key], "portable SSE2 " + key)
    print("Verified 9,856 full scans, both hosts, portable SSE2 bytes and 32 CPU selections")
    if args.source:
        reproduce(args.source.resolve(), zen["builds"])
