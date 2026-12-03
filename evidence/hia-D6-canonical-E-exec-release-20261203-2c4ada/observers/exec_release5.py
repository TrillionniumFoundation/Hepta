"""Run the unchanged ExecRelease Native5 against one original canonical cold.

This is an external evidence driver, not a product override. It does not build
or reuse cold reports, alter authority, select development mode, change any
qualification budget, install a wheel, or grant whole-distribution qualification.
"""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

def need(value, message):
    if not value:
        raise AssertionError(message)

def file_pin(path):
    path = Path(path).resolve(strict=True)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        digest = sha256()
        count = 0
        for block in iter(lambda: stream.read(1 << 20), b""):
            count += len(block)
            digest.update(block)
        after = os.fstat(stream.fileno())
    expected = (before.st_dev, before.st_ino, before.st_size,
                before.st_mtime_ns, before.st_ctime_ns)
    observed = (after.st_dev, after.st_ino, after.st_size,
                after.st_mtime_ns, after.st_ctime_ns)
    need(expected == observed and count == before.st_size, "input changed while fingerprinting")
    return {"path": str(path), "bytes": count, "sha256": digest.hexdigest(),
            "dev": before.st_dev, "inode": before.st_ino,
            "mtime_ns": before.st_mtime_ns, "ctime_ns": before.st_ctime_ns}

