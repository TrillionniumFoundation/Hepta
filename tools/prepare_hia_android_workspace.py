#!/usr/bin/env python3
"""Run the named native workspace component on this candidate's three modules.

The Linux CLI is executed through its held descriptor with an empty PATH and
10+3-second ownership. The complete native output is retained for the later
Mac direct AArch64 producer; the source input is never a prelinked Core.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.hia_android_aarch64_current import canonical, load_helpers, need, pin, read_file, source_admission


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--source-manifest-sha256", required=True)
    parser.add_argument("--native-compiler", type=Path, required=True)
    parser.add_argument("--component-build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    need(sys.platform == "linux" and sys.flags.isolated == 1 and sys.dont_write_bytecode
         and sys.flags.optimize == 0, "isolated -I -B Linux workspace producer")
    manifest, source, texts = source_admission(ROOT, args.source_manifest, args.source_manifest_sha256)
    helper = load_helpers(ROOT, texts)["hia_android_workspace_input"]
    workspace = texts[helper.WORKSPACE_PATH]; helper.workspace(workspace)
    compiler, compiler_identity = read_file(args.native_compiler, 2 << 20)
    component, component_identity = read_file(args.component_build, 1 << 20)
    need(pin(compiler)["sha256"] == helper.COMPILER_SHA256
         and pin(component)["sha256"] == helper.COMPONENT_BUILD_SHA256, "exact native workspace component inputs")
    output = args.output.resolve(); need(output != ROOT and ROOT not in output.parents, "independent producer output")
    os.umask(0o077); output.mkdir(mode=0o700, parents=False)
    source_raw, source_manifest_identity = read_file(args.source_manifest, 1 << 20)
    for name, raw in (("SOURCE.json", source_raw), ("workspace.json", workspace),
                      ("native-compiler", compiler), ("component-build.json", component)):
        (output / name).write_bytes(raw)
    libc = ctypes.CDLL(None, use_errno=True)
    need(libc.prctl(36, 1, 0, 0, 0) == 0, "native workspace owner subreaper")
    descriptor = os.open(args.native_compiler, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    process = None; stdout = stderr = b""; timed_out = False; cleanup_error = None
    ended = None; echild = group_empty = False
    try:
        need(all(getattr(os.fstat(descriptor), key) == value for key, value in compiler_identity["physical"].items()),
             "held actual native compiler descriptor")
        started = time.monotonic_ns()
        intent = {"argv": ["/proc/self/fd/" + str(descriptor), "--core-json"], "environment": {"PATH": ""},
            "stdin": pin(workspace), "native_compiler": pin(compiler), "work_ns": 10000000000,
            "cleanup_ns": 3000000000, "cpu_limit_seconds": [10, 10],
            "address_space_limit_bytes": [268435456, 268435456],
            "started_ns": started, "deadline_ns": started + 10000000000}
        (output / "INTENT.json").write_bytes(canonical(intent))
        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
            resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        process = subprocess.Popen(intent["argv"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=output, env=intent["environment"], pass_fds=(descriptor,),
            preexec_fn=limits, start_new_session=True)
        try:
            stdout, stderr = process.communicate(workspace,
                timeout=max(0.001, (intent["deadline_ns"] - time.monotonic_ns()) / 1000000000))
        except subprocess.TimeoutExpired:
            timed_out = True
            try: os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            try: stdout, stderr = process.communicate(timeout=3)
            except subprocess.TimeoutExpired: cleanup_error = "native workspace cleanup timeout"
        try: os.killpg(process.pid, 0)
        except ProcessLookupError: group_empty = True
        if not group_empty:
            os.killpg(process.pid, signal.SIGKILL)
            cleanup_error = "native workspace process group not terminal"
        try: os.waitpid(-1, os.WNOHANG)
        except ChildProcessError: echild = True
    except BaseException:
        if process is not None and process.poll() is None:
            try: os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            try: stdout, stderr = process.communicate(timeout=3)
            except subprocess.TimeoutExpired: cleanup_error = "native workspace exceptional cleanup timeout"
        raise
    finally:
        ended = time.monotonic_ns()
        os.close(descriptor)
        (output / "native-core.stdout").write_bytes(stdout)
        (output / "native-core.stderr").write_bytes(stderr)
        if "intent" in locals():
            result = {**intent, "ended_ns": ended, "elapsed_ns": ended - intent["started_ns"],
                "returncode": None if process is None else process.returncode, "timed_out": timed_out,
                "terminal_echild": echild, "process_group_empty": group_empty,
                "cleanup_error": cleanup_error, "stdout": pin(stdout), "stderr": pin(stderr)}
            (output / "RESULT.json").write_bytes(canonical(result))
    need(process is not None and process.returncode == 0 and not timed_out and cleanup_error is None
         and echild and group_empty and ended <= intent["deadline_ns"] and stderr == b""
         and 0 < len(stdout) <= 1 << 20, "original native workspace result and terminal ownership")
    need(read_file(args.native_compiler, 2 << 20)[1] == compiler_identity
         and read_file(args.component_build, 1 << 20)[1] == component_identity
         and read_file(args.source_manifest, 1 << 20)[1] == source_manifest_identity
         and source_admission(ROOT, args.source_manifest, args.source_manifest_sha256)[1] == source,
         "terminal exact producer, compiler, component and source identities")
    files = {name: (output / name).read_bytes() for name in helper.MEMBERS if name != "WORKSPACE.json"}
    record = {"schema": helper.PROFILE, "status": "PASS_NATIVE_WORKSPACE_CORE_INPUT",
        "source_commit": manifest["source_commit"], "source_tree": manifest["source_tree"],
        "source_manifest_sha256": args.source_manifest_sha256,
        "native_component_commit": helper.COMPONENT_COMMIT, "native_component_tree": helper.COMPONENT_TREE,
        "native_component_qualification": "DEVELOPMENT_NOT_COLD_QUALIFICATION",
        "modules": ["app", "sha_core", "sha_helpers"], "module_functions": [1, 1, 4],
        "files": {name: pin(raw) for name, raw in files.items()}, "whole_common_installation_qualified": False}
    files["WORKSPACE.json"] = canonical(record); (output / "WORKSPACE.json").write_bytes(files["WORKSPACE.json"])
    archive = output / "native-workspace-input.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as stream:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)); info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED; stream.writestr(info, raw)
    raw = archive.read_bytes()
    admitted = helper.admit(raw, archive_sha256=pin(raw)["sha256"],
        manifest_sha256=args.source_manifest_sha256, manifest=manifest)
    print(json.dumps({"status": record["status"], "archive": str(archive), "archive_pin": pin(raw),
        "binding": admitted["binding"], "elapsed_ns": ended - started,
        "source_commit": manifest["source_commit"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
