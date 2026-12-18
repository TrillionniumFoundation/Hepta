"""Qualify actual returned-loan calls and cyclic caller CFG resource invariants."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_capability_call_cfg_trace import PROFILE, capture, render
from tools.hia_capability_trace import identity, require, selected_reference_checker
from tools.qualify_hia_capability_call_trace import SOURCE_FILES as CALL_SOURCES
from tools.qualify_hia_capability_trace import (
    file_digest, write_json, checkout_identity, support_identity, run_lean, ALLOWED_AXIOMS,
)

SCHEMA = "hepta.hia.actual-checker-call-cfg-borrow-qualification.v1"
SOURCE_FILES = tuple(sorted(set(CALL_SOURCES) | {
    "formal/HiaCapabilityCallCfg.lean", "tools/hia_capability_call_cfg_trace.py",
    "tools/qualify_hia_capability_call_cfg_trace.py",
}))
CASES = tuple(ROOT / ("formal/call_cfg_borrow_trace_cases/" + name + ".hepta")
              for name in ("loop_shared_returns", "loop_mutable_returns"))
THEOREMS = frozenset({
    "actual_call_cfg_transitions_refine", "actual_call_cfg_all_observed_prefixes_safe",
    "actual_call_cfg_contexts_and_returns_valid", "actual_call_cfg_all_edges_transfer",
    "actual_call_cfg_any_finite_walk_safe", "actual_call_cfg_arbitrary_cycle_iterations",
    "actual_call_cfg_access_exclusive", "actual_call_cfg_normal_returns_discharged",
    "actual_call_cfg_declaration_ids_unique",
})
PROVED_CLAIMS = (
    "actual_caller_callee_expanded_and_transfer_checkers_replayed",
    "production_leaf_expansion_trace_check_completed",
    "observed_source_transitions_proved_to_refine_resource_flow",
    "observed_caller_callee_and_expanded_capability_prefixes_proved_safe",
    "observed_call_context_frame_return_loans_and_finishes_proved",
    "all_original_and_expanded_cfg_edges_proved_transfer",
    "all_finite_recorded_resource_graph_walks_proved_safe",
    "recorded_returned_loan_call_cycle_proved_repeatable_for_all_natural_counts",
    "accessible_alias_exclusion_along_finite_resource_walks_proved",
    "normal_entry_local_resource_discharge_proved",
    "observed_resource_declaration_ids_proved_unique",
)
LIMITS = [
    "The input is concrete accepted primitive v8 Core with one scalar export, 2-4 functions and 2-8 caller blocks.",
    "There are 1-8 calls to noncalling single-block borrowed-view leaves; each leaf declares returned loans.",
    "All source caller operations, expanded operations, callee operations, normal finishes and CFG transfers are retained.",
    "The ordinary source and expanded checkers and the independent production ordered-expansion checker all run.",
    "Each CFG edge preserves every local capability, its full root/parent fields and the capability list order.",
    "Actual predecessor states, including backedges, agree in both original and expanded production checker observations.",
    "Other valid CFG projections or list reorderings, owner/chain call interfaces, nested calls and recursion are refused.",
    "Read formals may share an actual name or root; actual callee permissions remain typed and local declarations stay fresh.",
    "Return contracts bind exact actual parents and preserve the full caller frame, including explicit loan forwarding.",
    "There are at most 128 expanded operations, 128 scoped resource names and 16 simultaneously live capabilities.",
    "Lean proves every finite walk in the recorded static resource graph preserves Closed, Unique and Compatible.",
    "A reachable recorded cycle containing an actual returned-loan call can be repeated for every natural iteration count.",
    "Both branch edges are allowed by the resource graph; scalar feasibility and concrete source execution are not represented.",
    "Resource name freshness concerns currently live capabilities; temporal allocation identities are not modeled.",
    "Loop termination, liveness, fuel, call-depth budgets and runtime failure paths are separate unproved obligations.",
    "Scalar arithmetic, allocation success, heap bytes, bounds, initialization, stack execution and machine calls are not proved.",
    "The Python checker, exporter and expander do not receive a universal refinement or whole-language soundness theorem.",
    "ABIs, concurrency, native execution, installation and deployment are outside these resource-graph theorems.",
    "The pinned Lean support files, fresh trusted CPython process, host and operating system remain trusted.",
    "The serialized receipt grants no execution, loading, installation, deployment or adoption authority.",
]


def source_identity():
    return {name: file_digest(ROOT / name) for name in SOURCE_FILES}


def theorem_dependencies(log):
    prefix = "HiaActualCallCfgBorrowTrace"
    found = re.findall(r"^'" + prefix + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    found += [(name, "") for name in re.findall(
        r"^'" + prefix + r"\.([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(found) == len(THEOREMS) and {name for name, _ in found} == THEOREMS,
            "call-CFG theorem dependency inventory differs")
    result = {name: [part.strip() for part in axioms.split(",") if part.strip()] for name, axioms in found}
    require(all(set(used) <= ALLOWED_AXIOMS for used in result.values()), "unexpected call-CFG theorem axioms")
    require("error:" not in log and "sorryAx" not in log, "call-CFG proof contains an error or placeholder")
    return result


def qualify(lean, output_directory, *, core_paths=CASES, expected_head=None):
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "started",
        "expected_head": expected_head, "cases": [], "limits": list(LIMITS),
        "claims": {
            **{name: False for name in PROVED_CLAIMS},
            "python_checker_exporter_or_expander_general_refinement_proved": False,
            "scalar_loop_execution_feasibility_termination_or_liveness_proved": False,
            "runtime_call_heap_or_machine_execution_proved": False,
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
            proof_path = directory / "actual-call-cfg-borrow.lean"
            proof_path.write_text(proof, encoding="utf-8")
            contexts = [context for block in trace["blocks"] for context in block["contexts"]]
            case = {
                "source_path": str(path), "source": identity(raw),
                "canonical_core": trace["canonical_core"], "expanded_core": trace["expanded_core"],
                "block_count": len(trace["blocks"]), "call_count": len(contexts),
                "source_operation_count": sum(len(block["source_observations"]) for block in trace["blocks"]),
                "expanded_operation_count": sum(len(block["observations"]) for block in trace["blocks"]),
                "callee_operation_count": sum(len(context["callee_observations"]) for context in contexts),
                "returned_loan_count": sum(len(context["returns"]) for context in contexts),
                "cfg_edge_count": len(trace["edges"]), "graph_transition_count": len(trace["transitions"]),
                "cycle_start": trace["cycle_start"],
                "cycle_transition_indices": trace["cycle_transition_indices"],
                "entry_path_transition_indices": trace["entry_path_transition_indices"],
                "normal_return_nodes": trace["normal_returns"],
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
                    "Lean rejected actual call-CFG-borrow trace")
            case["theorems"] = theorem_dependencies(process["stdout"] + process["stderr"])
            require(proof_path.read_text(encoding="utf-8") == proof, "call-CFG proof input changed during replay")
            case["kernel_checked"] = True
        require(source_identity() == sources, "call-CFG checker/model/qualification source changed during replay")
        require(checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "source checkout changed during call-CFG replay")
        require([path.read_bytes() for path in paths] == original_inputs, "original Core changed during call-CFG replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during call-CFG replay")
        selected_reference_checker()
        for name in PROVED_CLAIMS:
            report["claims"][name] = True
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