def write(path, raw):
    with Path(path).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "cold", "wheel", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("expected-head", "expected-tree", "expected-cold-sha256",
                 "expected-index-sha256", "expected-compiler-sha256",
                 "expected-wheel-sha256", "canonical-campaign"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    cold = args.cold.resolve(strict=True)
    wheel = args.wheel.resolve(strict=True)
    for name in ("expected_head", "expected_tree"):
        need(re.fullmatch("[0-9a-f]{40}", getattr(args, name)), "exact Git identity required")
    for name in ("expected_cold_sha256", "expected_index_sha256",
                 "expected_compiler_sha256", "expected_wheel_sha256"):
        need(re.fullmatch("[0-9a-f]{64}", getattr(args, name)), "exact input SHA-256 required")
    def git(*argv):
        command = ["/usr/bin/git", "-C", str(source), *argv]
        result = subprocess.run(command, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
        need(result.returncode == 0 and not result.stderr, "source Git read failed")
        return result.stdout
    need(git("rev-parse", "HEAD").strip().decode() == args.expected_head, "source HEAD differs")
    need(git("rev-parse", "HEAD^{tree}").strip().decode() == args.expected_tree, "source tree differs")
    need(git("status", "--porcelain", "--untracked-files=all") == b"", "source is not clean")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source))
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.build_hia_json_preflight import current_sources
    inputs = read_cold_build_inputs(cold)
    need(inputs.report_path.resolve() == cold, "original report path differs")
    need(inputs.sources == current_sources(), "current native source contract differs")
    before = {
        "cold": file_pin(inputs.report_path),
        "index": file_pin(inputs.location_path),
        "compiler": file_pin(inputs.compiler),
        "wheel": file_pin(wheel),
        "interpreter": file_pin(sys.executable),
        "tests": file_pin(source / "tests/test_hia_exec_release.py"),
        "qualifier": file_pin(source / "tools/qualify_hia_exec_release.py"),
        "reader": file_pin(source / "tools/read_hia_exec_release.py"),
    }
    for name, expected in (
        ("cold", args.expected_cold_sha256),
        ("index", args.expected_index_sha256),
        ("compiler", args.expected_compiler_sha256),
        ("wheel", args.expected_wheel_sha256),
    ):
        need(before[name]["sha256"] == expected, "canonical " + name + " pin differs")
    need(len(inputs.generations) == 3, "three original generations required")
    generation_pins = [file_pin(path) for path, raw in inputs.generations]
    need(all(row["sha256"] == before["compiler"]["sha256"] for row in generation_pins),
         "original B1/B2/B3 byte identity differs")

    output = args.output.absolute()
    need(not output.exists(), "new evidence directory required; preserve previous attempts")
    output.mkdir(mode=0o700, parents=False)
    private_tmp = output / "private-tmp"
    private_tmp.mkdir(mode=0o700)
    # The native admission forbids a development compiler pin. Remove both
    # optional development variables; all authority comes from original cold.
    os.environ.pop("HEPTA_HIA_EXEC_RELEASE_DEVELOPMENT", None)
    os.environ.pop("HEPTA_HIA_EXEC_RELEASE_COMPILER_SHA256", None)
    os.environ["HEPTA_HIA_EXEC_RELEASE_COMPILER"] = str(inputs.compiler)
    os.environ["HEPTA_HIA_EXEC_RELEASE_COLD_REPORT"] = str(inputs.report_path)
    os.environ["HEPTA_HIA_EXEC_RELEASE_EVIDENCE"] = str(output / "native-five")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTHONNOUSERSITE"] = "1"
    os.environ["TMPDIR"] = str(private_tmp)
    tempfile.tempdir = str(private_tmp)
    from tools import qualify_hia_exec_release
    need(qualify_hia_exec_release.SECONDS == 120
         and qualify_hia_exec_release.CLEANUP_SECONDS == 3, "original 120+3 changed")
    report = {
        "schema": "hepta.exec-release.canonical-five-connection.v1",
        "canonical_campaign": args.canonical_campaign,
        "source_head": args.expected_head, "source_tree": args.expected_tree,
        "inputs": before, "generations": generation_pins,
        "qualification_seconds": 120, "cleanup_seconds": 3,
        "development": False, "whole_native_delivery_qualified": False,
        "wheel_installation_qualified_by_this_driver": False,
        "python_version": sys.version,
        "test_name": "tests.test_hia_exec_release.ExecReleaseNativeTests",
    }
    began = time.monotonic_ns()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(report["test_name"])
        with (output / "suite.stdout").open("x") as stdout, (
                output / "suite.stderr").open("x") as stderr:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                result = unittest.TextTestRunner(stream=stderr, verbosity=2).run(suite)
            stdout.flush(); os.fsync(stdout.fileno())
            stderr.flush(); os.fsync(stderr.fileno())
        report["tests"] = {"run": result.testsRun, "failures": len(result.failures),
                          "errors": len(result.errors), "skipped": len(result.skipped)}
        need(result.testsRun == 5 and not result.failures and not result.errors
             and not result.skipped, "original five-test gate did not pass")
        raw = (output / "native-five/report.json").read_bytes()
        native = json.loads(raw)
        readback_raw = (output / "native-five/independent-readback/READBACK.json").read_bytes()
        independent = json.loads(readback_raw)
        need(native["status"] == "PASS_CURRENT_SOURCE_NATIVE_EXEC_RELEASE_FINITE"
             and native["development_only"] is False, "current native finite report missing")
        need(independent["evidence_integrity"] == "PASS"
             and independent["development_only"] is False
             and independent["whole_native_delivery_qualified"] is False,
             "independent reader scope or integrity differs")
        need(independent["observed"]["actual_owned_commands"] == 44
             and independent["observed"]["native_installed_program_executions"] == 12,
             "original command or installed-execution gate changed")
        report["producer_report"] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        report["independent_report"] = {"bytes": len(readback_raw),
                                      "sha256": sha256(readback_raw).hexdigest()}
        report["observed"] = independent["observed"]
        report["status"] = "PASS_CANONICAL_CURRENT_COLD_EXEC_RELEASE_NATIVE5"
    except Exception as exc:
        report["status"] = "HOLD"
        report["error"] = type(exc).__name__ + ": " + str(exc)
        report["traceback"] = traceback.format_exc()
    finally:
        try:
            inputs.unchanged()
            for name, pin in before.items():
                need(file_pin(pin["path"]) == pin, "input changed: " + name)
            need(git("rev-parse", "HEAD").strip().decode() == args.expected_head, "HEAD changed")
            need(git("status", "--porcelain", "--untracked-files=all") == b"", "source changed")
        except Exception:
            report["status"] = "HOLD"
            report["terminal_custody_error"] = traceback.format_exc()
        report["wall_ns"] = time.monotonic_ns() - began
        raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        write(output / "RESULT.json", raw)
        print(json.dumps({"status": report["status"], "report": str(output / "RESULT.json"),
                          "sha256": sha256(raw).hexdigest(), "tests": report.get("tests"),
                          "observed": report.get("observed"), "error": report.get("error")}))
    return 0 if report["status"] == "PASS_CANONICAL_CURRENT_COLD_EXEC_RELEASE_NATIVE5" else 1

if __name__ == "__main__":
    raise SystemExit(main())
