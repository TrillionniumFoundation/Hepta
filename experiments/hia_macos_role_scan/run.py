"""Apple Silicon NEON comparison over the 62 pinned HIA MCP role sources."""
import argparse
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCAN = HERE.parent / "hia_scan_mobile"
sys.path.insert(0, str(SCAN))
from suite import ARM, MACOS, digest, produce, require
from build_mobile import rust_source

ROSTER = "4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291"
NAMES = ("hia", "cpp", "rust")
TASKS = ("count_lf", "count_starts")


def corpus(root, work):
    raw = (root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes()
    require(digest(raw) == ROSTER, "unexpected role inventory")
    rows = sorted(json.loads(raw)["cases"], key=lambda c: c["path"])
    require(len({row["path"] for row in rows}) == len(rows) == 62, "role count")
    joined = bytearray()
    entries, totals = [], [0, 0]
    for row in rows:
        path = (root / row["path"]).resolve(strict=True)
        require(path.is_relative_to(root), "file outside role checkout")
        b = path.read_bytes()
        require(len(b) == row["source_bytes"] <= 1 << 20 and digest(b) == row["source_sha256"], "role input")
        a = b.count(b"\n")
        z = sum((value & 192) != 128 for value in b)
        entries.append("{%d,%d,{%d,%d}}" % (len(joined), len(b), a, z))
        totals[0] += a
        totals[1] += z
        joined.extend(b)
    require(len(joined) == 8209909, "corpus bytes")
    (work / "corpus.bin").write_bytes(joined)
    (work / "cases.inc").write_text("static const struct item { unsigned offset, size, expected[2]; } cases[] = {"
                                    + ",\n".join(entries) + "};\n")
    return dict(roster_sha256=ROSTER, corpus_sha256=digest(joined), calls_per_pass=len(rows),
                bytes_per_pass=len(joined), expected_totals=totals)


def measure(root, work):
    def run(*args):
        return subprocess.run(args, cwd=work, check=True, timeout=120)

    data = corpus(root, work)
    emitted = produce(ROOT, work, MACOS)
    retained = json.loads((SCAN / "build.json").read_bytes())["mac"]
    require(all(emitted[k] == retained[k] for k in emitted), "changed HIA objects")
    # Apply the same guard suite to all three function pairs before timing.
    header = work / "subjects.inc"
    text = header.read_text()
    token = "{{count_lf,count_starts}}"
    require(text.count(token) == 1, "caller table")
    header.write_text(text.replace(token, "{{count_lf,count_starts},{cpp_count_lf,cpp_count_starts},"
                                          "{rust_count_lf,rust_count_starts}}"))
    (work / "rust.rs").write_text(rust_source((ARM / "simd.rs").read_text(), "rust"))
    run("rustc", "--edition=2021", "--crate-type=lib", "--emit=obj", "-Copt-level=3",
        "-Cpanic=abort", "rust.rs", "-o", "rust.o")
    run("clang++", "-std=c++17", "-O3", "-Dcount_lf=cpp_count_lf", "-Dcount_starts=cpp_count_starts",
        "-c", ARM / "simd.cpp", "-o", "cpp.o")
    run("clang", "-std=gnu11", "-O3", "-Wall", "-Wextra", "-Werror", "-I.", "-I", SCAN,
        HERE / "scan.c", "cpp.o", "rust.o", "neon128.o", "varied.o", "-o", "scan")
    proc = subprocess.run(["./scan"], cwd=work, check=True, capture_output=True, timeout=120)
    require(proc.stderr == b"ASIMD 16384 6 6894 16 14992\n", "native checks")
    require(digest((work / "corpus.bin").read_bytes()) == data["corpus_sha256"], "corpus changed")
    rows = [list(map(int, line.split())) for line in proc.stdout.splitlines()]
    require(len(rows) == 48 and all(row[:2] == list(divmod(i, 2)) and len(row) == 5
                                  and min(row[2:]) > 0 for i, row in enumerate(rows)), "timed inventory")
    times = {task: [row[2:] for row in rows[i::2]] for i, task in enumerate(TASKS)}
    times_ms = {k: [statistics.median(col)/16e6 for col in zip(*v)] for k, v in times.items()}
    files = (HERE / "scan.c", HERE / "run.py", SCAN / "guards.h", SCAN / "suite.py",
             ARM / "simd.cpp", ARM / "simd.rs", work / "cpp.o", work / "rust.o",
             work / "neon128.o", work / "varied.o", work / "scan")
    return dict(schema="hepta.hia.apple-role-scan.v1", inputs=data, clock="CLOCK_MONOTONIC_RAW",
                machine=platform.machine(), macos=platform.mac_ver()[0],
                cpu=subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip(),
                compilers=[subprocess.check_output([tool, "--version"], text=True).splitlines()[0]
                           for tool in ("clang++", "rustc")], guards=proc.stderr.decode().strip(),
                sha256={p.name:digest(p.read_bytes()) for p in files}, columns=NAMES, passes_per_sample=16,
                elapsed_ns=times, median_ms_per_pass=times_ms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role_checkout", type=Path)
    args = parser.parse_args()
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "native Apple Silicon required")
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(measure(args.role_checkout.resolve(strict=True), Path(folder).resolve()),
                         sort_keys=True, indent=2))
