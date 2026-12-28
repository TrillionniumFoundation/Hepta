"""Record balanced process measurements for six HIA packing variants and three controls."""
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
RUNNER = "9f41e98ba2416d5c48924195908444a16a79383b4d3220d74d029765d9ad581b"
IMAGES = {
    "stream": ("bbd21e1b6593fbb42987057d567ebef0da07be232a245dc42962800198d23aaf",
               "c110f96e1ba443d2be70c898114ab99532dfcc5a7d12f6b766c3ae7ae35aca85"),
    "blocks": ("2be9cf4834153121c89feb1b423eadbbe5dbf0896a794249cc1354d649bac8da",
               "f15226ba3b06789c07f73a65a76818a3f5a37190fc92903ac1e5a4703e244b8c"),
    "scatter": ("6261ace90c887253d683696a4a96291f767037d968c42709ed317d162b5f4692",
                "dfd8b9da0b2da8ec9470b212600b6799b6843f95e27bff3bdbb593e497c6bfe1"),
    "slim": ("361a260dba7d4c9b70d8d5ec810100da563eced721c8418d76fd5161fd637510",
             "3ed0c8cee62b7ab36c5aa1351577993792aeb026cb97f552349122cf2ca4bd7e"),
    "single": ("0e1509fe58500713522f3d9278b441a672f961ddcc94fbf8fb9a7274a06bc8d0",
               "17fac50ae3fafa92096990722254155e0057ce136be3e1956a0eb7db61d856b3"),
    "literal": ("6f01cc18ccb27353e37e772dd7083fbec2d312878cddb2196a8e45927937c483",
                "b30015f29a6dd546b39b7537a3082c91504f833e518379ff50dd704205e60019"),
}
EXTRA = dict(accepted=82, rejected=38, sha256="8aa692a66a091b09f136805da8deef8ac1b0819108cdab8641a4adb4aec8c7cb")
TOOLS = ("borrow_words", *IMAGES, "rust", "cpp")
AUTHORS = ("generate.py", "scatter.py", "quick.py", "literal.py", "controls.py", "measure_pack.py")


def inputs():
    return {k: sha256((HERE / k).read_bytes()).hexdigest() for k in AUTHORS}


def schedule(block):
    # Each of nine rotations is paired with its reversal.
    rng = random.Random(901421 + block)
    for turn in range(18):
        order = list(range(71))
        rng.shuffle(order)
        for rank in order:
            group = [TOOLS[(block + rank + turn + i) % 9] for i in (0, 1, 8, 2, 7, 3, 6, 4, 5)]
            yield turn, rank, group if turn < 9 else group[::-1]


def build(args, out, compiler, m, b):
    from hepta.hia_agent_assembly import assemble_program
    pins = {}
    for name, (sha, image) in IMAGES.items():
        script, mode = {
            "stream": ("generate", ["stream"]), "blocks": ("generate", ["blocks"]),
            "scatter": ("scatter", []), "slim": ("quick", ["slim"]), "single": ("quick", ["single"]),
            "literal": ("literal", []),
        }[name]
        source = subprocess.check_output([sys.executable, "-I", "-B", HERE / (script + ".py"),
                                          args.root, args.parent, *mode], cwd=out, timeout=60)
        b["require"](b["digest"](source) == sha, "generated " + name)
        doc = assemble_program(source).as_dict()
        b["require"](doc["schema"] == "hepta.hia.program.v9" and doc["module"] == "selfhost_exec", "admission")
        pins[name] = dict(sha256=sha, bytes=len(source), functions=len(doc["functions"]))
        (out / (name + ".hepta")).write_bytes(source)
        product = b["M"]["command"](out, compiler, source, name, m)
        b["pinned"](product, image)
    return pins


