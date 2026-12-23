"""Replay concrete accepted-Core borrow checker states with the pinned Lean kernel.

This qualification concerns observed static capability transitions only. It is
not a generic proof of Python admission, heap execution, machine code or a
permission to execute an artifact.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from tools.hia_capability_trace import (
    MODEL_BLOBS, PROFILE, capture, identity, render, require, selected_reference_checker,
)
from tools.hia_core_source_identity import _source_state

SCHEMA = "hepta.hia.actual-checker-borrow-qualification.v1"
THEOREMS = frozenset({
    "actual_prefix_safe", "actual_access_exclusive", "actual_all_local_resources_discharged",
})
ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
CASES = tuple(ROOT / ("formal/borrow_trace_cases/" + name + ".hepta")
              for name in ("shared_siblings", "nested_reborrow", "parallel_roots"))
SOURCE_FILES = tuple(sorted({
    *("hepta/" + name for name in CORE_ADMISSION_SOURCE_FILES),
    "hepta/__init__.py", *MODEL_BLOBS,
    "formal/toolchain-lock.json", "formal/proof-dependencies.txt",
    "tools/hia_capability_trace.py", "tools/qualify_hia_capability_trace.py",
    "tools/hia_core_source_identity.py",
}))
LIMITS = [
    "Each theorem concerns the observed static states of this particular accepted Core source.",
    "The profile is primitive v6, one function, one straight-line block, scalar parameters/returns and local buffers.",
    "Every actual instruction is retained; unsupported opcodes, transitions, native helper selections and control flow are refused.",
    "Pure scalar instructions retain an unchanged resource state; their arithmetic semantics are not proved by this trace.",
    "Allocation success, bounds, byte initialization, runtime traps and concrete memory contents are not modeled.",
    "Calls, loops, CFG edges, chains, external capabilities and resource-bearing interfaces are outside this profile.",
    "Python source-to-model export and Python admission are hash-bound observations, not universally proved implementations.",
    "The reviewed Lean model, kernel and observed support files, CPython, operating system and host remain trusted.",
    "Source and toolchain observations require a fresh trusted process and stable local files; they do not attest a hostile host.",
    "A serialized receipt grants no loading, execution, deployment or adoption authority.",
]


def file_digest(path):
    value = sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def source_identity():
    return {name: file_digest(ROOT / name) for name in SOURCE_FILES}


def checkout_identity(expected_head, *, required_sources=SOURCE_FILES):
    if expected_head is None:
        return None
    require(re.fullmatch(r"[0-9a-f]{40}", expected_head) is not None, "full expected HEAD required")
    top = subprocess.check_output(
        ["git", "--no-replace-objects", "rev-parse", "--show-toplevel"], cwd=ROOT, text=True).strip()
    require(Path(top).resolve() == ROOT, "qualification root is not the checkout root")
    state = _source_state()
    require(state["head"] == expected_head and state["status"] == "", "exact clean expected HEAD required")
    require(set(required_sources) <= set(state["files"]), "qualification source missing from expected tree")
    return {"head": state["head"], "tree": state["tree"],
            "files": len(state["files"]),
            "file_inventory_sha256": sha256(json.dumps(
                state["files"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


def support_identity(executable):
    root = executable.parent.parent
    names = ["lib/lean/libInit_shared.so", "lib/lean/libleanshared.so", "lib/lean/libleanshared_1.so"]
    names += ["lib/lean/" + line for line in
              (ROOT / "formal/proof-dependencies.txt").read_text().splitlines()
              if line and not line.startswith("#")]
    return {name: file_digest(root / name) for name in names}


def theorem_dependencies(log):
    matches = re.findall(
        r"^'HiaActualBorrowTrace\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    matches += [(name, "") for name in re.findall(
        r"^'HiaActualBorrowTrace\.([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(matches) == len(THEOREMS) and {name for name, _ in matches} == THEOREMS,
            "Lean theorem dependency inventory differs")
    result = {name: [v.strip() for v in axioms.split(",") if v.strip()] for name, axioms in matches}
    require(all(set(used) <= ALLOWED_AXIOMS for used in result.values()), "unexpected theorem axioms")
    require("error:" not in log and "sorryAx" not in log, "proof contains an error or placeholder")
    return result


def run_lean(executable, source, *, deadline=None, module_output=None, import_paths=()):
    started = time.monotonic()
    environment = dict(os.environ)
    environment.pop("LEAN_PATH", None)
    environment.pop("LEAN_SRC_PATH", None)
    environment["LEAN_SYSROOT"] = str(executable.parent.parent)
    if import_paths:
        environment["LEAN_PATH"] = os.pathsep.join(str(path) for path in import_paths)
    # Synchronous elaboration still kernel-checks every declaration and axiom
    # query. Pin one worker too: host CPU discovery need not reflect the CPU
    # allowance of this process, even when asynchronous elaboration is off.
    command = [str(executable)]
    if module_output is not None:
        command += ["-o", str(module_output)]
    command += ["-DElab.async=false", "-j1", str(source)]
    remaining = None if deadline is None else deadline - started
    seconds = 60 if remaining is None else min(60, remaining)
    constraint = "whole_gate_deadline" if remaining is not None and remaining <= 60 else "case_timeout"
    metrics = {"phase": source.stem, "started_monotonic": started, "kernel_threads": 1,
               "whole_gate_seconds_remaining_at_start": remaining,
               "timeout_seconds": max(0.0, seconds), "deadline_constraint": constraint}
    if seconds <= 0:
        return metrics | {"returncode": None, "raw_returncode": None, "timed_out": True,
            "timeout_reason": "whole_gate_deadline_before_launch", "launched": False,
            "elapsed_seconds": 0.0, "stdout": "", "stderr": "", "command": command}
    try:
        completed = subprocess.run(command, cwd=source.parent, env=environment,
                                   capture_output=True, text=True, timeout=seconds)
        result = {"returncode": completed.returncode, "raw_returncode": completed.returncode,
                  "timed_out": False, "timeout_reason": None,
                  "stdout": completed.stdout, "stderr": completed.stderr}
    except subprocess.TimeoutExpired as error:
        decode = lambda value: value.decode("utf-8", "replace") if isinstance(value, bytes) else value or ""
        result = {"returncode": None, "raw_returncode": None, "timed_out": True,
                  "timeout_reason": constraint,
                  "stdout": decode(error.stdout), "stderr": decode(error.stderr)}
    finished = time.monotonic()
    if deadline is not None and finished > deadline:
        # Keep the observed exit status even when the deadline makes it unusable
        # for qualification. A late zero exit is not an accepted proof, and a
        # late nonzero exit is not an accepted negative control.
        result.update(returncode=None, timed_out=True,
                      timeout_reason="whole_gate_deadline" if result["timed_out"] else "whole_gate_deadline_after_exit")
    require(len(result["stdout"].encode()) + len(result["stderr"].encode()) <= 1 << 20,
            "Lean output budget exceeded")
    result.update(metrics, command=command, launched=True, elapsed_seconds=finished - started)
    return result


def lean_failure_message(process, message):
    """Distinguish an unfinished check from a completed semantic refusal."""
    if not process["timed_out"]:
        return message
    reason = process.get("timeout_reason", process.get("deadline_constraint", "kernel_timeout"))
    return ("Lean qualification budget exhausted (" + reason + "): " + message
            + "; phase=" + str(process.get("phase", process.get("failed_unit", "unknown")))
            + "; elapsed_seconds=" + str(process.get("elapsed_seconds"))
            + "; raw_returncode=" + str(process.get("raw_returncode")))


def qualify(lean, output_directory, *, core_paths=CASES, expected_head=None):
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "started",
        "expected_head": expected_head, "cases": [], "limits": list(LIMITS),
        "claims": {
            "actual_core_admission_and_block_checker_replay_completed": False,
            "every_observed_capability_prefix_proved_closed_unique_compatible": False,
            "observed_accessible_alias_exclusion_proved": False,
            "normal_return_local_resource_discharge_proved": False,
            "python_checker_general_soundness_proved": False,
            "python_exporter_general_refinement_proved": False,
            "runtime_heap_or_machine_execution_proved": False,
            "calls_or_loops_proved": False,
            "whole_language_soundness_proved": False,
            "receipt_authorizes_execution": False,
        },
    }
    write_json(output / "report.json", report)
    try:
        selected_reference_checker()
        paths = tuple(Path(path).resolve(strict=True) for path in core_paths)
        require(1 <= len(paths) <= 16, "one to sixteen Core inputs required")
        require(len(paths) == len(set(paths)), "Core input list contains duplicate paths")
        before = source_identity()
        checkout = checkout_identity(expected_head)
        executable = Path(lean).resolve(strict=True)
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        binary = file_digest(executable)
        require(binary == lock["lean_binary_sha256"], "Lean must match the pinned binary SHA-256")
        support = support_identity(executable)
        write_json(output / "lean-support-files.json", support)
        report.update({
            "source_identity": before, "source_checkout": checkout,
            "lean": {"path": str(executable), "version": lock["version"],
                     "binary_sha256": binary, "archive_sha256": lock["archive_sha256"],
                     "support_files": len(support),
                     "support_manifest_sha256": file_digest(output / "lean-support-files.json")},
            "python": {"implementation": sys.implementation.name, "version": sys.version,
                       "executable": sys.executable, "executable_sha256": file_digest(sys.executable)},
        })
        inputs = []
        for number, path in enumerate(paths):
            raw = path.read_bytes()
            require(0 < len(raw) <= 1 << 20, "Core input bound differs")
            inputs.append(raw)
            trace = capture(raw)
            proof = render(trace)
            case_output = output / ("case_" + str(number))
            case_output.mkdir()
            (case_output / "source.core.json").write_bytes(raw)
            (case_output / "canonical.core.json").write_text(trace["canonical_core_text"], encoding="utf-8")
            write_json(case_output / "checker-trace.json", trace)
            proof_path = case_output / "actual-borrow.lean"
            proof_path.write_text(proof, encoding="utf-8")
            case = {
                "source_path": str(path), "source": identity(raw),
                "canonical_core": trace["canonical_core"],
                "operation_count": len(trace["observations"]),
                "capability_names": trace["names"],
                "trace_sha256": file_digest(case_output / "checker-trace.json"),
                "generated_lean_sha256": file_digest(proof_path),
                "all_instructions_retained": len(trace["observations"]) + 1 == len(trace["states"]),
                "kernel_checked": False,
            }
            report["cases"].append(case)
            write_json(output / "report.json", report)
            result = run_lean(executable, proof_path)
            write_json(case_output / "process.json", result)
            (case_output / "stdout.txt").write_text(result["stdout"], encoding="utf-8")
            (case_output / "stderr.txt").write_text(result["stderr"], encoding="utf-8")
            case["process"] = {"returncode": result["returncode"], "timed_out": result["timed_out"],
                               "sha256": file_digest(case_output / "process.json")}
            require(result["returncode"] == 0 and not result["timed_out"], "Lean rejected actual borrow trace")
            case["theorems"] = theorem_dependencies(result["stdout"] + result["stderr"])
            require(proof_path.read_text(encoding="utf-8") == proof, "Lean input changed during replay")
            case["kernel_checked"] = True
        require(source_identity() == before, "checker/model/qualification source changed during replay")
        require(checkout_identity(expected_head) == checkout, "source checkout changed during replay")
        require([path.read_bytes() for path in paths] == inputs, "original Core input changed during replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during replay")
        selected_reference_checker()
        for claim in (
            "actual_core_admission_and_block_checker_replay_completed",
            "every_observed_capability_prefix_proved_closed_unique_compatible",
            "observed_accessible_alias_exclusion_proved",
            "normal_return_local_resource_discharge_proved",
        ):
            report["claims"][claim] = True
        report.update(ok=True, status="passed")
    except Exception as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
        write_json(output / "report.json", report)
        raise
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--core", action="append", help="actual primitive v6 Core source; repeat up to sixteen times")
    args = parser.parse_args()
    result = qualify(args.lean, args.output_directory, core_paths=args.core or CASES,
                     expected_head=args.expected_head)
    print(json.dumps({"ok": result["ok"], "profile": PROFILE,
                      "cases": len(result["cases"]), "expected_head": args.expected_head}, sort_keys=True))


if __name__ == "__main__":
    main()
