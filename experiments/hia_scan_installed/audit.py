"""Recompute the controlled scan comparisons without loading machine code."""
from collections import Counter
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HISTORY = ROOT / "benchmarks/hia_source_scan_plan/d3d94b3"
HEAD = "d3d94b3341bc342575154e42235e939b37a4210c"
TREE = "164d5bb4ea00f549f47ed8ca2e45bd202f2173c7"
CORE = "96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd"
KERNELS = ("count_lf", "count_starts")
GENERIC = {"cpp", "rust", "cpp_native", "rust_native"}
FLAGS = {"sse2": ("sse2",), "avx2": ("avx2",), "avx512": ("avx512f", "avx512bw", "popcnt")}
CONTROLS = {
    "a": "129732be9c256920c21c24d03ebb3c35bc8e47ceca85f96832766781fa99b42e",
    "b": "75263b0fc58404923795ea93aff09ab6b25273ff3379c63d6f83d3a399847d3b",
}
RECORDS = {
    "c": "9f8e059df6c6dcb6945fec21259b53e3624c9117792823bc44ca27653181b6cf",
    "m5": "2a73b4ce1b6260846a538caab53b15ca4c7534fd40518b124d1048053e8e43b7",
    "a": "b837a933d36ffede33865b1815f28ddec8d17b0d7ed69d61db0d9ff05b2c2a16",
    "b": "3fdf66ea4ad5ff61edcee7647b6654668fa541fa626c06f938dd4d90f3709b90",
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == expected, path.name)
    return json.loads(data)


def driver(record, script, folder, names):
    check(record["driver_sha256"] == pin(HERE / script), "driver changed")
    plan = ROOT / "benchmarks/hia_source_scan_plan"
    inputs = [plan / p for p in ("choices.py", "run_plan.py", "scan128.hepta")]
    inputs += [ROOT / "benchmarks" / folder / name for name in names]
    check(record["sources"] == {p.name: pin(p) for p in inputs}, "benchmark source changed")


def x86(name, record, ref):
    check(record["schema"] == "hepta.scan.installed-x86.v1"
          and record["installed_verified_before_and_after"] is True, "installation")
    driver(record, "run.py", "hia_source_scan_x86_simd",
           ["run.py", "emit.py", "features.c", "simd.cpp", "simd.rs"])
    hw = record["hardware"]
    enabled = hw["enabled"]
    check(enabled["sse2"] is True and type(hw["affinity"]) is int, "SSE2 or affinity")
    targets = ["sse2"]
    if enabled["avx2"]:
        targets.append("avx2")
        if all(enabled[k] for k in FLAGS["avx512"]):
            targets.append("avx512")
    check(hw["targets"] == targets and set(targets) == set(record["installed"]), "supported targets")
    builds = record["builds"]
    if name in CONTROLS:
        check(record["versions"][:3] == ref["versions"] and record["platform"] == ref["platform"],
              "control toolchain")
        for arm in GENERIC | {"plan128"}:
            check(all(ref["builds"][arm][k] == v for k, v in builds[arm].items()), "control " + arm)
    explicit = set()
    for target in targets:
        source = builds[target]
        installed = record["installed"][target]
        check(installed["linker"] == "ld" and re.fullmatch("[0-9a-f]{64}", installed["artifact_sha256"])
              and installed["core_sha256"] == source["core_sha256"] == builds["plan128"]["core_sha256"] == CORE
              and source["source_sha256"] == builds["plan128"]["source_sha256"] == record["sources"]["scan128.hepta"]
              and set(installed["text"]) == set(KERNELS) and installed["text"] == source["text"], "library")
        explicit.update(("cpp_" + target, "rust_" + target))
        cpp = builds["cpp_" + target]["command"]
        rust = builds["rust_" + target]["command"]
        check({"-O3", "simd.cpp", *("-m" + k for k in FLAGS[target])} <= set(cpp), "explicit C++")
        check({"-Copt-level=3", "simd.rs", "-Ctarget-feature=" + ",".join("+" + k for k in FLAGS[target])}
              <= set(rust), "explicit Rust")
    sizes = sorted(set(range(260)) | {128*i + d for i in (127, 128, 254, 255, 256, 510)
                                     for d in range(-3, 4)} | {1048576 - d for d in range(4)})
    return (GENERIC | {"plan128"} | set(targets) | explicit, explicit, "avx2", "plan128", sizes,
            110 if len(targets) == 2 else 112)


