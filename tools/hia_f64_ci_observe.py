"""Read-only evidence checks for the explicit finite-F64 CI lane.

This module never imports the compiler, discovers tests, generates a program,
executes a native image, or interprets a model checkpoint. The workflow calls
the original 17 CLIs. Their normal statuses and complete retained evidence
remain necessary; this observer is not a replacement native owner.
"""
from __future__ import annotations
import argparse
from decimal import Decimal
from hashlib import sha1, sha256
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parents[1]
GENERATED = (
    "examples/hia_bootstrap/selfhost_keyword_f64_v10.hepta",
    "examples/hia_bootstrap/function_shape.hepta",
    "examples/hia_bootstrap/program_shape.hepta",
    "examples/hia_bootstrap/instruction_policy.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "docs/HIA_OPCODE_REFERENCE.md",
    "docs/hia-opcode-catalog.v10.json",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
)
CHANGEABLE = frozenset(GENERATED[1:])
A1_SHA = "c25d4feb403482c8b8d76066e1873c0558fc16f12530b0b8e8adb479998b1683"
PHASES = {
    "A": (("A2", "A3"), 25, 180),
    "B": (tuple("B" + str(i) for i in range(1, 11)), 220, 360),
    "C": (("C",), 160, 300),
    "D": (("D",), 80, 180),
    "E": (("E",), 420, 240),
    "F": (("F",), 160, 300),
    "G": (("G",), 160, 300),
}
WALL = dict(zip(
    ("A2", "A3", *("B" + str(i) for i in range(1, 11)), "C", "D", "E", "F", "G"),
    (80, 10, 60, 60, 60, 90, 15, 15, 60, 90, 30, 30, 280, 160, 210, 280, 280),
))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def exclusive(path, raw):
    path = Path(path)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(path, cap=8 << 20):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= cap,
            "bounded regular JSON required: " + str(path))
    raw = path.read_bytes()
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def git(*args):
    result = subprocess.run(
        ["git", *args], cwd=SOURCE, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15, check=False)
    require(result.returncode == 0 and len(result.stdout) <= 4 << 20
            and len(result.stderr) <= 65536, "bounded Git metadata read failed")
    return result.stdout


def file_pin(path, cap=32 << 20):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and not path.is_symlink()
            and 0 <= before.st_size <= cap, "regular bounded source file")
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_mtime_ns, s.st_ctime_ns)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    h = sha256()
    g = sha1(b"blob " + str(before.st_size).encode() + b"\0")
    count = 0
    with os.fdopen(fd, "rb") as stream:
        require(identity(os.fstat(stream.fileno())) == identity(before), "source changed at open")
        while True:
            data = stream.read(1 << 20)
            if not data:
                break
            count += len(data)
            require(count <= before.st_size, "source grew during read")
            h.update(data)
            g.update(data)
        require(identity(os.fstat(stream.fileno())) == identity(before), "source changed while read")
    require(count == before.st_size and identity(path.lstat()) == identity(before),
            "source changed after read")
    return {"bytes": count, "sha256": h.hexdigest(), "git_blob": g.hexdigest(),
            "mode": "100755" if before.st_mode & 0o111 else "100644"}


def snapshot():
    rows = {}
    total = 0
    for directory, dirs, names in os.walk(SOURCE, followlinks=False):
        directory = Path(directory)
        dirs[:] = sorted(name for name in dirs if not (directory == SOURCE and name == ".git"))
        require(all(not (directory / name).is_symlink() for name in dirs), "source directory symlink")
        for name in sorted(names):
            path = directory / name
            relative = path.relative_to(SOURCE).as_posix()
            require(relative != ".git", "ordinary Git checkout required")
            pin = file_pin(path)
            rows[relative] = pin
            total += pin["bytes"]
            require(len(rows) <= 8192 and total <= 256 << 20, "fixed source extent exceeded")
    return {"files": rows, "file_count": len(rows), "bytes": total}


