"""Two balanced comparisons with the qualified image and the earlier compact experiment."""
import argparse
import csv
from datetime import datetime, timezone
import itertools
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import sys


HERE = Path(__file__).resolve().parent
OWNERS = runpy.run_path(str(HERE / "owners.py"))
require, pinned, digest = (OWNERS[k] for k in ("require", "pinned", "digest"))
GROUP = ("hia", "fast", "compact", "full", "rust", "cpp")
STUDY = "66b79ab291cb475071742e05f225027384f3dc0919a89512ba4684169e4b66ba"
GENERATOR = "c96bea511d74265daac3e7692d5f742ee42ad91a3b4b860804e3e551c657e289"
SWAP = "b65c2ac6670d8dee87df9ac5517d8d08baf0fca2aa98cf432e7fde950b458739"


def block(args, parent, trial):
    work = parent / str(trial)
    work.mkdir(mode=0o700)
    for name, sha in (("study.py", STUDY), ("planner.py", GENERATOR), ("swap.hepta", SWAP),
                      ("backend.py", OWNERS["FAMILY"]["BACKEND"]), ("fused.hepta", OWNERS["PLANNER"])):
        pinned(args.backend / name, sha)
    study = runpy.run_path(str(args.backend / "study.py"))
    pinned(args.fast / "compare.py", study["COMPARE"])
    fast = runpy.run_path(str(args.fast / "compare.py"))
    m = fast["load_base"](args.compare)
    signal.signal(signal.SIGALRM, m["time_limit"])
    tools, versions, _ = m["build"](args.root, args.compiler, work)
    modes, sources = study["assemble"](m, args, work, tools)
    src = (work / "programs/fused.hepta").read_bytes()
    require(src == (args.backend / "fused.hepta").read_bytes(), "changed scanner")
    candidate = study["compile_one"](work / "compact/gen-3", src, work / "small", m["binary_info"])
    require(candidate.read_bytes() == tools["fused"].read_bytes(), "compact mismatch")
    tools["compact"] = candidate
    tools["full"] = study["compile_one"](work / "full/gen-3", src, work / "qualified", m["binary_info"])
    pinned(tools["full"], OWNERS["PROGRAM"])
    tools = {k: tools[k] for k in GROUP}
    info = {k: m["binary_info"](p) for k, p in tools.items()}
    frames = m["REF"]["corpus"](args.root)
    require(len(frames) == 62 and sources["fused"] == OWNERS["PLANNER"], "inventory")
    valid = rejected = 0
    for _, payload, expected in itertools.chain(m["REF"]["controls"](), fast["extra_controls"](m["REF"])):
        for tool in tools.values():
            m["invoke"](tool, payload, expected)
        valid += expected is not None
        rejected += expected is None
    require(valid == 333 and rejected == 182, "controls")
    for frame in frames:
        for name, tool in tools.items():
            study["submit"](m, tool, name, frame)
    path = parent / f"timing-{trial}.csv"
    started = datetime.now(timezone.utc).isoformat()
    with path.open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(study["HEADER"])
        for turn, rank, order in study["schedule"](GROUP, trial):
            for slot, key in enumerate(order):
                counters = study["submit"](m, tools[key], key, frames[rank])
                writer.writerow([turn, rank, slot, key, *counters])
    finish = datetime.now(timezone.utc).isoformat()
    require(info == {k: m["binary_info"](p) for k, p in tools.items()}
            and set(args.cpus) == os.sched_getaffinity(0), "measurement drift")
    m["verify_inputs"](args.root, args.compiler)
    print(trial, digest(path.read_bytes()), flush=True)
    return dict(trial=trial, started=started, finished=finish, stream_sha256=digest(path.read_bytes()),
                images=info, versions=versions, compiler_flags=m["FLAGS"], trials_per_source=study["TURNS"],
                valid_per_tool=valid, rejected_per_tool=rejected, names=[r[0] for r in frames],
                compilers={name: modes[name]["generations"][-1] for name in ("full", "compact")})


def main():
    command = argparse.ArgumentParser(description=__doc__)
    for key in ("backend", "fast", "compare", "root", "compiler", "output"):
        command.add_argument("--" + key, required=True, type=Path)
    command.add_argument("--cpus", type=int, nargs=2, required=True)
    args = command.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and args.output.resolve() == args.output and all(not args.output.is_relative_to(p.resolve())
                for p in (HERE, args.root, args.fast, args.backend, args.compare)), "private output")
    root = Path("/sys/devices/system/cpu")
    siblings = [(root / f"cpu{k}/topology/thread_siblings_list").read_text().strip() for k in args.cpus]
    require(len(set(siblings)) == 2 and set(args.cpus) <= os.sched_getaffinity(0), "CPU selection")
    os.umask(0o077)
    args.output.mkdir(mode=0o700)
    os.sched_setaffinity(0, args.cpus)
    trials = [block(args, args.output, k) for k in (1, 2)]
    require(trials[0]["images"] == trials[1]["images"], "nonidentical images")
    report = dict(schema="hia.partition.full-comparison.v1", cpus=args.cpus, siblings=siblings,
                  kernel=platform.release(), python=platform.python_version(), trials=trials,
                  runner_sha256=digest(Path(__file__).read_bytes()), source=OWNERS["PLANNER"],
                  cpu=next(x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                           if x.startswith("model name")))
    (args.output / "timing.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
