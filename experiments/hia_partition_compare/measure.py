"""Clean build, differential checks and balanced one-request-per-process HIA planner trials."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import io
import itertools
import json
import os
from pathlib import Path
import platform
import random
import resource
import runpy
import signal
import struct
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
REF = runpy.run_path(str(HERE / "reference.py"))
require, digest, pinned = (REF[name] for name in ("require", "digest", "pinned"))
ROOT_COMMIT = "57627c2c9bf1f14af4938989fe1023ef56a3022c"
ROOT_TREE = "08f4ddd2a518b5726b37cb604ce70838de88cf67"
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
SOURCE = "6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8"
IMAGE = "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"
FLAGS = {
    "cpp": ("-std=c++20 -O3 -march=native -mtune=native -flto -ffunction-sections -fdata-sections "
            "-Wl,--gc-sections -static -no-pie -s -Wall -Wextra -Werror").split(),
    "rust": ("--edition=2021 -D warnings -C opt-level=3 -C target-cpu=native -C codegen-units=1 "
             "-C lto=fat -C panic=abort -C target-feature=+crt-static -C relocation-model=static "
             "-C link-arg=-no-pie -C strip=symbols").split(),
}
TOOLS = ("hia", "rust", "cpp")
ORDERS = tuple(itertools.permutations(TOOLS))
COLUMNS = ("block", "round", "source", "position", "tool", "wall_ns", "user_us", "system_us",
           "voluntary", "involuntary", "minor_faults", "major_faults")
ROUNDS = 12
ENV = {"PATH": "", "LANG": "C"}


def source_files():
    return {file: digest((HERE / file).read_bytes()) for file in
            ("partition.cpp", "partition.rs", "reference.py", "measure.py")}


def verify_inputs(root, compiler):
    identifiers = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), "rev-parse", "HEAD", "HEAD^{tree}"],
        timeout=15).decode().splitlines()
    require(identifiers == [ROOT_COMMIT, ROOT_TREE], "different pinned source checkout")
    pinned(compiler, SEED)
    return pinned(root / REF["PROFILE"] / "partition.hepta", SOURCE)


def binary_info(path):
    raw = path.read_bytes()
    require(raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", raw, 16) == (2, 62),
            "expected Linux x86-64 executable")
    start, = struct.unpack_from("<Q", raw, 32)
    size, count = struct.unpack_from("<HH", raw, 54)
    types = [struct.unpack_from("<I", raw, start + i * size)[0] for i in range(count)]
    require(1 in types and 2 not in types and 3 not in types, "dynamic linker or dynamic segment")
    return {"bytes": len(raw), "sha256": digest(raw), "static_exec": True}


def build(root, compiler, work):
    source = verify_inputs(root, compiler)
    tools = {name: work / name for name in TOOLS}
    p = subprocess.run([compiler], input=source, capture_output=True, check=True, timeout=30, env=ENV, cwd=work)
    require(not p.stderr and len(p.stdout) == 64014 and digest(p.stdout) == IMAGE, "different HIA executable")
    tools["hia"].write_bytes(p.stdout)
    versions = {}
    for tool, producer, source_name in (("rust", "rustc", "partition.rs"), ("cpp", "g++", "partition.cpp")):
        versions[tool] = subprocess.check_output([producer, "--version"], timeout=15).decode().splitlines()[0]
        subprocess.run([producer, *FLAGS[tool], HERE / source_name, "-o", tools[tool]],
                       cwd=work, timeout=120, check=True)
    for path in tools.values():
        path.chmod(0o500)
    info = {name: binary_info(path) for name, path in tools.items()}
    return tools, versions, info


def schedule(block, count):
    # Every input occupies every permutation twice in each 12-round block.
    rng = random.Random(855797 + block)
    for turn in range(ROUNDS):
        order = list(range(count))
        rng.shuffle(order)
        for rank in order:
            yield turn, rank, ORDERS[(turn + rank + block) % len(ORDERS)]


def invoke(tool, payload, expected):
    # A separate alarm gives us a hard stop without timeout-based waitpid polling.
    signal.setitimer(signal.ITIMER_REAL, 15)
    try:
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.perf_counter_ns()
        p = subprocess.run([tool], input=payload, capture_output=True, cwd=tool.parent, env=ENV)
        elapsed = time.perf_counter_ns() - start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    require(p.returncode == (2 if expected is None else 0) and p.stdout == (expected or b"") and not p.stderr,
            f"complete stdout, exit or stderr mismatch {tool.name} {digest(payload)}")
    return (elapsed, round((after.ru_utime - before.ru_utime) * 1e6),
            round((after.ru_stime - before.ru_stime) * 1e6),
            after.ru_nvcsw - before.ru_nvcsw, after.ru_nivcsw - before.ru_nivcsw,
            after.ru_minflt - before.ru_minflt, after.ru_majflt - before.ru_majflt)


def time_limit(*_):
    raise TimeoutError("partition command exceeded the wall limit")


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and platform.machine() == "x86_64", "isolated Linux x86-64 Python required")
    original_affinity = os.sched_getaffinity(0)
    chosen = set(args.cpus)
    require(len(chosen) == 2 and chosen <= original_affinity, "select two allowed logical CPUs")
    topology = Path("/sys/devices/system/cpu")
    siblings = [(topology / f"cpu{i}/topology/thread_siblings_list").read_text().strip() for i in sorted(chosen)]
    require(len(set(siblings)) == 2, "choose separate physical cores")
    root, compiler, work = args.root, args.compiler, args.output
    require(all(path.resolve() == path for path in (work, root, compiler))
            and not work.is_relative_to(root) and not work.is_relative_to(HERE), "private absolute output required")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    sources = source_files()
    tools, versions, binaries = build(root, compiler, work)
    frames = REF["corpus"](root)
    receipt = {
        "schema": "hia.partition.process-comparison.v1", "root_commit": ROOT_COMMIT, "root_tree": ROOT_TREE,
        "seed_sha256": SEED, "source_sha256": SOURCE, "sources": sources, "binaries": binaries,
        "versions": versions, "flags": FLAGS, "rounds_per_block": ROUNDS,
        "cpu": next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                    if x.startswith("model name")),
        "linux": platform.release(), "python": platform.python_version(), "blocks": [],
        "input_order": [name for name, *_ in frames],
        "inventory": {name: facts for name, _, _, facts in frames},
    }
    signal.signal(signal.SIGALRM, time_limit)
    counts = Counter()
    for label, frame, expected in REF["controls"]():
        for tool in tools.values():
            invoke(tool, frame, expected)
        counts[label] += 1
    require(counts == {"insufficient": 43, "cyclic": 110, "singletons": 79, "refusal": 11},
            "missing graph controls")
    receipt["controls_per_binary"] = dict(counts)
    print("Validated every control against all three commands.", flush=True)
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(COLUMNS)
    try:
        for block, affinity in enumerate((original_affinity, chosen)):
            os.sched_setaffinity(0, affinity)
            require(os.sched_getaffinity(0) == affinity, "affinity mismatch")
            # One complete untimed pass on the same input set before each measured block.
            for i, (_, frame, expected, _) in enumerate(frames):
                for name in ORDERS[i % len(ORDERS)]:
                    invoke(tools[name], frame, expected)
            start = datetime.now(timezone.utc).isoformat()
            pressure = os.getloadavg()
            for turn, rank, order in schedule(block, len(frames)):
                _, frame, expected, _ = frames[rank]
                for pos, name in enumerate(order):
                    values = invoke(tools[name], frame, expected)
                    writer.writerow((block, turn, rank, pos, name, *values))
            require(os.sched_getaffinity(0) == affinity, "affinity drift")
            receipt["blocks"].append({"logical_cpus": sorted(affinity), "start_utc": start,
                                      "end_utc": datetime.now(timezone.utc).isoformat(),
                                      "load_before": pressure, "load_after": os.getloadavg()})
            print("Checked block", block, len(frames) * ROUNDS * 3, "timed processes", flush=True)
    finally:
        os.sched_setaffinity(0, original_affinity)
    require(sources == source_files() and frames == REF["corpus"](root), "source or expected output changed")
    verify_inputs(root, compiler)
    require(binaries == {name: binary_info(path) for name, path in tools.items()}, "executables changed")
    csv_bytes = table.getvalue().encode("ascii")
    receipt["samples_sha256"] = digest(csv_bytes)
    (work / "samples.csv").write_bytes(csv_bytes)
    (work / "receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print("PASS", len(csv_bytes), receipt["samples_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("root", "compiler", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--cpus", type=int, nargs=2, required=True)
    run(parser.parse_args())
