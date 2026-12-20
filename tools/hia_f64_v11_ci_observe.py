"""Metadata bridge for v11 in the existing finite-F64 GitHub workflow.

Consumes only the same run/head's completed original A--G artifact. It does
not rerun cold, import the compiler, execute an image or generate a program.
Original v10 observer/source/gates remain unchanged. CLI execution belongs
to the workflow; this module records and checks the additional v11 results.
"""
from __future__ import annotations

import argparse
from decimal import Decimal
import importlib.metadata
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools import hia_f64_ci_observe as original

GENERATED = (
    "examples/hia_bootstrap/selfhost_keyword_f64_divsqrt_v11.hepta",
    "docs/hia-opcode-catalog.v11.json",
)
PHASES = {
    "H": (("H1", "H2", "H3", "H4", "H5"), 200, 660),
    "I": (("I",), 160, 300),
    "J": (("J",), 160, 300),
}
WALL = {"H1": 90, "H2": 15, "H3": 15, "H4": 280, "H5": 160, "I": 280, "J": 280}
EXPECTED_J = [["compile","copy"],["compile","add"],["compile","mul"],["compile","div"],["compile","sqrt"],["compile","readout"],["returned","copy-0"],["returned","copy-1"],["returned","copy-2"],["returned","copy-3"],["returned","copy-4"],["returned","copy-5"],["returned","copy-6"],["returned","copy-7"],["returned","add-0"],["returned","add-1"],["returned","add-2"],["returned","add-3"],["returned","add-4"],["returned","add-5"],["returned","add-6"],["returned","add-7"],["returned","add-8"],["returned","add-9"],["returned","add-10"],["returned","mul-0"],["returned","mul-1"],["returned","mul-2"],["returned","mul-3"],["returned","mul-4"],["returned","mul-5"],["returned","mul-6"],["returned","mul-7"],["returned","mul-8"],["returned","mul-9"],["returned","mul-10"],["returned","div-0"],["returned","div-1"],["returned","div-2"],["returned","div-3"],["returned","div-4"],["returned","div-5"],["returned","div-6"],["returned","div-7"],["returned","div-8"],["returned","div-9"],["returned","div-10"],["returned","div-11"],["returned","sqrt-0"],["returned","sqrt-1"],["returned","sqrt-2"],["returned","sqrt-3"],["returned","sqrt-4"],["returned","sqrt-5"],["returned","sqrt-6"],["returned","sqrt-7"],["returned","sqrt-8"],["returned","sqrt-9"],["sigill-output-unchanged","positive-infinity"],["sigill-output-unchanged","quiet-nan"],["sigill-output-unchanged","addition-overflow"],["sigill-output-unchanged","multiplication-overflow"],["sigill-output-unchanged","division-zero"],["sigill-output-unchanged","division-overflow"],["sigill-output-unchanged","square-root-negative"],["returned","readout-feature_major"],["returned","readout-bias_first"],["returned","readout-no_fma"],["returned","readout-negative_zero"],["returned","readout-gradual_underflow"],["returned","readout-short-input"],["returned","readout-wrong-header"],["returned","readout-nonempty-scratch"],["sigill-output-unchanged","readout-protected-core-nan"],["sigill-output-unchanged","readout-late-output-nine-overflow"],["compiler-refusal","v8-type-and-op-refused"],["compiler-refusal","v9-type-and-op-refused"],["compiler-refusal","missing-trap"],["compiler-refusal","from-bits-output-type"],["compiler-refusal","from-bits-input-type"],["compiler-refusal","to-bits-output-type"],["compiler-refusal","arithmetic-input-type"],["compiler-refusal","implicit-int-cast"],["compiler-refusal","f64-literal"],["compiler-refusal","keyword-suffix"],["compiler-refusal","schema-suffix"],["compiler-refusal","public-f64-abi"],["compiler-refusal","private-add-missing-trap"],["compiler-refusal","private-mul-missing-trap"],["compiler-refusal","private-from-bits-missing-trap"],["compiler-refusal","v10-division-refused"],["compiler-refusal","v10-square-root-refused"],["compiler-refusal","division-arity"],["compiler-refusal","square-root-arity"],["compiler-refusal","division-missing-trap"],["compiler-refusal","square-root-missing-trap"]]
CONSUMED = (
    "ENVIRONMENT.json", "SUMMARY.json", "SOURCE_BEFORE.json",
    "SOURCE_AFTER_B.json", "SOURCE_AFTER_ALL.json", "GENERATED_CHANGESET.json",
    "PHASE_G.json", "f64-qualification/qualification.json",
    "cold.json", "cold.cold/qualification.evidence/B3.image.bin", "run-original.sh",
) + tuple("generated/" + path for path in original.GENERATED)
require, encode = original.require, original.encode
exclusive, read_json, pin = original.exclusive, original.read_json, original.file_pin


