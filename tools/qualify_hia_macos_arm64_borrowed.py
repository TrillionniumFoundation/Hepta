"""One bounded actual macOS ARM64 qualification of the separate borrowed ABI.

Original scalar profiles/observers remain unchanged. The whole 180-second
external envelope, 30-second link and 20-second target limits are retained.
No emulation, alternate producer, installation or retry is selected.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

STARTED = time.monotonic()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.clang_capture import run_bounded
from hepta.hia_arm64_borrowed import build_arm64_borrowed_object, emit_arm64_borrowed_object
from hepta.hia_program import verify_program
from tools.hia_arm64_borrowed_fixtures import canonical, fixtures, fixture_files, fixture_include
from tools.hia_arm64_borrowed_observation import validate_borrowed_observer
from tools.hia_platform_evidence import source_snapshot
from tools.qualify_hia_macos_arm64_scalar import file_hash, macho_function

TARGET = "arm64-apple-macos13"
WHOLE_SECONDS = 180
SUPPORT = ("tools/qualify_hia_macos_arm64_borrowed.py",
    "tools/hia_arm64_borrowed_fixtures.py", "tools/hia_arm64_borrowed_observation.py",
    "tools/hia_arm64_borrowed_observer.h", "tools/macos_arm64_borrowed_observer.c",
    "tools/macos_arm64_scalar_observer.S")


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MACOS_BORROWED_QUALIFICATION: " + message)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-fixtures", type=Path)
    parser.add_argument("--expected-commit")
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.prepare_fixtures is not None:
        require(not any((args.expected_commit, args.fixtures, args.output)), "prepare-only arguments")
        args.prepare_fixtures.mkdir(parents=True, exist_ok=False)
        for name, raw in fixture_files().items():
            (args.prepare_fixtures/name).write_bytes(raw)
        return 0
    require(args.expected_commit and args.fixtures and args.output, "exact source, fixtures and output")
    require(sys.dont_write_bytecode and sys.platform == "darwin"
            and platform.machine() == "arm64", "actual native macOS arm64 and Python -B")
    output, fixture_root = args.output.resolve(), args.fixtures.resolve()
    require(not output.is_relative_to(ROOT), "new external evidence directory")
    output.mkdir(parents=True, exist_ok=False)
    deadline = STARTED+WHOLE_SECONDS
    report = {"schema": "hepta.hia.macos-arm64-borrowed-native-qualification.v1",
        "status": "STARTED", "target": TARGET, "whole_timeout_seconds": WHOLE_SECONDS,
        "source_root": str(ROOT), "python": sys.version, "uname": platform.uname()._asdict(),
        "commands": [], "native_requests": 0, "native_invocations": 0,
        "emulator_fallback": False, "self_hosted": False, "benchmark": False,
        "mcp_producer": False, "whole_release_qualified": False,
        "backend_refinement_proved": False, "hardware_attestation_proved": False,
        "whole_resource_lifecycle_qualified": False, "detached_descendant_containment": False}
    def save():
        report["wall_seconds"] = time.monotonic()-STARTED
        (output/"summary.json").write_bytes(canonical(report))
    def remaining():
        available = deadline-time.monotonic()
        require(available > 0, "original whole deadline expired")
        return available
    def capture(label, command, timeout):
        effective = min(timeout,remaining()-3)
        require(effective > 0, "original budget for command and capture cleanup")
        row = {"label": label, "argv": command, "timeout_seconds": timeout,
               "effective_timeout_seconds": effective, "status": "STARTED"}
        report["commands"].append(row); save()
        started, out, err = time.monotonic(), b"", b""
        try:
            result = run_bounded(command,cwd=output,timeout=effective,
                                 stdout_limit=1048576,stderr_limit=1048576)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(status="COMPLETED",returncode=result.returncode)
            require(time.monotonic()-started <= effective, "command returned after original budget")
            require(result.returncode == 0, "native command failed: "+label)
            remaining()
            return result.stdout
        except BaseException as error:
            failure = getattr(error,"capture",None)
            if failure is not None:
                out,err = failure.stdout,failure.stderr
                row.update(returncode=failure.returncode,stdout_total_bytes=failure.stdout_total_bytes,
                           stderr_total_bytes=failure.stderr_total_bytes)
            row.update(status="REJECTED",error=type(error).__name__+": "+str(error),
                       capture_error=getattr(error,"capture_error",None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic()-started
            for name,raw in (("stdout",out),("stderr",err)):
                (output/(label+"."+name)).write_bytes(raw)
                row[name+"_sha256"] = sha256(raw).hexdigest()
                row[name+"_bytes"] = len(raw)
            save()
    try:
        status = capture("source-clean",["git","-C",str(ROOT),"status","--porcelain","--untracked-files=all"],10)
        require(not status, "clean ordinary exact source checkout")
        before,manifest = source_snapshot(ROOT,args.expected_commit)
        report["source_before"] = before
        (output/"source-manifest.json").write_bytes(canonical(manifest))
        report["observer_sources_before"] = {name:file_hash(ROOT/name) for name in SUPPORT}
        require(all(name in manifest for name in SUPPORT) and "hepta/hia_arm64_borrowed.py" in manifest,
                "complete committed producer and observer source")
        frozen = fixture_files()
        require({p.name for p in fixture_root.iterdir()} == set(frozen)
                and all((fixture_root/name).read_bytes() == raw for name,raw in frozen.items()),
                "exact immutable common borrowed fixture bytes")
        report["fixture_sha256"] = {name:sha256(raw).hexdigest() for name,raw in frozen.items()}
        workload,texts,artifacts = fixtures(),[],{}
        report["builds"] = []
        for item in workload:
            raw = (fixture_root/(item["name"]+".core.json")).read_bytes()
            exports = ((item["name"],item["extent"]),)
            image = emit_arm64_borrowed_object(verify_program(raw),target=TARGET,
                                              foreign_buffer_exports=exports)
            path = output/(item["name"]+".o")
            receipt = build_arm64_borrowed_object(raw,path,target=TARGET,foreign_buffer_exports=exports)
            require(path.read_bytes() == image.object_bytes
                    and macho_function(image.object_bytes,item["name"],len(image.text_bytes)) == image.text_bytes,
                    "direct object and complete public function extent")
            report["builds"].append(receipt); texts.append(image.text_bytes)
            artifacts[path.name] = file_hash(path); remaining()
        (output/"fixture.inc").write_text(fixture_include(workload,texts))
        for source,destination in (("tools/macos_arm64_borrowed_observer.c","observer.c"),
                ("tools/macos_arm64_scalar_observer.S","observer.S"),
                ("tools/hia_arm64_borrowed_observer.h","hia_arm64_borrowed_observer.h")):
            (output/destination).write_bytes((ROOT/source).read_bytes())
        compiler = shutil.which("clang")
        require(compiler is not None, "pre-existing native compiler")
        compiler = str(Path(compiler).resolve())
        report["compiler"] = {"path":compiler,"sha256":file_hash(compiler)}
        report["compiler_version"] = capture("compiler-version",[compiler,"--version"],10)
        executable = output/"observer"
        capture("link-observer",[compiler,"-std=c11","-O2","-Wall","-Wextra","-Werror",
                "-arch","arm64","-mmacosx-version-min=13.0","-ffixed-x18","-mgeneral-regs-only",
                "observer.S","observer.c",*artifacts,"-o",str(executable)],30)
        linked = executable.read_bytes()
        for item,text in zip(workload,texts):
            require(macho_function(linked,item["name"],len(text)) == text,
                    "whole linked HIA text remains identical")
        for name in ("fixture.inc","observer.c","observer.S","hia_arm64_borrowed_observer.h","observer"):
            artifacts[name] = file_hash(output/name)
        report["artifacts_before"] = artifacts
        report["native_requests"],report["native_invocations"] = 1,None
        report["observer_resource_limits"] = {"cpu_seconds":10,"stack_bytes":8388608,"core_bytes":0}
        save()
        raw = capture("native-observer",[str(executable)],20)
        report["native_invocations"] = 1
        report["observation"] = validate_borrowed_observer(raw,workload,texts,TARGET)
        after,after_manifest = source_snapshot(ROOT,args.expected_commit)
        report["source_after"] = after
        report["artifacts_after"] = {name:file_hash(output/name) for name in artifacts}
        report["observer_sources_after"] = {name:file_hash(ROOT/name) for name in SUPPORT}
        require(before == after and manifest == after_manifest
                and report["artifacts_after"] == artifacts
                and report["observer_sources_after"] == report["observer_sources_before"]
                and file_hash(compiler) == report["compiler"]["sha256"]
                and all((fixture_root/name).read_bytes() == raw for name,raw in frozen.items()),
                "complete source, fixture, compiler and object/executable identities remain stable")
        require(not capture("source-clean-after",["git","-C",str(ROOT),"status","--porcelain","--untracked-files=all"],10),
                "clean final source")
        remaining()
        report.update(status="PASS",source_files_stable=True,
                      object_final_loaded_text_bound=True,native_execution_terminal_observed=True)
    except BaseException as error:
        report.update(status="FAIL",error=type(error).__name__+": "+str(error))
    finally:
        save()
    print(json.dumps({"status":report["status"],"summary":str(output/"summary.json"),
                      "native_invocations":report["native_invocations"],"error":report.get("error")},sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
