"""Observe actual native path and sealed-descriptor startup, with full bytes.

This gate covers the service startup component only. It neither substitutes for
the ordinary complete Worker installation gate nor claims public Runtime tool
dispatch: no Worker request is sent by this observer.
"""
from __future__ import annotations

import argparse
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode() + b"\n"


REQUEST = b"".join(map(wire, (
    {"jsonrpc": "2.0", "id": "init", "method": "initialize", "params": {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "sealed-config-native-control", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": "list", "method": "tools/list", "params": {}},
    {"jsonrpc": "2.0", "id": "ping", "method": "ping"},
)))
HIA_NAMES = ("hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect",
             "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback")


def require(value, message):
    if not value:
        raise ValueError(message)


def observe(service, original, component, config, manifest, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    paths = {"service": service, "original_service": original,
             "component_report": component, "runtime_configuration": config,
             "controller_manifest": manifest}
    frozen = {name: path.read_bytes() for name, path in paths.items()}
    construction = json.loads(frozen["component_report"])
    require(construction["passed"] is True and construction["source_stable"] is True,
            "native component construction is not complete")
    require(construction["executable"] == {"path": str(service), **pin(frozen["service"])},
            "selected native service differs from construction report")
    require(construction["original_service"] == {"path": str(original), **pin(frozen["original_service"])},
            "selected original service differs from construction report")
    controller = json.loads(frozen["controller_manifest"])
    require(controller["schema"] == "hepta.hia.mcp.controller.v26" and len(controller["files"]) == 19,
            "original complete controller domain differs")
    role_bytes = {}
    for name, digest in controller["files"].items():
        require(Path(name).name == name, "controller role path is not local")
        raw = (manifest.parent / name).read_bytes()
        require(pin(raw)["sha256"] == digest, "whole controller role differs: " + name)
        role_bytes[name] = raw
    report = {"schema": "hepta.hia.mcp.sealed-config-native-startup.v1", "passed": False,
              "scope": "actual native path and sealed-config startup; no Worker request",
              "whole_installation_qualified": False, "public_runtime_dispatch_qualified": False,
              "worker_executed": False, "request": pin(REQUEST),
              "inputs_before": {name: pin(raw) for name, raw in frozen.items()},
              "controller_roles": {name: pin(raw) for name, raw in role_bytes.items()}, "cases": []}
    (output / "request.jsonl").write_bytes(REQUEST)
    env = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_EFFECT_OWNER_")}
    env["PATH"] = ""
    config_raw = frozen["runtime_configuration"]
    config_sha = pin(config_raw)["sha256"]
    manifest_sha = pin(frozen["controller_manifest"])["sha256"]
    reference = None

    def save():
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def run(name, selected, argument, *, fds=(), digest=config_sha, refusal=False):
        nonlocal reference
        row = {"case": name, "refusal_expected": refusal,
               "native_executable": pin(selected.read_bytes()), "configuration_sha256": digest}
        target = output / name
        target.mkdir(mode=0o700)
        argv = ["/usr/bin/strace", "-f", "-qq", "-s", "80", "-e",
                "trace=execve,execveat,fcntl,pread64,fstat,close", "-o", str(target / "syscalls.trace"),
                str(selected), argument, digest, str(manifest), manifest_sha]
        (target / "command.json").write_text(json.dumps({"argv": argv, "pass_fds": list(fds)}, indent=2) + "\n")
        started = time.monotonic()
        try:
            result = subprocess.run(argv, input=REQUEST, capture_output=True, env=env,
                                    pass_fds=fds, timeout=30)
            (target / "stdout.jsonl").write_bytes(result.stdout)
            (target / "stderr.bin").write_bytes(result.stderr)
            row.update(returncode=result.returncode, elapsed_seconds=time.monotonic() - started,
                       stdout=pin(result.stdout), stderr=pin(result.stderr),
                       trace=pin((target / "syscalls.trace").read_bytes()))
            report["cases"].append(row)
            save()
            if refusal:
                require(result.returncode == 65 and result.stdout == b"" and result.stderr == b"",
                        "native startup refusal differs: " + name)
            else:
                require(result.returncode == 0 and result.stderr == b"", "native startup failed: " + name)
                messages = [json.loads(line) for line in result.stdout.splitlines()]
                require([m.get("id") for m in messages] == ["init", "list", "ping"],
                        "complete native response sequence differs: " + name)
                require(all("error" not in m for m in messages), "native JSON-RPC error: " + name)
                names = [tool["name"] for tool in messages[1]["result"]["tools"]]
                require(len(names) == 14 and len(set(names)) == 14 and set(HIA_NAMES) <= set(names),
                        "original fourteen-tool native catalog differs: " + name)
                row["tool_names"] = names
                if reference is None:
                    reference = result.stdout
                require(result.stdout == reference, "complete original and new native responses differ: " + name)
                row["whole_reference_response_equal"] = True
            row["passed"] = True
            save()
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            if row not in report["cases"]:
                report["cases"].append(row)
            save()
            raise

    def memfd(raw=config_raw, *, mode=0o600, seals=15):
        fd = os.memfd_create("hia-public-configuration-control", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
        try:
            os.fchmod(fd, mode)
            written = 0
            while written < len(raw):
                n = os.write(fd, raw[written:])
                require(n > 0, "memfd write made no progress")
                written += n
            if seals:
                fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
            return fd
        except BaseException:
            os.close(fd)
            raise

    def fd_case(name, *, raw=config_raw, mode=0o600, seals=15, digest=config_sha,
                refusal=False, argument=None, readonly=False):
        fd = memfd(raw, mode=mode, seals=seals)
        try:
            if readonly:
                other = os.open("/proc/self/fd/" + str(fd), os.O_RDONLY | os.O_CLOEXEC)
                os.close(fd)
                fd = other
            # A descriptor's current offset cannot stand in for its file bytes.
            os.lseek(fd, len(raw), os.SEEK_SET)
            run(name, service, argument(fd) if argument else "fd:" + str(fd),
                fds=(fd,), digest=digest, refusal=refusal)
            if not refusal and not readonly:
                try:
                    os.pwrite(fd, b"X", 0)
                except OSError as error:
                    require(error.errno == errno.EPERM, "unexpected sealed write result")
                else:
                    raise ValueError("sealed configuration remained writable")
        finally:
            os.close(fd)

    try:
        run("original-path", original, str(config))
        run("current-path", service, str(config))
        fd_case("sealed-nonzero-offset")
        fd_case("sealed-read-only-descriptor", readonly=True)
        fd_case("unsealed", seals=0, refusal=True)
        fd_case("missing-write-seal", seals=7, refusal=True)
        fd_case("extra-seal", seals=31, refusal=True)
        fd_case("mode-0644", mode=0o644, refusal=True)
        fd_case("empty", raw=b"", refusal=True)
        fd_case("over-eight-mib", raw=b" " * (8388608 + 1), refusal=True)
        fd_case("wrong-digest", digest=("1" if config_sha[0] != "1" else "0") + config_sha[1:], refusal=True)
        fd_case("malformed-json", raw=b"{", digest=pin(b"{")["sha256"], refusal=True)
        fd_case("leading-zero", argument=lambda fd: "fd:0" + str(fd), refusal=True)
        fd_case("trailing-character", argument=lambda fd: "fd:" + str(fd) + "x", refusal=True)
        fd_case("descriptor-overflow", argument=lambda fd: "fd:2147483648", refusal=True)
        for number in (0, 1, 2, 2147483647):
            run("forbidden-or-closed-fd-" + str(number), service, "fd:" + str(number), refusal=True)
        regular = os.open(config, os.O_RDONLY | os.O_CLOEXEC)
        try:
            run("ordinary-file-descriptor", service, "fd:" + str(regular), fds=(regular,), refusal=True)
        finally:
            os.close(regular)
        # Explicitly prove the selected bytes survive a later path mutation.
        detached = output / "changed-path.json"
        detached.write_bytes(config_raw)
        detached.chmod(0o600)
        fd = memfd(detached.read_bytes())
        try:
            detached.write_bytes(b"{\"changed_after_capture\":true}\n")
            run("path-changed-after-sealed-capture", service, "fd:" + str(fd), fds=(fd,))
            run("changed-path-original-sha-refused", service, str(detached), refusal=True)
        finally:
            os.close(fd)
        report["inputs_after"] = {name: pin(path.read_bytes()) for name, path in paths.items()}
        require(report["inputs_after"] == report["inputs_before"], "startup inputs changed during controls")
        require(all((manifest.parent / name).read_bytes() == raw for name, raw in role_bytes.items()),
                "complete controller changed during startup controls")
        report.update(passed=True, source_stable=True, complete_original_responses_equal=True,
                      native_cases=len(report["cases"]))
        return report
    finally:
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("service", "original-service", "component", "config", "manifest", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = observe(args.service.resolve(strict=True), args.original_service.resolve(strict=True),
                     args.component.resolve(strict=True), args.config.resolve(strict=True),
                     args.manifest.resolve(strict=True), args.output.resolve())
    print(json.dumps({name: report[name] for name in ("passed", "scope", "native_cases")}, sort_keys=True))


if __name__ == "__main__":
    main()