def mac(record):
    driver(record, "arm64.py", "hia_source_scan_arm64", ["measure.py", "a64.py", "simd.cpp", "simd.rs"])
    check(record["schema"] == "hepta.scan.published-arm64.v1" and record["cpu"] == "Apple M5"
          and record["cpu_affinity"] is None and record["asimd"] is True
          and record["loaded_text_checked_before_and_after"] is True, "Mac host")
    obj = record["published"]["receipt"]
    check(obj["core_sha256"] == CORE == obj["input_sha256"] == record["builds"]["batch128"]["core_sha256"]
          and obj["target"] == "arm64-apple-macos" and obj["required_isa"] == "ASIMD"
          and obj["text_sha256"] == "08bd46908391b58104fef6c1422c93778025d40d6972dca152422a9016e2dcc9"
          and obj["backend_refinement_proved"] is False and obj["native_execution_qualified"] is False,
          "published object")
    check([(f["name"], f["offset"], f["bytes"], f["equal_byte"], f["extent"], f["predicate_cases"])
           for f in obj["functions"]] == [("count_lf", 0, 300, 10, 1048576, 512),
                                          ("count_starts", 300, 308, None, 1048576, 512)], "published bodies")
    check(record["published"]["command"] == ["clang", "-dynamiclib", "published.o", "-o", "published.dylib"]
          and record["builds"]["neon128"]["object_sha256"] != obj["object_sha256"], "separate link")
    explicit = {"cpp_neon", "rust_neon"}
    check({"-O3", "-mcpu=native", "simd.cpp"} <= set(record["builds"]["cpp_neon"]["command"])
          and {"-Copt-level=3", "-Ctarget-cpu=native", "simd.rs"} <= set(record["builds"]["rust_neon"]["command"]),
          "NEON controls")
    sizes = sorted(set(range(260)) | {128*i + d for i in (255, 256, 510) for d in range(-2, 3)}
                   | {1048576 - d for d in range(3)})
    arms = GENERIC | explicit | {"word8", "batch64", "batch128", "neon128"}
    return arms, explicit, "neon128", "batch128", sizes, 120


def observations(name, record, ref):
    check(record["commit"] == ref["commit"] == HEAD and record["tree"] == ref["tree"] == TREE
          and record["files"] == ref["files"] == 6719, "input snapshot")
    arms, explicit, selected, baseline, lengths, rounds = mac(record) if name == "m5" else x86(name, record, ref)
    check(set(record["builds"]) == arms and selected in arms, "arms")
    for arm in GENERIC:
        cpp = arm.startswith("cpp")
        command = record["builds"][arm]["command"]
        native = ("-mcpu=native" if name == "m5" else "-march=native") if cpp else "-Ctarget-cpu=native"
        check(("scan.cpp" if cpp else "scan.rs") in command and ("-O3" if cpp else "-Copt-level=3") in command
              and (native in command) == arm.endswith("_native"), "generic control flags")
    n = len(arms)
    check(record["warmups_per_arm"] == 1 and record["control_calls"] == n*16
          and record["extra_buffers_per_arm"] == 98945 and record["guard"]["lengths"] == lengths
          and record["guard"]["calls"] == n*(4*len(lengths)+2), "control totals")
    order = record["order"]
    check(len(order) == rounds and all(set(r) == arms and len(r) == n for r in order), "design")
    count = rounds // n
    check(all(Counter(p) == {k: count for k in arms} for p in zip(*order)), "positions")
    pairs = Counter((a, b) for r in order for a, b in zip(r, r[1:]))
    check(pairs == {(a, b): count for a in arms for b in arms if a != b}, "adjacent pairs")
    check(set(record["corpora"]) == {"hia", "other_text"}, "corpora")
    for label, corpus in record["corpora"].items():
        old = ref["corpora"][label]
        check(all(corpus[k] == old[k] for k in ("suffixes", "sha256", "bytes", "files")), label)
        for kernel in KERNELS:
            row = corpus[kernel]
            check(all(row[k] == old[kernel][k] for k in ("chunks", "result")), "reference result")
            check(set(row["samples_ns"]) == set(row["summary"]) == arms, "coverage")
            for key, raw in row["samples_ns"].items():
                check(len(raw) == rounds and all(type(x) is int and x > 0 for x in raw), "samples")
                s = sorted(raw)
                check(row["summary"][key] == dict(median_ns=median(s), p95_ns=s[ceil(rounds*.95)-1],
                                                   p99_ns=s[ceil(rounds*.99)-1]), "quantiles")
            summary = row["summary"]
            def delta(metric, controls):
                best = min(summary[k][metric] for k in controls)
                return round(100*(summary[selected][metric]/best - 1), 2)
            print(name, label, kernel, "median ns", summary[selected]["median_ns"],
                  "vs explicit median/p95 %", delta("median_ns", explicit), delta("p95_ns", explicit),
                  "vs native median %", delta("median_ns", {"rust_native", "cpp_native"}),
                  "vs scalar median %", delta("median_ns", {baseline}))
    return 4 * n * rounds


def main():
    count = 0
    text = {}
    for name, digest in RECORDS.items():
        key = name if name in CONTROLS else "a"
        ref = read(HISTORY / (key + ".json"), CONTROLS[key])["results"]
        record = read(HERE / (name + ".json"), digest)
        count += observations(name, record, ref)
        for target, receipt in record.get("installed", {}).items():
            check(text.setdefault(target, receipt["text"]) == receipt["text"], "cross-host text")
    print(count, "verified timed scans")


if __name__ == "__main__":
    main()
