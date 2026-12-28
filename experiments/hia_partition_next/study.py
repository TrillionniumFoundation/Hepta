"""Paired code generation, process timings and isolated startup diagnostics."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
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
MODES = ("edge", "memory", "full", "compact")
PLANNERS = ("hia", "fast", *MODES, "rows", "both", "fused_stock", "fused", "rust", "cpp")
PROBES = ("empty", "drain", "shape", "clear")
TURNS = 24
SAMPLES = ("wall_ns", "user_us", "system_us", "voluntary", "involuntary", "minor_faults", "major_faults")
HEADER = ("turn", "source", "slot", "name", *SAMPLES)
COMPARE = "9426c974809daefa568cf63d0f6dd17f3e918f48919fc00ec9110e786d6b5895"
BASE = "5e3abe97a48b57c11e80f70336de33b11aae83ecf4d1e4de8fa5e9039e11c860"
ENV = {"PATH": "", "LANG": "C"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def programs():
    return {k: digest(HERE / k) for k in ("study.py", "planner.py", "backend.py", "swap.hepta")}


def schedule(tools, trial):
    # At each source every position sees every tool twice (six times
    # for diagnostics). Reverse the order on every second cycle.
    rng = random.Random(359288 + trial * 59 + len(tools))
    players = list(tools)
    for turn in range(TURNS):
        if turn % (len(tools) * 2) == 0:
            rng.shuffle(players)
        ids = list(range(62))
        rng.shuffle(ids)
        for rank in ids:
            first = (rank + turn) % len(tools)
            sequence = players[first:] + players[:first]
            if (turn // len(tools)) % 2:
                sequence.reverse()
            yield turn, rank, sequence


def compile_one(driver, source, target, validate):
    p = subprocess.run([driver], input=source, capture_output=True, check=True,
                       cwd=target.parent, env=ENV, timeout=30)
    require(not p.stderr, "compiler diagnostic")
    with target.open("xb") as out:
        out.write(p.stdout)
    target.chmod(0o500)
    validate(target)
    return target


def selfhost(m, args, work):
    compilers, compiler_data = {"stock": args.compiler}, {}
    validate = m["binary_info"]
    for mode in MODES:
        folder = work / mode
        folder.mkdir(mode=0o700)
        source_file = folder / "compiler.hepta"
        command = [sys.executable, "-I", "-B", HERE / "backend.py", "--root", args.root, "--mode", mode]
        source = subprocess.check_output(command, cwd=folder, timeout=45)
        source_file.write_bytes(source)
        steps = [args.compiler]
        for i in range(3):
            steps.append(compile_one(steps[-1], source, folder / f"gen-{i+1}", validate))
        require(steps[-2].read_bytes() == steps[-1].read_bytes(), "no fixed point " + mode)
        compilers[mode] = steps[-1]
        compiler_data[mode] = {
            "compiler_source": digest(source_file), "compiler_source_bytes": len(source),
            "blocks": source.count(b"\nblock "), "generations": [validate(p) for p in steps[1:]],
        }
    return compilers, compiler_data


def swap(m, driver, target):
    valid = (HERE / "swap.hepta").read_bytes()
    # The scalar swap on the self edge is valid. Swapping mutable loans
    # on that back edge would give them conflicting transfer identities.
    refused = valid.replace(b"b1(v7,v8,v10,v9", b"b1(v8,v7,v10,v9")
    require(refused != valid, "self edge control missing")
    invoke = m["invoke"]
    invoke(driver, refused, None)
    compile_one(driver, valid, target, m["binary_info"])
    for body in (b"12345678", bytes(8), b"\xff" * 8, bytes.fromhex("01020304ff0080fe")):
        invoke(target, b"x" + body, body[::-1])


def assemble(m, args, work, tools):
    compilers, compiler_data = selfhost(m, args, work)
    for mode, driver in compilers.items():
        swap(m, driver, work / ("swap-" + mode))
    src = work / "programs"
    subprocess.run([sys.executable, "-I", "-B", HERE / "planner.py", args.root, args.fast, src],
                   cwd=work, check=True, timeout=45)
    sources = {p.stem: digest(p) for p in src.glob("*.hepta")}
    scanner = (args.fast / "partition.hepta").read_bytes()
    build = m["binary_info"]
    for mode, driver in compilers.items():
        label = "fast" if mode == "stock" else mode
        tools[label] = compile_one(driver, scanner, work / ("plan-" + label), build)
    require(digest(tools["fast"]) == BASE, "baseline")
    for label, name, mode in (("rows", "active", "stock"), ("both", "active", "compact"),
                              ("fused", "fused", "compact"), ("fused_stock", "fused", "stock"),
                              ("poison", "poison", "compact"), ("drain", "drain", "stock"),
                              ("shape", "shape", "stock"), ("clear", "clear", "stock")):
        raw = (src / (name + ".hepta")).read_bytes()
        tools[label] = compile_one(compilers[mode], raw, work / label, build)
    tools["empty"] = tools["drain"]
    return compiler_data, sources

def submit(m, command, name, frame):
    _, payload, expected, _ = frame
    if name == "empty":
        payload, expected = b"", b""
    elif name == "drain":
        expected = b""
    elif name in ("shape", "clear"):
        payload = len(expected).to_bytes(8, "little") + payload[8:]
        expected = bytes(len(expected))
    return m["invoke"](command, payload, expected)


def measure(m, tools, frames, trial, out, group):
    names = PLANNERS if group == "plans" else PROBES
    count = 0
    with out.open("x", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(HEADER)
        for turn, rank, sequence in schedule(names, trial):
            for slot, name in enumerate(sequence):
                fields = submit(m, tools[name], name, frames[rank])
                writer.writerow([turn, rank, slot, name, *fields])
                count += 1
    require(count == TURNS * 62 * len(names), "sample count")
    return {"sha256": digest(out), "samples": count}


def study(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and platform.machine() == "x86_64", "isolated Linux x86-64 Python required")
    require(all(p.resolve() == p for p in (args.root, args.compiler, args.output, args.fast, args.compare))
            and all(not args.output.is_relative_to(p) for p in (args.root, HERE, args.compare, args.fast)),
            "private absolute output directory required")
    require(digest(args.fast / "compare.py") == COMPARE, "planner harness")
    fast = runpy.run_path(str(args.fast / "compare.py"))
    m = fast["load_base"](args.compare)
    require(set(args.cpus) <= os.sched_getaffinity(0) and len(set(args.cpus)) == 2, "CPU pair")
    sysfs = Path("/sys/devices/system/cpu")
    threads = [(sysfs / f"cpu{i}/topology/thread_siblings_list").read_text().strip() for i in args.cpus]
    require(len(set(threads)) == 2, "separate physical cores")
    os.umask(0o077)
    work = args.output
    work.mkdir(mode=0o700)
    tools, versions, _ = m["build"](args.root, args.compiler, work)
    signal.signal(signal.SIGALRM, m["time_limit"])
    compilers, sources = assemble(m, args, work, tools)
    images = {name: m["binary_info"](p) for name, p in tools.items()}
    frames = m["REF"]["corpus"](args.root)
    require(len(frames) == 62, "inventory")
    controls = Counter()
    for key, payload, expected in itertools.chain(m["REF"]["controls"](), fast["extra_controls"](m["REF"])):
        for name in (*PLANNERS, "poison"):
            m["invoke"](tools[name], payload, expected)
        controls["valid" if expected is not None else "rejected"] += 1
    require(controls == {"valid": 333, "rejected": 182}, "unexpected controls")
    print(args.trial, "controls", controls, flush=True)
    os.sched_setaffinity(0, args.cpus)
    for frame in frames:
        for name in (*PLANNERS, *PROBES, "poison"):
            submit(m, tools[name], name, frame)
    receipt = {
        "schema": "hia.partition.backend-cost.v1", "root_commit": m["ROOT_COMMIT"], "root_tree": m["ROOT_TREE"],
        "seed": m["SEED"], "sources": programs(), "fast": fast["sources"](), "base": m["source_files"](),
        "source": m["SOURCE"], "compiler": compilers, "generated": sources, "images": images,
        "cpus": args.cpus, "siblings": threads, "linux": platform.release(), "python": platform.python_version(),
        "cpu": next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                    if x.startswith("model name")),
        "controls_per_planner": controls, "swap_per_compiler": {"valid": 4, "rejected": 1},
        "versions": versions, "flags": m["FLAGS"], "trial": args.trial, "turns": TURNS, "streams": {},
        "frames": [dict(name=name, bytes=len(data), answer_bytes=len(answer),
                        sha256=sha256(data).hexdigest(), answer_sha256=sha256(answer).hexdigest())
                   for name, data, answer, _ in frames],
        "started": now(),
    }
    for group in ("plans", "probes"):
        target = work / f"{group}-{args.trial}.csv"
        receipt["streams"][group] = measure(m, tools, frames, args.trial, target, group)
        print(args.trial, group, receipt["streams"][group], flush=True)
    receipt["finished"] = now()
    require(images == {name: m["binary_info"](p) for name, p in tools.items()}, "binary drift")
    m["verify_inputs"](args.root, args.compiler)
    require(programs() == receipt["sources"] and fast["sources"]() == receipt["fast"] and
            m["source_files"]() == receipt["base"] and set(args.cpus) == os.sched_getaffinity(0), "input drift")
    path = work / f"receipt-{args.trial}.json"
    path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    print(path.name, digest(path), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "output", "fast", "compare"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--trial", required=True, type=int, choices=(1, 2))
    p.add_argument("--cpus", type=int, nargs=2, required=True)
    study(p.parse_args())


if __name__ == "__main__":
    main()

