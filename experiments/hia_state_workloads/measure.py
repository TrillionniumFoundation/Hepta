"""Rebuild three ordinary libraries and verify every full native run."""
import argparse
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import LIMIT, STRIDES, datasets, digest, require

COMMIT = "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
TREE = "d92769721a294831243b315194c05d2e5cf61d43"
ARMS = ("hia", "rust", "cpp")
FIELDS = ("elapsed_ns", "user_us", "system_us", "ready_hwm_kib", "peak_hwm_kib",
          "minor_faults", "major_faults", "voluntary", "involuntary", "chunks", "checked_bytes")
COMMANDS = {
    "observe": ["cc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "observe.c", "-ldl", "-o", "observe"],
    "cpp": ["clang++-18", "-O3", "-march=native", "-std=c++17", "-fPIC", "-shared", "tasks.cpp", "-o", "cpp.so"],
    "rust": ["rustc", "-Copt-level=3", "-Ctarget-cpu=native", "-Cpanic=abort", "--edition=2021",
             "--crate-type=cdylib", "tasks.rs", "-o", "rust.so"],
}


def sources():
    return {name: digest((HERE / name).read_bytes())
            for name in ("tasks.hepta", "tasks.cpp", "tasks.rs", "observe.c", "cases.py", "measure.py")}


def order():
    # Four copies of all six permutations, randomized in groups of six.
    rng = random.Random(83358)
    rows = []
    for _ in range(4):
        batch = list(permutations(ARMS))
        rng.shuffle(batch)
        rows.extend(list(row) for row in batch)
    return rows


def snapshot(root):
    sys.path.insert(1, str(root))
    from benchmarks.hia_source_scan import run
    require(run.HERE == root / "benchmarks/hia_source_scan", "pinned checkout driver")
    files, tree = run.snapshot(root, COMMIT)
    require(tree == TREE, "input tree")
    return files


def direct_build(root, filename):
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_program_native as native
    require(Path(native.__file__).resolve().parent == root / "hepta", "pinned compiler")
    exports = tuple((name, LIMIT) for name in STRIDES)
    verified = assemble_program((HERE / "tasks.hepta").read_text(), source_name="tasks.hepta")
    # Default checked path, with only the borrowed-buffer ABI requested.
    result = native.build_program_machine(verified, filename, foreign_buffer_exports=exports)
    require(result["artifact_sha256"] == digest(filename.read_bytes()) and
            result["core_sha256"] == verified.sha256 and result["machine_plan_sha256"] is None,
            "direct result identity")
    return {k: result[k] for k in (
        "profile", "target", "kind", "artifact_bytes", "artifact_sha256", "core_sha256", "object_sha256",
        "implementation_sha256", "machine_text_sha256", "machine_text_bytes", "foreign_buffer_exports",
        "exports", "machine_plan_sha256", "claims", "function_frames")}


def build(root, tmp):
    direct = direct_build(root, tmp / "hia.so")
    versions = {}
    for arm, args in COMMANDS.items():
        versions[arm] = subprocess.check_output([args[0], "--version"], text=True).splitlines()[0]
        for arg in args:
            if arg.endswith((".c", ".cpp", ".rs")):
                (tmp / arg).write_bytes((HERE / arg).read_bytes())
        subprocess.run(args, cwd=tmp, check=True, timeout=90)
    return dict(direct=direct, commands=COMMANDS, tools=versions)


def artifacts(tmp):
    names = ["observe", *(arm + ".so" for arm in ARMS)]
    return {name: digest((tmp / name).read_bytes()) for name in names}


def controls(tmp, arm):
    result = subprocess.run([sys.executable, "-IB", HERE / "cases.py", tmp / (arm+".so")],
                            capture_output=True, timeout=45)
    return dict(exit=result.returncode, calls=int(result.stdout) if not result.returncode else None,
                stderr_sha256=digest(result.stderr), stderr_bytes=len(result.stderr))


def reject_bad_references(tmp):
    # A wrong expected byte must reach the same mismatch path as a real failure.
    (tmp / "sample").write_bytes(b"{")
    results = []
    for task in STRIDES:
        raw = (b"\0"*(2048+8) if task == "histogram" else b"\0"*9)
        (tmp / "wrong").write_bytes(raw)
        for arm in ARMS:
            proc = subprocess.run(["./observe", task, "./"+arm+".so", "sample", "wrong"],
                                  cwd=tmp, capture_output=True, timeout=30)
            results.append([task, arm, proc.returncode, proc.stderr.decode("ascii").strip()])
    return results


def sample(tmp, task, arm):
    args = ["./observe", task, "./"+arm+".so", task+".in", task+".ref"]
    try:
        result = subprocess.run(args, cwd=tmp, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return dict(failure="timeout")
    if result.returncode or result.stderr:
        return dict(exit=result.returncode, failure=result.stderr[:512].decode("ascii", errors="replace"))
    row = [int(x) for x in result.stdout.split()]
    require(len(row) == len(FIELDS), "observer fields")
    return row


def run(root, output):
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and sys.byteorder == "little",
            "Linux x86-64")
    require(not any(name.startswith("HEPTA_HIA_") and value for name, value in os.environ.items()),
            "ordinary default compiler environment")
    require(not output.is_relative_to(root), "external output")
    output.mkdir(mode=0o700, exist_ok=False)
    files = snapshot(root)
    model = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name"))
    report = dict(schema="hepta.workloads.direct.v1", commit=COMMIT, tree=TREE, sources=sources(),
                  cpu=model, python=platform.python_version(), kernel=platform.release(),
                  cpu_affinity=sorted(os.sched_getaffinity(0)), nice=os.getpriority(os.PRIO_PROCESS, 0),
                  order=order(), fields=FIELDS, runs=[], arms=ARMS, failures=0)

    def save():
        raw = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
        (output / "results.json").write_bytes(raw)
        return digest(raw)

    save()
    with tempfile.TemporaryDirectory(dir=output) as stage:
        tmp = Path(stage)
        report["build"] = build(root, tmp)
        report["artifacts"] = artifacts(tmp)
        report["controls"] = {arm: controls(tmp, arm) for arm in ARMS}
        report["negative_controls"] = reject_bad_references(tmp)
        save()
        require(all(x["calls"] == 1068 and not x["stderr_bytes"] for x in report["controls"].values()),
                "borrowed ABI controls")
        require(all(code == 71 and text == ("MISMATCH 984 0 1" if task == "histogram" else "MISMATCH 0 0 123")
                    for task, _, code, text in report["negative_controls"]), "negative controls")
        report["datasets"] = datasets(root, files, tmp)
        save()
        print("All build and reference checks passed", flush=True)
        # Alternate workload order. Each timed run executes in a new process.
        for round_id, sequence in enumerate([list(ARMS), *report["order"]], start=-1):
            for task in list(STRIDES)[::(-1 if round_id % 2 else 1)]:
                for arm in sequence:
                    values = sample(tmp, task, arm)
                    report["runs"].append([round_id, task, arm, values])
                    report["failures"] += int(isinstance(values, dict))
                    save()
            if round_id in (-1, 5, 11, 17, 23):
                print("completed round", round_id, "failures", report["failures"], flush=True)
        for task, info in report["datasets"].items():
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((tmp / (task+suffix)).read_bytes()) == info[key], "data changed")
        require(artifacts(tmp) == report["artifacts"] and snapshot(root) == files and
                sources() == report["sources"], "input or binary changed")
        rebuilt = direct_build(root, tmp / "repeat.so")
        require(rebuilt == report["build"]["direct"] and
                (tmp / "repeat.so").read_bytes() == (tmp / "hia.so").read_bytes(), "repeated direct build")
        report["post_run_verified"] = True
    print("results.json", save(), flush=True)
    require(not report["failures"], "retained native run failures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.source.resolve(), args.out.resolve())
