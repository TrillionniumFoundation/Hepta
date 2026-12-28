"""Add the bulk source to a six-way record trial while retaining both original controls."""
import argparse
import csv
import os
from pathlib import Path
import platform
import random
import runpy
import signal
import sys
import json
from datetime import datetime, timezone
from hashlib import sha256


HERE = Path(__file__).resolve().parent
RUNNER = "558576d211eb25ee3bf714d3f24d88652dc79c8edce9d60870d0f8860033bc4f"
BULK = "7d64d248e1a0d40237e3e2b22b7fcdd4d9f85641e8955edbb3727a738ba5c842"
OLD = "39eb9f644ca76bced8ea400d74db378e11dbc6ca472180f16c2737946ece5515"
NEW = "55f37eb89f930b5cd353c31a5f226b20134396fcdbc31abdb918f3b8e9ffb89e"
TOOLS = ("hia", "full", "bulk", "full_bulk", "rust", "cpp")
if sha256((HERE / "measure.py").read_bytes()).hexdigest() != RUNNER:
    raise ValueError("measurement code")
M = runpy.run_path(str(HERE / "measure.py"))
require, digest, pinned = (M[k] for k in ("require", "digest", "pinned"))


def schedule(block):
    rng = random.Random(63319 + block)
    for turn in range(12):
        order = list(range(71))
        rng.shuffle(order)
        for rank in order:
            yield turn, rank, [TOOLS[(turn + block + rank + i) % 6] for i in (0, 1, 5, 2, 4, 3)]


def build(out, base, m, f, root, seed, source):
    versions = base["compile_all"](root, seed, out, m, f)
    generations = M["full"](root, out, seed, m)
    for name, cli, identity in (("bulk", seed, OLD), ("full_bulk", out / "compiler-3", NEW)):
        pinned(M["command"](out, cli, source, name, m), identity)
    return versions, generations


def run(root, compiler, compare, source, output, cpus):
    require(sys.platform == "linux" and platform.machine() == "x86_64" and sys.flags.isolated
            and sys.dont_write_bytecode and all(p.resolve() == p for p in (root, compiler, output, compare, source))
            and all(not output.is_relative_to(p) for p in (root, HERE, compare)), "Linux and private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    program = pinned(source, BULK)
    for name, sha in M["BASE"].items():
        pinned(compare / name, sha)
    base = runpy.run_path(str(compare / "measure_records.py"))
    base["validate"](root)
    m = runpy.run_path(str(root / "experiments/hia_partition_compare/measure.py"))
    f = runpy.run_path(str(root / "experiments/hia_workspace_frontend/producer.py"))
    require(m["COLUMNS"] == M["COLUMNS"] and m["ROUNDS"] == 12, "measurement profile")
    signal.signal(signal.SIGALRM, m["time_limit"])
    original = os.sched_getaffinity(0)
    pair = set(cpus)
    require(len(pair) == 2 and pair < original, "CPU pair")
    siblings = [Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
                for k in sorted(pair)]
    require(siblings[0] != siblings[1], "separate cores")
    report = dict(schema="hia.records.bulk.v1", source=base["HEAD_ID"], tree=base["TREE"], files=M["BASE"],
                  runner_sha256=RUNNER, bulk_runner_sha256=digest(Path(__file__).read_bytes()), bulk=BULK,
                  batch=M["BATCH"], seed=m["SEED"], author=M["BACKEND"], full_source=M["FULL_SOURCE"],
                  flags=m["FLAGS"], controls=base["TRANSCRIPT"], reference=base["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings,
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[])
    for block, affinity in enumerate((original, pair, pair, original)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions, generations = build(out, base, m, f, root, compiler, program)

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
            controls = base["controls"]()
            require(len(controls) == 75 and sum(y is not None for _, y in controls) == 31, "control count")
            for key in TOOLS:
                transcript = sha256()
                for raw, expected in controls:
                    m["invoke"](out / key, raw, expected)
                    transcript.update(sha256(raw).digest() + sha256(expected or b"").digest()
                                      + bytes([0 if expected else 2]))
                require(transcript.hexdigest() == base["TRANSCRIPT"], "control transcript")
            for rank, frame in enumerate(frames):
                for shift in range(6):
                    m["invoke"](out / TOOLS[(rank + shift) % 6], *frame)
            print("Controls and warmup", block, flush=True)
            start = datetime.now(timezone.utc).isoformat()
            load = os.getloadavg()
            with stream.open("x", newline="") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow(M["COLUMNS"])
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
        pinned(source, BULK)
        pinned(compiler, m["SEED"])
        require(base["local"]() == M["BASE"], "comparator drift")
        print("Verified", block, report["blocks"][-1]["sha256"], flush=True)
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "output", "compare", "source"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(p.parse_args()))
