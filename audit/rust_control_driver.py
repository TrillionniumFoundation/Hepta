"""Prepare locked Rust inputs and own one exact named-control invocation.

Dependency download is preparation; product compilation happens only inside the
unchanged 180-second owner. Full source/harness postflight remains a final gate.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import time
import tomllib
import traceback

FILES = (
    ".github/workflows/hia-main-control-rust-38b4.yml",
    "audit/MAIN_CONTROL_BINDING.json", "audit/hia_selfhost_process_owner.py",
    "audit/observe_original_owner_source.py", "audit/rust_control_driver.py",
    "audit/rust_control_worker.py",
)


def require(value, message):
    if not value:
        raise RuntimeError(message)


def create(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def document(path, value):
    create(path, (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())


def digest(path):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink >= 1, "regular input required: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    names = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    physical = [getattr(before, name) for name in names]
    require(physical == [getattr(after, name) for name in names], "input changed during read")
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "physical": physical}


def inventory(root):
    root = Path(root).resolve(strict=True)
    rows = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "registry symlink outside this input profile")
        if path.is_dir():
            continue
        rows[str(path.relative_to(root))] = digest(path)
    require(rows, "empty registry input domain")
    return rows


def git(checkout, *command):
    result = subprocess.run(["git", *command], cwd=checkout, capture_output=True, timeout=30, check=False)
    require(result.returncode == 0, "Git metadata query failed")
    return result.stdout


def load_binding(harness):
    path = harness / "audit/MAIN_CONTROL_BINDING.json"
    binding = json.loads(path.read_bytes())
    require(binding["schema"] == "hepta.named-rust-control.binding.v1", "binding schema differs")
    require(re.fullmatch(r"[0-9a-f]{40}", binding["source_commit"] or "") is not None, "future source remains unbound")
    require(binding["source_commit"] == "d6fad15f4ce4796359e35f0a77a662af66e4751c" and
            binding["source_tree"] == "1ff367f069ef59359fbab6d2862204cd5e491551", "reviewed source identity differs")
    require(binding["source_files"] == 11523 and binding["source_bytes"] == 729232677, "complete source domain differs")
    require(binding["qualification_seconds"] == 180 and binding["cleanup_seconds"] == 3 and
            binding["cargo_build_timeout_seconds"] == 240 and binding["rust_cli_timeout_seconds"] == 15,
            "original execution bounds differ")
    require(binding["expected_cargo_builds"] == 1 and binding["expected_rust_cli_calls"] == 10 and binding["expected_tests"] == 1,
            "named-control cardinality differs")
    require(digest(harness / "audit/hia_selfhost_process_owner.py")["sha256"] == binding["owner_sha256"], "original owner differs")
    require(digest(harness / "audit/observe_original_owner_source.py")["sha256"] == binding["source_observer_sha256"], "original source observer differs")
    return binding


def binding_step(args, binding):
    require(os.environ["GITHUB_EVENT_NAME"] == "push" and os.environ["GITHUB_RUN_ATTEMPT"] == "1", "only the original push attempt is admitted")
    require(os.environ["GITHUB_REF"] == "refs/heads/" + binding["runner_branch"], "runner branch differs")
    commit = os.environ["GITHUB_SHA"]
    require(re.fullmatch(r"[0-9a-f]{40}", commit) is not None, "runner commit is incomplete")
    require(git(args.harness, "rev-parse", "HEAD").decode().strip() == commit, "runner checkout differs")
    listed = [os.fsdecode(p) for p in git(args.harness, "ls-files", "-z").split(b"\0") if p]
    require(sorted(listed) == sorted(FILES), "runner must contain exactly its six reviewed files")
    require(not git(args.harness, "status", "--porcelain", "--untracked-files=all"), "runner checkout is not clean")
    tree = git(args.harness, "rev-parse", "HEAD^{tree}").decode().strip()
    require(git(args.harness, "write-tree").decode().strip() == tree, "runner index differs")
    args.output.mkdir(mode=0o700)
    for name in ("source-capture", "harness-capture", "preparation", "workload"):
        (args.output / name).mkdir(mode=0o700)
    values = {"source_commit": binding["source_commit"], "source_tree": binding["source_tree"],
              "source_files": binding["source_files"], "source_bytes": binding["source_bytes"],
              "harness_tree": tree, "harness_files": len(FILES),
              "harness_bytes": sum((args.harness / p).stat().st_size for p in FILES)}
    document(args.output / "STARTED.json", {"schema": "hepta.named-rust-control.started.v1",
        "event": "push", "run_id": int(os.environ["GITHUB_RUN_ID"]), "run_attempt": 1,
        "runner_commit": commit, "branch": binding["runner_branch"], **values,
        "source_candidate_only": True, "scope": "one named Rust/Python parity test"})
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        for key, value in values.items():
            stream.write(key + "=" + str(value) + "\n")
    return 0


def prepare(args, binding):
    require(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86_64 control host required")
    require(list(sys.version_info[:2]) == binding["python_minor"], "Python minor differs")
    prefix = args.output.parent
    cache = prefix / "cargo-cache"
    target = prefix / "cargo-target"
    fetch_target = prefix / "cargo-fetch-target"
    cache.mkdir(mode=0o700)
    target.mkdir(mode=0o700)
    fetch_target.mkdir(mode=0o700)
    report = {"schema": "hepta.named-rust-control.preparation.v1", "passed": False,
              "product_compilations": 0, "hia_generated_native_executions": 0,
              "network_phase": "Rust toolchain and locked registry preparation only", "commands": []}
    out = args.output / "preparation"

    def command(argv, timeout, env, cwd):
        index = len(report["commands"])
        row = {"argv": list(argv), "cwd": str(cwd), "timeout_seconds": timeout,
               "stream_representation": "original-returned-bytes",
               "started_ns": time.monotonic_ns(), "completed": False}
        report["commands"].append(row)
        document(out / ("command-%02d.REQUEST.json" % index), row)
        try:
            result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=timeout, check=False)
            create(out / ("command-%02d.stdout" % index), result.stdout)
            create(out / ("command-%02d.stderr" % index), result.stderr)
            row.update(completed=True, returncode=result.returncode, elapsed_ns=time.monotonic_ns() - row["started_ns"])
            require(result.returncode == 0, "preparation command failed; no test was qualified")
            return result.stdout.decode("utf-8")
        except subprocess.TimeoutExpired as error:
            row.update(timed_out=True, elapsed_ns=time.monotonic_ns() - row["started_ns"],
                       error=type(error).__name__ + ": " + str(error))
            for name in ("stdout", "stderr"):
                value = getattr(error, name)
                partial = {"available": value is not None, "complete": False}
                if value is not None:
                    raw = value.encode() if type(value) is str else value
                    require(type(raw) is bytes, "timeout partial stream must be bytes or text")
                    filename = out / ("command-%02d.%s.partial" % (index, name))
                    create(filename, raw)
                    partial.update(path=str(filename), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                   representation="utf8-reencoded-timeout-text" if type(value) is str else "original-timeout-bytes")
                row[name + "_partial"] = partial
            raise
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            raise
        finally:
            document(out / ("command-%02d.RESULT.json" % index), row)

    try:
        manifest = args.source / "rust/hia-core-shadow/Cargo.toml"
        lock_path = args.source / "rust/hia-core-shadow/Cargo.lock"
        require(digest(manifest)["sha256"] == binding["cargo_toml_sha256"] and
                digest(lock_path)["sha256"] == binding["cargo_lock_sha256"], "locked Cargo inputs differ")
        parsed = tomllib.loads(lock_path.read_text())
        packages = [item for item in parsed["package"] if "source" in item]
        require(packages == binding["expected_registry_packages"] and len(packages) == 21, "exact 21 locked registry dependencies required")
        rustup_found = shutil.which("rustup")
        require(rustup_found is not None, "Rustup is unavailable")
        rustup = Path(rustup_found).resolve(strict=True)
        rustup_home = Path(os.environ.get("RUSTUP_HOME", str(Path.home() / ".rustup"))).resolve(strict=True)
        env = {"PATH": os.environ["PATH"], "RUSTUP_HOME": str(rustup_home), "CARGO_HOME": str(cache),
               "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "CARGO_TERM_COLOR": "never"}
        report["rustup_before"] = digest(rustup)
        command([str(rustup), "toolchain", "install", "1.95.0", "--profile", "minimal", "--no-self-update"], 300, env, args.source)
        cargo = Path(command([str(rustup), "which", "--toolchain", "1.95.0", "cargo"], 30, env, args.source).strip()).resolve(strict=True)
        rustc = Path(command([str(rustup), "which", "--toolchain", "1.95.0", "rustc"], 30, env, args.source).strip()).resolve(strict=True)
        require(cargo.parent == rustc.parent, "Cargo and rustc must share the pinned toolchain")
        env["PATH"] = str(cargo.parent) + os.pathsep + "/usr/bin:/bin"
        env["CARGO_TARGET_DIR"] = str(fetch_target)
        env["CARGO_INCREMENTAL"] = "0"
        env["CARGO_BUILD_JOBS"] = "1"
        cargo_version = command([str(cargo), "--version"], 15, env, args.source).strip()
        rustc_version = command([str(rustc), "--version", "--verbose"], 15, env, args.source).strip()
        require(cargo_version.startswith("cargo 1.95.0 ") and rustc_version.startswith("rustc 1.95.0 "), "pinned Rust version differs")
        command([str(cargo), "fetch", "--locked", "--manifest-path", str(manifest)], 120, env, args.source)
        require(not any(target.iterdir()), "dependency preparation must not prebuild the product")
        env["CARGO_TARGET_DIR"] = str(target)
        require(digest(manifest)["sha256"] == binding["cargo_toml_sha256"] and digest(lock_path)["sha256"] == binding["cargo_lock_sha256"], "dependency preparation changed source inputs")
        archive_rows = []
        for package in packages:
            name = package["name"] + "-" + package["version"]
            archives = list((cache / "registry/cache").glob("*/" + name + ".crate"))
            sources = list((cache / "registry/src").glob("*/" + name))
            require(len(archives) == 1 and len(sources) == 1 and sources[0].is_dir(), "one complete locked crate source/archive required: " + name)
            row = digest(archives[0])
            require(row["sha256"] == package["checksum"], "Cargo.lock archive checksum differs")
            archive_rows.append({"name": name, "archive": row, "source": str(sources[0])})
        actual_archives = list((cache / "registry/cache").glob("*/*.crate"))
        require(len(actual_archives) == 21, "unexpected registry archives")
        tools = {"cargo": digest(cargo), "rustc": digest(rustc), "python": digest(Path(sys.executable).resolve(strict=True)), "rustup": digest(rustup)}
        for name in ("cc", "ld", "as"):
            found = shutil.which(name, path=env["PATH"])
            require(found is not None, "required system tool is unavailable: " + name)
            tools[name] = digest(Path(found).resolve(strict=True))
        require(report["rustup_before"] == tools["rustup"], "Rustup executable changed")
        registry = inventory(cache / "registry")
        document(args.output / "REGISTRY_INPUTS_BEFORE.json", registry)
        env["CARGO_NET_OFFLINE"] = "true"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        report.update(passed=True, tools=tools, cargo_version=cargo_version, rustc_version=rustc_version,
                      registry_archives=archive_rows, registry_files=len(registry), registry_bytes=sum(v["bytes"] for v in registry.values()),
                      child_environment=env, cargo_target=str(target), registry_root=str(cache / "registry"))
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        traceback.print_exc()
    finally:
        document(args.output / "PREPARATION.json", report)
    return 0 if report["passed"] else 1


def run_control(args, binding):
    prep = json.loads((args.output / "PREPARATION.json").read_bytes())
    require(prep["passed"] is True and prep["product_compilations"] == 0, "complete preparation required")
    report = {"schema": "hepta.named-rust-control.owned.v1", "owned_named_test_passed": False,
              "full_source_and_harness_postflight_pending": True, "qualification_seconds": 180, "cleanup_seconds": 3}
    registry = json.loads((args.output / "REGISTRY_INPUTS_BEFORE.json").read_bytes())
    tools = prep["tools"]
    try:
        require(inventory(prep["registry_root"]) == registry, "prepared registry input changed before execution")
        require(all(digest(v["path"]) == v for v in tools.values()), "prepared tool changed before execution")
        owner_path = args.harness / "audit/hia_selfhost_process_owner.py"
        require(digest(owner_path)["sha256"] == binding["owner_sha256"], "original owner differs")
        module_spec = importlib.util.spec_from_file_location("hia_reviewed_named_control_owner", owner_path)
        owner = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(owner)
        command = [sys.executable, "-I", "-S", "-B", str(args.harness / "audit/rust_control_worker.py"),
                   "--source", str(args.source), "--output", str(args.output / "workload"),
                   "--binding", str(args.harness / "audit/MAIN_CONTROL_BINDING.json")]
        result = owner.run_owned(command, cwd=args.source, env=prep["child_environment"],
            stdout_path=args.output / "control.stdout", stderr_path=args.output / "control.stderr",
            receipt_path=args.output / "OWNER_RECEIPT.json", qualification_seconds=180, cleanup_seconds=3)
        report["owner"] = result
        cleanup = result.get("cleanup", {})
        require(result.get("status") == "OWNED_PROCESS_COMPLETED" and result.get("returncode") == 0 and
                result.get("supervisor_returncode") == 0 and result.get("exit_observed_before_deadline") is True and
                result.get("timed_out") is False and not result.get("interrupted_signals") and
                result.get("event_overflow") is False and cleanup.get("complete") is True and
                cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True and
                cleanup.get("deadline_exceeded") is False and cleanup.get("remaining_direct_children") == [] and
                not cleanup.get("errors") and not any(e["kind"] == "owned_child_sigkill" for e in result["events"]),
                "original owner did not complete without timeout/kill/cleanup anomalies")
        worker = json.loads((args.output / "workload/WORKER_RESULT.json").read_bytes())
        require(worker["passed"] is True and worker["tests_run"] == 1 and len(worker["calls"]) == 11,
                "one original named control and its eleven top-level subprocesses must actually pass")
        report["worker_result"] = digest(args.output / "workload/WORKER_RESULT.json")
        report["owned_named_test_passed"] = True
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        traceback.print_exc()
    finally:
        try:
            after_registry = inventory(prep["registry_root"])
            document(args.output / "REGISTRY_INPUTS_AFTER.json", after_registry)
            after_tools = {name: digest(row["path"]) for name, row in tools.items()}
            document(args.output / "TOOLS_INPUTS_AFTER.json", after_tools)
            report["tool_and_registry_postflight_equal"] = after_registry == registry and after_tools == tools
        except BaseException as error:
            report["tool_and_registry_postflight_equal"] = False
            report["postflight_error"] = type(error).__name__ + ": " + str(error)
        report["owned_named_test_passed"] = report["owned_named_test_passed"] and report["tool_and_registry_postflight_equal"]
        document(args.output / "CONTROL_RESULT.json", report)
    return 0 if report["owned_named_test_passed"] else 1


def finalize(args, binding):
    result = {"schema": "hepta.named-rust-control.final.v1", "passed": False,
              "status": "FAILED_OR_INCOMPLETE", "source_commit": binding["source_commit"],
              "source_tree": binding["source_tree"], "selector": binding["selector"], "scope": binding["claims"]}
    try:
        control = json.loads((args.output / "CONTROL_RESULT.json").read_bytes())
        require(control["owned_named_test_passed"] is True, "owned named control did not pass")
        started = json.loads((args.output / "STARTED.json").read_bytes())
        for name, commit, tree, files, total in (
            ("source-capture", binding["source_commit"], binding["source_tree"], binding["source_files"], binding["source_bytes"]),
            ("harness-capture", started["runner_commit"], started["harness_tree"], 6, started["harness_bytes"]),
        ):
            directory = args.output / name
            before = gzip.decompress((directory / "before-source.json.gz").read_bytes())
            after = gzip.decompress((directory / "after-source.json.gz").read_bytes())
            require(before == after, "full source/harness input map changed")
            summary = json.loads((directory / "after-source-summary.json").read_bytes())
            require(summary["commit"] == commit and summary["tree"] == tree and summary["files"] == files and
                    summary["bytes"] == total and summary["physical_comparison"] == "IDENTICAL" and
                    hashlib.sha256(after).hexdigest() == summary["source_map_sha256"], "full after-capture differs")
        worker = json.loads((args.output / "workload/WORKER_RESULT.json").read_bytes())
        require(worker["passed"] is True and worker["tests_run"] == 1 and len(worker["calls"]) == 11, "worker result differs")
        require(digest(args.output / "workload/WORKER_RESULT.json") == control["worker_result"], "worker result changed after owner readback")
        result.update(passed=True, status="PASS_ONE_NAMED_RUST_CONTROL_ONLY", tests=1, cargo_builds=1, rust_cli_calls=10,
                      skipped=0, source_files=11523, source_bytes=729232677, harness_files=6,
                      qualification_seconds=180, cleanup_seconds=3, original_cargo_timeout_seconds=240,
                      original_rust_cli_timeout_seconds=15, runner_commit=started["runner_commit"], run_id=started["run_id"], run_attempt=1)
    except BaseException as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        traceback.print_exc()
    finally:
        document(args.output / "QUALIFICATION_RESULT.json", result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("binding", "prepare", "run", "finalize"))
    parser.add_argument("--harness", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.harness = args.harness.resolve(strict=True)
    args.output = args.output.absolute()
    if args.phase != "binding":
        args.source = args.source.resolve(strict=True)
        args.output = args.output.resolve(strict=True)
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated stdlib driver required")
    binding = load_binding(args.harness)
    return {"binding": binding_step, "prepare": prepare, "run": run_control, "finalize": finalize}[args.phase](args, binding)


if __name__ == "__main__":
    raise SystemExit(main())
