"""One isolated D93 host-checker ABI experiment, with complete source readback."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import stat
import sys
import time
import traceback

START = time.monotonic()
DEADLINE = START + 180


def require(value, reason):
    if not value:
        raise ValueError(reason)


def check():
    if time.monotonic() >= DEADLINE:
        raise TimeoutError("host checker ABI experiment 180-second work budget")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def interpreter_image(helper, path):
    # /proc/self/exe names this observer's own live executable. The original
    # interpreter may be root-owned; only its exact owned copy is executed.
    descriptor = os.open("/proc/self/exe", os.O_RDONLY)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_uid in (0, os.getuid())
                and before.st_nlink >= 1 and not (before.st_mode & 0o022)
                and 0 < before.st_size <= 64 << 20, "ordinary protected interpreter image")
        chunks = []
        while True:
            check()
            raw = os.read(descriptor, 1 << 20)
            if not raw:
                break
            chunks.append(raw)
        raw = b"".join(chunks)
        version = helper.stamp(before)
        require(len(raw) == before.st_size and version == helper.stamp(os.fstat(descriptor))
                == helper.stamp(os.stat(path, follow_symlinks=False)), "live interpreter identity changed")
        return raw, version
    finally:
        os.close(descriptor)


def load(name, path, expected):
    raw = path.read_bytes()
    require(pin(raw) == expected, "complete reused component bytes differ")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--observer", type=Path, required=True)
    parser.add_argument("--dependency", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pins-sha256", required=True)
    args = parser.parse_args()
    source, observer, output = args.source.absolute(), args.observer.absolute(), args.output.absolute()
    require(source.resolve(strict=True) == source and observer.resolve(strict=True) == observer,
            "source and observer must be exact ordinary roots")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.host-checker-abi-experiment.v1", "status": "HOLD",
              "source_commit": "93dc38752bc4300664d57aee58086a7c6d92fda8",
              "whole_work_seconds": 180, "per_child_work_seconds": 60, "cleanup_seconds": 3,
              "original_nested_subprocess_timeout_seconds": 45,
              "whole_trusted_kernel_qualified": False, "native_semantic_refinement_claimed": False,
              "production_activated": False, "original_product_ref_changed": False,
              "calls": [], "source_snapshots": {}, "deliberate_test_restoration_stat_changes": {}}
    helper = None
    owner = None
    physical = {}
    dependency_physical = {}
    try:
        pins_path = observer / "observer-pins.json"
        pins_raw = pins_path.read_bytes()
        require(pin(pins_raw)["sha256"] == args.pins_sha256, "exact observer manifest")
        pins = json.loads(pins_raw)
        scripts = observer / ".github/scripts"
        helper = load("_abi_source_authority", scripts / "run_opcode_source.py",
                      pins["files"][".github/scripts/run_opcode_source.py"])
        owner_module = load("_abi_original_process_owner", scripts / "r5_native_prepare.py",
                            pins["files"][".github/scripts/r5_native_prepare.py"])
        for name, expected in pins["files"].items():
            raw, version = helper.held(observer / name)
            require(pin(raw) == expected, "complete observer file differs: " + name)
            physical[name] = (raw, version)
        physical["observer-pins.json"] = helper.held(pins_path)
        transition_raw, _version = physical["abi-transition.json"]
        transition = json.loads(transition_raw)
        require(len(transition["files"]) == 4, "exact four-path source transition")
        dependency = args.dependency.absolute()
        require(dependency.resolve(strict=True) == dependency, "exact isolated solver root")
        for path in sorted(dependency.rglob("*")):
            require(not path.is_symlink(), "solver input aliases refused")
            if path.is_file():
                dependency_physical[str(path.relative_to(dependency))] = helper.held(path)
        require(dependency_physical, "complete isolated dependency inputs")
        report["dependency_inputs"] = {name: {**pin(raw), "stat": version}
                                       for name, (raw, version) in dependency_physical.items()}
        rows, authority = helper.authority(source)
        report["original_authority"] = authority
        before = helper.snapshot(source, rows)
        report["source_snapshots"]["original_before"] = helper.save(output, "original-before.json", before)

        executable_path = Path(sys.executable).resolve(strict=True)
        executable_raw, executable_version = interpreter_image(helper, executable_path)
        report["python_image"] = {**pin(executable_raw), "original_path": str(executable_path),
                                  "original_stat": executable_version}

        def run(phase):
            nonlocal owner
            check()
            child_report = output / (phase + "-methods.json")
            argv = [str(executable_path), "-I", "-B", str(scripts / "checker_abi_identity_tests.py"),
                    "--source", str(source), "--manifest", str(observer / "abi-transition.json"),
                    "--dependency", str(dependency), "--phase", phase, "--output", str(child_report)]
            env = {"PATH": "", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
                   "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(dependency)}
            owner = owner_module.Owner()
            started = time.monotonic()
            deadline = min(DEADLINE, started + 60)
            child = None
            timed_out = False
            error = None
            try:
                child = owner.launch(phase, argv, output, cwd=source, env=env)
                while child.returncode is None:
                    require(not owner.interrupted, "test process owner interrupted")
                    if time.monotonic() >= deadline:
                        timed_out = True
                        break
                    owner.tick()
                    if child.returncode is None:
                        time.sleep(min(0.025, max(0, deadline - time.monotonic())))
                work_ended = time.monotonic()
                timed_out = timed_out or work_ended > deadline
            except BaseException as caught:
                work_ended = time.monotonic()
                error = {"type": type(caught).__name__, "message": str(caught)}
            finally:
                cleanup = owner.cleanup()
                events = list(owner.events)
                interrupted = owner.interrupted
                owner.close()
                owner = None
            stdout, _stdout_version = helper.held(output / (phase + ".stdout"))
            stderr, _stderr_version = helper.held(output / (phase + ".stderr"))
            row = {"phase": phase, "argv": argv, "pid": None if child is None else child.pid,
                   "returncode": None if child is None else child.returncode,
                   "timed_out": timed_out, "error": error, "interrupted": interrupted,
                   "work_seconds": 60, "actual_work_seconds": work_ended - started,
                   "cleanup": cleanup, "events": events, "stdout": pin(stdout), "stderr": pin(stderr)}
            report["calls"].append(row)
            helper.save(output, phase + "-owner.json", row)
            require(not timed_out and error is None and interrupted is None
                    and child is not None and child.returncode == 0
                    and cleanup["complete"] and cleanup["observed_echild"]
                    and cleanup["remaining_children"] == [] and not cleanup["errors"]
                    and cleanup["elapsed_seconds"] < 3, "actual owned test process failed: " + phase)
            raw, _version = helper.held(child_report)
            value = json.loads(raw)
            require(value["phase"] == phase and value["experiment_expectation_met"], "test report refused")
            report.setdefault("method_reports", {})[phase] = {**pin(raw), "tests": value["tests_run"],
                    "classification": value["classification"], "elapsed_seconds": value["elapsed_seconds"]}

        def snapshot(label, replacements):
            check()
            complete = {}
            total = 0
            for name, wanted in sorted(rows.items()):
                raw, version = helper.held(source / name)
                expected = replacements.get(name, before["files"][name])
                require(pin(raw) == {key: expected[key] for key in ("bytes", "sha256")},
                        "complete source bytes changed: " + name)
                require(stat.S_IMODE(version[2]) == int(wanted["mode"][-3:], 8),
                        "complete source mode changed: " + name)
                complete[name] = {**pin(raw), "mode": wanted["mode"],
                                  "git_blob": helper.object_sha("blob", raw), "version": list(version)}
                total += len(raw)
            require(len(complete) == 8591, "complete source file count")
            expected_total = before["total_bytes"] + sum(
                wanted["bytes"] - before["files"][name]["bytes"] for name, wanted in replacements.items())
            require(total == expected_total, "complete source byte count")
            # Original tests intentionally rewrite and restore source bytes and modes.
            # Preserve their changed ctime/mtime instead of claiming stat equality.
            changed = [name for name in complete if complete[name]["version"] != before["files"][name]["version"]]
            value = {"files": complete, "file_count": len(complete), "total_bytes": total}
            report["source_snapshots"][label] = helper.save(output, label + ".json", value)
            report["deliberate_test_restoration_stat_changes"][label] = changed
            return value

        def install_files(names):
            for item in transition["files"]:
                name = item["path"]
                if name not in names:
                    continue
                raw, version = helper.held(source / name)
                require(pin(raw) == item["before"], "exact source preimage differs: " + name)
                candidate, _version = physical["patches/" + name]
                require(pin(candidate) == item["after"], "exact candidate patch differs: " + name)
                descriptor = os.open(source / name, os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                try:
                    require(helper.stamp(os.fstat(descriptor)) == version, "source replaced before own write")
                    os.ftruncate(descriptor, 0)
                    view = memoryview(candidate)
                    while view:
                        amount = os.write(descriptor, view)
                        require(amount > 0, "short source write")
                        view = view[amount:]
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
                require(helper.held(source / name)[0] == candidate, "complete source write readback")

        run("original")
        snapshot("original_after", {})
        tests = {item["path"] for item in transition["files"] if item["path"].startswith("tests/")}
        products = {item["path"] for item in transition["files"] if item["path"].startswith("hepta/")}
        install_files(tests)
        run("counterexample")
        snapshot("counterexample_after", {item["path"]: item["after"] for item in transition["files"]
                                         if item["path"] in tests})
        install_files(products)
        candidate_before = snapshot("candidate_before", {item["path"]: item["after"] for item in transition["files"]})
        run("candidate")
        candidate_after = snapshot("candidate_after", {item["path"]: item["after"] for item in transition["files"]})
        require({name: {key: row[key] for key in ("bytes", "sha256", "mode", "git_blob")}
                 for name, row in candidate_before["files"].items()} ==
                {name: {key: row[key] for key in ("bytes", "sha256", "mode", "git_blob")}
                 for name, row in candidate_after["files"].items()}, "final complete candidate bytes and modes")
        require(interpreter_image(helper, executable_path) == (executable_raw, executable_version),
                "original interpreter changed")
        for name, expected in physical.items():
            require(helper.held(observer / name) == expected, "observer input changed: " + name)
        require(sorted(str(path.relative_to(dependency)) for path in dependency.rglob("*") if path.is_file())
                == sorted(dependency_physical), "complete isolated dependency namespace changed")
        for name, expected in dependency_physical.items():
            require(helper.held(dependency / name) == expected, "isolated solver input changed: " + name)
        check()
        report["status"] = "ORIGINAL_20_PASS_BASELINE_GAP_REPRODUCED_CANDIDATE_25_PASS"
        report["complete_original_bytes"] = before["total_bytes"]
        report["complete_candidate_bytes"] = candidate_after["total_bytes"]
        report["complete_source_files"] = len(rows)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        if owner is not None:
            try:
                owner.close()
            except BaseException as error:
                report["cleanup_error"] = {"type": type(error).__name__, "message": str(error)}
                report["status"] = "HOLD"
        report["elapsed_seconds"] = time.monotonic() - START
        raw = encoded(report)
        with (output / "run-report.json").open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        print(json.dumps({"status": report["status"], "elapsed_seconds": report["elapsed_seconds"],
                          "error": report.get("error", {}).get("message"), "report": pin(raw)}, sort_keys=True), flush=True)
    raise SystemExit(0 if report["status"] != "HOLD" else 1)


if __name__ == "__main__":
    def interrupted(signum, frame):
        raise InterruptedError("observer interrupted by signal " + str(signum))
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    main()
