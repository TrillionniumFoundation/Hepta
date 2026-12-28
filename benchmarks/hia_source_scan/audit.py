"""Check retained samples and source digests independently of the measurement process."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parent
RUNS = {
    "scalar": ("scan.hepta", "24d1d8366c5067e01c28268aaddcc2518d3ec33d9cefcf1bd031e648aa4981f0"),
    "word": ("scan_word.hepta", "d83d1caa3221fc392e4b139b116a0078ad63c77c10b1250efe817ca7044eb7f1"),
    "batch": ("scan_batch.hepta", "28dc61f8c6a6bf7f5c3388af6bd35cbac315ea56f57b4f98148d00bc8e819c4d"),
}
CURRENT = {
    "batch": ("scan_batch.hepta", "3094819850a1f672891869db6c2c2d4731cd9fe83ec2d3dad82ab9e8706585b7"),
    "ascii": ("scan_ascii.hepta", "56dadfff63934d4c1af5d72825195b868fa63c34be534419eed820fe33a4746f"),
}
BACKENDS = ("hia", "rust", "cpp")
KERNELS = ("count_lf", "count_starts")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(data, hia_file, commit, tree):
    require(data["commit"] == commit, "commit")
    require(data["tree"] == tree, "tree")
    require(data["sources"] == {
        f: sha256((ROOT / (hia_file if f == "scan.hepta" else f)).read_bytes()).hexdigest()
        for f in ("scan.hepta", "scan.rs", "scan.cpp", "run.py")
    }, "benchmark source bytes")
    require(data["control_calls"] == 48 and data["warmups_per_backend"] == 1, "controls")
    require(Counter(map(tuple, data["order"])) == Counter(list(permutations(BACKENDS)) * 17),
            "unbalanced order")
    common = {k: data[k] for k in ("commit", "tree", "order", "cpu_affinity", "chunk_bytes")}
    common["controls"] = [data["build"]["images"][k] for k in ("cpp", "rust")]
    require(set(data["corpora"]) == {"hia", "other_text"}, "corpus inventory")
    for name, row in data["corpora"].items():
        common[name] = {k: row[k] for k in ("suffixes", "files", "bytes", "sha256")}
        for kernel in KERNELS:
            info = row[kernel]
            common[name][kernel] = info["result"]
            require(set(info["samples_ns"]) == set(BACKENDS), "incomplete backend set")
            for backend, ns in info["samples_ns"].items():
                require(len(ns) == 102 and all(type(n) is int and n > 0 for n in ns), "timings")
                ordered = sorted(ns)
                expected = {"median_ns": median(ns), "p95_ns": ordered[96], "p99_ns": ordered[100]}
                require(expected == info["summary"][backend], "incorrect summary")
    return common


def verify_group(directory, runs, commit, tree):
    common = None
    for name, (hia_file, expected) in runs.items():
        raw = (directory / (name + ".json")).read_bytes()
        require(sha256(raw).hexdigest() == expected, "receipt digest")
        observed = verify(json.loads(raw), hia_file, commit, tree)
        require(common is None or common == observed, "variant input or control mismatch")
        common = observed


def main():
    verify_group(ROOT, RUNS, "e8e4620c38ddad64a57a8fc54aed027fb85b82b7",
                 "02044ffc44b6f1910531a69c75cd36e0aa62c346")
    verify_group(ROOT / "9874cb6", CURRENT, "9874cb6a039f133e9d097cf693174d933ec14c7b",
                 "3382b175d5f5fe905643f84a40b2377caf66b2a4")
    print("Verified five runs across two source trees and 6,120 full-scan samples")


if __name__ == "__main__":
    main()
