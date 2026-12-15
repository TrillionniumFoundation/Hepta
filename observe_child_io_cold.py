"""Run one fixed new-source cold replay with the original180/3 inner owner."""
from __future__ import annotations
import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

SOURCE_HEAD = "58062c5f39e73b652f1979e979e4a7908203dcc6"
SOURCE_TREE = "308d61456d9765d0cf095b9001f0f3b813edab7d"
FILES = 3372
BYTES = 91092753
PYTHON_SHA256 = "ee456eb76dd1a7a1b86a41a8002901f24a7b7ae9ca89ea8ceae77dc5a9f94cba"
CAPTURE_SHA256 = "601173a1950d350c8ca60d625c596131632dff6dc4ff3748d5f8f30ce90224ff"
PINS = {
    "tools/replay_hia_selfhost_cold.py": "732e93ce69fc997e9d9cb11aed89d015045f0a2f06c1962ea1134cc9359da38b",
    "tools/hia_selfhost_process_owner.py": "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2",
    "tools/qualify_hia_selfhost.py": "09160d19c49d537af90df8f22e9649699e5b40f8bcade96556c4ed5cc62c800d",
    "tools/hia_selfhost_native_observer.py": "676ab0c2b1c005c451c8425c4587e1840dc14993944ca6b949d62fc74494e6f1",
    "tools/hia_selfhost_child.py": "1468b9d83693ae803ba3ae6939e2b7cf443dcc0852f438d6edffae27503eac1e",
    "tests/test_hia_selfhost.py": "1f16b02abedf488a56398bf94c711549cc8b2af22364801c103c289d654565a5",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": "5240ba2af4901ac5b0e346344b642f4e75d765efe94a6ffdf3e24152e58261c6",
}
EXPECTED_CHECKS = {
    "nested_process_exit_zero", "owned_process_tree_cleanup_confirmed",
    "nested_full_qualification_pass", "source_export_hashes_preserved",
    "origin_hashes_preserved", "export_manifest_matches_qualification",
    "isolated_python_without_site", "no_inherited_seed_or_successor_images",
    "no_inherited_home_or_python_cache", "no_bytecode_cache_created",
    "no_ancestor_git_identity",
}
def require(value, message):
    if not value:
        raise AssertionError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def pin(raw):
    return {"bytes": len(raw), "sha256": sha(raw),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    source, output = Path(args.source).resolve(), Path(args.output).resolve()
    require(not output.exists() and source != output and source not in output.parents, "new independent cold output")
    output.mkdir(parents=True, mode=0o700)
    result = {"schema": "hepta.audit.disposable-child-io-cold.v1", "status": "HOLD",
              "source_head": SOURCE_HEAD, "source_tree": SOURCE_TREE,
              "original_failed_run": 49418260662, "original_failure_preserved": True,
              "qualification_seconds": 180, "cleanup_seconds": 3, "qualification_workers": 2,
              "product_call_count": 0, "production_activated": False, "whole_runtime_qualified": False,
              "observer_sha256": sha(Path(__file__).read_bytes()),
              "original_cleanup_complete": False}
    started = time.monotonic()
    capture = None
    entries = None
    source_before = physical_before = None
    try:
        helper = Path(__file__).with_name("observe_child_io.py")
        require(sha(helper.read_bytes()) == CAPTURE_SHA256, "exact shared capture code")
        spec = importlib.util.spec_from_file_location("_fixed_source_capture", helper)
        capture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(capture)
        require(capture.SOURCE_FILES == FILES, "closed source capture extent")
        require(sys.version_info[:3] == (3, 14, 10), "original Python version")
        result["python"] = {"path": str(Path(sys.executable).resolve()), "version": sys.version,
                            "sha256": sha(Path(sys.executable).read_bytes())}
        require(result["python"]["sha256"] == PYTHON_SHA256, "original Python image")
        result["host"] = {"platform": platform.platform(), "machine": platform.machine(),
                          "logical_cpus": os.cpu_count(), "available_bytes": os.statvfs(output).f_bavail * os.statvfs(output).f_frsize}
        require(capture.git(source, "rev-parse", "HEAD").decode().strip() == SOURCE_HEAD, "source HEAD")
        require(capture.git(source, "rev-parse", "HEAD^{tree}").decode().strip() == SOURCE_TREE, "source tree")
        require(not capture.git(source, "status", "--porcelain=v1", "--untracked-files=all"), "clean exact source")
        entries = capture.inventory(source)
        expected = {x["path"]: x["git_blob"] for x in entries}
        source_before, physical_before, before_pin = capture.snapshot(source, entries, expected, output, "before")
        require(before_pin["files"] == FILES and before_pin["total_bytes"] == BYTES, "full source extent")
        result["before"] = before_pin
        for path, digest in PINS.items():
            require(source_before[path]["sha256"] == digest, "exact source pin " + path)
        # This is the original public entry and its unchanged internal180/3 owner.
        # No test, generator, compiler, prior binary, or replay precedes it in this job.
        report = output / "cold.json"
        command = [sys.executable, "-B", str(source / "tools/replay_hia_selfhost_cold.py"),
                   "--output", str(report)]
        env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
               "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1"}
        result["command"] = command
        began = time.monotonic()
        with (output / "cold.stdout").open("xb") as stdout, (output / "cold.stderr").open("xb") as stderr:
            process = subprocess.Popen(command, cwd=source, env=env, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, close_fds=True)
            result["product_call_count"] = 1
            result["direct_pid"] = process.pid
            # The original entry enforces180 seconds and3 seconds cleanup itself.
            # This observer does not add a new child/security-property combination.
            returncode = process.wait()
        result["outer_returncode"] = returncode
        result["entry_wall_seconds"] = time.monotonic() - began
        result["stdout"] = capture.pin((output / "cold.stdout").read_bytes())
        result["stderr"] = capture.pin((output / "cold.stderr").read_bytes())
        require(report.is_file(), "original cold result exists")
        cold_raw = report.read_bytes()
        cold = json.loads(cold_raw)
        result["original_cold_result"] = capture.pin(cold_raw)
        result["cold_status"] = cold.get("status")
        result["cold_checks"] = cold.get("checks")
        result["owner"] = cold.get("process_owner")
        result["original_cleanup_complete"] = (
            type(result["owner"]) is dict and result["owner"].get("cleanup", {}).get("complete") is True)
        result["cold_wall_elapsed_ns"] = cold.get("wall_elapsed_ns")
        result["generation_sha256"] = cold.get("generation_sha256")
        result["modified_generation_sha256"] = cold.get("modified_generation_sha256")
        require(cold.get("schema") == "hepta.hia.selfhost-cold-replay.v1"
                and cold.get("qualification_wall_limit_seconds") == 180
                and cold.get("cleanup_wall_limit_seconds") == 3, "original cold schema/bounds")
        require(type(cold.get("checks")) is dict and set(cold["checks"]) == EXPECTED_CHECKS,
                "complete original cold predicates")
        after, physical_after, after_pin = capture.snapshot(source, entries, expected, output, "after")
        result["after"] = after_pin
        require(after == source_before and physical_after == physical_before, "immutable complete source")
        require(not capture.git(source, "status", "--porcelain=v1", "--untracked-files=all"), "final source clean")
        require(sha(helper.read_bytes()) == CAPTURE_SHA256, "capture code preserved")
        if returncode == 0 and cold.get("status") == "COLD_SELFHOST_REPLAY_PASS":
            require(all(value is True for value in cold["checks"].values()), "all original predicates")
            result["status"] = "PASS"
        else:
            result["status"] = "FAILED_ORIGINAL_COLD_GATE"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)[:8192]}
    finally:
        if entries is not None and capture is not None and "after" not in result:
            try:
                _, _, after_pin = capture.snapshot(source, entries, None, output, "failure-after")
                result["failure_after"] = after_pin
            except BaseException as error:
                result["failure_capture_error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        result["elapsed_seconds"] = time.monotonic() - started
        (output / "RESULT.json").write_bytes(wire(result))
        # Original kernel/phase receipts remain original bytes, not synthetic terminal flags.
        small = ["RESULT.json", "cold.json", "cold.stdout", "cold.stderr",
                 "cold.cold/process-owner.json", "cold.cold/request.json"]
        if result["original_cleanup_complete"]:
            small.append("cold.cold/qualification.evidence/phase-index.json")
        originals = []
        for name in small:
            path = output / name
            if path.is_file():
                raw = path.read_bytes()
                row = {"path": name, **pin(raw)}
                originals.append(row)
                print("HIA_COLD_ORIGINAL " + json.dumps({**row, "data_base64": base64.b64encode(raw).decode("ascii")},
                                                       sort_keys=True), flush=True)
        if capture is not None:
            manifest = []
            paths = output.rglob("*") if result["original_cleanup_complete"] else output.iterdir()
            for path in sorted(paths):
                if path.is_file() and not path.is_symlink():
                    before = path.stat()
                    raw = path.read_bytes()
                    after = path.stat()
                    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                            "retained artifact changed while reading: " + str(path))
                    manifest.append({"path": path.relative_to(output).as_posix(), "mode": oct(after.st_mode & 0o777),
                                     **pin(raw)})
            final = {"schema": "hepta.audit.file-manifest.v1", "files": manifest, "small_originals": originals,
                     "native_artifact_tree_complete": result["original_cleanup_complete"],
                     "scope": "full original output tree after original owner cleanup receipt" if result["original_cleanup_complete"]
                              else "observer output only; original owner cleanup is unconfirmed"}
            raw = wire(final)
            (output / "MANIFEST.json").write_bytes(raw)
            print("HIA_COLD_MANIFEST " + json.dumps(pin(raw), sort_keys=True), flush=True)
        print(json.dumps({"status": result["status"], "product_call_count": result["product_call_count"],
                          "whole_runtime_qualified": False, "production_activated": False}, sort_keys=True), flush=True)
    return 0 if result["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
