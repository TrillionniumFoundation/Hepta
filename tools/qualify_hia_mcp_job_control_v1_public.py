"""Observe the new native job-control profile through its actual stdio endpoint.

This development observer uses a real nineteen-role controller bundle. Its
negative cases never request a Worker job. A separately identified native
pause workload may later exercise durable ownership; no installed Worker or
whole-cold qualification is inferred from these component observations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import select
import signal
import stat
import subprocess
import sys
import tarfile
import time
import traceback


CONTRACT = "hepta.hia.job-control.v1"
NAMES = ("hia_job_status_v1", "hia_job_cancel_v1")
INIT = {"jsonrpc": "2.0", "id": "init", "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {},
    "clientInfo": {"name": "job-control-v1-native-component", "version": "1"}}}
READY = {"jsonrpc": "2.0", "method": "notifications/initialized"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha(raw), "mode": stat.S_IMODE(path.stat().st_mode)}


def encode(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode() + b"\n"


def unpack(archive, expected_size, expected_sha, output):
    raw = archive.read_bytes()
    require(len(raw) == expected_size and sha(raw) == expected_sha, "complete package pin differs")
    output.mkdir(mode=0o700)
    names, total = set(), 0
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            path = PurePosixPath(member.name)
            require(member.isfile() and not path.is_absolute() and ".." not in path.parts
                    and path.parts and all(part not in ("", ".") for part in path.parts)
                    and member.name not in names and 0 <= member.size <= 64 << 20,
                    "package layout is not a distinct regular-file inventory")
            names.add(member.name)
            total += member.size
            require(len(names) <= 128 and total <= 128 << 20, "package inventory bound exceeded")
            target = output.joinpath(*path.parts)
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with source.extractfile(member) as reader, target.open("xb") as writer:
                content = reader.read(member.size + 1)
                require(len(content) == member.size, "package member was truncated")
                writer.write(content)
            target.chmod(member.mode & 0o777)
    manifest = json.loads((output / "transport.json").read_bytes())
    require(manifest["schema"] == "hepta.hia.job-control-development-transport.v1"
            and manifest["whole_cold_qualified"] is False
            and manifest["installed_worker_claimed"] is False, "component scope differs")
    expected = {}
    for row in manifest["files"]:
        require(row["path"].startswith("controller/") and row["path"] not in expected,
                "controller manifest layout differs")
        target = output / row["path"]
        actual = pin(target)
        require(actual == {key: row[key] for key in ("bytes", "sha256", "mode")},
                "controller full byte or mode readback differs: " + row["path"])
        expected[row["path"]] = actual
    require({"controller/" + path.name for path in (output / "controller").iterdir()}
            == set(expected), "controller member set differs")
    return manifest, expected


class Wire:
    def __init__(self, argv, directory):
        self.directory = directory
        self.stdin_raw = bytearray()
        self.stdout_raw = bytearray()
        self.stderr_raw = bytearray()
        self.pending = bytearray()
        self.frames = []
        self.cleanup_signals = []
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("HEPTA_EFFECT_OWNER_")}
        env["PATH"] = ""
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, env=env, start_new_session=True)
        self.pidfd = os.pidfd_open(self.process.pid, 0)
        os.set_blocking(self.process.stdin.fileno(), False)
        os.set_blocking(self.process.stdout.fileno(), False)
        os.set_blocking(self.process.stderr.fileno(), False)

    def send(self, raw, deadline):
        cursor = 0
        while cursor < len(raw):
            remaining = deadline - time.monotonic()
            require(remaining > 0, "public request send exceeded its original 15-second deadline")
            _, ready, _ = select.select([], [self.process.stdin], [], remaining)
            require(ready, "public request send did not become ready")
            try:
                count = os.write(self.process.stdin.fileno(), raw[cursor:])
            except BlockingIOError:
                continue
            require(count > 0, "public request write made no progress")
            self.stdin_raw.extend(raw[cursor:cursor + count])
            cursor += count
        require(time.monotonic() < deadline, "public request send returned after its original deadline")

    def call(self, request, *, raw=None):
        started = time.monotonic()
        deadline = started + 15
        self.send(encode(request) if raw is None else raw, deadline)
        while b"\n" not in self.pending:
            remaining = deadline - time.monotonic()
            require(remaining > 0, "public response exceeded its original 15-second deadline")
            ready, _, _ = select.select([self.process.stdout], [], [], remaining)
            require(ready, "public response did not become ready")
            part = os.read(self.process.stdout.fileno(), 65536)
            require(part, "public endpoint closed before a response")
            self.stdout_raw.extend(part)
            self.pending.extend(part)
            require(len(self.stdout_raw) <= 16 << 20, "public observation output bound exceeded")
        raw_line, _, self.pending = self.pending.partition(b"\n")
        result = json.loads(raw_line)
        require(time.monotonic() < deadline, "public response returned after its original deadline")
        require(result.get("jsonrpc") == "2.0" and result.get("id") == request["id"],
                "public response identity differs")
        self.frames.append(result)
        return result, time.monotonic() - started

    def close(self):
        try:
            if not self.process.stdin.closed:
                self.process.stdin.close()
            deadline = time.monotonic() + 15
            pending_streams = {self.process.stdout.fileno(): "stdout", self.process.stderr.fileno(): "stderr"}
            while pending_streams:
                remaining = deadline - time.monotonic()
                require(remaining > 0, "public endpoint did not close within original 15 seconds")
                ready, _, _ = select.select(list(pending_streams), [], [], remaining)
                require(ready, "public endpoint EOF was not observed")
                for descriptor in ready:
                    part = os.read(descriptor, 65536)
                    if not part:
                        del pending_streams[descriptor]
                    elif descriptor == self.process.stdout.fileno():
                        self.stdout_raw.extend(part)
                        self.pending.extend(part)
                    else:
                        self.stderr_raw.extend(part)
                    require(len(self.stdout_raw) <= 16 << 20 and len(self.stderr_raw) <= 1 << 20,
                            "public transcript exceeded its original observation bound")
            code = self.process.wait(timeout=max(0.001, deadline - time.monotonic()))
            require(time.monotonic() < deadline and code == 0 and not self.pending,
                    "public endpoint exit, transcript or close deadline differs")
            require(not self.stderr_raw, "public endpoint emitted unexpected stderr")
            return {"exit_code": code, "stdout_eof": True, "stderr_eof": True,
                    "cleanup_signals": self.cleanup_signals, "extra_stdout_bytes": len(self.pending)}
        finally:
            if self.process.poll() is None:
                signal.pidfd_send_signal(self.pidfd, signal.SIGKILL)
                self.cleanup_signals.append("SIGKILL-owned-MCP-leader-only")
                self.process.wait(timeout=3)
            os.close(self.pidfd)
            (self.directory / "stdin.bin").write_bytes(self.stdin_raw)
            (self.directory / "stdout.bin").write_bytes(self.stdout_raw)
            (self.directory / "stderr.bin").write_bytes(self.stderr_raw)
            (self.directory / "frames.json").write_bytes(encode(self.frames))


def fixture(controller, state):
    pins = json.loads((controller / "hia-controller.json").read_bytes())["files"]
    host = {"ssh_target": "hia-job-controls-unused-target", "remote_state_dir": "/srv/jobs",
            "execution_mode": "operator", "allow_execute": True, "allow_write": True,
            "allow_job_network": True, "allowed_read_path_prefixes": ["/srv/hia", "/srv/artifacts"],
            "allowed_write_path_prefixes": ["/srv/hia/state"], "native_jobs": {}}
    for key, name in (("entry", "hia-job-entry"), ("submit", "hia-job-submit"),
                      ("observation", "hia-job-observation"), ("cancel", "hia-job-cancel"),
                      ("launcher", "hia-job-launch")):
        host["native_jobs"][key] = {"executable": str(controller / name), "sha256": pins[name]}
    profile = {"host": "rog", "python_executable": "/srv/hia/install/hia-subprocess",
               "working_directory": "/srv/hia/install", "state_root": "/srv/hia/state",
               "worker_sha256": "a" * 64, "backend_sha256": "b" * 64,
               "catalog_sha256": pins["HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
               "artifact_roots": ["/srv/artifacts"],
               "native_helpers_manifest": "/srv/hia/install/native.json",
               "native_helpers_sha256": "d" * 64}
    return {"state_dir": str(state), "hosts": {"rog": host}, "hia_worker": profile}


def jobs(state):
    root = state / "jobs"
    if not root.exists():
        return {}
    result = {}
    for path in sorted(root.iterdir()):
        require(path.is_file() and not path.is_symlink(), "job inventory has a nonordinary member")
        result[path.name] = pin(path)
    return result


def observe(controller, output):
    config = output / "config.json"
    state = output / "state"
    config.write_bytes(encode(fixture(controller, state)))
    config.chmod(0o600)
    manifest = controller / "hia-controller.json"
    expected = json.loads((controller / "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json").read_bytes())
    argv = [str(controller / "hia-mcp-service"), str(config), pin(config)["sha256"],
            str(manifest), pin(manifest)["sha256"]]
    wire = Wire(argv, output)
    report = {"argv": argv, "config": pin(config), "cases": [], "passed": False,
              "accepted_worker_jobs_executed": False, "public_durable_cancellation_executed": False}
    try:
        result, elapsed = wire.call(INIT)
        require(result.get("result", {}).get("protocolVersion") == "2025-11-25", "initialization differs")
        wire.send(encode(READY), time.monotonic() + 15)
        result, elapsed = wire.call({"jsonrpc": "2.0", "id": "catalog", "method": "tools/list", "params": {}})
        tools = result.get("result", {}).get("tools", [])
        require(len(tools) == 16 and len({tool["name"] for tool in tools}) == 16
                and [tool for tool in tools if tool["name"] in NAMES] == expected["additional_tools"],
                "public catalog does not advertise the exact independent versioned controls")
        report["cases"].append({"case": "actual-public-catalog", "seconds": elapsed, "passed": True})
        original = {"tool": "hia_describe", "arguments": {"section": "manifest"}, "operation": {
            "host": "rog", "job_id": "missing-native-job", "request_sha256": "0" * 64,
            "report_artifact": None}}
        controls = [("missing-arguments", {}, "params"), ("missing-binding", original, "missing")]
        for label, transform in (
            ("unknown-outer-field", lambda row: row.update(pid=1)),
            ("unknown-inner-operation-field", lambda row: row["operation"].update(pid=1)),
            ("invalid-original-tool", lambda row: row.update(tool="process_cancel")),
            ("invalid-original-arguments", lambda row: row.update(arguments={"unexpected": True})),
            ("uppercase-digest", lambda row: row["operation"].update(request_sha256="A" * 64)),
            ("unsafe-job-name", lambda row: row["operation"].update(job_id="../unrelated")),
            ("non-null-report-artifact", lambda row: row["operation"].update(report_artifact={})),
        ):
            row = json.loads(json.dumps(original))
            transform(row)
            controls.append((label, row, "params"))
        for name in NAMES:
            for index, (label, arguments, expectation) in enumerate(controls):
                before = jobs(state)
                request = {"jsonrpc": "2.0", "id": name + "-" + str(index), "method": "tools/call",
                           "params": {"name": name, "arguments": arguments}}
                result, elapsed = wire.call(request)
                if expectation == "params":
                    require(result.get("error", {}).get("code") == -32602, "strict public input was accepted: " + label)
                else:
                    envelope = result.get("result", {})
                    body = envelope.get("structuredContent")
                    require(envelope.get("isError") is True and isinstance(body, dict)
                            and body.get("contract_version") == CONTRACT and body.get("status") == "rejected"
                            and body.get("error", {}).get("code") == "HIA_JOB_BINDING_NOT_FOUND"
                            and body["error"].get("automatic_operation_retry") is False,
                            "missing binding did not produce the explicit public refusal")
                after = jobs(state)
                require(after == before == {}, "control route created or changed a durable job")
                report["cases"].append({"case": name + "/" + label, "passed": True,
                                        "seconds": elapsed, "jobs_before": before, "jobs_after": after})
                print(json.dumps({"case": name + "/" + label, "passed": True, "seconds": elapsed}), flush=True)
        report["passed"] = True
        return report
    finally:
        try:
            report["close"] = wire.close()
        except Exception:
            report["passed"] = False
            raise
        finally:
            (output / "public-admission.json").write_bytes(encode(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--archive-bytes", type=int, required=True)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "native public observation requires Python -I -B with assertions enabled")
    os.umask(0o022)
    require(args.output.is_absolute() and not args.output.exists() and args.output.parent.resolve() == args.output.parent,
            "observation output must be a fresh path under its canonical owned parent")
    args.output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.job-control-public-admission-observation.v1", "status": "HOLD",
              "whole_cold_qualified": False, "installed_worker_claimed": False,
              "accepted_worker_jobs_executed": False, "public_durable_cancellation_executed": False,
              "automatic_retry": False, "cases": [], "source_observer": pin(Path(__file__))}
    start = time.monotonic()
    try:
        require(os.getuid() == os.geteuid(), "observation requires equal effective and real owner")
        report["system_trust"] = {str(path): {"uid": path.stat().st_uid, "mode": stat.S_IMODE(path.stat().st_mode),
                                              "symlink": path.is_symlink()}
                                  for path in (Path("/usr/bin"), Path("/usr/bin/ssh"))}
        require(all(row["uid"] in (0, os.geteuid()) and not row["symlink"]
                    for row in report["system_trust"].values()), "original SSH trust-directory owner gate is not satisfied")
        manifest, expected = unpack(args.archive, args.archive_bytes, args.archive_sha256, args.output / "package")
        report.update(package=pin(args.archive), source_base=manifest["source_base"], controller_files=expected)
        observed = observe(args.output / "package/controller", args.output)
        report["cases"] = observed["cases"]
        require(observed["passed"], "public admission cases did not complete")
        for relative, identity in expected.items():
            require(pin(args.output / "package" / relative) == identity, "selected endpoint bytes changed after execution")
        report["status"] = "PUBLIC_ADMISSION_COMPONENT_PASS"
    except Exception as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        report["seconds"] = time.monotonic() - start
        (args.output / "report.json").write_bytes(encode(report))
        print(json.dumps({"status": report["status"], "seconds": report["seconds"],
                          "cases": len(report["cases"]), "error": report.get("error", {}).get("message")}), flush=True)
    return 0 if report["status"] == "PUBLIC_ADMISSION_COMPONENT_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
