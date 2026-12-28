"""Independent five-program check using the pinned ELF commands and fresh batches."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import runpy
import signal
import sys

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "measure_tight.py"))
TOOLS = ("single", "rust", "short", "cpp", "lanes_short")
COLUMNS = ("block", "round", "source", "position", "tool", "wall_ns", "user_us", "system_us",
           "voluntary", "involuntary", "minor_faults", "major_faults")


def require(good, label):
    if not good:
        raise ValueError(label)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def order(block):
    rng = random.Random(670980 + block)
    for turn in range(20):
        ranks = list(range(71))
        rng.shuffle(ranks)
        for rank in ranks:
            group = [TOOLS[(block + 3*rank + turn + i) % 5] for i in (0, 1, 4, 2, 3)]
            yield turn, rank, group if turn % 10 < 5 else group[::-1]


def repeat(root, compare, pack, records, output):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolation")
    require(all(p == p.resolve() for p in (root, compare, pack, records, output))
            and all(not output.is_relative_to(p) for p in (root, compare, pack, records, HERE)), "paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    prior = json.loads((records / "report.json").read_bytes())
    require(prior["authors"] == P["inputs"]() and prior["schema"] == "hia.records.tight.v1", "report")
    require(sha(compare / "measure_records.py") == "501e3faea254926b35c39fb58c99cb20a49081336d0576c87f7b1a84832ad771"
            and sha(pack / "controls.py") == P["PACK"]["controls.py"], "base")
    b = runpy.run_path(str(compare / "measure_records.py"))
    ctrl = runpy.run_path(str(pack / "controls.py"))
    b["validate"](root)
    m = runpy.run_path(str(root / "experiments/hia_partition_compare/measure.py"))
    f = runpy.run_path(str(root / "experiments/hia_workspace_frontend/producer.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    report = dict(schema="hia.records.tight-repeat.v1", parent=sha(records / "report.json"),
                  source=prior["source"], runner=sha(Path(__file__)), blocks=[], images={k:prior["binaries"][k]
                  for k in TOOLS}, controls=b["TRANSCRIPT"], extra=P["EXTRA"])
    initial = os.sched_getaffinity(0)
    for index in range(4):
        slot = 3-index
        exe = records / f"build-{slot}"
        affinity = set(prior["blocks"][index]["logical_cpus"])
        require(affinity <= initial, "affinity")
        def check():
            require(all(m["binary_info"](exe / k) == prior["binaries"][k]
                        for k in (*TOOLS, "reader", "planner")), "prior executables")
        check()
        frames, inventory = b["corpus"](root, exe, f)
        require(inventory == prior["inventory"] and len(frames) == 71, "input")
        os.sched_setaffinity(0, affinity)
        try:
            for k in TOOLS:
                trace = sha256()
                for raw, ref in b["controls"]():
                    m["invoke"](exe / k, raw, ref)
                    trace.update(sha256(raw).digest() + sha256(ref or b"").digest() + bytes([0 if ref else 2]))
                require(trace.hexdigest() == b["TRANSCRIPT"], "controls")
            require(ctrl["verify"](b, m, [exe / k for k in TOOLS]) == P["EXTRA"], "extra cases")
            for j, pair in enumerate(frames):
                for i in range(5):
                    m["invoke"](exe / TOOLS[(j+i) % 5], *pair)
            path = output / f"repeat-{index}.csv"
            before = os.getloadavg()
            start = datetime.now(timezone.utc).isoformat()
            with path.open("x", newline="") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow(COLUMNS)
                for turn, rank, group in order(index):
                    for pos, k in enumerate(group):
                        writer.writerow((index, turn, rank, pos, k, *m["invoke"](exe / k, *frames[rank])))
            end = datetime.now(timezone.utc).isoformat()
            after = os.getloadavg()
            require(os.sched_getaffinity(0) == affinity, "mask drift")
            check()
            report["blocks"].append(dict(block=index, slot=slot, logical_cpus=sorted(affinity),
                                         start=start, finish=end, before=before, after=after, sha256=sha(path)))
            print(index, sha(path), before, after, flush=True)
        finally:
            os.sched_setaffinity(0, initial)
        b["validate"](root)
    (output / "repeat.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "compare", "pack", "records", "output"):
        p.add_argument("--" + k, type=Path, required=True)
    repeat(**vars(p.parse_args()))
