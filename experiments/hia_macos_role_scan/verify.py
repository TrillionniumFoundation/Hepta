"""Check the retained Apple role scans and optionally an additional local run."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SCAN = HERE.parent / "hia_scan_mobile"
ARM = HERE.parents[1] / "benchmarks/hia_source_scan_arm64"
PINS = {
    "run1.json": "68bf3dafd55c5255050d83b0fa95a492767e4b932330e34154e1cfbd2308d398",
    "run2.json": "ce75b4683eb2d63af678c923f521467623b923b2fa4293239fac5a50403e999d",
}
TASKS = ("count_lf", "count_starts")
INPUTS = dict(bytes_per_pass=8209909, calls_per_pass=62, expected_totals=[208753, 8209909],
              roster_sha256="4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291",
              corpus_sha256="8bb0095d2db9b961830ef6a132dc0b8ad77ee0b46f2bdb0ada2f601fff72b0f8")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(doc, files):
    require(doc["schema"] == "hepta.hia.apple-role-scan.v1" and doc["machine"] == "arm64"
            and doc["clock"] == "CLOCK_MONOTONIC_RAW" and doc["guards"] == "ASIMD 16384 6 6894 16 14992",
            "platform, timer or native guards")
    require(doc["inputs"] == INPUTS and doc["passes_per_sample"] == 16
            and doc["columns"] == ["hia", "cpp", "rust"], "input or call schedule")
    require(all(doc["sha256"][name] == sha for name, sha in files.items()), "source or HIA object")
    require(set(doc["elapsed_ns"]) == set(doc["median_ms_per_pass"]) == set(TASKS), "kernels")
    for name in TASKS:
        rows = doc["elapsed_ns"][name]
        require(len(rows) == 24 and all(len(row) == 3 and all(type(x) is int and x > 0 for x in row)
                                        for row in rows), "timed rows")
        ms = [median(col) / 16e6 for col in zip(*rows)]
        require(ms == doc["median_ms_per_pass"][name], "per-pass medians")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    sources = (HERE / "run.py", HERE / "scan.c", SCAN / "guards.h", SCAN / "suite.py",
               ARM / "simd.cpp", ARM / "simd.rs")
    files = {path.name: digest(path.read_bytes()) for path in sources}
    docs = []
    for name, sha in PINS.items():
        raw = (HERE / name).read_bytes()
        require(digest(raw) == sha, name)
        docs.append(json.loads(raw))
    first, second = docs
    require(first["sha256"] == second["sha256"], "build mismatch")
    files.update({name: first["sha256"][name] for name in ("varied.o", "neon128.o")})
    if args.compare:
        docs.append(json.loads(args.compare.read_bytes()))
    for index, doc in enumerate(docs):
        verify(doc, files)
        for other in docs[:index]:
            require(all(doc["elapsed_ns"][k] != other["elapsed_ns"][k] for k in TASKS), "reused timing")
        for name in TASKS:
            hia, cpp, rust = doc["median_ms_per_pass"][name]
            delta = (hia / min(cpp, rust) - 1) * 100
            print(f'{index + 1} {name} {hia:.6f} {cpp:.6f} {rust:.6f} ms {delta:+.2f}%')
    print("PASS", len(docs), "Apple role scan records")


if __name__ == "__main__":
    main()