def artifact_file(root, name):
    path = root
    for part in Path(name).parts:
        require(part not in {"", ".", ".."} and not Path(part).is_absolute(), "fixed relative artifact path")
        path /= part
        require(not stat.S_ISLNK(path.lstat().st_mode), "artifact path symlink")
    require(path.is_file(), "ordinary consumed artifact file required")
    return path


def predecessor_inputs(root):
    require(root.is_dir() and not root.is_symlink(), "downloaded predecessor directory")
    manifest_path = artifact_file(root, "OUTPUT_MANIFEST.json")
    manifest = read_json(manifest_path)
    require(manifest.get("complete") is True and type(manifest.get("files")) is dict,
            "complete original A--G manifest required")
    rows = {}
    for name in CONSUMED:
        wanted = manifest["files"].get(name)
        require(type(wanted) is dict and set(wanted) == {"bytes", "sha256", "git_blob", "mode"}
                and wanted["mode"] in {"100644", "100755"}, "original manifest member missing")
        actual = pin(artifact_file(root, name), cap=32 << 20)
        require(all(actual[key] == wanted[key] for key in ("bytes", "sha256", "git_blob")),
                "downloaded original bytes changed: " + name)
        # GitHub's artifact transport normalizes permissions; it does not
        # attest original POSIX modes. Restore only the eight source modes
        # from the pinned original snapshot below, never from ZIP flags.
        rows[name] = {"original": wanted, "downloaded": actual}
    return {"manifest": pin(manifest_path), "members": rows}


def expected_commands(evidence, predecessor):
    cold = predecessor / "cold.json"
    compiler = predecessor / "cold.cold/qualification.evidence/B3.image.bin"
    return {
        "H1": ["python", "-B", "-m", "tools.generate_hia_selfhost_f64_divsqrt",
               "--report", str(evidence / "author.generate.json")],
        "H2": ["python", "-B", "-m", "tools.generate_hia_catalog", "--include-v11"],
        "H3": ["python", "-B", "-m", "tools.generate_hia_catalog", "--include-v11", "--check"],
        "H4": ["python", "-B", "tools/run_hia_unittest_gate.py",
               "tests.test_hia_finite_f64_divsqrt", "tests.test_hia_hcsn_law_step"],
        "H5": ["python", "-B", "tools/run_hia_unittest_gate.py",
               "tests.test_hia_finite_f64_divsqrt_native"],
        "I": ["python", "-B", "tools/build_hia_selfhost_f64_divsqrt.py",
              "--output", str(evidence / "v11-build"), "--compiler", str(compiler),
              "--cold-report", str(cold)],
        "J": ["python", "-B", "tools/qualify_hia_finite_f64_divsqrt.py",
              "--compiler-build", str(evidence / "v11-build/build.json"),
              "--output", str(evidence / "v11-qualification")],
    }


