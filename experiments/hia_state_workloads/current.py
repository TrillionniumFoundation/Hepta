"""Run the original stateful workloads against an explicit current checkout."""
import argparse
from collections import Counter
from itertools import permutations
import json
from math import ceil
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from benchmarks.hia_source_scan_plan import run_plan
import measure
from cases import STRIDES, datasets, digest, require


def admit(root, output, commit):
    require(sys.flags.isolated, "isolated Python required")
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and
            sys.byteorder == "little", "Linux x86-64 required")
    require(root == ROOT and not output.is_relative_to(root),
            "producer's own checkout and external output required")
    return run_plan.source_identity(root, commit)


def retained_command(args, cwd, logs, name, timeout):
    """Keep original process bytes and terminal outcome, including timeouts."""
    stdout, stderr = logs / (name + ".stdout"), logs / (name + ".stderr")
    receipt = logs / (name + ".json")
    require(not any(path.exists() or path.is_symlink() for path in (stdout, stderr, receipt)),
            "process evidence already exists")
    entry = dict(command=[str(arg) for arg in args], cwd=str(cwd), timeout_seconds=timeout)
    try:
        with stdout.open("xb") as out, stderr.open("xb") as err:
            try:
                process = subprocess.run(args, cwd=cwd, stdout=out, stderr=err, timeout=timeout)
                entry.update(exit_code=process.returncode, timed_out=False)
            except subprocess.TimeoutExpired:
                entry.update(exit_code=None, timed_out=True)
                raise
            except OSError as error:
                entry.update(exit_code=None, timed_out=False,
                             launch_error=type(error).__name__ + ": " + str(error))
                raise
            finally:
                out.flush()
                err.flush()
                os.fsync(out.fileno())
                os.fsync(err.fileno())
    finally:
        for label, path in (("stdout", stdout), ("stderr", stderr)):
            if path.exists():
                raw = path.read_bytes()
                entry[label] = dict(path=path.name, bytes=len(raw), sha256=digest(raw))
        with receipt.open("x") as stream:
            stream.write(json.dumps(entry, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    return process.returncode, stdout.read_bytes(), stderr.read_bytes()


def commands(cpp):
    result = {key: list(value) for key, value in measure.COMMANDS.items()}
    result["cpp"][0] = cpp
    return result


def build(root, stage, logs, cpp):
    direct = measure.direct_build(root, stage / "hia.so")
    selected, versions = commands(cpp), {}
    for arm, args in selected.items():
        code, out, err = retained_command([args[0], "--version"], stage, logs, "version-" + arm, 30)
        require(code == 0 and out, "compiler version failed")
        versions[arm] = out.decode().splitlines()[0]
        for arg in args:
            if arg.endswith((".c", ".cpp", ".rs")):
                (stage / arg).write_bytes((HERE / arg).read_bytes())
        code, _, _ = retained_command(args, stage, logs, "build-" + arm, 90)
        require(code == 0, "comparator or observer build failed")
    return dict(direct=direct, commands=selected, tools=versions)


def check_controls(stage, logs):
    controls, negatives = {}, []
    for arm in measure.ARMS:
        code, out, err = retained_command(
            [sys.executable, "-IB", HERE / "cases.py", stage / (arm + ".so")],
            stage, logs, "controls-" + arm, 45)
        controls[arm] = dict(exit=code, calls=int(out) if code == 0 else None,
                             stderr_sha256=digest(err), stderr_bytes=len(err))
        require(controls[arm] == dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b"")),
                "borrowed ABI controls")
    (stage / "sample").write_bytes(b"{")
    for task in STRIDES:
        (stage / "wrong").write_bytes(b"\0" * (2056 if task == "histogram" else 9))
        for arm in measure.ARMS:
            code, out, err = retained_command(
                ["./observe", task, "./" + arm + ".so", "sample", "wrong"],
                stage, logs, "negative-" + task + "-" + arm, 30)
            expected = "MISMATCH 984 0 1" if task == "histogram" else "MISMATCH 0 0 123"
            negatives.append([task, arm, code, err.decode("ascii").strip()])
            require(code == 71 and not out and negatives[-1][-1] == expected,
                    "incorrect reference must fail with original diagnostic")
    return controls, negatives


def sample(stage, logs, round_id, task, arm):
    args = ["./observe", task, "./" + arm + ".so", task + ".in", task + ".ref"]
    name = f"sample-{round_id + 1:02d}-{task}-{arm}"
    try:
        code, out, err = retained_command(args, stage, logs, name, 120)
    except subprocess.TimeoutExpired:
        return dict(failure="timeout", log=name)
    if code or err:
        return dict(failure="native process", exit=code, log=name)
    try:
        row = [int(value) for value in out.split()]
        require(len(row) == len(measure.FIELDS), "observer columns")
        return row
    except ValueError:
        return dict(failure="observer output", log=name)


