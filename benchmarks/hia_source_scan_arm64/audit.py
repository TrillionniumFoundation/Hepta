"""Audit both Mac studies and the Android stream. Optionally re-emit all objects."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a64
from a64 import require, digest
import measure
import mobile


DIGESTS = {
    "macos.json": "be6a058a93a3cd306577a868b0338edd11dc3bdf4458fa8acdb42a549ce9385c",
    "repeat.json": "c51e8aa820dfc11b9f5a58016fb5b01ca91cd531b12fc470f117be761bb24dba",
    "android.json": "d1f83e66b5ebe2faa353d5e928977ff51db37a1d9c4d30a1fe93c68d0e66a664",
    "../hia_source_scan_plan/results.json": "7d79e79716e252e2bf2f195f12c63f8c865710eef4836a8956ba5eac2e8b4b20",
}


def read(name):
    raw = (HERE / name).read_bytes()
    require(digest(raw) == DIGESTS[name], "receipt " + name)
    return json.loads(raw)


def common(ref, record):
    require(record["commit"] == a64.ROOT and record["loaded_text_checked_before_and_after"] is True,
            "version or loaded bytes")
    for field in ("tree", "files"):
        require(record[field] == ref[field], "source " + field)
    require(set(record["corpora"]) == set(ref["corpora"]), "input streams")
    for name, stream in ref["corpora"].items():
        for field in ("bytes", "files", "sha256"):
            require(stream[field] == record["corpora"][name][field], "input " + field)


def mac(ref, record):
    common(ref, record)
    require(record["sources"] == measure.sources(), "benchmark sources")
    require(record["control_calls"] == 160 and record["extra_buffers_per_arm"] == 98945
            and record["guard"]["calls"] == 11140 and record["warmups_per_arm"] == 1, "controls")
    arms = set(measure.ARMS)
    require(set(record["builds"]) == arms, "build inventory")
    for name, width in a64.PROFILES.items():
        require(record["builds"][name]["core_sha256"] == a64.CORE[width], "pinned Core")
    for name in arms - set(a64.PROFILES):
        compiler = name.split("_")[0]
        command = record["builds"][name]["command"]
        opt, native = ("-O3", "-mcpu=native") if compiler == "cpp" else ("-Copt-level=3", "-Ctarget-cpu=native")
        require(opt in command and (native in command) == ("_" in name), "control flags")
        suffix = "rs" if compiler == "rust" else "cpp"
        require(("simd." + suffix in command) == name.endswith("_neon"), "control source")
    order = record["order"]
    require(len(order) == 120 and all(len(row) == 10 and set(row) == arms for row in order), "schedule")
    require(all(Counter(p) == {a: 12 for a in arms} for p in zip(*order)), "positions")
    edges = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(edges == {(a, b): 12 for a in arms for b in arms if a != b}, "adjacency")
    for label, data in record["corpora"].items():
        for kernel in a64.KERNELS:
            row = data[kernel]
            for field in ("chunks", "result"):
                require(row[field] == ref["corpora"][label][kernel][field], field)
            require(set(row["samples_ns"]) == set(row["summary"]) == arms, "arm coverage")
            for arm, values in row["samples_ns"].items():
                require(len(values) == 120 and all(type(x) is int and x > 0 for x in values), "samples")
                s = sorted(values)
                expected = dict(median_ns=median(s), p95_ns=s[113], p99_ns=s[118])
                require(row["summary"][arm] == expected, "quantiles")


def android(ref, record, mac_builds):
    common(ref, record)
    require(record["sources"] == mobile.artifacts(), "observer sources")
    require(record["hardware"] == dict(abi="arm64-v8a", api=36, binding_stable=True,
                                        cleanup_confirmed=True, hashes_checked_before_and_after=True,
                                        shell_v2=True, terminal_status=0), "device observation")
    require(record["controls"] == 160, "device controls")
    builds = record["build"]["builds"]
    require(set(builds) == set(a64.PROFILES), "all ELF objects")
    for name, item in builds.items():
        for field in ("source_sha256", "core_sha256", "text"):
            require(item[field] == mac_builds[name][field], "cross-platform " + field)
    require(record["build"]["symbols"] ==
            [f"hia_{p}_{k}" for p in a64.PROFILES for k in a64.KERNELS], "result order")
    data = record["results"]
    require(len(data) == 102 and all(len(row) == 8 and row == row[:2]*4 for row in data), "device values")
    require(digest(b"".join(struct.pack("<8Q", *row) for row in data)) ==
            record["stdout_sha256"], "observer output")
    sizes = []
    for name in ("hia", "other_text"):
        stream = record["corpora"][name]
        start = len(sizes)
        n = stream["bytes"]
        sizes.extend(min(a64.LIMIT, n-pos) for pos in range(0, n, a64.LIMIT))
        require(stream["first_chunk"] == start and stream["chunks"] == len(sizes)-start, "slicing")
        for index, kernel in enumerate(a64.KERNELS):
            require(sum(row[index] for row in data[start:len(sizes)]) ==
                    ref["corpora"][name][kernel]["result"], "aggregate " + kernel)
    require(record["sizes"] == sizes, "chunk lengths")


def rebuild(root, mac_builds, device):
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    from hepta.hia_agent_assembly import assemble_program
    require(base.HERE == root / "benchmarks/hia_source_scan", "driver path")
    manifest, tree = base.snapshot(root, a64.ROOT)
    require(tree == device["tree"], "source tree")
    for profile in a64.PROFILES:
        source = measure.program(root, profile)
        for target, records in (("macos", mac_builds), ("elf", device["build"]["builds"])):
            _, _, info = a64.build(source, profile, target)
            require(all(records[profile][k] == v for k, v in info.items()), "object reproduction")
        # Modified canonical programs and wrong-width requests must be refused.
        program = assemble_program(source.decode(), source_name="scan.hepta").as_dict()
        payload = json.dumps(program, sort_keys=True, separators=(",", ":")).encode()
        edited = payload.replace(b'"value":10}', b'"value":11}', 1)
        require(edited != payload, "changed predicate")
        other = "batch64" if profile == "word8" else "word8"
        for raw, name in ((edited, profile), (payload, other), (payload, "unknown")):
            try:
                a64.lower(raw, name)
            except ValueError:
                continue
            raise ValueError("accepted modified or unsupported scan")
    result = []
    for suffixes in ([".hepta"], [".py", ".md", ".json"]):
        _, raw = base.corpus(root, manifest, suffixes)
        for start in range(0, len(raw), a64.LIMIT):
            chunk = raw[start:start+a64.LIMIT]
            result.append([base.oracle(chunk, k) for k in a64.KERNELS] * 4)
    require(result == device["results"], "device chunks")
    require(base.snapshot(root, a64.ROOT) == (manifest, tree), "source changed")
    print("Rebuilt eight objects, rejected twelve invalid inputs and recomputed 816 results")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", type=Path)
    options = args.parse_args()
    ref = read("../hia_source_scan_plan/results.json")
    first, repeat, device = (read(k) for k in ("macos.json", "repeat.json", "android.json"))
    mac(ref, first)
    mac(ref, repeat)
    require(first["builds"] == repeat["builds"], "repeated builds")
    android(ref, device, first["builds"])
    print("Verified 9,600 timings, matching AArch64 texts and 816 Android counts")
    if options.source:
        rebuild(options.source.resolve(), first["builds"], device)