def run(args):
    root, output = args.root, args.output
    require_paths = all(p.resolve() == p for p in vars(args).values() if isinstance(p, Path))
    if (sys.platform != "linux" or platform.machine() != "x86_64" or not sys.flags.isolated
            or not sys.dont_write_bytecode or not require_paths or
            any(output.is_relative_to(p) for p in (root, HERE, args.compare, args.borrow, args.words, args.full))):
        raise ValueError("isolated Linux paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    w = args.words / "measure_words.py"
    if sha256(w.read_bytes()).hexdigest() != RUNNER:
        raise ValueError("word measurement")
    word = runpy.run_path(str(w))
    r = word["base"](args.borrow)
    b = r["base"](args.full)
    m0 = b["M"]
    require, digest, pinned = (m0[k] for k in ("require", "digest", "pinned"))
    ctrl = runpy.run_path(str(HERE / "controls.py"))
    pinned(args.borrow / "borrow.patch", r["PATCH"])
    original = pinned(args.source, word["WORDS"])
    bulk = pinned(args.bulk, b["BULK"])
    src = pinned(args.program, r["SOURCE"])
    for name, pin in m0["BASE"].items():
        pinned(args.compare / name, pin)
    baseline = runpy.run_path(str(args.compare / "measure_records.py"))
    baseline["validate"](root)
    sys.path.insert(0, str(root))
    exp = root / "experiments"
    batch = pinned(exp / "hia_workspace_frontend/batch.hepta", m0["BATCH"])
    m = runpy.run_path(str(exp / "hia_partition_compare/measure.py"))
    f = runpy.run_path(str(exp / "hia_workspace_frontend/producer.py"))
    study = runpy.run_path(str(exp / "hia_partition_next/study.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    cpus, pair = os.sched_getaffinity(0), set(args.cpus)
    require(len(pair) == 2 and pair < cpus, "CPU pair")
    siblings = [Path(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list").read_text().strip()
                for k in sorted(pair)]
    require(siblings[0] != siblings[1], "separate cores")
    report = dict(schema="hia.records.pack.v1", source=baseline["HEAD_ID"], tree=baseline["TREE"], files=m0["BASE"],
                  words_runner_sha256=RUNNER, words=word["WORDS"], bulk=b["BULK"], batch=m0["BATCH"],
                  seed=m["SEED"], flags=m["FLAGS"], controls=baseline["TRANSCRIPT"], reference=baseline["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings, authors=inputs(),
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[], patch=r["PATCH"], candidate=r["SOURCE"],
                  flat_image=r["FLAT"], extra=EXTRA, rounds=18, swap_per_compiler={"accepted": 4, "refused": 1})
    for block, affinity in enumerate((cpus, pair, pair, cpus)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions, generations = b["build"](out, baseline, m, f, root, args.compiler, bulk)
        candidate = r["build"](b, args.compiler, batch, bulk, src, m, out, study)
        cli = out / "new-2"
        baseline_image = m0["command"](out, cli, original, "borrow_words", m)
        pinned(baseline_image, word["IMAGES"]["borrow_words"][0])
        programs = build(args, out, cli, m, b)

        def images():
            return {key: m["binary_info"](out / key) for key in (*TOOLS, "reader", "planner")}

        binaries = images()
        frames, inventory = baseline["corpus"](root, out, f)
        for k, value in (("inventory", inventory), ("binaries", binaries), ("versions", versions),
                         ("generations", generations), ("new_generations", candidate), ("programs", programs)):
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
            require(ctrl["verify"](baseline, m, [out / key for key in TOOLS]) == EXTRA, "added controls")
            for rank, frame in enumerate(frames):
                for shift in range(9):
                    m["invoke"](out / TOOLS[(rank + shift) % 9], *frame)
            print("All controls and warmups passed", block, flush=True)
            start, load = datetime.now(timezone.utc).isoformat(), os.getloadavg()
            with stream.open("x", newline="") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow(m0["COLUMNS"])
                for turn, rank, order in schedule(block):
                    for pos, key in enumerate(order):
                        row = m["invoke"](out / key, *frames[rank])
                        writer.writerow((block, turn, rank, pos, key, *row))
            finish = datetime.now(timezone.utc).isoformat()
            require(images() == binaries and os.sched_getaffinity(0) == affinity, "drift")
            report["blocks"].append(dict(block=block, start=start, finish=finish, logical_cpus=sorted(affinity),
                                         before=load, after=os.getloadavg(), sha256=digest(stream.read_bytes())))
        finally:
            os.sched_setaffinity(0, cpus)
        baseline["validate"](root)
        pinned(args.compiler, m["SEED"])
        pinned(args.program, r["SOURCE"])
        pinned(args.source, word["WORDS"])
        require(baseline["local"]() == m0["BASE"] and inputs() == report["authors"], "comparator drift")
        print("Verified", block, report["blocks"][-1]["sha256"], flush=True)
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "output", "compare", "source", "full", "program", "borrow", "words", "parent", "bulk"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(p.parse_args())
