#!/usr/bin/env python3
"""Fresh host SMT plus one explicit sealed Android static-function invocation.

The operator host proves the finite Core/object/final-function relation. The
Android child supplies the actual complete RX mapping and waits for the same
nonce-bound request before executing. This is not the x86 same-child release
gate and does not enable any Agent execution/adoption profile.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import stat
import sys
import time

STARTED = time.monotonic()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta import hia_arm64_static_execution as owner
from hepta.clang_capture import run_bounded
from tools.qualify_hia_android_arm64_scalar import complete_source_snapshot, pinned_tools, require_shell_v2_feature
from tools.qualify_hia_macos_arm64_scalar import canonical, file_hash

WHOLE_SECONDS, CLEANUP_RESERVE_SECONDS = 240, 45
SUBJECT_SCHEMA = "hepta.hia.android-arm64-static-execution-subject.v1"
LIMITS = {"source": 1024 * 1024, "object": 4 * 1024 * 1024,
          "final_image": owner.MAX_FINAL_BYTES, "cases": 128 * 1024}
require = owner.require


def capture_file(path, limit):
    path = Path(path)
    require(path.is_absolute(), "absolute source-bound member path required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 < before.st_size <= limit, "bounded ordinary single-link input required")
    raw, hashed = owner.original.capture_regular(path, limit,
        owner.original.Budget(owner.PROOF_TIMEOUT_MS), retain=True)
    def physical(row):
        return {"device": row.st_dev, "inode": row.st_ino, "mode": row.st_mode,
                "links": row.st_nlink, "bytes": row.st_size,
                "mtime_ns": row.st_mtime_ns, "ctime_ns": row.st_ctime_ns}
    require(physical(before) == physical(path.lstat()), "input path changed during capture")
    return raw, {"path": str(path), **hashed, "physical": physical(before)}


def capture_subject(manifest_path, expected):
    """Original bytes/physical custody; no supplied proof authorizes execution."""
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected),
            "exact subject manifest SHA256 required")
    raw, binding = capture_file(manifest_path, 65536)
    require(sha256(raw).hexdigest() == expected, "original subject manifest changed")
    document = json.loads(raw)
    require(type(document) is dict and set(document) == {"schema", "profile", "target", *LIMITS}
            and document["schema"] == SUBJECT_SCHEMA and document["profile"] == owner.PROFILE
            and document["target"] == owner.TARGET, "one explicit static Android subject required")
    data, records = {}, {"manifest": binding}
    for name, limit in LIMITS.items():
        row = document[name]
        require(type(row) is dict and set(row) == {"path", "sha256"}
                and type(row["path"]) is str and Path(row["path"]).is_absolute()
                and type(row["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]),
                "bounded ordinary exact subject member required")
        member, record = capture_file(Path(row["path"]), limit)
        require(record["sha256"] == row["sha256"], "subject member SHA256 differs: " + name)
        data[name], records[name] = member, record
    cases = json.loads(data["cases"])
    # Data-only preflight. The execution owner takes a different fresh private
    # nonce and accepts neither this value nor any retained validation record.
    owner.request_bytes(data["source"], data["object"], data["final_image"], cases, nonce=b"\x01" * 32)
    return data, cases, records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("source-manifest", "tool-device-manifest", "subject-manifest", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    for flag in ("source-tree", "subject-manifest-sha256", "device-directory"):
        parser.add_argument("--" + flag, required=True)
    args = parser.parse_args(argv)
    require(sys.platform == "linux" and platform.machine() == "x86_64" and sys.dont_write_bytecode,
            "original Linux x86-64 Python -B operator required")
    require(re.fullmatch(r"/data/local/tmp/hia-static-final-[a-z0-9-]{16,64}", args.device_directory),
            "one private task-owned device directory required")
    out = args.output.resolve()
    require(not out.is_relative_to(ROOT), "evidence must remain outside exact source")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    deadline = STARTED + WHOLE_SECONDS
    report = {"schema": "hepta.hia.android-arm64-static-execution-qualification.v1",
        "status": "HOLD", "profile": owner.PROFILE, "target": owner.TARGET,
        "source_root": str(ROOT), "source_tree": args.source_tree, "python": sys.version,
        "whole_timeout_seconds": WHOLE_SECONDS, "cleanup_reserved_within_whole_seconds": CLEANUP_RESERVE_SECONDS,
        "owner_wall_seconds": owner.WALL_SECONDS, "owner_cpu_seconds": owner.CPU_SECONDS,
        "owner_cleanup_seconds": owner.CLEANUP_SECONDS, "proof_timeout_ms": owner.PROOF_TIMEOUT_MS,
        "proof_execution_location": "operator-host Python/Z3",
        "native_execution_location": "explicit Android freestanding child",
        "same_child_x86_release_profile": False, "whole_language_safety_proved": False,
        "elf_startup_executed": False, "pie_or_macho_qualified": False,
        "mcp_arm_execution_enabled": False, "serialized_evidence_is_authority": False,
        "physical_device_qualified": False, "native_requests": 0, "native_calls": 0,
        "device_directory": args.device_directory, "device_directory_created": False,
        "device_directory_creation_unknown": False, "device_cleanup_confirmed": False,
        "device_execution_terminal_observed": False, "commands": []}
    def save():
        report["wall_seconds"] = time.monotonic() - STARTED
        (out / "summary.json").write_bytes(canonical(report))
    def remaining():
        value = deadline - time.monotonic()
        require(value > 0, "original whole qualification deadline expired")
        return value
    def capture(label, command, timeout, *, private=False, cleanup=False):
        effective = min(timeout, remaining() - (0 if cleanup else CLEANUP_RESERVE_SECONDS) - owner.CLEANUP_SECONDS)
        require(effective > 0, "original command and cleanup budget exhausted")
        row = {"label": label, "argv": command, "declared_timeout_seconds": timeout,
               "effective_timeout_seconds": effective, "status": "STARTED"}
        report["commands"].append(row); save()
        started, stdout, stderr = time.monotonic(), b"", b""
        try:
            result = run_bounded(command, cwd=out, timeout=effective,
                stdout_limit=1024 * 1024, stderr_limit=65536)
            stdout = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            stderr = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, status="COMPLETED")
            require(result.returncode == 0 and time.monotonic() - started <= effective,
                    "original command rejected or expired: " + label)
            remaining()
            return result.stdout
        except BaseException as exc:
            cap = getattr(exc, "capture", None)
            if cap is not None:
                stdout, stderr = cap.stdout, cap.stderr
                row["returncode"] = cap.returncode
            row.update(status="REJECTED", error=type(exc).__name__ + ": " + str(exc))
            raise
        finally:
            for name, raw in (("stdout", stdout), ("stderr", stderr)):
                retained = b"[device identity bytes deliberately omitted]\n" if private else raw
                (out / (label + "." + name)).write_bytes(retained)
                row[name + "_sha256"] = sha256(raw).hexdigest()
                row[name + "_bytes"] = len(raw)
                row[name + "_retained_sha256"] = sha256(retained).hexdigest()
            row["seconds"] = time.monotonic() - started; save()
    target = args.device_directory + "/owner.elf"
    try:
        source_raw, source_record = capture_file(args.source_manifest.resolve(), 2 * 1024 * 1024)
        tool_raw, tool_record = capture_file(args.tool_device_manifest.resolve(), 128 * 1024)
        manifest, tool_manifest = json.loads(source_raw), json.loads(tool_raw)
        require(all(name in manifest for name in owner.SOURCE_FILES), "complete new owner source closure required")
        before = complete_source_snapshot(ROOT, manifest, args.source_tree, deadline - CLEANUP_RESERVE_SECONDS)
        report["source_before"] = before
        report["input_manifests_before"] = {"source": source_record, "tools": tool_record}
        data, cases, inputs = capture_subject(args.subject_manifest.resolve(), args.subject_manifest_sha256)
        report["subject_before"] = inputs
        for name, raw in data.items():
            (out / ("input-" + name + ".bin")).write_bytes(raw)
        report["tools_before"] = pinned_tools(tool_manifest)
        tools = report["tools_before"]
        clang, linker = (tools[name]["invocation_path"] for name in ("clang", "linker"))
        adb = tools["adb"]["resolved_binary"]
        expected_device = tool_manifest["device"]
        transport = expected_device["transport_id"]
        require(type(transport) is int and 0 < transport <= 0x7fffffff, "explicit device transport required")
        adb_device = [adb, "-t", str(transport)]
        def device_binding(phase, *, cleanup=False):
            raw = capture("device-" + phase + "-list", [adb, "devices", "-l"], 5, private=True, cleanup=cleanup)
            online = [line.split() for line in raw.splitlines() if len(line.split()) >= 2 and line.split()[1] == "device"]
            require(len(online) == 1 and "transport_id:" + str(transport) in online[0],
                    "same unique pre-observed online device")
            boot = capture("device-" + phase + "-boot", adb_device +
                ["shell", "cat", "/proc/sys/kernel/random/boot_id"], 5, private=True, cleanup=cleanup).strip()
            build = capture("device-" + phase + "-build", adb_device +
                ["shell", "getprop", "ro.build.fingerprint"], 5, private=True, cleanup=cleanup).strip()
            digest = sha256((online[0][0] + "\0" + boot + "\0" + build).encode()).hexdigest()
            require(digest == expected_device["binding_sha256"], "original device/boot/build differs")
            return {"transport_id": transport, "binding_sha256": digest, "serial_exposed": False,
                    "properties": expected_device["properties"]}
        report["device_before"] = device_binding("before")
        report["device_features"] = require_shell_v2_feature(capture("device-features", adb_device + ["features"], 5))
        report["clang_version"] = capture("clang-version", [clang, "--version"], 5)
        report["linker_version"] = capture("linker-version", [linker, "--version"], 5)
        copied = {}
        for name in ("android_arm64_static_execution_owner.c", "android_arm64_static_execution_owner.S",
                     "android_arm64_static_execution_owner.ld", "hia_arm64_static_execution_wire.h"):
            raw = (ROOT / "tools" / name).read_bytes()
            (out / name).write_bytes(raw); copied[name] = sha256(raw).hexdigest()
        cflags = ["--target=aarch64-linux-gnu", "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding",
            "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie",
            "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror", "-std=c11"]
        capture("compile-owner", [clang, *cflags, "-c", "android_arm64_static_execution_owner.c", "-o", "owner-c.o"], 35)
        capture("assemble-owner", [clang, "--target=aarch64-linux-gnu", "-c",
                                  "android_arm64_static_execution_owner.S", "-o", "owner-s.o"], 35)
        executable = out / "owner.elf"
        capture("link-owner", [linker, "-m", "aarch64linux", "-static", "-z", "noexecstack", "-z", "max-page-size=65536",
            "-T", "android_arm64_static_execution_owner.ld", "owner-c.o", "owner-s.o", "-o", str(executable)], 45)
        artifacts = {name: file_hash(out / name) for name in (*copied, "owner-c.o", "owner-s.o", "owner.elf")}
        report["artifacts_before"] = artifacts
        report["device_directory_creation_unknown"] = True; save()
        capture("device-mkdir", adb_device + ["shell", "mkdir", "-m", "700", args.device_directory], 5)
        report["device_directory_created"] = True
        report["device_directory_creation_unknown"] = False; save()
        capture("device-push", adb_device + ["push", str(executable), target], 15)
        capture("device-chmod", adb_device + ["shell", "chmod", "500", target], 5)
        def device_artifact(phase):
            row = capture("device-" + phase + "-sha256", adb_device + ["shell", "sha256sum", target], 5).split()
            require(row == [artifacts["owner.elf"], target], "whole device owner binary differs")
            raw = capture("device-" + phase + "-stat", adb_device +
                ["shell", "stat", "-c", "%d:%i:%f:%h:%s:%u:%g:%Y:%Z", target], 5).strip()
            fields = raw.split(":")
            require(len(fields) == 9 and all(re.fullmatch(r"[0-9a-f]+", value) for value in fields),
                    "complete ordinary owner physical identity required")
            values = [int(value, 16 if index == 2 else 10) for index, value in enumerate(fields)]
            require(values[1] > 0 and values[2] == 0o100500 and values[3] == 1
                    and values[4] == executable.stat().st_size, "ordinary private device owner mode/extent differs")
            return {"sha256": row[0], "physical": values}
        report["device_artifact_before"] = device_artifact("before")
        require(remaining() >= owner.WALL_SECONDS + owner.CLEANUP_SECONDS + CLEANUP_RESERVE_SECONDS,
                "original owner plus cleanup must fit the unchanged whole deadline")
        report["native_requests"] = 1; report["native_calls"] = None; save()
        exchange = owner._run_owned_adb(data["source"], data["object"], data["final_image"], cases,
            adb_device + ["shell", "-T", target], out / "exchange", expected_adb_sha256=tools["adb"]["sha256"])
        report["exchange"] = exchange
        require(exchange["status"] == "ORIGINAL_PROOF_AND_COMPLETE_LOADED_BYTES_OBSERVED"
                and exchange["go_sent"] is True and exchange["remote_terminal_observed"] is True
                and exchange["cleanup"]["leader_reaped"] is True, "original fresh-proof/nonce/sealed owner rejected")
        report["native_calls"] = exchange["native_calls"]
        report["device_execution_terminal_observed"] = True
        report["device_artifact_after"] = device_artifact("after")
        require(report["device_artifact_before"] == report["device_artifact_after"],
                "actual device owner file identity changed")
        report["status"] = "OBSERVATIONS_COMPLETE"
    except BaseException as exc:
        report.update(status="HOLD", error=type(exc).__name__ + ": " + str(exc))
    finally:
        if report["device_directory_created"]:
            try:
                report["device_after"] = device_binding("cleanup", cleanup=True)
                capture("device-remove-own-file", adb_device + ["shell", "rm", "-f", target], 5, cleanup=True)
                capture("device-remove-own-directory", adb_device + ["shell", "rmdir", args.device_directory], 5, cleanup=True)
                report["device_cleanup_confirmed"] = True
            except BaseException as exc:
                report.update(status="HOLD", cleanup_error=type(exc).__name__ + ": " + str(exc))
        if report["status"] == "OBSERVATIONS_COMPLETE":
            try:
                after = complete_source_snapshot(ROOT, manifest, args.source_tree, deadline)
                data_after, cases_after, inputs_after = capture_subject(args.subject_manifest.resolve(), args.subject_manifest_sha256)
                report["source_after"], report["subject_after"] = after, inputs_after
                report["tools_after"] = pinned_tools(tool_manifest)
                report["artifacts_after"] = {name: file_hash(out / name) for name in artifacts}
                source_raw_after, source_record_after = capture_file(args.source_manifest.resolve(), 2 * 1024 * 1024)
                tool_raw_after, tool_record_after = capture_file(args.tool_device_manifest.resolve(), 128 * 1024)
                require(before == after and data == data_after and cases == cases_after and inputs == inputs_after,
                        "full source or original subject bytes/physical custody changed")
                require(report["tools_before"] == report["tools_after"] and report["artifacts_before"] == report["artifacts_after"]
                        and source_raw == source_raw_after and tool_raw == tool_raw_after
                        and source_record == source_record_after and tool_record == tool_record_after,
                        "source manifests, tools or complete observer changed")
                require(report["device_cleanup_confirmed"] is True, "own-device cleanup must be confirmed")
                remaining()
                report.update(status="PASS", physical_device_qualified=True,
                              complete_loaded_rx_observed=True, full_source_stable=True)
            except BaseException as exc:
                report.update(status="HOLD", error=type(exc).__name__ + ": " + str(exc))
        save()
    print(json.dumps({"status": report["status"], "summary": str(out / "summary.json"),
                      "native_calls": report["native_calls"], "wall_seconds": report["wall_seconds"],
                      "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
