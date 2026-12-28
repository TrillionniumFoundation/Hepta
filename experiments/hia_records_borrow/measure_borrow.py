"""Measure root descriptor reuse with the validated records fixtures and controls."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import sys
from hashlib import sha256


HERE = Path(__file__).resolve().parent
PATCH = "cf0434149cad9c9e01d794995c1384f363d915b6335c76e43717767e3ca45a8c"
RUNNER = "f7d2ac3295313442c5628f72e1028543c5d375c7a7d4e8f04a3b7aa29c46442c"
CLI = "1dbd38ab6537df25bb00b195be6033eb05d47ba73575a369ae5b30b395e95f3b"
SOURCE = "4ce5b7a819b6ac6ad0a4e6aa1523d4e921ac27094341be08828c434634e5f47b"
FLAT = "1b3ed50d9feebd14c0fc8b043a3955aefaa9aa4a8a76ee7245e730144b6af730"
BULK_IMAGE = "0e87611d03bfcd652de895150c8b3cb9f14272c67ffde0792d87e3050c71beed"
TOOLS = ("borrow_batch", "full", "borrow_bulk", "full_bulk", "rust", "cpp")
# Keep the timing order and workload of the earlier six-way study, replacing
# its two stock images with the respective new candidate.
NAMES = {"hia": "borrow_batch", "bulk": "borrow_bulk"}


def base(folder):
    source = folder / "bulk.py"
    if sha256(source.read_bytes()).hexdigest() != RUNNER:
        raise ValueError("comparison code")
    b = runpy.run_path(str(source))
    if tuple(NAMES.get(k, k) for k in b["TOOLS"]) != TOOLS:
        raise ValueError("group")
    return b


def schedule(b, index):
    for turn, rank, order in b["schedule"](index):
        yield turn, rank, [NAMES.get(k, k) for k in order]


def build(b, seed, batch, bulk, src, m, out, study):
    core = src.replace(b" selfhost\n", b" selfhost_exec\n", 1)
    b["require"](b["digest"](core) == "ee51f0c679f9b4d324f2a847d223ce518dc50836a60060f8c751a51455add30f",
                 "executable source")
    command = b["M"]["command"]
    cli = seed
    generations = []
    for i in range(3):
        cli = command(out, cli, core, f"new-{i}", m)
        generations.append(m["binary_info"](cli))
    b["require"](generations[0] != generations[1] == generations[2] and generations[2]["sha256"] == CLI,
                 "command fixed point")
    b["pinned"](command(out, cli, src, "flat.bin", m), FLAT)
    b["pinned"](command(out, cli, bulk, "borrow_bulk", m), BULK_IMAGE)
    command(out, cli, batch, "borrow_batch", m)
    for label, driver in (("seed", seed), ("full", out / "compiler-3"), ("borrow", cli)):
        study["swap"](m, driver, out / ("permutation-" + label))
    return generations


def run(root, compiler, compare, full, source, program, output, cpus):
    b = base(full)
    M = b["M"]
    require, digest, pinned = (M[k] for k in ("require", "digest", "pinned"))
    paths = (root, compiler, compare, full, source, program, output)
    require(sys.platform == "linux" and platform.machine() == "x86_64" and sys.flags.isolated
            and sys.dont_write_bytecode and all(p.resolve() == p for p in paths)
            and all(not output.is_relative_to(p) for p in (root, HERE, compare, full)), "Linux and private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    pinned(HERE / "borrow.patch", PATCH)
    bulk = pinned(source, b["BULK"])
    src = pinned(program, SOURCE)
    for name, pin in M["BASE"].items():
        pinned(compare / name, pin)
    baseline = runpy.run_path(str(compare / "measure_records.py"))
    baseline["validate"](root)
    exp = root / "experiments"
    batch = pinned(exp / "hia_workspace_frontend/batch.hepta", M["BATCH"])
    m = runpy.run_path(str(exp / "hia_partition_compare/measure.py"))
    f = runpy.run_path(str(exp / "hia_workspace_frontend/producer.py"))
    study = runpy.run_path(str(exp / "hia_partition_next/study.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    original = os.sched_getaffinity(0)
    pair = set(cpus)
    require(len(pair) == 2 and pair < original, "CPU pair")
    siblings = [Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
                for k in sorted(pair)]
    require(siblings[0] != siblings[1], "separate cores")
    report = dict(schema="hia.records.borrow.v1", source=baseline["HEAD_ID"], tree=baseline["TREE"], files=M["BASE"],
                  runner_sha256=b["RUNNER"], bulk_runner_sha256=RUNNER,
                  record_sha256=digest(Path(__file__).read_bytes()), bulk=b["BULK"],
                  batch=M["BATCH"], seed=m["SEED"], author=M["BACKEND"], full_source=M["FULL_SOURCE"],
                  flags=m["FLAGS"], controls=baseline["TRANSCRIPT"], reference=baseline["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings,
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[], patch=PATCH, candidate=SOURCE, flat_image=FLAT,
                  swap_per_compiler={"accepted": 4, "refused": 1})
    for block, affinity in enumerate((original, pair, pair, original)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions, generations = b["build"](out, baseline, m, f, root, compiler, bulk)
        new = build(b, compiler, batch, bulk, src, m, out, study)

        def images():
            return {name: m["binary_info"](out / name) for name in (*b["TOOLS"], "reader", "planner",
                                                                    "borrow_batch", "borrow_bulk")}

        binaries = images()
        frames, inventory = baseline["corpus"](root, out, f)
        for k, value in (("inventory", inventory), ("binaries", binaries), ("versions", versions),
                         ("generations", generations), ("new_generations", new)):
            require(report.setdefault(k, value) == value, "rebuild differs " + k)
        os.sched_setaffinity(0, affinity)
        try:
            require(os.sched_getaffinity(0) == affinity, "affinity")
            controls = baseline["controls"]()
            require(len(controls) == 75 and sum(y is not None for _, y in controls) == 31, "control count")
            for key in TOOLS:
                transcript = sha256()
                for raw, expected in controls:
                    m["invoke"](out / key, raw, expected)
                    transcript.update(sha256(raw).digest() + sha256(expected or b"").digest()
                                      + bytes([0 if expected else 2]))
                require(transcript.hexdigest() == baseline["TRANSCRIPT"], "control transcript")
            for rank, frame in enumerate(frames):
                for shift in range(6):
                    m["invoke"](out / TOOLS[(rank + shift) % 6], *frame)
            print("Controls and warmup", block, flush=True)
            start = datetime.now(timezone.utc).isoformat()
            load = os.getloadavg()
            with stream.open("x", newline="") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow(M["COLUMNS"])
                for turn, rank, order in schedule(b, block):
                    for pos, key in enumerate(order):
                        row = m["invoke"](out / key, *frames[rank])
                        writer.writerow((block, turn, rank, pos, key, *row))
            finish = datetime.now(timezone.utc).isoformat()
            require(images() == binaries and os.sched_getaffinity(0) == affinity, "drift")
            report["blocks"].append(dict(block=block, start=start, finish=finish, logical_cpus=sorted(affinity),
                                         before=load, after=os.getloadavg(), sha256=digest(stream.read_bytes())))
        finally:
            os.sched_setaffinity(0, original)
        baseline["validate"](root)
        pinned(source, b["BULK"])
        pinned(compiler, m["SEED"])
        pinned(program, SOURCE)
        require(baseline["local"]() == M["BASE"], "comparator drift")
        print("Verified", block, report["blocks"][-1]["sha256"], flush=True)
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "output", "compare", "source", "full", "program"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(p.parse_args()))