def summarize(report):
    """Reconcile all observations against the original order and full outputs."""
    require(report["failures"] == 0 and report["post_run_verified"], "failed or incomplete run")
    require(report["order"] == measure.order(), "original randomized order")
    require(Counter(map(tuple, report["order"])) ==
            {row: 4 for row in permutations(measure.ARMS)}, "balanced order")
    schedule = [(r, task, arm) for r, seq in enumerate([list(measure.ARMS), *measure.order()], start=-1)
                for task in list(STRIDES)[::(-1 if r % 2 else 1)] for arm in seq]
    cells = {task: {arm: [] for arm in measure.ARMS} for task in STRIDES}
    for row, expected in zip(report["runs"], schedule, strict=True):
        r, task, arm, values = row
        require((r, task, arm) == expected and type(values) is list and
                all(type(value) is int and value >= 0 for value in values), "native observation")
        fields = dict(zip(measure.FIELDS, values, strict=True))
        data = report["datasets"][task]
        require(fields["chunks"] == data["chunks"] and fields["checked_bytes"] == data["reference_bytes"],
                "complete result comparison")
        require(fields["elapsed_ns"] > 0 and fields["peak_hwm_kib"] >= fields["ready_hwm_kib"] > 0 and
                fields["user_us"] + fields["system_us"] > 0, "time and resource observations")
        if r >= 0:
            cells[task][arm].append(fields)
    result = {}
    for task, arms in cells.items():
        result[task] = {}
        for arm, rows in arms.items():
            require(len(rows) == 24, "24 measured samples per arm")
            elapsed = sorted(row["elapsed_ns"] for row in rows)
            result[task][arm] = dict(median_ms=median(elapsed) / 1e6,
                p95_ms=elapsed[ceil(.95 * len(rows)) - 1] / 1e6,
                median_cpu_ms=median(row["user_us"] + row["system_us"] for row in rows) / 1e3,
                peak_hwm_kib=max(row["peak_hwm_kib"] for row in rows),
                major_faults=sum(row["major_faults"] for row in rows))
        for arm in ("rust", "cpp"):
            result[task][arm]["hia_time_ratio"] = result[task]["hia"]["median_ms"] / result[task][arm]["median_ms"]
    return result


def execute(root, output, commit, cpu, cpp):
    identity = admit(root, output, commit)
    from benchmarks.hia_source_scan import run as base
    files, tree = base.snapshot(root, commit)
    require(tree == identity["tree"] and measure.HERE == HERE, "source provenance")
    sources, driver = measure.sources(), digest(Path(__file__).read_bytes())
    output.mkdir(mode=0o700, exist_ok=False)
    logs = output / "logs"
    logs.mkdir(mode=0o700)
    os.sched_setaffinity(0, {cpu})
    report = dict(schema="hepta.workloads.direct.current.v1", commit=commit, tree=tree,
        source_checkout=identity, sources=sources, driver_sha256=driver,
        cpu=next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name")), cpu_affinity=sorted(os.sched_getaffinity(0)),
        nice=os.getpriority(os.PRIO_PROCESS, 0), python=platform.python_version(), kernel=platform.release(),
        order=measure.order(), fields=measure.FIELDS, arms=measure.ARMS, runs=[], failures=0,
        status="RUNNING", post_run_verified=False)

    def save():
        (output / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")

    save()
    try:
        with tempfile.TemporaryDirectory(dir=output) as temporary:
            stage = Path(temporary)
            report["build"] = build(root, stage, logs, cpp)
            report["artifacts"] = measure.artifacts(stage)
            report["controls"], report["negative_controls"] = check_controls(stage, logs)
            report["datasets"] = datasets(root, files, stage)
            save()
            print("Original controls and full current-corpus references passed", flush=True)
            for round_id, sequence in enumerate([list(measure.ARMS), *report["order"]], start=-1):
                for task in list(STRIDES)[::(-1 if round_id % 2 else 1)]:
                    for arm in sequence:
                        value = sample(stage, logs, round_id, task, arm)
                        report["runs"].append([round_id, task, arm, value])
                        report["failures"] += int(isinstance(value, dict))
                        save()
                if round_id in (-1, 5, 11, 17, 23):
                    print("completed round", round_id, "failures", report["failures"], flush=True)
            for task, info in report["datasets"].items():
                for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                    require(digest((stage / (task + suffix)).read_bytes()) == info[key], "corpus changed")
            require(measure.artifacts(stage) == report["artifacts"], "timed binaries changed")
            repeated = measure.direct_build(root, stage / "repeat.so")
            require(repeated == report["build"]["direct"] and
                    (stage / "repeat.so").read_bytes() == (stage / "hia.so").read_bytes(), "repeated direct build")
            kept = output / "artifacts"
            kept.mkdir(mode=0o700)
            for name in report["artifacts"]:
                shutil.copyfile(stage / name, kept / name)
            require(base.snapshot(root, commit) == (files, tree) and admit(root, output, commit) == identity and
                    measure.sources() == sources and digest(Path(__file__).read_bytes()) == driver and
                    os.sched_getaffinity(0) == {cpu}, "source, driver or affinity changed")
            report["post_run_verified"] = True
            report["summary"] = summarize(report)
            report["status"] = "PASS"
            save()
    except BaseException as error:
        report.update(status="FAIL", failure_type=type(error).__name__, failure=str(error))
        save()
        raise
    print(json.dumps(report["summary"], sort_keys=True), flush=True)


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", type=run_plan.exact_commit, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--cpp", required=True)
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = arguments()
    execute(args.source.resolve(), args.out.resolve(), args.commit, args.cpu, args.cpp)