def initialize(evidence, predecessor):
    require(sys.version_info[:3] == (3, 14, 10) and sys.platform == "linux",
            "original Linux CPython 3.14.10 CI")
    require(importlib.metadata.version("jsonschema") == "4.26.0", "original schema comparator")
    require(not evidence.exists() and evidence.parent.is_dir()
            and ROOT not in evidence.parents and evidence not in ROOT.parents
            and predecessor != evidence and predecessor not in evidence.parents
            and evidence not in predecessor.parents, "fresh separate evidence directory")
    evidence.mkdir(mode=0o700)
    custody = predecessor_inputs(predecessor)
    exclusive(evidence / "PREDECESSOR_INPUTS.json", encode(custody))
    environment = read_json(predecessor / "ENVIRONMENT.json")
    head = original.git("rev-parse", "HEAD").decode().strip()
    tree = original.git("rev-parse", "HEAD^{tree}").decode().strip()
    require(head == os.environ["GITHUB_SHA"] == environment.get("head")
            and tree == environment.get("tree")
            and environment.get("workflow_run_id") == os.environ["GITHUB_RUN_ID"]
            and environment.get("workflow_run_attempt") == os.environ["GITHUB_RUN_ATTEMPT"],
            "same current workflow run, attempt, commit and tree required")
    summary = read_json(predecessor / "SUMMARY.json")
    require(summary.get("complete") is True
            and summary.get("status") == "ORIGINAL_17_CLI_OBSERVED"
            and summary.get("completed_phases") == list(original.PHASES),
            "all original current-head A--G phases required")
    qualified = read_json(predecessor / "f64-qualification/qualification.json")
    require(qualified.get("status") == "FINITE_F64_NATIVE_QUALIFIED"
            and qualified.get("source_and_build_unchanged") is True
            and qualified.get("case_counts") == {
                "compile": 4, "returned": 38, "sigill-output-unchanged": 6, "compiler-refusal": 15}
            and [[row.get("kind"), row.get("case")] for row in qualified.get("observations", [])]
                == original.EXPECTED_G, "original full ordered63 observations required")
    before = original.snapshot()
    require(before == read_json(predecessor / "SOURCE_BEFORE.json"),
            "fresh checkout differs from original exact-head checkout")
    exclusive(evidence / "SOURCE_CHECKOUT.json", encode(before))
    after = read_json(predecessor / "SOURCE_AFTER_B.json")
    require(after == read_json(predecessor / "SOURCE_AFTER_ALL.json"),
            "original source after B/all differs")
    changed = {name for name in set(before["files"]) | set(after["files"])
               if before["files"].get(name) != after["files"].get(name)}
    require(changed <= original.CHANGEABLE, "predecessor changed a non-generated source")
    for name in original.GENERATED:
        source = artifact_file(predecessor, "generated/" + name)
        wanted = after["files"].get(name)
        require(wanted == custody["members"]["generated/" + name]["original"],
                "generated file differs from original source snapshot")
        target = ROOT / name
        raw = source.read_bytes()
        if name in before["files"]:
            require(pin(target) == before["files"][name], "checkout generated preimage changed")
            with target.open("wb") as stream:
                stream.write(raw)
        else:
            exclusive(target, raw)
        target.chmod(0o755 if wanted["mode"] == "100755" else 0o644)
        require(pin(target) == wanted, "restored generated source differs")
    require(original.snapshot() == after, "complete restored current-head source mismatch")
    exclusive(evidence / "SOURCE_BEFORE_V11.json", encode(after))
    tools = {}
    for name in ("python", "cc", "ld", "timeout", "/usr/bin/time"):
        found = sys.executable if name == "python" else original.shutil.which(name)
        require(found is not None, "v11 executable missing: " + name)
        target = Path(found).resolve(strict=True)
        tools[name] = {"path": str(target), **pin(target, cap=1 << 30)}
    exclusive(evidence / "ENVIRONMENT.json", encode({
        "schema": "hepta.finite-f64.v11-ci.environment.v1",
        "head": head, "tree": tree, "python": sys.version, "tools": tools,
        "predecessor": str(predecessor), "artifact_from_same_workflow_attempt": True,
        "downloaded_posix_modes_preserved": False, "all_eight_source_modes_restored": True,
        "new_cold_execution": False, "new_qualification_inferred_from_v10": False,
    }))
    exclusive(evidence / "EXPECTED_COMMANDS.json", encode(expected_commands(evidence, predecessor)))
    (evidence / "commands").mkdir(mode=0o700)


def phase_start(evidence, phase):
    number = tuple(PHASES).index(phase)
    if number:
        require(read_json(evidence / ("PHASE_" + tuple(PHASES)[number - 1] + ".json")).get("complete") is True,
                "previous v11 phase incomplete")
    else:
        read_json(evidence / "SOURCE_BEFORE_V11.json")
    exclusive(evidence / ("PHASE_" + phase + ".start.json"), encode({
        "phase": phase, "started_monotonic_ns": time.monotonic_ns(),
        "work_cpu_ceiling_seconds": PHASES[phase][1], "total_wall_seconds": PHASES[phase][2],
    }))


