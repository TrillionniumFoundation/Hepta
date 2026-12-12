#!/usr/bin/env python3
"""One bounded twelve-program Android scalar XOR v2 CPU qualification.

Original eleven programs use v1 and retained whole-object hashes. The exact
fresh-Agent program adds 256 u8 cases through the explicit v2 producer.
No selfhost, MCP, whole-language or backend-refinement authority is implied.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sys
import time

MODULE_STARTED = time.monotonic()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.qualify_hia_macos_arm64_scalar import canonical, file_hash, _fixture_include
from tools.qualify_hia_android_arm64_scalar import (
    require, complete_source_snapshot, elf_function, validate_android_observer,
    pinned_tools, require_shell_v2_feature,
)
from tools.hia_arm64_scalar_xor_v2_fixtures import (
    FRESH_NAME, TOTAL_PROGRAMS, TOTAL_CASES, fixtures, fixture_files,
    qualification_scope, legacy_object_identities,
)

WHOLE_SECONDS = 240
CLEANUP_RESERVE_SECONDS = 45
SUPPORT = (
    "tools/qualify_hia_android_arm64_scalar.py",
    "tools/qualify_hia_android_arm64_scalar_xor_v2.py",
    "tools/qualify_hia_macos_arm64_scalar.py",
    "tools/hia_arm64_scalar_xor_v2_fixtures.py",
    "tools/android_arm64_scalar_observer.c",
    "tools/android_arm64_scalar_xor_v2_observer.c",
    "tools/android_arm64_scalar_observer.S",
    "tools/android_arm64_scalar_link.ld",
    "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta",
    "examples/hia_portable_scalar_xor_v2/android_v1_objects.json",
    "examples/hia_portable_scalar_xor_v2/provenance.json",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--tool-device-manifest", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device-directory", required=True)
    args = parser.parse_args(argv)
    args.output = args.output.resolve()
    args.fixtures = args.fixtures.resolve()
    require(sys.platform == "linux" and platform.machine() == "x86_64", "actual operator Linux x86-64 host")
    require(not args.output.is_relative_to(ROOT), "keep evidence outside the exact source tree")
    require(re.fullmatch(r"/data/local/tmp/hepta-hia-android-a6095-[a-z0-9-]{16,64}",
                         args.device_directory), "one explicit private device directory")
    args.output.mkdir(parents=True, exist_ok=False)
    started, deadline = MODULE_STARTED, MODULE_STARTED + WHOLE_SECONDS
    report = {
        "schema": "hepta.hia.android-arm64-scalar-xor-native-qualification.v2",
        "status": "STARTED", "mode": "android-arm64-scalar-xor-v2-object-hosted",
        "python": sys.version, "platform": platform.platform(), "source_root": str(ROOT),
        "whole_timeout_seconds": WHOLE_SECONDS, "command_cleanup_timeout_seconds": 3,
        "cleanup_reserved_within_whole_seconds": CLEANUP_RESERVE_SECONDS,
        "whole_deadline_includes": ["source", "fixtures", "device_identity", "build", "execution", "collection", "cleanup"],
        "device_directory": args.device_directory, "device_directory_created": False,
        "device_directory_creation_unknown": False, "device_cleanup_confirmed": False,
        "device_cleanup_scope": "known-created file and directory only; remote process retirement not inferred",
        "device_execution_terminal_observed": False, "native_requests": 0, "native_invocations": 0, "commands": [],
        "self_hosted": False, "mcp_producer": False, "refinement_proof": False,
        "whole_release_qualified": False, "benchmark": False,
        "bionic_jni_or_app_delivery_qualified": False,
        "loaded_mapping_permissions_observed": False, "detached_descendant_containment": False,
        "workload_scope": qualification_scope(),
    }

    def save():
        report["wall_seconds"] = time.monotonic() - started
        (args.output / "summary.json").write_bytes(canonical(report))

    def remaining():
        available = deadline - time.monotonic()
        require(available > 0, "original whole qualification deadline expired")
        return available

    def capture(label, command, timeout, *, private=False, cleanup=False):
        # The capture primitive has its existing three-second reap budget. It
        # is reserved inside this job's one original deadline, never added to it.
        reserve = 0 if cleanup else CLEANUP_RESERVE_SECONDS
        effective = min(timeout, remaining() - reserve - 3)
        require(effective > 0, "no original whole budget remains for command and cleanup")
        row = {"label": label, "argv": command, "declared_timeout_seconds": timeout,
               "effective_timeout_seconds": effective, "status": "STARTED",
               "identity_output_omitted": private, "cleanup_phase": cleanup}
        report["commands"].append(row)
        save()
        command_started, out, err = time.monotonic(), b"", b""
        try:
            result = run_bounded(command, cwd=args.output, timeout=effective,
                                 stdout_limit=1024 * 1024, stderr_limit=65536)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, stdout_total_bytes=len(out),
                       stderr_total_bytes=len(err), status="COMPLETED")
            require(time.monotonic() - command_started <= effective,
                    "command returned after its original wall budget: " + label)
            remaining()
            require(result.returncode == 0, "command failed: " + label)
            return result.stdout
        except BaseException as error:
            failure = getattr(error, "capture", None)
            if failure is not None:
                out, err = failure.stdout, failure.stderr
                row.update(returncode=failure.returncode,
                           stdout_total_bytes=failure.stdout_total_bytes,
                           stderr_total_bytes=failure.stderr_total_bytes)
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic() - command_started
            for stream, raw in (("stdout", out), ("stderr", err)):
                retained = b"[device identity bytes deliberately omitted]\n" if private else raw
                (args.output / (label + "." + stream)).write_bytes(retained)
                row[stream + "_original_prefix_sha256"] = sha256(raw).hexdigest()
                row[stream + "_original_prefix_bytes"] = len(raw)
                row[stream + "_retained_sha256"] = sha256(retained).hexdigest()
                row[stream + "_retained_bytes"] = len(retained)
            save()

    save()
    try:
        source_manifest_raw = args.source_manifest.read_bytes()
        tool_manifest_raw = args.tool_device_manifest.read_bytes()
        source_manifest = json.loads(source_manifest_raw)
        require(all(path in source_manifest for path in SUPPORT), "complete v2 qualifier and fixture source closure")
        tool_manifest = json.loads(tool_manifest_raw)
        before = complete_source_snapshot(ROOT, source_manifest, args.source_tree,
                                          deadline - CLEANUP_RESERVE_SECONDS)
        report.update(source_before=before, source_manifest_sha256=sha256(source_manifest_raw).hexdigest(),
                      tool_device_manifest_sha256=sha256(tool_manifest_raw).hexdigest(),
                      observer_source_before={p: file_hash(ROOT / p) for p in SUPPORT})
        from hepta.clang_capture import run_bounded
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_android_arm64_scalar import (
            PROFILE as V1_PROFILE, XOR_V2_PROFILE,
            build_android_arm64_scalar_object as build_v1, emit_android_arm64_scalar_object as emit_v1,
            build_android_arm64_scalar_xor_v2_object as build_v2,
            emit_android_arm64_scalar_xor_v2_object as emit_v2,
        )
        require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
                        for k, v in os.environ.items()), "explicit hosted producer selection only")
        frozen = fixture_files()
        require(set(p.name for p in args.fixtures.iterdir()) == set(frozen), "exact shared fixture inventory")
        for name, raw in frozen.items():
            require((args.fixtures / name).read_bytes() == raw, "unchanged portable Core/case bytes")
        report["fixture_sha256"] = {name: sha256(raw).hexdigest() for name, raw in frozen.items()}
        report["tools_before"] = pinned_tools(tool_manifest)
        report["tools_binary_hash_scope"] = tool_manifest["tools_binary_hash_scope"]
        clang, linker, adb = (report["tools_before"][name]["invocation_path"]
                              for name in ("clang", "linker", "adb"))
        expected_device = tool_manifest["device"]
        transport = expected_device["transport_id"]
        require(type(transport) is int and transport > 0, "explicit pre-observed device transport")
        adb_device = [adb, "-t", str(transport)]

        def device_binding(phase, *, cleanup=False):
            raw = capture("device-" + phase + "-list", [adb, "devices", "-l"], 5, private=True, cleanup=cleanup)
            online = [line.split() for line in raw.splitlines() if len(line.split()) >= 2
                      and line.split()[1] == "device"]
            require(len(online) == 1 and "transport_id:" + str(transport) in online[0],
                    "same unique pre-observed online device")
            boot = capture("device-" + phase + "-boot", adb_device +
                           ["shell", "cat", "/proc/sys/kernel/random/boot_id"], 5, private=True, cleanup=cleanup).strip()
            fingerprint = capture("device-" + phase + "-build", adb_device +
                                  ["shell", "getprop", "ro.build.fingerprint"], 5, private=True, cleanup=cleanup).strip()
            digest = sha256((online[0][0] + "\0" + boot + "\0" + fingerprint).encode()).hexdigest()
            require(digest == expected_device["binding_sha256"], "exact device boot/build binding")
            return {"binding_sha256": digest, "transport_id": transport, "serial_exposed": False,
                    "properties": expected_device["properties"]}

        report["device_before"] = device_binding("before")
        features = require_shell_v2_feature(capture("device-features", adb_device + ["features"], 5))
        report["device_features"] = features
        report["device_shell_v2_confirmed"] = True
        report["clang_version"] = capture("clang-version", [clang, "--version"], 5)
        report["linker_version"] = capture("linker-version", [linker, "--version"], 5)
        workload, texts, artifacts = fixtures(), [], {}
        require(len(workload) == TOTAL_PROGRAMS
                and sum(len(row["cases"]) for row in workload) == TOTAL_CASES,
                "fixed twelve-program 1124-case workload")
        original_objects = legacy_object_identities("android")
        report["legacy_object_bytes_checked"] = []
        report["builds"] = []
        for fixture in workload:
            remaining()
            raw = (args.fixtures / (fixture["name"] + ".core.json")).read_bytes()
            checked = verify_program(raw)
            for case in fixture["cases"]:
                result = execute_program(checked, fixture["name"], case["arguments"], max_steps=128)
                require(result["status"] == "returned" and result["values"] == [case["expected"]],
                        "independent current Core execution differs from modular reference")
            legacy = fixture["name"] != FRESH_NAME
            emit = emit_v1 if legacy else emit_v2
            build = build_v1 if legacy else build_v2
            selected_profile = V1_PROFILE if legacy else XOR_V2_PROFILE
            image = emit(checked)
            path = args.output / (fixture["name"] + ".o")
            built = build(raw, path)
            require(image.profile == selected_profile and built["profile"] == selected_profile,
                    "exact separate v1 or v2 producer profile")
            if legacy:
                expected = original_objects[path.name]
                require(len(image.object_bytes) == expected["bytes"]
                        and file_hash(path) == expected["sha256"],
                        "original whole v1 Android object bytes")
                report["legacy_object_bytes_checked"].append(path.name)
            require(path.read_bytes() == image.object_bytes, "public builder equals direct emitter")
            require(elf_function(image.object_bytes, fixture["name"], len(image.text_bytes)) == image.text_bytes,
                    "exact whole object function bytes")
            report["builds"].append(built)
            texts.append(image.text_bytes)
            artifacts[path.name] = file_hash(path)
        (args.output / "fixture.inc").write_text(_fixture_include(workload, texts))
        for source, destination in (("tools/android_arm64_scalar_xor_v2_observer.c", "observer.c"),
                                    ("tools/android_arm64_scalar_observer.S", "observer.S"),
                                    ("tools/android_arm64_scalar_link.ld", "link.ld")):
            (args.output / destination).write_bytes((ROOT / source).read_bytes())
        cflags = ["--target=aarch64-linux-gnu", "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding",
                  "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie",
                  "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-O2", "-Wall", "-Wextra",
                  "-Werror", "-std=c11"]
        capture("compile-c", [clang, *cflags, "-c", "observer.c", "-o", "observer-c.o"], 35)
        capture("compile-assembly", [clang, "--target=aarch64-linux-gnu", "-c", "observer.S",
                                      "-o", "observer-s.o"], 35)
        executable = args.output / "observer.elf"
        capture("link", [linker, "-m", "aarch64linux", "-static", "-z", "noexecstack",
                         "-z", "max-page-size=65536", "-T", "link.ld", "observer-c.o", "observer-s.o",
                         *artifacts, "-o", str(executable)], 45)
        final = executable.read_bytes()
        for fixture, text in zip(workload, texts):
            require(elf_function(final, fixture["name"], len(text), executable=True) == text,
                    "final executable preserves exact whole HIA function bytes")
        for name in ("fixture.inc", "observer.c", "observer.S", "link.ld", "observer-c.o", "observer-s.o", "observer.elf"):
            artifacts[name] = file_hash(args.output / name)
        report["artifacts_before"] = artifacts
        report["object_to_executable_text_equal"] = True
        report["declared_elf_segments_checked"] = True
        target = args.device_directory + "/observer.elf"
        report["device_directory_creation_unknown"] = True
        capture("device-mkdir", adb_device + ["shell", "mkdir", "-m", "700", args.device_directory], 5)
        report["device_directory_created"] = True
        report["device_directory_creation_unknown"] = False
        save()
        capture("device-push", adb_device + ["push", str(executable), target], 15)
        capture("device-chmod", adb_device + ["shell", "chmod", "700", target], 5)

        def device_artifact(phase):
            row = capture("device-" + phase + "-sha256", adb_device + ["shell", "sha256sum", target], 5).split()
            require(row == [artifacts["observer.elf"], target], "exact full executable bytes on device")
            return row[0]

        report["device_artifact_before"] = device_artifact("before")
        require(len(report["legacy_object_bytes_checked"]) == 11, "all legacy object bytes checked")
        report["native_requests"] = 1
        report["native_invocations"] = None
        report["native_transport"] = "adb shell -T; shell-v2 remote exit status, no PTY"
        report["observer_own_resource_limits"] = {
            "cpu_seconds": 10, "stack_bytes": 8388608, "core_bytes": 0,
            "wall_alarm_seconds": 20, "set_and_readback_required": True,
        }
        save()
        output = capture("native", adb_device + ["shell", "-T", target], 20)
        report["native_invocations"] = 1
        report["device_execution_terminal_observed"] = True
        report["observation"] = validate_android_observer(output, workload, texts)
        require(report["observation"]["programs"] == TOTAL_PROGRAMS
                and report["observation"]["cases"] == TOTAL_CASES,
                "complete fixed v2 observation denominator")
        report["device_artifact_after"] = device_artifact("after")
        report["status"] = "OBSERVATIONS_COMPLETE"
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
    finally:
        if report["device_directory_created"]:
            report["cleanup_status"] = "STARTED"
            try:
                report["device_after"] = device_binding("cleanup", cleanup=True)
                capture("device-remove-own-file", adb_device + ["shell", "rm", "-f", target], 5, cleanup=True)
                capture("device-remove-own-directory", adb_device + ["shell", "rmdir", args.device_directory], 5, cleanup=True)
                report.update(device_cleanup_confirmed=True, cleanup_status="CONFIRMED")
            except BaseException as cleanup_error:
                report["cleanup_status"] = "NOT_CONFIRMED"
                report["cleanup_error"] = type(cleanup_error).__name__ + ": " + str(cleanup_error)
                if report["status"] == "OBSERVATIONS_COMPLETE":
                    report.update(status="FAIL", error="own-directory cleanup was not confirmed")
        else:
            report["cleanup_status"] = "NOT_OWNED_CREATION_UNKNOWN" if report["device_directory_creation_unknown"] else "NOT_CREATED"
        if report["status"] == "OBSERVATIONS_COMPLETE":
            try:
                after = complete_source_snapshot(ROOT, source_manifest, args.source_tree, deadline)
                report["source_after"] = after
                report["observer_source_after"] = {p: file_hash(ROOT / p) for p in SUPPORT}
                report["artifacts_after"] = {name: file_hash(args.output / name) for name in artifacts}
                report["tools_after"] = pinned_tools(tool_manifest)
                require(before == after and report["observer_source_before"] == report["observer_source_after"],
                        "full source and observer identities remain stable")
                require(report["artifacts_before"] == report["artifacts_after"]
                        and report["tools_before"] == report["tools_after"], "exact artifacts and selected tool binaries remain stable")
                require(args.source_manifest.read_bytes() == source_manifest_raw
                        and args.tool_device_manifest.read_bytes() == tool_manifest_raw, "frozen input manifest bytes remain stable")
                require(set(p.name for p in args.fixtures.iterdir()) == set(frozen)
                        and all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()),
                        "same complete portable fixture bytes remain stable")
                remaining()
                report.update(status="PASS", source_files_stable=True, fixtures_stable=True,
                              device_identity_stable=True, source_tests_executed=0)
            except BaseException as identity_error:
                report.update(status="FAIL", error=type(identity_error).__name__ + ": " + str(identity_error))
        save()
    print(json.dumps({"status": report["status"], "summary": str(args.output / "summary.json"),
                      "native_invocations": report["native_invocations"], "wall_seconds": report["wall_seconds"],
                      "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