def initialize(evidence):
    require(sys.version_info[:3] == (3, 14, 10), "original CI Python version")
    require(importlib.metadata.version("jsonschema") == "4.26.0", "original schema comparator version")
    require(sys.platform == "linux", "Linux native CI required")
    require(evidence.parent.is_dir() and not evidence.exists()
            and SOURCE not in evidence.parents and evidence not in SOURCE.parents,
            "fresh external evidence directory")
    evidence.mkdir(mode=0o700)
    head = git("rev-parse", "HEAD").decode().strip()
    require(head == os.environ["GITHUB_SHA"], "workflow commit differs from checkout")
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    raw_tree = git("ls-tree", "-r", "-z", "HEAD")
    exclusive(evidence / "GIT_TREE.original.z", raw_tree)
    before = snapshot()
    expected = {}
    for item in raw_tree.split(b"\0"):
        if not item:
            continue
        prefix, name = item.split(b"\t", 1)
        mode, kind, oid = prefix.decode().split()
        require(kind == "blob" and mode in {"100644", "100755"}, "ordinary source leaf required")
        expected[name.decode()] = (mode, oid)
    require(set(before["files"]) == set(expected), "checkout path domain differs from HEAD")
    require(all((pin["mode"], pin["git_blob"]) == expected[path]
                for path, pin in before["files"].items()), "checkout bytes differ from HEAD")
    require(before["files"][GENERATED[0]]["sha256"] == A1_SHA
            and before["files"][GENERATED[0]]["bytes"] == 464345, "actual original A1 generated bytes")
    tools = {}
    for name in ("python", "cc", "gcc", "ld", "clang-20", "timeout", "/usr/bin/time"):
        found = sys.executable if name == "python" else shutil.which(name)
        require(found is not None, "required CI executable missing: " + name)
        target = Path(found).resolve(strict=True)
        tools[name] = {"path": str(target), **file_pin(target, cap=1 << 30)}
    environment = {
        "schema": "hepta.finite-f64.original-cli-ci.environment.v1",
        "head": head, "tree": tree, "python": sys.version, "executable": sys.executable,
        "jsonschema": importlib.metadata.version("jsonschema"), "tools": tools,
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID"),
        "workflow_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "base_source": "e3ff51605c1bb3cdfce11f734d9b73096b1fa20b",
        "hosted_runner": True, "historical_development_receipt_reused": False,
        "model_or_private_checkpoint_inputs": False,
        "original_full_ci_result_inferred": False,
    }
    exclusive(evidence / "SOURCE_BEFORE.json", encode(before))
    exclusive(evidence / "ENVIRONMENT.json", encode(environment))
    exclusive(evidence / "EXPECTED_COMMANDS.json", encode(WALL))
    (evidence / "commands").mkdir(mode=0o700)

EXPECTED_G = [["compile","copy"],["compile","add"],["compile","mul"],["compile","readout"],["returned","copy-0"],["returned","copy-1"],["returned","copy-2"],["returned","copy-3"],["returned","copy-4"],["returned","copy-5"],["returned","copy-6"],["returned","copy-7"],["returned","add-0"],["returned","add-1"],["returned","add-2"],["returned","add-3"],["returned","add-4"],["returned","add-5"],["returned","add-6"],["returned","add-7"],["returned","add-8"],["returned","add-9"],["returned","add-10"],["returned","mul-0"],["returned","mul-1"],["returned","mul-2"],["returned","mul-3"],["returned","mul-4"],["returned","mul-5"],["returned","mul-6"],["returned","mul-7"],["returned","mul-8"],["returned","mul-9"],["returned","mul-10"],["sigill-output-unchanged","positive-infinity"],["sigill-output-unchanged","quiet-nan"],["sigill-output-unchanged","addition-overflow"],["sigill-output-unchanged","multiplication-overflow"],["returned","readout-feature_major"],["returned","readout-bias_first"],["returned","readout-no_fma"],["returned","readout-negative_zero"],["returned","readout-gradual_underflow"],["returned","readout-short-input"],["returned","readout-wrong-header"],["returned","readout-nonempty-scratch"],["sigill-output-unchanged","readout-protected-core-nan"],["sigill-output-unchanged","readout-late-output-nine-overflow"],["compiler-refusal","v8-type-and-op-refused"],["compiler-refusal","v9-type-and-op-refused"],["compiler-refusal","missing-trap"],["compiler-refusal","from-bits-output-type"],["compiler-refusal","from-bits-input-type"],["compiler-refusal","to-bits-output-type"],["compiler-refusal","arithmetic-input-type"],["compiler-refusal","implicit-int-cast"],["compiler-refusal","f64-literal"],["compiler-refusal","keyword-suffix"],["compiler-refusal","schema-suffix"],["compiler-refusal","public-f64-abi"],["compiler-refusal","private-add-missing-trap"],["compiler-refusal","private-mul-missing-trap"],["compiler-refusal","private-from-bits-missing-trap"]]


def phase_start(evidence, phase):
    require(phase in PHASES, "declared phase required")
    order = tuple(PHASES)
    number = order.index(phase)
    if number:
        previous = read_json(evidence / ("PHASE_" + order[number - 1] + ".json"))
        require(previous.get("complete") is True, "previous original phase incomplete")
    exclusive(evidence / ("PHASE_" + phase + ".start.json"), encode({
        "phase": phase, "started_monotonic_ns": time.monotonic_ns(),
        "work_cpu_ceiling_seconds": PHASES[phase][1],
        "total_wall_seconds": PHASES[phase][2],
    }))


