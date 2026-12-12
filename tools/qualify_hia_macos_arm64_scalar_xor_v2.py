#!/usr/bin/env python3
"""Explicit twelve-program macOS scalar XOR v2 qualification.

Original eleven programs use the v1 producer and retained whole-object hashes.
Only the exact fresh-Agent program uses the v2 producer. The original qualifier
and its command-line interface remain unchanged.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.qualify_hia_macos_arm64_scalar import (
    require, canonical, file_hash, source_snapshot, macho_function,
    _fixture_include, validate_observer,
)
from tools.hia_arm64_scalar_xor_v2_fixtures import (
    FRESH_NAME, TOTAL_PROGRAMS, TOTAL_CASES, fixtures, fixture_files,
    qualification_scope, legacy_object_identities,
)

MODES = ("macos-arm64-scalar-xor-v2-object-hosted",)
SUPPORT = (
    "tools/qualify_hia_macos_arm64_scalar.py",
    "tools/qualify_hia_macos_arm64_scalar_xor_v2.py",
    "tools/hia_arm64_scalar_xor_v2_fixtures.py",
    "tools/macos_arm64_scalar_observer.c",
    "tools/macos_arm64_scalar_xor_v2_observer.c",
    "tools/macos_arm64_scalar_observer.S",
    "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta",
    "examples/hia_portable_scalar_xor_v2/macos_v1_objects.json",
    "examples/hia_portable_scalar_xor_v2/provenance.json",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-fixtures", type=Path)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--source-manifest", type=Path)
    args = parser.parse_args(argv)
    if args.prepare_fixtures is not None:
        require(not any((args.mode, args.fixtures, args.output, args.source_manifest)), "prepare-only arguments")
        args.prepare_fixtures.mkdir(parents=True, exist_ok=False)
        for name, payload in fixture_files().items():
            (args.prepare_fixtures / name).write_bytes(payload)
        return 0
    require(all((args.mode, args.fixtures, args.output, args.source_manifest)), "explicit qualification arguments")
    # macOS /tmp and /var are system symlinks. Resolve the caller's evidence
    # directory once; the production API still requires an ordinary parent.
    args.output = args.output.resolve()
    args.fixtures = args.fixtures.resolve()
    mac = True
    require(sys.platform == "darwin" and platform.machine() == "arm64", "actual matching native host")
    source = args.source_root.resolve()
    require(source == ROOT.resolve(), "qualifier and producers share the exact pinned source root")
    require(not args.output.resolve().is_relative_to(source), "keep evidence outside source tree")
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.macos-arm64-scalar-xor-native-qualification.v2",
              "status": "STARTED", "mode": args.mode, "python": sys.version,
              "platform": platform.platform(), "source_root": str(source), "commands": [],
              "self_hosted": False, "refinement_proof": False, "whole_release_qualified": False,
              "benchmark": False, "detached_descendant_containment": False,
              "native_requests": 0, "native_invocations": 0,
              "workload_scope": qualification_scope()}
    def save():
        (args.output / "summary.json").write_bytes(canonical(report))
    def capture(label, command, timeout):
        row = {"label": label, "argv": command, "timeout_seconds": timeout, "status": "STARTED"}
        report["commands"].append(row); save()
        started = time.monotonic()
        try:
            result = run_bounded(command, cwd=args.output, timeout=timeout,
                                 stdout_limit=1024 * 1024, stderr_limit=1024 * 1024)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, status="COMPLETED")
        except BaseException as error:
            failure = getattr(error, "capture", None)
            out = failure.stdout if failure is not None else b""
            err = failure.stderr if failure is not None else b""
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       returncode=failure.returncode if failure is not None else None,
                       stdout_total_bytes=failure.stdout_total_bytes if failure is not None else None,
                       stderr_total_bytes=failure.stderr_total_bytes if failure is not None else None,
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic() - started
            for stream, raw in (("stdout", out), ("stderr", err)):
                (args.output / (label + "." + stream)).write_bytes(raw)
                row[stream + "_sha256"] = sha256(raw).hexdigest()
                row[stream + "_retained_bytes"] = len(raw)
            save()
        require(row["wall_seconds"] <= timeout, "command returned after its original wall budget")
        require(result.returncode == 0, "native command failed: " + label)
        return result.stdout
    try:
        source_manifest = json.loads(args.source_manifest.read_bytes())
        require(all(path in source_manifest for path in SUPPORT), "complete v2 qualifier and fixture source closure")
        before = source_snapshot(source, source_manifest)
        report["source_before"] = before
        support = {p: file_hash(ROOT / p) for p in SUPPORT}
        report["observer_source_before"] = support
        sys.path.insert(0, str(source))
        from hepta.clang_capture import run_bounded
        from hepta.hia_program import verify_program, execute_program
        from hepta.hia_arm64_scalar import (
            PROFILE as V1_PROFILE, XOR_V2_PROFILE,
            build_macos_arm64_scalar_object as build_v1, emit_macos_arm64_scalar_object as emit_v1,
            build_macos_arm64_scalar_xor_v2_object as build_v2,
            emit_macos_arm64_scalar_xor_v2_object as emit_v2,
        )
        require("hepta/hia_arm64_scalar.py" in source_manifest
                and "hepta/hia_machine_aarch64_macho.py" in source_manifest, "manifest binds hosted producers")
        require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
                        for k, v in os.environ.items()), "explicit hosted/reference selection only")
        frozen = fixture_files()
        require(set(p.name for p in args.fixtures.iterdir()) == set(frozen), "exact shared fixture inventory")
        for name, payload in frozen.items():
            require((args.fixtures / name).read_bytes() == payload, "exact frozen fixture bytes")
        report["fixture_sha256"] = {name: sha256(raw).hexdigest() for name, raw in frozen.items()}
        workload, texts, artifacts = fixtures(), [], {}
        require(len(workload) == TOTAL_PROGRAMS
                and sum(len(row["cases"]) for row in workload) == TOTAL_CASES,
                "fixed twelve-program 1124-case workload")
        original_objects = legacy_object_identities("macos")
        report["legacy_object_bytes_checked"] = []
        report["builds"] = []
        for fixture in workload:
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
                        "original whole v1 Mac object bytes")
                report["legacy_object_bytes_checked"].append(path.name)
            require(path.read_bytes() == image.object_bytes, "public builder matches direct emitter bytes")
            report["builds"].append(built)
            texts.append(image.text_bytes if mac else b"")
            artifacts[path.name] = file_hash(path)
            if mac:
                require(macho_function(path.read_bytes(), fixture["name"], len(image.text_bytes)) == image.text_bytes,
                        "exact object text extent")
        (args.output / "fixture.inc").write_text(_fixture_include(workload, texts))
        observer = args.output / "observer.c"
        observer.write_bytes((ROOT / "tools/macos_arm64_scalar_xor_v2_observer.c").read_bytes())
        assembly = args.output / "observer.S"
        assembly.write_bytes((ROOT / "tools/macos_arm64_scalar_observer.S").read_bytes())
        compiler = shutil.which("clang" if mac else "cc")
        require(compiler is not None, "ordinary pre-existing platform C compiler")
        compiler = str(Path(compiler).resolve())
        report["compiler_sha256"] = file_hash(compiler)
        capture("compiler-version", [compiler, "--version"], 10)
        executable = args.output / "observer"
        command = [compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
        if mac:
            command += ["-arch", "arm64", "-mmacosx-version-min=13.0", str(assembly)]
        command += [str(observer), *[str(args.output / name) for name in artifacts], "-o", str(executable)]
        capture("link-observer", command, 30)
        if mac:
            linked = executable.read_bytes()
            for fixture, code in zip(workload, texts):
                require(macho_function(linked, fixture["name"], len(code)) == code, "whole linked HIA text differs")
        artifacts.update({name: file_hash(args.output / name) for name in
                          ("fixture.inc", "observer.c", "observer.S", "observer")})
        report["artifact_before"] = artifacts
        require(len(report["legacy_object_bytes_checked"]) == 11, "all legacy object bytes checked")
        report["native_requests"] = 1
        report["native_invocations"] = None
        save()
        output = capture("native-observer", [str(executable)], 20)
        report["native_invocations"] = 1
        report["observation"] = validate_observer(output, workload, texts, mac)
        require(report["observation"]["programs"] == TOTAL_PROGRAMS
                and report["observation"]["cases"] == TOTAL_CASES,
                "complete fixed v2 observation denominator")
        report["source_after"] = source_snapshot(source, source_manifest)
        report["observer_source_after"] = {p: file_hash(ROOT / p) for p in support}
        report["artifact_after"] = {name: file_hash(args.output / name) for name in artifacts}
        require(report["source_after"] == before and report["observer_source_after"] == support
                and report["artifact_after"] == artifacts and file_hash(compiler) == report["compiler_sha256"],
                "source, observer, compiler or artifact changed")
        require(all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()),
                "shared fixture changed during qualification")
        report.update(status="PASS", source_files_stable=True,
                      mac_object_final_loaded_text_bound=mac,
                      linux_reference_functional_only=not mac,
                      proof_claim=False, whole_language_qualified=False)
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        save()
    print(json.dumps({key: report[key] for key in ("status", "mode", "observation")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
