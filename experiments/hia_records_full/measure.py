"""Time the original function-record batch program with two fixed HIA compilers."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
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
BASE = {
    "measure_records.py": "501e3faea254926b35c39fb58c99cb20a49081336d0576c87f7b1a84832ad771",
    "records.cpp": "010c5c87a8bcf0c93d7f6cbd50386a07fe0c04313e20b89cebf0d19f13745afe",
    "records.rs": "4b82b30fb1d9df2777e2b70c6c173e1fe369d2d2005ff28e163392f2009e377b",
}
FULL_SOURCE = "479fad52880345a82acf536f0205508acae01085094fc1465fbe94df5dc1defa"
FULL_CLI = "8f71eb93ddbed6ea3a54b8f351af3110e2e51f53c5cfbb9fb04fefd77574ec66"
FULL_IMAGE = "db2f2a20f630c9b8a5947b3639ec0a9c8d707d18c32ee6f1968df956fc35c95c"
BATCH = "bea68b98eca276771d245dd48a216ed0b7155da6e7b1c0d1c9d8d72540692585"
BACKEND = "3999eb74880a7254c42bd35114532a908e3cd52cb4c5a476d9fb1001ab124aaa"
TOOLS = ("hia", "full", "rust", "cpp")
COLUMNS = ("block", "round", "source", "position", "tool", "wall_ns", "user_us", "system_us",
           "voluntary", "involuntary", "minor_faults", "major_faults")


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, pin):
    raw = path.read_bytes()
    require(digest(raw) == pin, "changed " + path.name)
    return raw


def schedule(block):
    # A balanced Latin square. Each tool has each other tool as predecessor
    # exactly once every four rounds per batch. Fresh batch shuffles in each pass.
    rng = random.Random(107299 + block)
    for turn in range(12):
        ranks = list(range(71))
        rng.shuffle(ranks)
        for rank in ranks:
            shift = turn + block + rank
            yield turn, rank, [TOOLS[(shift + i) % 4] for i in (0, 1, 3, 2)]


def command(out, compiler, program, result, m):
    p = subprocess.run([compiler], input=program, capture_output=True, timeout=30, env=m["ENV"], cwd=out)
    require(p.returncode == 0 and not p.stderr and p.stdout, "build " + result)
    path = out / result
    path.write_bytes(p.stdout)
    path.chmod(0o500)
    return path


def full(root, out, seed, m):
    author = root / "experiments/hia_partition_next/backend.py"
    pinned(author, BACKEND)
    src = subprocess.check_output([sys.executable, "-I", "-B", author, "--root", root, "--mode", "full"],
                                  cwd=out, timeout=60)
    require(digest(src) == FULL_SOURCE, "compiler source")
    generations = []
    compiler = seed
    for i in range(3):
        compiler = command(out, compiler, src, f"compiler-{i + 1}", m)
        generations.append(m["binary_info"](compiler))
    require(generations[0] != generations[1] == generations[2]
            and generations[2]["sha256"] == FULL_CLI, "compiler fixed point")
    batch = pinned(root / "experiments/hia_workspace_frontend/batch.hepta", BATCH)
    image = command(out, compiler, batch, "full", m)
    pinned(image, FULL_IMAGE)
    return generations


def verify_controls(base, m, out, frames):
    controls = base["controls"]()
    require(len(controls) == 75 and sum(y is not None for _, y in controls) == 31, "control counts")
    for key in TOOLS:
        transcript = sha256()
        for raw, expected in controls:
            m["invoke"](out / key, raw, expected)
            transcript.update(sha256(raw).digest() + sha256(expected or b"").digest()
                              + bytes([0 if expected else 2]))
        require(transcript.hexdigest() == base["TRANSCRIPT"], "control transcript")
    for rank, frame in enumerate(frames):
        for shift in range(4):
            m["invoke"](out / TOOLS[(rank + shift) % 4], *frame)


def run(root, compiler, compare, output, cpus):
    require(sys.platform == "linux" and platform.machine() == "x86_64" and sys.flags.isolated
            and sys.dont_write_bytecode and all(p.resolve() == p for p in (root, compiler, output, compare))
            and all(not output.is_relative_to(p) for p in (root, HERE, compare)), "Linux and private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    for name, sha in BASE.items():
        pinned(compare / name, sha)
    base = runpy.run_path(str(compare / "measure_records.py"))
    base["validate"](root)
    m = runpy.run_path(str(root / "experiments/hia_partition_compare/measure.py"))
    f = runpy.run_path(str(root / "experiments/hia_workspace_frontend/producer.py"))
    require(m["COLUMNS"] == COLUMNS and m["ROUNDS"] == 12, "measurement profile")
    signal.signal(signal.SIGALRM, m["time_limit"])
    original = os.sched_getaffinity(0)
    pair = set(cpus)
    require(len(pair) == 2 and pair < original, "CPU pair")
    siblings = [(Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip())
                for k in sorted(pair)]
    require(siblings[0] != siblings[1], "separate cores")
    report = dict(schema="hia.records.backend.v1", source=base["HEAD_ID"], tree=base["TREE"], files=BASE,
                  runner_sha256=digest(Path(__file__).read_bytes()), batch=BATCH, seed=m["SEED"], author=BACKEND,
                  full_source=FULL_SOURCE, flags=m["FLAGS"], controls=base["TRANSCRIPT"], reference=base["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings,
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[])
    # Reverse the two affinities in the second pair of fresh builds.
    for block, affinity in enumerate((original, pair, pair, original)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions = base["compile_all"](root, compiler, out, m, f)
        generations = full(root, out, compiler, m)

        def images():
            return {name: m["binary_info"](out / name) for name in (*TOOLS, "reader", "planner")}

        binaries = images()
        frames, inventory = base["corpus"](root, out, f)
        for k, value in (("inventory", inventory), ("binaries", binaries), ("versions", versions),
                         ("generations", generations)):
            require(report.setdefault(k, value) == value, "rebuild differs " + k)
        os.sched_setaffinity(0, affinity)
        try:
            require(os.sched_getaffinity(0) == affinity, "affinity")
            verify_controls(base, m, out, frames)
            print("Controls and warmup", block, flush=True)
            start = datetime.now(timezone.utc).isoformat()
            load = os.getloadavg()
            with stream.open("x", newline="") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow(COLUMNS)
                for turn, rank, order in schedule(block):
                    for pos, key in enumerate(order):
                        row = m["invoke"](out / key, *frames[rank])
                        writer.writerow((block, turn, rank, pos, key, *row))
            finish = datetime.now(timezone.utc).isoformat()
            require(images() == binaries and os.sched_getaffinity(0) == affinity, "drift")
            report["blocks"].append(dict(block=block, start=start, finish=finish, logical_cpus=sorted(affinity),
                                         before=load, after=os.getloadavg(), sha256=digest(stream.read_bytes())))
        finally:
            os.sched_setaffinity(0, original)
        base["validate"](root)
        pinned(compiler, m["SEED"])
        require(base["local"]() == BASE, "comparator drift")
        print("Verified", block, report["blocks"][-1]["sha256"], flush=True)
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "output", "compare"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(p.parse_args()))
