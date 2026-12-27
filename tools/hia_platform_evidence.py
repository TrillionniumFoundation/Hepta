"""Run existing native platform qualifiers with exact checkout/terminal evidence.

This wrapper does not change their fixtures, per-command limits or proof scope.
Native runner execution does not qualify a user's LAN installation or recovery.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.clang_capture import run_bounded

MODES = ("linux-x86_64-reference", "macos-arm64-scalar-object-hosted", "linux-aarch64-native",
         "linux-aarch64-reference")
PROCFS_SOURCE = "linux-x86_64-procfs"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def checked_files(root, tree_entries):
    """Verify worktree bytes/modes against actual committed Git tree entries."""
    manifest = {}
    for entry in tree_entries.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, expected = header.decode("ascii").split()
        relative = Path(os.fsdecode(name))
        path = root / relative
        if (mode not in {"100644", "100755"} or kind != "blob" or relative.is_absolute()
                or ".." in relative.parts or path.is_symlink()
                or not path.resolve().is_relative_to(root.resolve()) or not path.is_file()):
            raise ValueError("ordinary tracked source required: " + str(relative))
        raw = path.read_bytes()
        actual = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        actual_mode = "100755" if path.stat().st_mode & 0o111 else "100644"
        if actual != expected or actual_mode != mode:
            raise ValueError("tracked source differs from committed bytes/mode: " + str(relative))
        manifest[relative.as_posix()] = sha256(raw).hexdigest()
    if not manifest or len(manifest) > 10000:
        raise ValueError("bounded complete tracked source inventory required")
    return manifest


def source_snapshot(root, expected_commit):
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], check=True,
                              capture_output=True, timeout=30).stdout
    commit = git("rev-parse", "HEAD").decode().strip()
    if len(expected_commit) != 40 or commit != expected_commit:
        raise ValueError("actual checkout differs from the explicitly selected commit")
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    manifest = checked_files(root, git("ls-tree", "-r", "-z", "HEAD"))
    return {"commit": commit, "tree": tree, "tracked_files": len(manifest),
            "manifest_sha256": sha256(canonical(manifest)).hexdigest()}, manifest


def require_host(mode):
    actual = platform.system(), platform.machine().lower()
    expected = {MODES[0]: ("Linux", {"x86_64", "amd64"}),
                MODES[1]: ("Darwin", {"arm64"}),
                MODES[2]: ("Linux", {"aarch64", "arm64"}),
                MODES[3]: ("Linux", {"aarch64", "arm64"})}[mode]
    if actual[0] != expected[0] or actual[1] not in expected[1]:
        raise ValueError("actual native host differs from explicit qualification mode")


def procfs_cpu_observation(raw, online, affinity):
    """Check a complete kernel-visible x86 CPU inventory, including virtual CPUs."""
    if not raw.endswith(b"\n\n") or b"\0" in raw:
        raise ValueError("complete /proc/cpuinfo records required")
    processors, models = set(), set()
    for record in raw[:-2].decode("ascii").split("\n\n"):
        fields = {}
        for line in record.split("\n"):
            key, sep, value = line.partition(":")
            key = key.strip()
            if not sep or not key or key in fields:
                raise ValueError("malformed or repeated /proc/cpuinfo field")
            fields[key] = value.strip()
        if (not all(fields.get(key, "").isdecimal() for key in
                    ("processor", "cpu family", "model", "stepping"))
                or not fields.get("vendor_id") or not fields.get("model name")
                or "lm" not in fields.get("flags", "").split()):
            raise ValueError("x86-64 CPU identity and long mode flag required")
        number = int(fields["processor"])
        if number in processors:
            raise ValueError("duplicate /proc/cpuinfo logical CPU")
        processors.add(number)
        models.add(fields["model name"])
    if len(processors) != online or not affinity or not processors.issuperset(affinity):
        raise ValueError("CPU inventory disagrees with online count or process affinity")
    return {"logical_cpu_ids": sorted(processors), "online_count": online,
            "process_affinity": sorted(affinity), "models": sorted(models),
            "byte_order": sys.byteorder, "kernel_view_only": True,
            "physical_cpu_attested": False, "sysfs_topology_observed": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--linker", default="ld.lld")
    parser.add_argument("--cpu-source", choices=("platform-default", PROCFS_SOURCE),
                        default="platform-default",
                        help="Explicit Linux x86-64 procfs observation for restricted containers")
    args = parser.parse_args(argv)
    procfs = args.cpu_source == PROCFS_SOURCE
    if procfs and args.mode != MODES[0]:
        raise ValueError("procfs CPU observation applies only to the Linux x86-64 reference")
    output = args.output.resolve()
    if output.is_relative_to(ROOT) or (args.mode != MODES[2]) != bool(args.fixtures):
        raise ValueError("fresh external evidence directory and exact scalar fixture selection required")
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.native-platform-terminal.v1", "status": "STARTED",
        "mode": args.mode, "uname": platform.uname()._asdict(), "python": sys.version,
        "python_executable": sys.executable, "python_sha256": sha256(Path(sys.executable).read_bytes()).hexdigest(),
        "runner_arch": os.environ.get("RUNNER_ARCH"), "runner_image": os.environ.get("ImageVersion"),
        "commands": [], "emulator_fallback": False, "lan_installation_recovery_qualified": False,
        "physical_device_release_qualified": False, "formal_refinement_proved": False}
    if procfs:
        report.update(schema="hepta.hia.linux-x86_64-procfs-terminal.v1",
                      cpu_source=PROCFS_SOURCE)
    def save():
        (output / "TERMINAL.json").write_bytes(canonical(report))
    def capture(label, command, timeout):
        row = {"label": label, "argv": command, "timeout_seconds": timeout, "status": "STARTED"}
        report["commands"].append(row); save()
        started = time.monotonic(); out = err = b""
        try:
            result = run_bounded(command, cwd=ROOT, timeout=timeout,
                                 stdout_limit=4 * 1024**2, stderr_limit=1024**2)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(status="COMPLETED", returncode=result.returncode)
        except BaseException as error:
            failure = getattr(error, "capture", None)
            if failure is not None:
                out, err = failure.stdout, failure.stderr
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       returncode=failure.returncode if failure is not None else None,
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            (output / (label + ".stdout")).write_bytes(out)
            (output / (label + ".stderr")).write_bytes(err)
            row.update(wall_seconds=time.monotonic() - started,
                       stdout_sha256=sha256(out).hexdigest(), stderr_sha256=sha256(err).hexdigest())
            save()
        if result.returncode != 0:
            raise ValueError("qualification command failed: " + label)
        return out
    try:
        require_host(args.mode)
        report["source_before"], manifest = source_snapshot(ROOT, args.expected_commit)
        manifest_path = output / "source-manifest.json"
        manifest_path.write_bytes(canonical(manifest))
        capture("uname", ["uname", "-a"], 10)
        if procfs:
            raw = capture("cpu", ["/bin/cat", "/proc/cpuinfo"], 10)
            report["cpu_observation"] = procfs_cpu_observation(
                raw, os.sysconf("SC_NPROCESSORS_ONLN"), os.sched_getaffinity(0))
        else:
            capture("cpu", (["sysctl", "-n", "machdep.cpu.brand_string"]
                             if sys.platform == "darwin" else ["lscpu", "--json"]), 10)
        if args.mode == MODES[2]:
            command = [sys.executable, "-B", str(ROOT / "tools/qualify_hia_aarch64_main.py"),
                "--execution", "native", "--clang", args.clang, "--linker", args.linker,
                "--output", str(output / "qualification")]
            result_path = output / "qualification/REPORT.json"
            timeout = 600
        else:
            command = [sys.executable, "-B", str(ROOT / "tools/qualify_hia_macos_arm64_scalar.py"),
                "--mode", args.mode, "--fixtures", str(args.fixtures.resolve()),
                "--source-root", str(ROOT), "--source-manifest", str(manifest_path),
                "--output", str(output / "qualification")]
            result_path = output / "qualification/summary.json"
            timeout = 180
        capture("qualifier", command, timeout)
        result = json.loads(result_path.read_bytes())
        if args.mode == MODES[2]:
            if (result.get("passed") is not True or result.get("native_runner_execution") is not True
                    or result.get("emulated_execution") is not False):
                raise ValueError("native AArch64 qualifier did not finish its original execution domain")
        elif result.get("status") != "PASS":
            raise ValueError("scalar qualifier did not finish its original native domain")
        report["source_after"], after = source_snapshot(ROOT, args.expected_commit)
        if report["source_after"] != report["source_before"] or after != manifest:
            raise ValueError("source changed during native qualification")
        report.update(status="PASS", qualification_sha256=sha256(result_path.read_bytes()).hexdigest(),
            artifact_sha256={p.relative_to(output).as_posix(): sha256(p.read_bytes()).hexdigest()
                for p in sorted((output / "qualification").rglob("*")) if p.is_file()})
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        save()
    summary = {"status": report["status"], "mode": args.mode,
               "source": report["source_before"], "output": str(output)}
    if procfs:
        summary.update(schema=report["schema"], cpu_source=PROCFS_SOURCE)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
