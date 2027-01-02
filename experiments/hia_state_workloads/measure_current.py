"""Run the original state workloads on an explicitly selected clean source commit.

The retained historical entry and its six source witnesses remain unchanged.
This entry retains all native artifacts and every original timing observation.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as original
from measure import (ARMS, FIELDS, artifacts, build, controls, direct_build,
                     order, reject_bad_references, sample, sources)
from cases import STRIDES, datasets, digest, require

HISTORICAL_RESULTS = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"
HISTORICAL_AUDIT = "c2db2905ef79f81ef620f86d108ac09b5ca4c48d288bc7b0d886620c6aac58db"


def original_protocol():
    retained = (HERE / "results.json").read_bytes()
    require(digest(retained) == HISTORICAL_RESULTS, "retained historical observation identity")
    require(sources() == json.loads(retained)["sources"], "all six original workload source witnesses")
    require(digest((HERE / "audit.py").read_bytes()) == HISTORICAL_AUDIT, "complete original audit identity")


def exact_commit(value):
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{40}", value) is None:
        raise argparse.ArgumentTypeError("commit must be exactly 40 lowercase hexadecimal characters")
    return value


def source_identity(root, commit):
    exact_commit(commit)
    require(original.HERE == HERE, "original workload module ownership")
    require(HERE == root / "experiments/hia_state_workloads", "current entry belongs to selected source")
    original_protocol()
    require(not any(os.environ.get(name) for name in (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")), "ambient Git source override")
    require(not any(name.startswith("HEPTA_HIA_") and value for name, value in os.environ.items()),
            "ordinary default compiler environment")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args],
                                       stderr=subprocess.PIPE, timeout=90).decode()

    require(Path(git("rev-parse", "--show-toplevel").strip()).resolve() == root,
            "source is complete checkout root")
    require(git("rev-parse", "HEAD").strip() == commit, "exact requested source commit")
    require(not git("status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching", "-z"),
            "clean complete source checkout including ignored files")
    require(not git("replace", "-l"), "Git replacement objects are not a source identity")
    require(all(row[:1] != "S" and not row[:1].islower()
                for row in git("ls-files", "-v", "-z").split("\0") if row),
            "tracked source flags cannot hide working bytes")
    tree = git("rev-parse", "HEAD^{tree}").strip()
    if commit == original.COMMIT:
        require(tree == original.TREE, "retained historical source tree")
    return {"root": str(root), "commit": commit, "tree": tree}


def entry_identity():
    return {"file": "measure_current.py", "sha256": digest(Path(__file__).read_bytes())}


def snapshot(root, commit, tree):
    sys.path.insert(1, str(root))
    from benchmarks.hia_source_scan import run
    require(run.HERE == root / "benchmarks/hia_source_scan", "selected source snapshot implementation")
    files, actual_tree = run.snapshot(root, commit)
    require(actual_tree == tree, "selected complete source tree")
    return files


def run(root, output, commit):
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and sys.byteorder == "little",
            "Linux x86-64")
    require(not any(name.startswith("HEPTA_HIA_") and value for name, value in os.environ.items()),
            "ordinary default compiler environment")
    require(not output.is_relative_to(root), "external output")
    identity = source_identity(root, commit)
    files = snapshot(root, commit, identity["tree"])
    output.mkdir(mode=0o700, exist_ok=False)
    model = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name"))
    report = dict(schema="hepta.workloads.direct-current.v1", commit=commit, tree=identity["tree"],
                  sources=sources(), source_checkout=identity, entry=entry_identity(), status="STARTED",
                  cpu=model, python=platform.python_version(), kernel=platform.release(),
                  cpu_affinity=sorted(os.sched_getaffinity(0)), nice=os.getpriority(os.PRIO_PROCESS, 0),
                  order=order(), fields=FIELDS, runs=[], arms=ARMS, failures=0)

    def save():
        raw = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
        (output / "results.json").write_bytes(raw)
        return digest(raw)

    save()
    tmp = output / "artifacts"
    tmp.mkdir(mode=0o700, exist_ok=False)
    report["artifact_directory"] = "artifacts"
    try:
        report["phase"] = "build"
        save()
        report["build"] = build(root, tmp)
        report["artifacts"] = artifacts(tmp)
        report["phase"] = "controls"
        report["controls"] = {arm: controls(tmp, arm) for arm in ARMS}
        report["negative_controls"] = reject_bad_references(tmp)
        save()
        require(all(x["calls"] == 1068 and not x["stderr_bytes"] for x in report["controls"].values()),
                "borrowed ABI controls")
        require(all(code == 71 and text == ("MISMATCH 984 0 1" if task == "histogram" else "MISMATCH 0 0 123")
                    for task, _, code, text in report["negative_controls"]), "negative controls")
        report["phase"] = "datasets"
        report["datasets"] = datasets(root, files, tmp)
        save()
        print("All build and reference checks passed", flush=True)
        report["phase"] = "measure"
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
        report["phase"] = "postcheck"
        for task, info in report["datasets"].items():
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((tmp / (task+suffix)).read_bytes()) == info[key], "data changed")
        require(artifacts(tmp) == report["artifacts"]
                and snapshot(root, commit, identity["tree"]) == files
                and source_identity(root, commit) == identity
                and entry_identity() == report["entry"]
                and sources() == report["sources"], "input or binary changed")
        rebuilt = direct_build(root, tmp / "repeat.so")
        require(rebuilt == report["build"]["direct"] and
                (tmp / "repeat.so").read_bytes() == (tmp / "hia.so").read_bytes(), "repeated direct build")
        report["post_run_verified"] = True
        require(not report["failures"], "retained native run failures")
        report["status"] = "PASS"
        from audit_current import audit
        audit(report, identity, report["datasets"])
    except BaseException as error:
        report["status"] = "FAIL"
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        save()
        raise
    print("results.json", save(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", type=exact_commit, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.source.resolve(), args.out.resolve(), args.commit)
