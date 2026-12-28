"""Compare both HIA record algorithms with the same descriptor-reuse compiler."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import sys


HERE = Path(__file__).resolve().parent
AUTHOR = "876af0581be6c699dff4aba53826e82bd71faf54668d9212f308243d2c1d99e7"
WORDS = "093d447f7a7df4c6afcf206623e6de18c43fd50be6140c382d925d9ac233da79"
IMAGES = {
    "stock_words": ("109774be38d74c57746c629bfc5bc61aac8f83c18943ceca465f67dee555cf9a", 182010),
    "full_words": ("a25c2a4d385ab18011e6e4757ee2b01d1e75254b19753bd8a3672c33e20ad7d2", 120754),
    "borrow_words": ("4bc0906278fd98680023d7713108eb68d99515e37ebe8ea7717fdb4ce544db0f", 75205),
}
TOOLS = ("stock_words", "full_words", "borrow_words", "borrow_bulk", "rust", "cpp")


def base(folder):
    script = folder / "measure_borrow.py"
    if sha256(script.read_bytes()).hexdigest() != AUTHOR:
        raise ValueError("compiler trial")
    return runpy.run_path(str(script))


def schedule(b, block):
    lookup = dict(zip(b["TOOLS"], TOOLS, strict=True))
    for turn, rank, order in b["schedule"](block + 4):
        yield turn, rank, [lookup[key] for key in order]


def run(root, compiler, compare, full, borrow, source, program, words, output, cpus):
    r = base(borrow)
    b = r["base"](full)
    M = b["M"]
    require, digest, pinned = (M[k] for k in ("require", "digest", "pinned"))
    args = (root, compiler, compare, full, borrow, source, program, words, output)
    require(sys.platform == "linux" and platform.machine() == "x86_64" and sys.flags.isolated
            and sys.dont_write_bytecode and all(p.resolve() == p for p in args)
            and all(not output.is_relative_to(p) for p in (root, HERE, compare, full, borrow)), "private Linux paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    pinned(borrow / "borrow.patch", r["PATCH"])
    new = pinned(words, WORDS)
    bulk = pinned(source, b["BULK"])
    src = pinned(program, r["SOURCE"])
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
    report = dict(schema="hia.records.words.v1", source=baseline["HEAD_ID"], tree=baseline["TREE"], files=M["BASE"],
                  runner_sha256=b["RUNNER"], bulk_runner_sha256=r["RUNNER"], record_sha256=AUTHOR,
                  words_runner_sha256=digest(Path(__file__).read_bytes()), words=WORDS, bulk=b["BULK"],
                  batch=M["BATCH"], seed=m["SEED"], author=M["BACKEND"], full_source=M["FULL_SOURCE"],
                  flags=m["FLAGS"], controls=baseline["TRANSCRIPT"], reference=baseline["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings,
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[], patch=r["PATCH"], candidate=r["SOURCE"],
                  flat_image=r["FLAT"], swap_per_compiler={"accepted": 4, "refused": 1})
    for block, affinity in enumerate((original, pair, pair, original)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions, generations = b["build"](out, baseline, m, f, root, compiler, bulk)
        candidate = r["build"](b, compiler, batch, bulk, src, m, out, study)
        for key, cli in zip(IMAGES, (compiler, out / "compiler-3", out / "new-2"), strict=True):
            path = M["command"](out, cli, new, key, m)
            require(len(pinned(path, IMAGES[key][0])) == IMAGES[key][1], "word scanner command")

        def images():
            return {key: m["binary_info"](out / key) for key in (*b["TOOLS"], "reader", "planner",
                                                                    "borrow_batch", "borrow_bulk", *IMAGES)}

        binaries = images()
        frames, inventory = baseline["corpus"](root, out, f)
        for k, value in (("inventory", inventory), ("binaries", binaries), ("versions", versions),
                         ("generations", generations), ("new_generations", candidate)):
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
            print("All controls and warmups passed", block, flush=True)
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
        pinned(program, r["SOURCE"])
        pinned(words, WORDS)
        require(baseline["local"]() == M["BASE"], "comparator drift")
        print("Verified", block, report["blocks"][-1]["sha256"], flush=True)
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "compiler", "output", "compare", "source", "full", "program", "borrow", "words"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(**vars(p.parse_args()))
