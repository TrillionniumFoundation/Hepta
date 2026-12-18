"""Qualify actual accepted-Core CFG capability transitions with pinned Lean."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_capability_cfg_trace import PROFILE, capture, render
from tools.hia_capability_trace import identity, require, selected_reference_checker
from tools.qualify_hia_capability_trace import (
    SOURCE_FILES as STRAIGHT_SOURCES, file_digest, write_json, checkout_identity,
    support_identity, run_lean, ALLOWED_AXIOMS,
)

SCHEMA = "hepta.hia.actual-checker-cfg-borrow-qualification.v1"
SOURCE_FILES = tuple(sorted(set(STRAIGHT_SOURCES) | {
    "tools/hia_capability_cfg_trace.py", "tools/qualify_hia_capability_cfg_trace.py",
}))
CASES = tuple(ROOT / ("formal/cfg_borrow_trace_cases/" + name + ".core.json")
              for name in ("diamond_shared", "loop_reborrow"))
THEOREMS = frozenset({
    "actual_cfg_prefix_safe", "actual_cfg_edges_refine", "actual_cfg_access_exclusive",
    "actual_cfg_normal_returns_discharged",
})
LIMITS = [
    "The theorem concerns observed static capability states and transfers of these concrete accepted Core sources.",
    "The explicit profile is primitive v6, one scalar-interface function, 2-8 blocks, local buffers and selected operations.",
    "At most 128 instructions, 64 scoped resource names and 16 live capabilities are admitted.",
    "All actual instructions, terminators and outgoing edges are retained; CFG joins and revisited blocks must agree exactly.",
    "The recorded resource order must survive each edge; otherwise even an accepted program is outside this profile.",
    "The finite actual SSA injection is extended to a total injective Nat renaming checked by Lean.",
    "Calls, external/resource-bearing interfaces, chains and selected native helpers are outside the profile.",
    "Scalar values, branch predicates, loop iteration arithmetic, progress and termination are not proved.",
    "Concrete heap bytes, bounds, initialization, traps, machine instructions, ABIs and concurrency are not modeled.",
    "The Python checker and exporter are source-bound observations, not universally proved implementations.",
    "A fresh trusted Python process, the observed pinned Lean toolchain, host and operating system remain trusted.",
    "The serialized receipt grants no execution, loading, installation or adoption authority.",
]


def source_identity():
    return {name: file_digest(ROOT / name) for name in SOURCE_FILES}


def theorem_dependencies(log):
    prefix = "HiaActualCfgBorrowTrace"
    found = re.findall(r"^'" + prefix + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    found += [(name, "") for name in re.findall(
        r"^'" + prefix + r"\.([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(found) == len(THEOREMS) and {name for name, _ in found} == THEOREMS,
            "CFG theorem dependency inventory differs")
    result = {name: [v.strip() for v in axioms.split(",") if v.strip()] for name, axioms in found}
    require(all(set(used) <= ALLOWED_AXIOMS for used in result.values()), "unexpected CFG theorem axioms")
    require("error:" not in log and "sorryAx" not in log, "CFG proof contains an error or placeholder")
    return result


def qualify(lean, output_directory, *, core_paths=CASES, expected_head=None):
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "started",
              "expected_head": expected_head, "cases": [], "limits": list(LIMITS),
              "claims": {
                  "actual_block_and_cfg_checker_replay_completed": False,
                  "observed_capability_prefixes_proved_closed_unique_compatible": False,
                  "every_observed_cfg_edge_proved_model_transfer": False,
                  "observed_accessible_alias_exclusion_proved": False,
                  "normal_return_local_resource_discharge_proved": False,
                  "python_checker_or_exporter_general_refinement_proved": False,
                  "loop_execution_arithmetic_or_termination_proved": False,
                  "calls_proved": False, "runtime_heap_or_machine_execution_proved": False,
                  "whole_language_soundness_proved": False, "receipt_authorizes_execution": False}}
    write_json(output / "report.json", report)
    try:
        selected_reference_checker()
        paths = tuple(Path(path).resolve(strict=True) for path in core_paths)
        require(1 <= len(paths) <= 16 and len(paths) == len(set(paths)), "one to sixteen distinct Core inputs required")
        sources, checkout = source_identity(), checkout_identity(expected_head, required_sources=SOURCE_FILES)
        executable = Path(lean).resolve(strict=True)
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        binary = file_digest(executable)
        require(binary == lock["lean_binary_sha256"], "Lean must match the pinned binary SHA-256")
        support = support_identity(executable)
        write_json(output / "lean-support-files.json", support)
        report.update({"source_identity": sources, "source_checkout": checkout,
                       "lean": {"path": str(executable), "version": lock["version"],
                                "binary_sha256": binary, "archive_sha256": lock["archive_sha256"],
                                "support_manifest_sha256": file_digest(output / "lean-support-files.json")},
                       "python": {"implementation": sys.implementation.name, "version": sys.version,
                                  "executable": sys.executable, "executable_sha256": file_digest(sys.executable)}})
        original_inputs = []
        for index, path in enumerate(paths):
            raw = path.read_bytes()
            require(0 < len(raw) <= 1 << 20, "Core input bound differs")
            original_inputs.append(raw)
            trace, directory = capture(raw), output / ("case_" + str(index))
            proof = render(trace)
            directory.mkdir()
            (directory / "source.core.json").write_bytes(raw)
            (directory / "canonical.core.json").write_text(trace["canonical_core_text"], encoding="utf-8")
            write_json(directory / "checker-trace.json", trace)
            proof_path = directory / "actual-cfg-borrow.lean"
            proof_path.write_text(proof, encoding="utf-8")
            case = {"source_path": str(path), "source": identity(raw),
                    "canonical_core": trace["canonical_core"], "block_count": len(trace["blocks"]),
                    "operation_count": sum(len(block["observations"]) for block in trace["blocks"]),
                    "edge_count": len(trace["edges"]),
                    "revisited_processed_block_edges": sum(edge["revisits_processed_block"] for edge in trace["edges"]),
                    "trace_sha256": file_digest(directory / "checker-trace.json"),
                    "generated_lean_sha256": file_digest(proof_path), "kernel_checked": False}
            report["cases"].append(case)
            write_json(output / "report.json", report)
            process = run_lean(executable, proof_path)
            write_json(directory / "process.json", process)
            (directory / "stdout.txt").write_text(process["stdout"], encoding="utf-8")
            (directory / "stderr.txt").write_text(process["stderr"], encoding="utf-8")
            case["process"] = {"returncode": process["returncode"], "timed_out": process["timed_out"],
                               "sha256": file_digest(directory / "process.json")}
            require(process["returncode"] == 0 and not process["timed_out"], "Lean rejected actual CFG borrow trace")
            case["theorems"] = theorem_dependencies(process["stdout"] + process["stderr"])
            require(proof_path.read_text(encoding="utf-8") == proof, "CFG proof input changed during replay")
            case["kernel_checked"] = True
        require(source_identity() == sources, "CFG checker/model/qualification source changed during replay")
        require(checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "source checkout changed during CFG replay")
        require([path.read_bytes() for path in paths] == original_inputs, "original Core changed during CFG replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during CFG replay")
        selected_reference_checker()
        for key in (
            "actual_block_and_cfg_checker_replay_completed",
            "observed_capability_prefixes_proved_closed_unique_compatible",
            "every_observed_cfg_edge_proved_model_transfer",
            "observed_accessible_alias_exclusion_proved",
            "normal_return_local_resource_discharge_proved",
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
