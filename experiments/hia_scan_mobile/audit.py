"""Offline audit. No device access, cross compiler or target execution."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suite import (ANDROID, ARMS, EXTRA, HERE, LIFE, LIMIT, MACOS, PROJECT, ROOT,
                   digest, emit_scan_object, lifecycle, programs, require, sources)
from qualify import NAMES
from build_mobile import rust_source

PINS = {
    "build.json": "399e5d17638d091c2bc1099ff39f8a740ff5f9af9f993258565d14fef805cbd5",
    "results.json": "1ebd658ac72296a95bec4b60f325b005fb8d50a8d78628f97e5d7d2d174618d3",
    "repeat/results.json": "b5c616e0d1f3eca559870e0c5407cb91c111a274cfbf0c892b2cc8f744c0dfcc",
    "previous": "736f9ceaf725e5fa6413592f383af85a53c88418202b06c923eed3e3904dc8fb",
}


def guard_calls(extent):
    lengths = list(range(260))
    for edge in (32640, 32768, 65280, 65536, LIMIT, extent):
        lengths.extend(range(edge-2, edge+3))
    return 5 + 4*sum(0 <= n <= extent for n in lengths)


def pinned(name):
    path = LIFE / "results.json" if name == "previous" else HERE / name
    raw = path.read_bytes()
    require(digest(raw) == PINS[name], "changed " + name)
    return json.loads(raw)


def check_build(receipt, prior):
    require(receipt["commit"] == prior["build"]["commit"] == ROOT and
            receipt["tree"] == prior["build"]["tree"], "pinned input")
    require(receipt["sources"] == sources(), "experiment source drift")
    for arm, source in (("rust", PROJECT / "benchmarks/hia_source_scan/scan.rs"),
                        ("rust_neon", PROJECT / "benchmarks/hia_source_scan_arm64/simd.rs")):
        require(digest(rust_source(source.read_text(), arm).encode()) == receipt["rust_sources"][arm],
                "comparator source")
    require([row["bootstrap"] for row in receipt["commands"]] ==
            ["core", "compiler_builtins"] + [None]*8, "only standard library builds")
    for i, cmd in enumerate(receipt["commands"][2:6]):
        args = cmd["argv"]
        require(("-Copt-level=3" in args and "--target=aarch64-linux-android" in args) if i < 2
                else ("-O3" in args and "aarch64-linux-android26-clang++" in args), "optimized controls")
    previous = prior["build"]["objects"]
    now = receipt["android"]["objects"]
    require(all(previous[name] == now[name] for name in ("word8", "batch64", "batch128")), "scalar objects")
    for field in ("source_sha256", "core_sha256"):
        require(now["neon128"][field] == previous["neon128"][field], "unchanged 128 Core")
    for label, core, exports in programs():
        for target, host in ((ANDROID, "android"), (MACOS, "mac")):
            image = emit_scan_object(core, target=target, foreign_buffer_exports=exports)
            actual = json.loads(image.manifest)
            before = receipt[host]["receipts"][label]
            # The surrounding compiler may have advanced since the observation.
            # Require the same sources listed above and byte-identical objects.
            for key, value in before.items():
                if key != "implementation_sha256":
                    require(actual[key] == value, f"reproduced {host} {label} {key}")
            require(before["required_isa"] == "ASIMD" and not before["native_execution_qualified"],
                    "object claim boundary")
        left, right = (receipt[h]["receipts"][label] for h in ("mac", "android"))
        require(left["functions"] == right["functions"] and left["text_sha256"] == right["text_sha256"]
                and left["implementation_sha256"] == right["implementation_sha256"], "same arm64 text")
    require(len(receipt["android"]["receipts"]["varied"]["functions"]) == len(EXTRA) == 16, "exports")
    total = sum(guard_calls(e) for _, e in EXTRA)
    require(receipt["mac"]["guard"] == f"ASIMD 16384 2 {2*guard_calls(LIMIT)} 16 {total}", "Mac guards")


def check_results(report, receipt, prior, folder):
    require(report["build_sha256"] == PINS["build.json"] and tuple(report["arms"]) == ARMS, "build binding")
    require(all(prior[k] == report[k] for k in ("corpus_sha256", "streams", "chunks")), "all chunk oracles")
    facts = report["observations"]
    require(facts["abi"] == "arm64-v8a" and facts["api"] == 36, "Android target")
    require(all(facts[k] is True for k in ("binding_stable", "file_hashes_before_after", "cleanup", "shell_v2")),
            "device or cleanup evidence")
    require(facts["process_pattern"] == [0, 1, 1, 2], "distinct invocations")
    total = sum(guard_calls(e) for _, e in EXTRA)
    guard = f"ASIMD 4096 12 {12*guard_calls(LIMIT)} 16 {total}\n".encode()
    samples, ids = [], []
    for i, (name, run) in enumerate(zip(NAMES, facts["runs"], strict=True)):
        raw = (folder / name).read_bytes()
        stderr = guard * (2 if i == 1 else 1)
        require(run["kind"] == ("direct" if i == 1 else "art") and run["exit_status"] == 0 and
                digest(raw) == run["projected_sha256"], "command or output")
        require(run["stderr_bytes"] == len(stderr) and run["stderr_sha256"] == digest(stderr) and
                run["guard_records"] == stderr.decode().splitlines(), "guard totals")
        timings, processes = lifecycle.parse(raw, i != 1, report["chunks"], report["streams"],
                                             receipt["android"]["objects"])
        samples.extend(timings)
        ids.extend(processes)
    require(ids == [1, 2, 2, 3], "process order")
    require(sum(len(v) for phase in samples for task in phase for v in task) == 2304, "samples")
    order = [[(p+r) % 6 for p in (0, 1, 5, 2, 4, 3)] for r in range(24)]
    require(all(Counter(col) == {i: 4 for i in range(6)} for col in zip(*order)), "positions")
    pairs = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(pairs == {(a, b): 4 for a in range(6) for b in range(6) if a != b}, "neighbors")
    return samples


if __name__ == "__main__":
    prior, receipt = pinned("previous"), pinned("build.json")
    check_build(receipt, prior)
    samples = check_results(pinned("results.json"), receipt, prior, HERE)
    samples.extend(check_results(pinned("repeat/results.json"), receipt, prior, HERE / "repeat"))
    print("Median milliseconds", *ARMS)
    comparisons = []
    names = [f"{n}/{phase}" for n in (1, 2) for phase in lifecycle.STAGES]
    for name, phase in zip(names, samples, strict=True):
        for task, rows in enumerate(phase):
            times = [median(column) for column in zip(*rows)]
            comparisons.append(times)
            print(name, task, *(f"{t/1e6:.4f}" for t in times))
    for i in (0, 2, 3, 4, 5):
        gaps = [100*(row[1]/row[i]-1) for row in comparisons]
        better = sum(x[1] < x[i] for phase in samples for task in phase for x in task)
        print(ARMS[i], "HIA NEON elapsed gap %", *(f"{f(gaps):+.3f}" for f in (min, median, max)),
              "lower elapsed in", better, "/ 768 paired rounds")
