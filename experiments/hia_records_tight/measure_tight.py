"""Record balanced process measurements for ten HIA packers and two native controls."""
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
    "single": ("0e1509fe58500713522f3d9278b441a672f961ddcc94fbf8fb9a7274a06bc8d0",
               "17fac50ae3fafa92096990722254155e0057ce136be3e1956a0eb7db61d856b3"),
    "loads": ("77ba35eca4c5fe4fad80fdfc24712027d8cdfe50e3eeb3e46ad39b374da4955b",
              "8e8afc88f75a238eacdbbf82da2dba0531ffe83b49efd027bff9a09e682a51bb"),
    "pair_loads": ("77ba35eca4c5fe4fad80fdfc24712027d8cdfe50e3eeb3e46ad39b374da4955b",
                   "e796af335309584692f4ca006d4b9c466d89e793f4b394d49fad936e9c85b8f0"),
    "lanes_loads": ("77ba35eca4c5fe4fad80fdfc24712027d8cdfe50e3eeb3e46ad39b374da4955b",
                    "7f065cde2eb16b5c2a71079d88d0a5206d6d27d39f0998f42ed4f3007a4ea771"),
    "short": ("b4704a521e5eb09c95ee46a7f0eb468915861ca72f90322e3cb1ae694de368c5",
              "476c3915d11440fc32a37c3e5c71eb2153c10582a4b8555a7a129d9d2b01ae15"),
    "pair_short": ("b4704a521e5eb09c95ee46a7f0eb468915861ca72f90322e3cb1ae694de368c5",
                   "fedc7d9bae41a5cbbef508c31a634e17e4e39b3dfe92d174ee9662d2f5219e93"),
    "lanes_short": ("b4704a521e5eb09c95ee46a7f0eb468915861ca72f90322e3cb1ae694de368c5",
                    "674a6ac513c669bc42d7e4e80cb28edefd8cbffd0fc9362b24e23454084bb31a"),
    "aggr": ("8131fd103352131fec98ac40ba56801ec7d68221179d7ef0192fd149e16ab250",
             "a321fb3519d995025d4a5ba0e41a3ac13b6e4eb5c19ed8878eb82a6c666af99d"),
    "pair_aggr": ("8131fd103352131fec98ac40ba56801ec7d68221179d7ef0192fd149e16ab250",
                  "73e7ea226cd256a45dde2e5c5a8cc8a148295377ac612857ae4c699c63c52d2a"),
    "lanes_aggr": ("8131fd103352131fec98ac40ba56801ec7d68221179d7ef0192fd149e16ab250",
                   "5cfa4576c974f88010fa3c9b03cc08df9c1077711086f7e4bc6e019450639b70"),
}
COMPILERS = {
    "pair": ("7029a918bd2f51bd6cff22a3270df53e790c5d183851aab1c1929a1779bcafc4",
             "560593e3f3e8be870e2f5c805a24c13672d8255905d50792fda8c616379e06f1",
             "d482b23026d5423dbd71fe02976bc3e8daa992c03c6606f9555349bca804d3b7"),
    "lanes": ("ad3ef42f13e3683cc8155a7f990036e926ea72077e728229fde1aaa9deffb783",
              "4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d",
              "cca9748257eab99ad23cb2e8aebbf2ca2196d989a9558dd4d0a6f3c2501ecf7e"),
}
PACK = {
    "quick.py": "f5cdca57c781287325826f42f1bc8bd55308637cce7bf3a9afc2ca3372dc7960",
    "scatter.py": "cdb56cf4116f2945780098135d14c60e5f24b4ff0ad0e732d2b2e2ff31bea060",
    "generate.py": "65b60d9bab5a1be69281536cfa7a545bb3df81389bcd8eb74931c5e9b7b19ca1",
    "controls.py": "c5f8b2ba496a91a2aa1d03b5d82e18169abbb45ced5621a014d5dcff7e3fccaf",
}
EXTRA = dict(accepted=82, rejected=38, sha256="8aa692a66a091b09f136805da8deef8ac1b0819108cdab8641a4adb4aec8c7cb")
TOOLS = (*IMAGES, "rust", "cpp")
AUTHORS = ("emit.py", "pair.s", "lanes.s", "direct.py", "fields.py", "measure_tight.py")


def inputs():
    return {k: sha256((HERE / k).read_bytes()).hexdigest() for k in AUTHORS}


