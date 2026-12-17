"""Run one unchanged named Rust test under the separately pinned process owner.

This adapter records original subprocess inputs/results and refuses extra Python
process launches. It is not an operating-system security sandbox or an ISA proof.
"""
from __future__ import annotations

import argparse
import ctypes  # Initialize stdlib Python API bindings before the product-load audit.
import hashlib
import importlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import traceback
import unittest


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
    require(stat.S_ISREG(before.st_mode) and before.st_nlink >= 1, "regular input required")
    raw = path.read_bytes()
    after = path.lstat()
    names = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    first = [getattr(before, name) for name in names]
    require(first == [getattr(after, name) for name in names], "input changed while read")
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "physical": first}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.resolve(strict=True)
    binding = json.loads(args.binding.read_bytes())
    require(not output.is_relative_to(source), "evidence must be outside the source checkout")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated stdlib Python required")
    require(list(sys.version_info[:2]) == binding["python_minor"], "Python minor differs")
    require(os.environ["CARGO_NET_OFFLINE"] == "true", "Rust execution must remain offline")
    require(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ), "inherited HIA selectors forbidden")
    target = Path(os.environ["CARGO_TARGET_DIR"]).resolve(strict=True)
    require(target == (output.parent.parent / "cargo-target").resolve(strict=True), "Cargo output must be the fresh sibling target directory")
    require(not any(target.iterdir()), "a prebuilt product cannot qualify this build")
    pin_path = source / "hepta/hia_default_native_pin.py"
    require(digest(pin_path)["sha256"] == binding["default_pin_sha256"], "portable source pin differs")
    gate_path = source / "tools/run_hia_unittest_gate.py"
    require(digest(gate_path)["sha256"] == binding["gate_sha256"], "original test loader differs")
    cfg_path = source / "tests/test_hia_rust_owned_cfg.py"
    bulk_path = source / "tests/test_hia_rust_bulk_vm.py"
    frozen = {str(p): digest(p) for p in (args.binding, Path(__file__), cfg_path, bulk_path, gate_path, pin_path)}
    document(output / "WORKER_INPUTS_BEFORE.json", frozen)
    calls = []
    active = [None]
    executable = [None]
    binary_pin = [None]
    original_run = subprocess.run
    report = {"schema": "hepta.named-rust-control.worker.v1", "passed": False,
              "selector": binding["selector"], "tests_run": 0,
              "hia_generated_native_authorized": False, "process_audit": [],
              "guard_denial_count": 0, "guard_denials": [],
              "cargo_build_timeout_seconds": 240, "rust_cli_timeout_seconds": 15}

    def deny(event, detail):
        report["guard_denial_count"] += 1
        if len(report["guard_denials"]) < 64:
            report["guard_denials"].append({"event": event, "detail": str(detail)[:512]})
        raise RuntimeError("control scope denied " + event + ": " + str(detail)[:256])

    def scoped_require(value, message):
        if not value:
            deny("subprocess-contract", message)

    def audit(event, values):
        if event == "subprocess.Popen":
            command = values[1]
            if active[0] is None or list(command) != active[0]:
                deny(event, "undeclared Python process launch")
            report["process_audit"].append(list(command))
        elif event in ("os.system", "os.exec", "os.posix_spawn", "ctypes.dlopen"):
            deny(event, "undeclared native launch/load")
        elif event in ("socket.connect", "socket.getaddrinfo"):
            deny(event, "Python network access is outside this offline control")

    def observed_run(command, *positional, **kwargs):
        scoped_require(not positional and type(command) is list and all(type(v) is str for v in command), "original list argv required")
        index = len(calls)
        scoped_require(index < 11, "extra Rust/Cargo invocation")
        is_build = index == 0
        if is_build:
            expected = ["cargo", "build", "--locked", "--offline", "--message-format=json",
                        "--manifest-path", str(source / "rust/hia-core-shadow/Cargo.toml")]
            scoped_require(command == expected, "original Cargo build command differs")
            scoped_require(set(kwargs) == {"cwd", "capture_output", "text", "timeout"}, "Cargo call options differ")
            scoped_require(kwargs["text"] is True and kwargs["timeout"] == 240, "original Cargo 240-second bound differs")
            raw_input = b""
        else:
            scoped_require(executable[0] is not None and command[0] == executable[0] and command[1] == "--owned-run", "unexpected Rust program or mode")
            scoped_require(set(kwargs) == {"input", "cwd", "capture_output", "timeout", "check"}, "Rust call options differ")
            scoped_require(kwargs["timeout"] == 15 and kwargs["check"] is False, "original Rust 15-second bound differs")
            suffix = (["not_entered", "[]", "1", "1024", "1"] if index <= 5 else
                      ["not_entered", "[]", "1", "1024", "none"] if index <= 8 else
                      ["bulk", "[3,2,7]", "1000", "1024", "none"] if index == 9 else
                      ["bulk", "[1,1,7]", "1", "1024", "1"])
            scoped_require(command[2:] == suffix, "original Rust case order/limits differ")
            raw_input = kwargs["input"]
            scoped_require(type(raw_input) is bytes and len(raw_input) <= 8 * 1024 * 1024, "bounded original bytes required")
            scoped_require(digest(executable[0]) == binary_pin[0], "compiled Rust executable changed")
        scoped_require(Path(kwargs["cwd"]).resolve(strict=True) == source and kwargs["capture_output"] is True, "original subprocess custody differs")
        prefix = output / ("call-%02d" % index)
        create(Path(str(prefix) + ".input"), raw_input)
        record = {"index": index, "kind": "cargo-build" if is_build else "rust-owned-run",
                  "argv": list(command), "cwd": str(source), "timeout_seconds": kwargs["timeout"],
                  "stream_representation": "utf8-reencoded-original-text-result" if is_build else "original-returned-bytes",
                  "input_bytes": len(raw_input), "input_sha256": hashlib.sha256(raw_input).hexdigest(),
                  "started_ns": time.monotonic_ns(), "completed": False}
        calls.append(record)
        document(Path(str(prefix) + ".REQUEST.json"), record)
        active[0] = list(command)
        try:
            result = original_run(command, **kwargs)
            stdout = result.stdout.encode() if type(result.stdout) is str else result.stdout
            stderr = result.stderr.encode() if type(result.stderr) is str else result.stderr
            scoped_require(type(stdout) is bytes and type(stderr) is bytes, "complete original subprocess streams required")
            create(Path(str(prefix) + ".stdout"), stdout)
            create(Path(str(prefix) + ".stderr"), stderr)
            record.update(completed=True, returncode=result.returncode, elapsed_ns=time.monotonic_ns() - record["started_ns"],
                          stdout_bytes=len(stdout), stdout_sha256=hashlib.sha256(stdout).hexdigest(),
                          stderr_bytes=len(stderr), stderr_sha256=hashlib.sha256(stderr).hexdigest())
            if is_build and result.returncode == 0:
                paths = [item["executable"] for line in result.stdout.splitlines()
                         if (item := json.loads(line)).get("reason") == "compiler-artifact"
                         and item.get("executable") and "bin" in item.get("target", {}).get("kind", [])]
                scoped_require(len(paths) == 1, "Cargo did not identify exactly one executable")
                path = Path(paths[0])
                scoped_require(path.is_absolute() and path.resolve(strict=True) == path and path.is_relative_to(target), "compiled product escaped the fresh target directory")
                executable[0] = str(path)
                binary_pin[0] = digest(path)
                retained = output / "COMPILED_RUST_EXECUTABLE.bin"
                binary = path.read_bytes()
                scoped_require(len(binary) == binary_pin[0]["bytes"] and hashlib.sha256(binary).hexdigest() == binary_pin[0]["sha256"], "complete compiled Rust bytes differ")
                create(retained, binary)
                retained.chmod(0o400)
                report["retained_compiled_rust"] = digest(retained)
            elif not is_build:
                scoped_require(digest(executable[0]) == binary_pin[0], "compiled Rust executable changed during a call")
            return result
        except subprocess.TimeoutExpired as error:
            record.update(timed_out=True, elapsed_ns=time.monotonic_ns() - record["started_ns"],
                          adapter_error=type(error).__name__ + ": " + str(error))
            for name in ("stdout", "stderr"):
                value = getattr(error, name)
                partial = {"available": value is not None, "complete": False}
                if value is not None:
                    raw = value.encode() if type(value) is str else value
                    scoped_require(type(raw) is bytes, "timeout partial stream must be bytes or text")
                    filename = Path(str(prefix) + "." + name + ".partial")
                    create(filename, raw)
                    partial.update(path=str(filename), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                   representation="utf8-reencoded-timeout-text" if type(value) is str else "original-timeout-bytes")
                record[name + "_partial"] = partial
            raise
        except BaseException as error:
            record["adapter_error"] = type(error).__name__ + ": " + str(error)
            raise
        finally:
            active[0] = None
            document(Path(str(prefix) + ".RESULT.json"), record)

    started = time.monotonic_ns()
    selected_class = None
    try:
        sys.addaudithook(audit)
        subprocess.run = observed_run
        sys.path.insert(0, str(source))
        gate = importlib.import_module("tools.run_hia_unittest_gate")
        suite, planned = gate.load_declared_suite([binding["selector"]])
        require(planned == (binding["selector"],) and suite.countTestCases() == 1, "exact one-method plan required")
        pending = [suite]
        selected = []
        while pending:
            value = pending.pop()
            if isinstance(value, unittest.TestSuite):
                pending.extend(value)
            else:
                selected.append(value)
        require(len(selected) == 1, "exactly one actual TestCase required")
        selected_class = type(selected[0])
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        report.update(planned=list(planned), tests_run=result.testsRun,
                      failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                      expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
        require(result.testsRun == 1 and result.wasSuccessful() and not (
            result.failures or result.errors or result.skipped or result.expectedFailures or result.unexpectedSuccesses),
            "the original selected method did not complete without anomalies")
        require(len(calls) == 11 and all(c["completed"] for c in calls), "one build and ten actual Rust calls required")
        require(calls[0]["returncode"] == 0 and calls[9]["returncode"] == 0 and all(
            calls[i]["returncode"] != 0 for i in (*range(1, 9), 10)), "original positive/refusal return codes differ")
        require(len(report["process_audit"]) == 11, "actual Python launch count differs")
        require(report["guard_denial_count"] == 0, "a scope denial remains a failure even if product code caught it")
        require(len(selected_class.observations) == 1 and len(selected_class.sources) == 1, "one positive parity observation required")
        positive = selected_class.observations[0]
        require(positive["rust"]["profile"] == "bounded-cfg-owned-word-memory-v6" and positive["rust"]["values"] == [7], "v9 must actually execute in v6")
        require(digest(report["retained_compiled_rust"]["path"]) == report["retained_compiled_rust"], "retained full Rust executable changed")
        report["passed"] = True
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        traceback.print_exc()
    finally:
        subprocess.run = original_run
        report["calls"] = calls
        report["elapsed_ns"] = time.monotonic_ns() - started
        report["compiled_rust_executable"] = binary_pin[0]
        if selected_class is not None:
            report["original_build"] = getattr(selected_class, "build", None)
            report["original_parity_observations"] = getattr(selected_class, "observations", None)
            report["original_positive_sources"] = getattr(selected_class, "sources", None)
        try:
            after = {name: digest(name) for name in frozen}
            document(output / "WORKER_INPUTS_AFTER.json", after)
            report["input_postflight_equal"] = after == frozen
        except BaseException as error:
            report["input_postflight_equal"] = False
            report["postflight_error"] = type(error).__name__ + ": " + str(error)
        report["passed"] = report["passed"] and report["input_postflight_equal"] and report["guard_denial_count"] == 0
        document(output / "WORKER_RESULT.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