def command_evidence(evidence, name):
    folder = evidence / "commands" / name
    code = (folder / "returncode.txt").read_text().strip()
    require(code == "0", "original command did not exit zero: " + name)
    argv = (folder / "argv.nul").read_bytes().split(b"\0")
    require(argv[-1] == b"" and len(argv) > 1, "complete original argv")
    fields = (folder / "time.txt").read_text().split()
    require(len(fields) == 5 and fields[4] == "0", "complete normal command timing")
    user, system, elapsed = (Decimal(value) for value in fields[:3])
    require(all(value.is_finite() and value >= 0 for value in (user, system, elapsed)),
            "finite nonnegative original command timing")
    require(elapsed <= Decimal(WALL[name]), "original command wall limit exceeded")
    return {
        "id": name, "argv": [value.decode() for value in argv[:-1]],
        "wall_limit_seconds": WALL[name], "returncode": 0,
        "reported_user_seconds": str(user), "reported_system_seconds": str(system),
        "reported_wall_seconds": str(elapsed), "max_rss_kib": int(fields[3]),
        "stdout": file_pin(folder / "stdout.log"),
        "stderr": file_pin(folder / "stderr.log"),
        "timing": file_pin(folder / "time.txt"),
        "measurement_scope": "GNU time of timeout command and its waited descendants; not a cgroup/provider total",
    }


def phase_after(evidence, phase):
    names, ceiling, wall = PHASES[phase]
    start = read_json(evidence / ("PHASE_" + phase + ".start.json"))
    commands = [command_evidence(evidence, name) for name in names]
    observed = sum((Decimal(row["reported_user_seconds"]) + Decimal(row["reported_system_seconds"])
                    for row in commands), Decimal(0))
    # GNU time's two-decimal rendering is retained. This comparison does not
    # convert it to an exact kernel account or a whole-provider cost proof.
    rendering_upper = observed + Decimal("0.02") * len(commands)
    require(rendering_upper <= ceiling, "original phase observed work CPU ceiling exceeded")
    elapsed_ns = time.monotonic_ns() - start["started_monotonic_ns"]
    require(0 <= elapsed_ns <= wall * 1000000000, "original entire phase wall exceeded")
    if phase in {"C", "D"}:
        expected = 51 if phase == "C" else 3
        text = (evidence / "commands" / phase / "stderr.log").read_text()
        require(len(re.findall(r"(?m)^Ran " + str(expected) + r" tests in .+$", text)) == 1
                and len(re.findall(r"(?m)^OK$", text)) == 1, "original full unittest count/status")
    if phase == "B":
        before = read_json(evidence / "SOURCE_BEFORE.json")["files"]
        after = snapshot()
        changed = sorted(path for path in set(before) | set(after["files"])
                         if before.get(path) != after["files"].get(path))
        require(set(changed) <= CHANGEABLE, "unexpected source change outside original generated domain")
        require(all(name in after["files"] for name in GENERATED), "complete eight generated artifacts")
        require(after["files"][GENERATED[0]] == before[GENERATED[0]], "actual A1 generated changed")
        exclusive(evidence / "SOURCE_AFTER_B.json", encode(after))
        generated = evidence / "generated"
        generated.mkdir(mode=0o700)
        for name in GENERATED:
            target = generated / name
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = (SOURCE / name).read_bytes()
            require(sha256(raw).hexdigest() == after["files"][name]["sha256"],
                    "generated artifact changed while retained")
            exclusive(target, raw)
        exclusive(evidence / "GENERATED_CHANGESET.json", encode({
            "changed_paths": changed, "allowed_paths": sorted(CHANGEABLE),
            "all_eight": {name: after["files"][name] for name in GENERATED},
            "public_authored_programs_only": True, "private_checkpoint_included": False,
            "original_full_ci_clean_generated_tree_proved": False,
        }))
    if phase == "E":
        cold = read_json(evidence / "cold.json")
        require(cold.get("status") == "COLD_SELFHOST_REPLAY_PASS"
                and len(cold.get("checks", {})) == 11
                and all(value is True for value in cold["checks"].values())
                and cold.get("qualification_wall_limit_seconds") == 180
                and cold.get("cleanup_wall_limit_seconds") == 3,
                "original cold qualification and unchanged limits")
        owner = cold.get("process_owner", {})
        require(owner.get("status") == "OWNED_PROCESS_COMPLETED"
                and owner.get("cleanup", {}).get("complete") is True,
                "original cold descendant cleanup incomplete")
    if phase == "F":
        build = read_json(evidence / "f64-build" / "build.json")
        require(build.get("status") == "NATIVE_FINITE_F64_BUNDLE_BUILT_NOT_ARITHMETIC_QUALIFIED"
                and build.get("finite_arithmetic_qualified") is False
                and build.get("successor_bundle_identical") is True
                and build.get("classic_successor_identical") is True
                and len(build.get("components", {})) == 3,
                "original finite builder result incomplete")
        require(all(row.get("successor_image_identical") is True
                    and type(row.get("native_compile_receipt")) is dict
                    and type(row.get("successor_native_compile_receipt")) is dict
                    for row in build["components"].values())
                and all(type(build.get(key)) is dict for key in
                        ("native_packer_receipt", "successor_packer_receipt", "classic_native_compile_receipt")),
                "all original nine build receipts required")
    if phase == "G":
        qualified = read_json(evidence / "f64-qualification" / "qualification.json")
        require(qualified.get("status") == "FINITE_F64_NATIVE_QUALIFIED"
                and qualified.get("source_and_build_unchanged") is True
                and qualified.get("case_counts") == {
                    "compile": 4, "returned": 38, "sigill-output-unchanged": 6, "compiler-refusal": 15}
                and len(qualified.get("observations", [])) == 63,
                "original full63 finite native qualification required")
        require([(row.get("kind"), row.get("case")) for row in qualified["observations"]]
                == [tuple(item) for item in EXPECTED_G], "original ordered native case domain")
    exclusive(evidence / ("PHASE_" + phase + ".json"), encode({
        "phase": phase, "complete": True, "commands": commands,
        "elapsed_monotonic_ns": elapsed_ns, "reported_command_cpu_seconds": str(observed),
        "two_decimal_rendering_upper_seconds": str(rendering_upper),
        "work_cpu_ceiling_seconds": ceiling, "whole_phase_cpu_proved": False,
        "phase_metadata_cpu_excluded_from_gnu_time": True,
    }))


