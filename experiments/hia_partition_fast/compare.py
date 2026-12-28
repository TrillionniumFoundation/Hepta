"""Measure four fresh static executables on the same two physical cores in all 24 orders."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import itertools
import json
import os
from pathlib import Path
import platform
import random
import runpy
import signal
import subprocess
import sys


HERE = Path(__file__).resolve().parent
SOURCE = "d1fd8f92955e2772955275e1db93bc0e04597445cb515ae5aeacb16287f60667"
IMAGE = "5e3abe97a48b57c11e80f70336de33b11aae83ecf4d1e4de8fa5e9039e11c860"
BASE = {
    "partition.cpp": "d6d58aa1fdbbdb7b4a9265ee188d1ac00584c9dc7cb3fec39c93458964ed8bb2",
    "partition.rs": "8876e55e4a54fc2f27d2ab6e1271a5149e5017e1d4134af2e46514249cdb7d0c",
    "measure.py": "2f4a82af3f2703172df6751327d59a0a6603432adffe89d9ae0b0247d516ab63",
    "reference.py": "e185415ed5a4dfacecb6835e868d0a29412a486120fca6eebc52bd2d34084f31",
}
TOOLS = ("hia", "fast", "rust", "cpp")
ORDERS = tuple(itertools.permutations(TOOLS))


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    return {key: digest((HERE / key).read_bytes()) for key in ("partition.hepta", "generate.py", "compare.py")}


def load_base(folder):
    for name, sha in BASE.items():
        path = folder / name
        require(not path.is_symlink() and digest(path.read_bytes()) == sha, "changed reference " + name)
    return runpy.run_path(str(folder / "measure.py"))


def schedule():
    rng = random.Random(2266493)
    for turn in range(len(ORDERS)):
        ranks = list(range(62))
        rng.shuffle(ranks)
        for rank in ranks:
            yield turn, rank, ORDERS[(turn + rank) % len(ORDERS)]


def extra_controls(ref):
    head = b"\x02hia-asm.v1 hepta.hia.program.v9 graph"
    tail = b'end\nfn f1()\nend\n'
    for i in range(128):
        # Cross every unrolled offset with a call, a short line that has no
        # assignment, an ordinary operation and a following-line delimiter.
        frame = (head + b" " * i + b"\nfn f0()\nx\n" + b"x" * i
                 + b' = call() {"function":"f1"}\n' + b" " * (127 - i) + b"_ = op()\n" + tail)
        yield "alignment", frame, ref["oracle"](frame)[0]
        yield "invalid_entry_call", frame.replace(b'"f1"', b'"f0"'), None
    a, b = head + b"\nfn f0()\n", b" = op()\n" + tail
    for count in (1048575, 1048576):
        frame = a + b"x" * (count - len(a) - len(b)) + b
        yield "long_line", frame, ref["oracle"](frame)[0]
    for n in (63, 64, 65, 127, 128, 129, 249, 250, 251, 252, 253, 254, 255, 256):
        # Fill the first matrix row. Duplicate targets count as operations
        # while each edge must appear exactly once in the complete matrix.
        frame = ref["fixture"]([list(range(1, n)) * 2] + [[] for _ in range(n - 1)],
                               [2 * (n - 1)] + [0] * (n - 1), min(64, n))
        yield "dense_row", frame, ref["oracle"](frame)[0]


def build(measure, args):
    work = args.output
    tools, versions, images = measure["build"](args.root, args.compiler, work)
    source = (HERE / "partition.hepta").read_bytes()
    generated = subprocess.check_output([sys.executable, "-IB", HERE / "generate.py", args.root], timeout=60)
    require(source == generated and digest(source) == SOURCE, "fast planner regeneration")
    p = subprocess.run([args.compiler], input=source, capture_output=True, cwd=work, env=measure["ENV"],
                       timeout=30, check=True)
    require(not p.stderr and len(p.stdout) == 79367 and digest(p.stdout) == IMAGE, "fast executable")
    tools["fast"] = work / "fast"
    tools["fast"].write_bytes(p.stdout)
    tools["fast"].chmod(0o500)
    images["fast"] = measure["binary_info"](tools["fast"])
    return tools, versions, images


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and platform.machine() == "x86_64", "isolated Linux x86-64 Python required")
    work = args.output
    require(work.resolve() == work and not any(work.is_relative_to(root.resolve())
            for root in (HERE, args.root, args.comparison)), "select a fresh private output")
    chosen, allowed = set(args.cpus), os.sched_getaffinity(0)
    require(len(chosen) == 2 and chosen <= allowed, "two allowed CPUs required")
    topology = Path("/sys/devices/system/cpu")
    siblings = [(topology / f"cpu{i}/topology/thread_siblings_list").read_text().strip() for i in sorted(chosen)]
    require(len(set(siblings)) == 2, "two physical cores required")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    measure = load_base(args.comparison)
    inputs = sources()
    tools, versions, images = build(measure, args)
    ref = measure["REF"]
    frames = ref["corpus"](args.root)
    counts = Counter()
    invoke = measure["invoke"]
    signal.signal(signal.SIGALRM, measure["time_limit"])
    for label, payload, expected in itertools.chain(ref["controls"](), extra_controls(ref)):
        for name in TOOLS:
            invoke(tools[name], payload, expected)
        counts[label] += 1
    print("Control counts per executable", dict(counts), flush=True)
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(measure["COLUMNS"])
    try:
        os.sched_setaffinity(0, chosen)
        require(os.sched_getaffinity(0) == chosen, "affinity changed")
        for i, (_, payload, expected, _) in enumerate(frames):
            for name in ORDERS[i % len(ORDERS)]:
                invoke(tools[name], payload, expected)
        start = datetime.now(timezone.utc).isoformat()
        pressure = os.getloadavg()
        for turn, rank, order in schedule():
            _, frame, expected, _ = frames[rank]
            for position, name in enumerate(order):
                metrics = invoke(tools[name], frame, expected)
                writer.writerow((0, turn, rank, position, name, *metrics))
        end = datetime.now(timezone.utc).isoformat()
        final_pressure = os.getloadavg()
        require(os.sched_getaffinity(0) == chosen, "affinity drift")
    finally:
        os.sched_setaffinity(0, allowed)
    measure["verify_inputs"](args.root, args.compiler)
    require(measure["source_files"]() == BASE and sources() == inputs and frames == ref["corpus"](args.root),
            "source or expected output drift")
    require(images == {key: measure["binary_info"](path) for key, path in tools.items()}, "binary drift")
    data = table.getvalue().encode("ascii")
    receipt = dict(schema="hia.partition.word-scanner.v1", base=BASE, inputs=inputs, images=images,
                   root=measure["ROOT_COMMIT"], tree=measure["ROOT_TREE"], compiler_sha256=measure["SEED"],
                   versions=versions, flags=measure["FLAGS"], python=platform.python_version(),
                   linux=platform.release(), logical_cpus=sorted(chosen), siblings=siblings,
                   cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                            if x.startswith("model name")), start_utc=start, end_utc=end, load_before=pressure,
                   load_after=final_pressure, controls=dict(counts), samples_sha256=digest(data),
                   input_order=[name for name, *_ in frames])
    (work / "samples.csv").write_bytes(data)
    (work / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    print("PASS", digest(data), len(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, default=HERE.parent / "hia_partition_compare")
    for option in ("root", "compiler", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--cpus", type=int, nargs=2, required=True)
    run(parser.parse_args())