def command_evidence(evidence, name):
    folder = evidence / "commands" / name
    require((folder / "returncode.txt").read_text().strip() == "0", "v11 command failed: " + name)
    argv = (folder / "argv.nul").read_bytes().split(b"\0")
    require(argv[-1] == b"", "complete v11 argv")
    decoded = [value.decode() for value in argv[:-1]]
    require(decoded == read_json(evidence / "EXPECTED_COMMANDS.json")[name], "v11 argv changed")
    fields = (folder / "time.txt").read_text().split()
    require(len(fields) == 5 and fields[4] == "0", "normal complete v11 timing")
    user, system, wall = (Decimal(value) for value in fields[:3])
    require(all(value.is_finite() and value >= 0 for value in (user, system, wall))
            and wall <= WALL[name], "v11 command wall/CPU values")
    return {"id": name, "argv": decoded, "returncode": 0, "wall_limit_seconds": WALL[name],
            "reported_user_seconds": str(user), "reported_system_seconds": str(system),
            "reported_wall_seconds": str(wall), "max_rss_kib": int(fields[3]),
            "stdout": pin(folder / "stdout.log"), "stderr": pin(folder / "stderr.log"),
            "timing": pin(folder / "time.txt"),
            "measurement_scope": "GNU time of original timeout wrapper and waited descendants; not whole-provider CPU"}


def phase_after(evidence, phase):
    names, cpu_limit, wall_limit = PHASES[phase]
    start = read_json(evidence / ("PHASE_" + phase + ".start.json"))
    commands = [command_evidence(evidence, name) for name in names]
    cpu = sum((Decimal(row["reported_user_seconds"]) + Decimal(row["reported_system_seconds"])
               for row in commands), Decimal(0))
    upper = cpu + Decimal("0.02") * len(commands)
    elapsed = time.monotonic_ns() - start["started_monotonic_ns"]
    require(upper <= cpu_limit and 0 <= elapsed <= wall_limit * 1000000000, "v11 phase budget")
    if phase == "H":
        report = read_json(evidence / "author.generate.json")
        generated = pin(ROOT / GENERATED[0], cap=1 << 20)
        inventory = report.get("inventory", {})
        rows = inventory.get("per_function", [])
        require(report.get("profile") == "hepta.hia.selfhost-keyword-finite-f64-div-sqrt-rne.v11"
                and report.get("path") == GENERATED[0]
                and report.get("source_bytes") == generated["bytes"]
                and report.get("source_sha256") == generated["sha256"]
                and report.get("native_or_vm_execution_performed") is False
                and report.get("qualified_native_compiler") is False, "actual v11 author binding")
        require(0 < inventory.get("functions", 0) == len(rows) <= 128
                and inventory.get("blocks") == sum(row["blocks"] for row in rows) <= 1536
                and inventory.get("operations") == sum(row["operations"] for row in rows) <= 8192
                and all(0 < row["blocks"] <= 256 and 0 <= row["ssa_names"] <= 2048 for row in rows),
                "unchanged author capacity limits")
        for name, count in (("H4", 12), ("H5", 2)):
            text = (evidence / "commands" / name / "stderr.log").read_text()
            require(len(re.findall(r"(?m)^Ran " + str(count) + r" tests in .+$", text)) == 1
                    and len(re.findall(r"(?m)^OK$", text)) == 1, "complete v11 zero-skip unittest domain")
        before = read_json(evidence / "SOURCE_BEFORE_V11.json")
        after = original.snapshot()
        changed = {name for name in set(before["files"]) | set(after["files"])
                   if before["files"].get(name) != after["files"].get(name)}
        require(changed <= set(GENERATED) and all(name in after["files"] for name in GENERATED),
                "only the two declared generated v11 files may change")
        exclusive(evidence / "SOURCE_AFTER_H.json", encode(after))
        for name in GENERATED:
            path = evidence / "generated" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            exclusive(path, (ROOT / name).read_bytes())
            require(pin(path) == after["files"][name], "v11 generated custody")
    if phase == "I":
        record = read_json(evidence / "v11-build/build.json")
        require(record.get("status") == "NATIVE_FINITE_F64_DIV_SQRT_BUNDLE_BUILT_NOT_ARITHMETIC_QUALIFIED"
                and record.get("finite_arithmetic_qualified") is False
                and record.get("successor_bundle_identical") is True
                and record.get("classic_successor_identical") is True
                and set(record.get("components", {})) == {"initializer", "semantic", "packer"},
                "v11 native build result")
        require(all(row.get("successor_image_identical") is True
                    and type(row.get("native_compile_receipt")) is dict
                    and type(row.get("successor_native_compile_receipt")) is dict
                    for row in record["components"].values())
                and all(type(record.get(key)) is dict for key in
                        ("native_packer_receipt", "successor_packer_receipt", "classic_native_compile_receipt")),
                "all nine original native build receipts")
    if phase == "J":
        record = read_json(evidence / "v11-qualification/qualification.json")
        observations = record.get("observations", [])
        counts = {"compile": 6, "returned": 60, "sigill-output-unchanged": 9, "compiler-refusal": 21}
        require(record.get("status") == "FINITE_F64_DIV_SQRT_NATIVE_QUALIFIED"
                and record.get("source_and_build_unchanged") is True
                and record.get("case_counts") == counts and len(observations) == 96,
                "complete v11 96 native observations")
        pairs = [[row.get("kind"), row.get("case")] for row in observations]
        require(pairs == EXPECTED_J, "complete ordered96 domain with original63 retained exactly once")
    if phase != "H":
        require(original.snapshot() == read_json(evidence / "SOURCE_AFTER_H.json"), "v11 source changed")
    exclusive(evidence / ("PHASE_" + phase + ".json"), encode({
        "phase": phase, "complete": True, "commands": commands, "elapsed_monotonic_ns": elapsed,
        "reported_command_cpu_seconds": str(cpu), "two_decimal_rendering_upper_seconds": str(upper),
        "work_cpu_ceiling_seconds": cpu_limit, "whole_phase_cpu_proved": False,
        "phase_metadata_cpu_excluded_from_gnu_time": True,
    }))