def schedule(block):
    # Each of twelve rotations is paired with its reversal.
    rng = random.Random(901421 + block)
    for turn in range(24):
        order = list(range(71))
        rng.shuffle(order)
        for rank in order:
            group = [TOOLS[(block + rank + turn + i) % 12] for i in (0, 1, 11, 2, 10, 3, 9, 4, 8, 5, 7, 6)]
            yield turn, rank, group if turn < 12 else group[::-1]


def build(args, out, compiler, m, b, study):
    from hepta.hia_agent_assembly import assemble_program
    pins, compilers, drivers = {}, {}, {"borrow": compiler}
    command = b["M"]["command"]
    for kind, (sha, cli_pin, flat_pin) in COMPILERS.items():
        payload = b["pinned"](getattr(args, kind), sha)
        executable = payload.replace(b" selfhost\n", b" selfhost_exec\n", 1)
        generations = []
        cli = args.compiler
        for i in range(3):
            cli = command(out, cli, executable, f"{kind}-{i}", m)
            generations.append(m["binary_info"](cli))
        b["require"](generations[0] != generations[1] == generations[2], "CLI fixed point")
        b["pinned"](cli, cli_pin)
        b["pinned"](command(out, cli, payload, kind + "-flat", m), flat_pin)
        study["swap"](m, cli, out / ("permutation-" + kind))
        compilers[kind] = dict(generations=generations, source=sha, flat=flat_pin)
        drivers[kind] = cli
    for name, (sha, image) in IMAGES.items():
        kind, _, profile = name.rpartition("_")
        if not kind:
            kind = "borrow"
            if profile == "single":
                author = [args.pack / "quick.py", args.root, args.parent, profile]
            else:
                author = [HERE / "fields.py", args.root, args.parent, args.pack, profile]
            source = subprocess.check_output([sys.executable, "-I", "-B", *author], cwd=out, timeout=60)
        else:
            source = (out / (profile + ".hepta")).read_bytes()
        b["require"](b["digest"](source) == sha, "generated " + name)
        doc = assemble_program(source).as_dict()
        b["require"](doc["schema"] == "hepta.hia.program.v9" and doc["module"] == "selfhost_exec", "admission")
        pins[name] = dict(sha256=sha, bytes=len(source), functions=len(doc["functions"]), compiler=kind)
        (out / (name + ".hepta")).write_bytes(source)
        product = command(out, drivers[kind], source, name, m)
        b["pinned"](product, image)
    return pins, compilers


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
    for k, sha in PACK.items():
        pinned(args.pack / k, sha)
    ctrl = runpy.run_path(str(args.pack / "controls.py"))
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
    report = dict(schema="hia.records.tight.v1", source=baseline["HEAD_ID"], tree=baseline["TREE"], files=m0["BASE"],
                  words_runner_sha256=RUNNER, words=word["WORDS"], bulk=b["BULK"], batch=m0["BATCH"],
                  seed=m["SEED"], flags=m["FLAGS"], controls=baseline["TRANSCRIPT"], reference=baseline["RESULTS"],
                  controller=platform.python_version(), kernel=platform.release(), siblings=siblings, authors=inputs(),
                  cpu=next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")), blocks=[], patch=r["PATCH"], candidate=r["SOURCE"],
                  flat_image=r["FLAT"], extra=EXTRA, rounds=24, pack=PACK, swap_per_compiler={"accepted": 4, "refused": 1})
    for block, affinity in enumerate((cpus, pair, pair, cpus)):
        out = output / f"build-{block}"
        out.mkdir(mode=0o700)
        stream = output / f"block-{block}.csv"
        versions, generations = b["build"](out, baseline, m, f, root, args.compiler, bulk)
        candidate = r["build"](b, args.compiler, batch, bulk, src, m, out, study)
        cli = out / "new-2"
        baseline_image = m0["command"](out, cli, original, "borrow_words", m)
        pinned(baseline_image, word["IMAGES"]["borrow_words"][0])
        programs, compilers = build(args, out, cli, m, b, study)

        def images():
            return {key: m["binary_info"](out / key) for key in (*TOOLS, "reader", "planner")}

        binaries = images()
        frames, inventory = baseline["corpus"](root, out, f)
        for k, value in (("inventory", inventory), ("binaries", binaries), ("versions", versions),
                         ("generations", generations), ("new_generations", candidate), ("programs", programs),
                         ("copy_compilers", compilers)):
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
                for shift in range(12):
                    m["invoke"](out / TOOLS[(rank + shift) % 12], *frame)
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
    for key in ("root", "compiler", "output", "compare", "source", "full", "program", "borrow", "words", "parent", "bulk",
                "pair", "lanes", "pack"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    run(p.parse_args())