def finish(evidence):
    failure = None
    phases = {}
    final_source = None
    try:
        for phase in PHASES:
            value = read_json(evidence / ("PHASE_" + phase + ".json"))
            require(value.get("complete") is True, "original phase incomplete: " + phase)
            phases[phase] = value
        final_source = snapshot()
        require(final_source == read_json(evidence / "SOURCE_AFTER_B.json"),
                "source changed after original generated closure")
        exclusive(evidence / "SOURCE_AFTER_ALL.json", encode(final_source))
        original = read_json(evidence / "ENVIRONMENT.json")
        for value in original["tools"].values():
            require(file_pin(value["path"], cap=1 << 30)
                    == {key: value[key] for key in ("bytes", "sha256", "git_blob", "mode")},
                    "CI executable changed during original commands")
    except BaseException as error:
        failure = type(error).__name__ + ": " + str(error)[:2048]
    summary = {
        "schema": "hepta.finite-f64.original-cli-ci.result.v1",
        "status": "ORIGINAL_17_CLI_OBSERVED" if failure is None else "INCOMPLETE_OR_FAILED",
        "complete": failure is None, "failure": failure,
        "completed_phases": list(phases), "expected_original_cli": 17,
        "new_model_calls": 0, "new_fixture_or_native_replacement": False,
        "original_full_ci_pass_inferred": False, "whole_provider_cpu_proved": False,
        "timeout_descendant_cleanup_inferred": False,
        "original_cold_cleanup_receipt_required": True,
        "before_B_and_after_all_source_pinned": final_source is not None,
        "scope": "original finite-F64 author checks,51reference/source,3direct-native,cold,9build,63native; not model/NDU/paired service",
    }
    exclusive(evidence / "SUMMARY.json", encode(summary))
    files = {}
    for directory, dirs, names in os.walk(evidence, followlinks=False):
        directory = Path(directory)
        dirs.sort()
        require(all(not (directory / name).is_symlink() for name in dirs),
                "evidence directory symlink")
        for name in sorted(names):
            path = directory / name
            files[path.relative_to(evidence).as_posix()] = file_pin(path, cap=1 << 30)
    exclusive(evidence / "OUTPUT_MANIFEST.json", encode({"files": files, "complete": failure is None}))
    print(json.dumps(summary, sort_keys=True))
    return 0 if failure is None else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("initialize", "phase-start", "phase-after", "finish"))
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--phase", choices=tuple(PHASES))
    args = parser.parse_args()
    evidence = args.evidence.absolute()
    if args.action == "initialize":
        initialize(evidence)
    elif args.action == "finish":
        return finish(evidence)
    else:
        require(args.phase is not None, "phase required")
        (phase_start if args.action == "phase-start" else phase_after)(evidence, args.phase)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
