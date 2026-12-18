"""Qualify actual accepted v8 leaf calls and borrowed-return contexts with Lean."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_optimization import CHECKER_SOURCE_FILES
from tools.hia_capability_call_trace import PROFILE, capture, render
from tools.hia_capability_trace import identity, require, selected_reference_checker
from tools.qualify_hia_capability_trace import (
    SOURCE_FILES as STRAIGHT_SOURCES, file_digest, write_json, checkout_identity,
    support_identity, run_lean, ALLOWED_AXIOMS,
)

SCHEMA = "hepta.hia.actual-checker-call-borrow-qualification.v1"
SOURCE_FILES = tuple(sorted(set(STRAIGHT_SOURCES) | {
    *("hepta/" + name for name in CHECKER_SOURCE_FILES),
    "hepta/hia_call_expansion.py", "formal/HiaCapabilityCalls.lean",
    "tools/hia_capability_cfg_trace.py", "tools/hia_capability_call_trace.py",
    "tools/qualify_hia_capability_call_trace.py",
}))
CASES = tuple(ROOT / ("formal/call_borrow_trace_cases/" + name + ".hepta")
              for name in ("aliased_shared_mixed", "composed_shared", "mutable_swapped"))
THEOREMS = frozenset({
    "actual_call_world_prefix_safe", "actual_original_caller_prefix_safe", "actual_callee_prefix_safe",
    "actual_call_contexts_valid", "actual_call_returns_and_finishes_valid", "actual_call_declaration_ids_unique",
    "actual_call_access_exclusive", "actual_entry_resources_discharged",
})
LIMITS = [
    "The theorems concern observed static capability states of these concrete accepted primitive v8 Core sources.",
    "The profile has one scalar export, 2-4 one-block functions, and 1-8 calls to noncalling borrowed-view leaves.",
    "All original caller, callee and actual expanded operations and normal returns are retained.",
    "There are at most 128 expanded operations, 128 global resource declarations and 16 live capabilities.",
    "The production leaf expander and independent ordered-trace checker both run, and both Core programs are ordinarily admitted.",
    "Read formal parameters may alias actual names or roots; fresh local declarations stay injective and disjoint from the caller frame.",
    "Each callee also has its own typed Step trace; a read formal does not acquire the permission of a mutable actual.",
    "Every actual callee prefix projects its local name, root, parent and origin fields onto the full retained caller frame.",
    "Normal finishes and return_loans bind each returned capability to its exact actual parent, with explicit forwarding events.",
    "This is finite static call-context composition, not a universal proof of the Python checker, exporter or expander.",
    "Owner/chain call interfaces, nested callee calls, recursion, loops, CFG edges and other opcodes are outside this profile.",
    "Scalar arithmetic, allocation success, concrete heap bytes, bounds, initialization, traps, stack execution and machine calls are not proved.",
    "VM fuel, call-depth budgets, runtime failure states, ABIs and concurrency are not covered by the call-context theorem.",
    "The pinned Lean toolchain, observed support files, fresh trusted CPython process, host and operating system remain trusted.",
    "The serialized receipt grants no execution, loading, installation, deployment or adoption authority.",
]


def source_identity():
    return {name: file_digest(ROOT / name) for name in SOURCE_FILES}


def theorem_dependencies(log):
    prefix = "HiaActualCallBorrowTrace"
    found = re.findall(r"^'" + prefix + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    found += [(name, "") for name in re.findall(
        r"^'" + prefix + r"\.([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(found) == len(THEOREMS) and {name for name, _ in found} == THEOREMS,
            "call theorem dependency inventory differs")
    result = {name: [part.strip() for part in axioms.split(",") if part.strip()] for name, axioms in found}
    require(all(set(used) <= ALLOWED_AXIOMS for used in result.values()), "unexpected call theorem axioms")
    require("error:" not in log and "sorryAx" not in log, "call proof contains an error or placeholder")
    return result


def qualify(lean, output_directory, *, core_paths=CASES, expected_head=None):
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "started",
        "expected_head": expected_head, "cases": [], "limits": list(LIMITS),
        "claims": {
            "actual_caller_callee_and_expanded_checkers_replayed": False,
            "production_leaf_expansion_trace_check_completed": False,
            "observed_caller_callee_and_expanded_capability_prefixes_proved_safe": False,
            "observed_call_context_and_frame_projection_proved": False,
            "observed_return_loans_and_normal_finishes_proved": False,
            "observed_resource_declaration_ids_proved_unique": False,
            "observed_accessible_alias_exclusion_proved": False,
            "normal_entry_local_resource_discharge_proved": False,
            "python_checker_exporter_or_expander_general_refinement_proved": False,
            "runtime_call_heap_or_machine_execution_proved": False,
            "recursion_loop_execution_or_termination_proved": False,
            "whole_language_soundness_proved": False,
            "receipt_authorizes_execution": False,
        },
    }
    write_json(output / "report.json", report)
    try:
        selected_reference_checker()
        paths = tuple(Path(path).resolve(strict=True) for path in core_paths)
        require(1 <= len(paths) <= 16 and len(paths) == len(set(paths)),
                "one to sixteen distinct Core inputs required")
        sources = source_identity()
        checkout = checkout_identity(expected_head, required_sources=SOURCE_FILES)
        executable = Path(lean).resolve(strict=True)
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        binary = file_digest(executable)
        require(binary == lock["lean_binary_sha256"], "Lean must match the pinned binary SHA-256")
        support = support_identity(executable)
        write_json(output / "lean-support-files.json", support)
        report.update({
            "source_identity": sources, "source_checkout": checkout,
            "lean": {"path": str(executable), "version": lock["version"],
                     "binary_sha256": binary, "archive_sha256": lock["archive_sha256"],
                     "support_files": len(support),
                     "support_manifest_sha256": file_digest(output / "lean-support-files.json")},
            "python": {"implementation": sys.implementation.name, "version": sys.version,
                       "executable": sys.executable, "executable_sha256": file_digest(sys.executable)},
        })
        original_inputs = []
        for index, path in enumerate(paths):
            raw = path.read_bytes()
            require(0 < len(raw) <= 1 << 20, "Core input bound differs")
            original_inputs.append(raw)
            trace, directory = capture(raw), output / ("case_" + str(index))
            proof = render(trace)
            directory.mkdir()
            (directory / "source.hepta").write_bytes(raw)
            (directory / "canonical.hepta").write_text(trace["canonical_core_text"], encoding="utf-8")
            (directory / "expanded.hepta").write_text(trace["expanded_core_text"], encoding="utf-8")
            write_json(directory / "checker-trace.json", trace)
            proof_path = directory / "actual-call-borrow.lean"
            proof_path.write_text(proof, encoding="utf-8")
            case = {
                "source_path": str(path), "source": identity(raw),
                "canonical_core": trace["canonical_core"], "expanded_core": trace["expanded_core"],
                "call_count": len(trace["contexts"]),
                "source_operation_count": len(trace["caller_checkpoints"]) - 1,
                "expanded_operation_count": len(trace["observations"]),
                "callee_operation_count": sum(len(context["callee_observations"]) for context in trace["contexts"]),
                "returned_loan_count": sum(len(context["returns"]) for context in trace["contexts"]),
                "production_expansion_verification": trace["expansion_verification"],
                "trace_sha256": file_digest(directory / "checker-trace.json"),
                "generated_lean_sha256": file_digest(proof_path), "kernel_checked": False,
            }
            report["cases"].append(case)
            write_json(output / "report.json", report)
            process = run_lean(executable, proof_path)
            write_json(directory / "process.json", process)
            (directory / "stdout.txt").write_text(process["stdout"], encoding="utf-8")
            (directory / "stderr.txt").write_text(process["stderr"], encoding="utf-8")
            case["process"] = {"returncode": process["returncode"], "timed_out": process["timed_out"],
                               "sha256": file_digest(directory / "process.json")}
            require(process["returncode"] == 0 and not process["timed_out"],
                    "Lean rejected actual call-borrow trace")
            case["theorems"] = theorem_dependencies(process["stdout"] + process["stderr"])
            require(proof_path.read_text(encoding="utf-8") == proof, "call proof input changed during replay")
            case["kernel_checked"] = True
        require(source_identity() == sources, "call checker/model/qualification source changed during replay")
        require(checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "source checkout changed during call replay")
        require([path.read_bytes() for path in paths] == original_inputs, "original Core changed during call replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during call replay")
        selected_reference_checker()
        for key in (
            "actual_caller_callee_and_expanded_checkers_replayed",
            "production_leaf_expansion_trace_check_completed",
            "observed_caller_callee_and_expanded_capability_prefixes_proved_safe",
            "observed_call_context_and_frame_projection_proved",
            "observed_return_loans_and_normal_finishes_proved",
            "observed_resource_declaration_ids_proved_unique",
            "observed_accessible_alias_exclusion_proved",
            "normal_entry_local_resource_discharge_proved",
        ):
            report["claims"][key] = True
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
    parser.add_argument("--core", action="append")
    args = parser.parse_args()
    result = qualify(args.lean, args.output_directory, core_paths=args.core or CASES,
                     expected_head=args.expected_head)
    print(json.dumps({"ok": result["ok"], "profile": PROFILE, "cases": len(result["cases"]),
                      "expected_head": args.expected_head}, sort_keys=True))


if __name__ == "__main__":
    main()
