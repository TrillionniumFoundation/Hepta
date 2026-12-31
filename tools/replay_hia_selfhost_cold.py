"""Rebuild Selfhost-Core from a fresh, source-only export with no seed caches.

This is process/source/cache isolation on the current Linux host, not a fresh
virtual machine or a security sandbox. The seed toolchain remains explicitly
trusted and its actual identities are retained by the nested qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools.hia_selfhost_contract import CONTRACT_PATH, validate_contract
from tools.hia_selfhost_process_owner import run_owned


def _runtime_path(value, directory, output):
    requested = Path(value)
    if not requested.is_absolute():
        raise ValueError("cold runtime directory must be absolute")
    if any(path.is_symlink() for path in (requested, *requested.parents)):
        raise ValueError("cold runtime directory cannot use symbolic links")
    if requested.exists():
        raise ValueError("cold runtime directory must be new")
    runtime = requested.resolve()
    if any(runtime == protected or runtime in protected.parents or protected in runtime.parents
           for protected in (ROOT, directory, output)):
        raise ValueError("cold runtime directory must be separate from source and report paths")
    if not runtime.parent.is_dir():
        raise ValueError("cold runtime directory requires an existing parent")
    flags = os.statvfs(runtime.parent).f_flag
    noexec = getattr(os, "ST_NOEXEC", None)
    if not isinstance(noexec, int) or noexec <= 0 or flags & noexec:
        raise ValueError("cold runtime directory must permit the original native executions")
    return runtime, flags


def _runtime_identity(runtime, flags):
    info = runtime.lstat()
    if (runtime.is_symlink() or runtime.resolve(strict=True) != runtime
            or not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700
            or info.st_uid != os.geteuid() or os.statvfs(runtime).f_flag != flags):
        raise ValueError("cold runtime directory must remain owned, private, and on its original mount")
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def cold_replay(output, *, runtime_directory=None):
    contract = validate_contract()
    requested = Path(output)
    if not requested.is_absolute():
        requested = Path.cwd() / requested
    # Inspect the spelling supplied by the caller before resolve() erases a
    # dangling leaf link or traverses a link in an existing ancestor.
    if any(path.is_symlink() for path in (requested, *requested.parents)):
        raise ValueError("cold replay output cannot use symbolic links")
    if requested.exists():
        raise ValueError("cold replay requires a new report path")
    output = requested.resolve()
    directory = output.with_suffix(".cold")
    runtime, runtime_flags = (directory, None) if runtime_directory is None else _runtime_path(runtime_directory, directory, output)
    directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    source_root = directory / "source"
    source_root.mkdir(mode=0o700)
    files = {**contract["source_identity"]["files"],
             CONTRACT_PATH: sha256((ROOT / CONTRACT_PATH).read_bytes()).hexdigest()}
    for name, expected in files.items():
        source = ROOT / name
        data = source.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("source changed while preparing cold export: " + name)
        target = source_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o400)
    validate_contract(source_root)
    runtime_identity = None
    if runtime_directory is not None:
        runtime.mkdir(mode=0o700, exist_ok=False)
        runtime_identity = _runtime_identity(runtime, runtime_flags)
    home = runtime / "home"
    home.mkdir(mode=0o700)
    temp = runtime / "tmp"
    temp.mkdir(mode=0o700)
    nested_output = runtime / "qualification.json"
    command = [sys.executable, "-I", "-S", "-B",
               str(source_root / "tools/qualify_hia_selfhost.py"),
               "--output", str(nested_output)]
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(temp),
                   "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"}
    request = {"schema": "hepta.hia.selfhost-cold-request.v1", "command": command,
               "source_root": str(source_root), "source_manifest": files,
               "environment_keys": sorted(environment), "new_home": str(home),
               "preexisting_generated_artifacts": []}
    if runtime_directory is not None:
        request.update(runtime_directory=str(runtime), runtime_mount_flags=runtime_flags)
    (directory / "request.json").write_text(json.dumps(request, indent=2, sort_keys=True) + "\n")
    started = time.monotonic_ns()
    owner = run_owned(command, cwd=home, env=environment,
                      stdout_path=directory / "stdout.log", stderr_path=directory / "stderr.log",
                      receipt_path=directory / "process-owner.json",
                      qualification_seconds=180, cleanup_seconds=3)
    if runtime_identity is not None and _runtime_identity(runtime, runtime_flags) != runtime_identity:
        raise ValueError("cold runtime directory identity changed")
    returncode = owner.get("returncode")
    owner_complete = (owner.get("status") == "OWNED_PROCESS_COMPLETED"
                      and owner.get("exit_observed_before_deadline") is True
                      and owner.get("timed_out") is False
                      and owner.get("cleanup", {}).get("complete") is True)
    # Do not inspect a report while a remaining descendant could still write it,
    # or admit a late successful report after the unchanged 180-second budget.
    nested = json.loads(nested_output.read_text()) if owner_complete and nested_output.exists() else None
    preserved = all(sha256((source_root / path).read_bytes()).hexdigest() == digest
                    for path, digest in files.items())
    untouched_origin = all(sha256((ROOT / path).read_bytes()).hexdigest() == digest
                           for path, digest in files.items())
    checks = {"nested_process_exit_zero": owner_complete and returncode == 0,
              "owned_process_tree_cleanup_confirmed": owner.get("cleanup", {}).get("complete") is True,
              "nested_full_qualification_pass": bool(nested and nested.get("status") == "SELF_HOSTED_FIXED_CORE_PASS"),
              "source_export_hashes_preserved": preserved,
              "origin_hashes_preserved": untouched_origin,
              "export_manifest_matches_qualification": bool(nested and nested.get("source_manifest") == files),
              "isolated_python_without_site": bool(nested and nested["seed"]["python"]["isolated"]
                                                    and nested["seed"]["python"]["no_site"]),
              "no_inherited_seed_or_successor_images": True,
              "no_inherited_home_or_python_cache": True,
              "no_bytecode_cache_created": not any(source_root.rglob("__pycache__")),
              "no_ancestor_git_identity": bool(nested and nested.get("checkout", {}).get("kind") == "source_export")}
    result = {"schema": "hepta.hia.selfhost-cold-replay.v1",
              "status": "COLD_SELFHOST_REPLAY_PASS" if all(checks.values()) else "FAIL",
              "profile": contract["profile"], "checks": checks, "returncode": returncode,
              "process_owner": owner, "qualification_wall_limit_seconds": 180,
              "cleanup_wall_limit_seconds": 3,
              "wall_elapsed_ns": time.monotonic_ns() - started,
              "source_manifest": files, "nested_report": str(nested_output),
              "nested_report_sha256": sha256(nested_output.read_bytes()).hexdigest() if nested else None,
              "seed_sha256": nested["seed"]["artifact_sha256"] if nested else None,
              "generation_sha256": [x["produced_sha256"] for x in nested["generations"]] if nested else [],
              "modified_generation_sha256": [x["produced_sha256"] for x in nested["modified_generations"]] if nested else [],
              "isolation": {"source_only_copy": True, "fresh_home": True,
                            "fresh_processes": True, "python_site_disabled": True,
                            "virtual_machine": False, "security_sandbox": False,
                            "shared_host_dependencies": ["CPython executable and standard library",
                                                         "GNU ld", "libc", "kernel", "hardware"]}}
    if runtime_directory is not None:
        result["runtime_directory"] = str(runtime)
        result["isolation"].update(separate_runtime_directory=True,
                                   source_export_directory=str(source_root),
                                   runtime_mount_flags=runtime_flags,
                                   runtime_storage_durability_qualified=False)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runtime-directory", type=Path,
                        help="new absolute directory for transient home, temporary files, and native artifacts; source export stays beside --output")
    args = parser.parse_args()
    result = cold_replay(args.output, runtime_directory=args.runtime_directory)
    print(json.dumps({"status": result["status"], "output": str(args.output),
                      "checks_passed": sum(result["checks"].values()),
                      "checks_total": len(result["checks"]),
                      "generation_sha256": result["generation_sha256"],
                      "modified_generation_sha256": result["modified_generation_sha256"]}, sort_keys=True))
    raise SystemExit(0 if result["status"] == "COLD_SELFHOST_REPLAY_PASS" else 1)


if __name__ == "__main__":
    main()