def finish(evidence):
    failure, phases = None, {}
    try:
        for phase in PHASES:
            record = read_json(evidence / ("PHASE_" + phase + ".json"))
            require(record.get("complete") is True, "v11 phase incomplete: " + phase)
            phases[phase] = record
        require(original.snapshot() == read_json(evidence / "SOURCE_AFTER_H.json"), "v11 final source changed")
        environment = read_json(evidence / "ENVIRONMENT.json")
        require(predecessor_inputs(Path(environment["predecessor"]))
                == read_json(evidence / "PREDECESSOR_INPUTS.json"), "consumed predecessor changed")
        for tool in environment["tools"].values():
            require(pin(tool["path"], cap=1 << 30)
                    == {key: tool[key] for key in ("bytes", "sha256", "git_blob", "mode")},
                    "v11 executable changed")
    except BaseException as error:
        failure = type(error).__name__ + ": " + str(error)[:2048]
    summary = {
        "schema": "hepta.finite-f64.v11-cli-ci.result.v1",
        "status": "V11_ORIGINAL_BACKEND_QUALIFIED" if failure is None else "INCOMPLETE_OR_FAILED",
        "complete": failure is None, "failure": failure, "completed_phases": list(phases),
        "new_cold_executions": 0, "new_model_calls": 0,
        "old_v10_result_relabelled_v11": False, "whole_provider_cpu_proved": False,
        "scope": "v11 author capacity;5 div/sqrt VM+7 State VM tests;2 direct-native;9build;96 selfhost observations",
        "law_step_native_qualification": False, "whole_hcsn_forward": False, "service_qualified": False,
    }
    exclusive(evidence / "SUMMARY.json", encode(summary))
    files = {}
    for directory, dirs, names in os.walk(evidence, followlinks=False):
        directory = Path(directory)
        dirs.sort()
        require(all(not (directory / name).is_symlink() for name in dirs), "evidence directory symlink")
        for name in sorted(names):
            path = directory / name
            files[path.relative_to(evidence).as_posix()] = pin(path, cap=1 << 30)
    exclusive(evidence / "OUTPUT_MANIFEST.json", encode({"files": files, "complete": failure is None}))
    print(json.dumps(summary, sort_keys=True))
    return 0 if failure is None else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("initialize", "phase-start", "phase-after", "finish"))
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--predecessor", type=Path)
    parser.add_argument("--phase", choices=tuple(PHASES))
    args = parser.parse_args()
    evidence = args.evidence.absolute()
    if args.action == "initialize":
        require(args.predecessor is not None, "same-run predecessor artifact required")
        initialize(evidence, args.predecessor.absolute())
    elif args.action == "finish":
        return finish(evidence)
    else:
        require(args.phase is not None, "v11 phase required")
        (phase_start if args.action == "phase-start" else phase_after)(evidence, args.phase)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
