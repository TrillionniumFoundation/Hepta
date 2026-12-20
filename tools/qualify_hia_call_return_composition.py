"""Qualify generic return-loan construction on actual accepted call traces."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_capability_call_trace as original
from tools.hia_capability_call_trace import capture
from tools.hia_call_return_composition import (
    ACTUAL_THEOREMS, GENERAL_THEOREMS, MODEL_SHA256, PROFILE, render,
)
from tools.hia_capability_trace import identity, require, selected_reference_checker
from tools.qualify_hia_capability_trace import (
    ALLOWED_AXIOMS, checkout_identity, file_digest, run_lean, support_identity, write_json,
)

SCHEMA = "hepta.hia.actual-checker-call-return-composition.v1"
SOURCE_FILES = tuple(sorted(set(original.SOURCE_FILES) | {
    "formal/calls/HiaCallReturnSafety.lean",
    "tools/hia_call_return_composition.py",
    "tools/qualify_hia_call_return_composition.py",
}))
CASES = original.CASES
LIMITS = list(original.LIMITS) + [
    "The generic return construction supports arbitrary finite lists satisfying the existing model premises.",
    "Actual checker witnesses remain restricted to the unchanged concrete leaf-call profile.",
    "Caller pre-state safety and callee pre-return compatibility are proved from original traces.",
    "No caller or expanded post-state safety theorem is supplied as a construction premise.",
]


def source_identity():
    return {name: file_digest(ROOT / name) for name in SOURCE_FILES}


def theorem_dependencies(log, prefix, expected):
    found = re.findall(
        r"^'" + re.escape(prefix) + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$",
        log, re.M,
    )
    found += [(name, "") for name in re.findall(
        r"^'" + re.escape(prefix) + r"\.([^']+)' does not depend on any axioms$",
        log, re.M,
    )]
    require(len(found) == len(expected) and {name for name, _ in found} == set(expected),
            "return composition theorem dependency inventory differs")
    result = {
        name: [part.strip() for part in axioms.split(",") if part.strip()]
        for name, axioms in found
    }
    require(all(set(used) <= ALLOWED_AXIOMS for used in result.values()),
            "unexpected return composition theorem axioms")
    require("error:" not in log and "sorryAx" not in log,
            "return composition proof contains an error or placeholder")
    return result


def qualify(lean, output_directory, *, core_paths=CASES, expected_head=None):
    require(isinstance(expected_head, str) and re.fullmatch(r"[0-9a-f]{40}", expected_head),
            "an exact expected source commit is required")
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "started",
        "expected_head": expected_head, "cases": [], "limits": LIMITS,
        "model_sha256": MODEL_SHA256,
        "claims": {
            "generic_return_batch_construction_kernel_checked": False,
            "actual_caller_callee_and_expanded_checkers_replayed": False,
            "actual_return_contract_and_prestate_premises_kernel_checked": False,
            "actual_return_construction_and_poststate_safety_kernel_checked": False,
            "poststate_safety_used_as_premise": False,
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
            "lean": {
                "path": str(executable), "version": lock["version"], "binary_sha256": binary,
                "archive_sha256": lock["archive_sha256"], "support_files": len(support),
                "support_manifest_sha256": file_digest(output / "lean-support-files.json"),
                "original_timeout_seconds": 60,
            },
            "python": {
                "implementation": sys.implementation.name, "version": sys.version,
                "executable": sys.executable, "executable_sha256": file_digest(sys.executable),
            },
        })
        original_inputs = []
        for index, path in enumerate(paths):
            raw = path.read_bytes()
            require(0 < len(raw) <= 1 << 20, "Core input bound differs")
            original_inputs.append(raw)
            trace = capture(raw)
            proof = render(trace)
            directory = output / ("case_" + str(index))
            directory.mkdir()
            (directory / "source.hepta").write_bytes(raw)
            (directory / "canonical.hepta").write_text(trace["canonical_core_text"], encoding="utf-8")
            (directory / "expanded.hepta").write_text(trace["expanded_core_text"], encoding="utf-8")
            write_json(directory / "checker-trace.json", trace)
            write_json(directory / "premise-provenance.json", proof["premises"])
            (directory / "original-call-borrow.lean").write_text(proof["original"], encoding="utf-8")
            (directory / "return-safety-model.lean").write_bytes(proof["model"])
            proof_path = directory / "call-return-composition.lean"
            proof_path.write_text(proof["combined"], encoding="utf-8")
            retained_inputs = {
                name: identity((directory / name).read_bytes())
                for name in (
                    "source.hepta", "canonical.hepta", "expanded.hepta", "checker-trace.json",
                    "premise-provenance.json", "original-call-borrow.lean", "return-safety-model.lean",
                    "call-return-composition.lean",
                )
            }
            case = {
                "source_path": str(path), "source": identity(raw),
                "canonical_core": trace["canonical_core"], "expanded_core": trace["expanded_core"],
                "call_count": len(trace["contexts"]),
                "returned_loan_count": sum(len(context["returns"]) for context in trace["contexts"]),
                "production_expansion_verification": trace["expansion_verification"],
                "trace_sha256": file_digest(directory / "checker-trace.json"),
                "original_proof_sha256": file_digest(directory / "original-call-borrow.lean"),
                "model_sha256": file_digest(directory / "return-safety-model.lean"),
                "generated_lean_sha256": file_digest(proof_path),
                "premise_provenance": proof["premises"],
                "premise_provenance_sha256": file_digest(directory / "premise-provenance.json"),
                "retained_files": retained_inputs,
                "kernel_checked": False,
            }
            report["cases"].append(case)
            write_json(output / "report.json", report)
            process = run_lean(executable, proof_path)
            write_json(directory / "process.json", process)
            (directory / "stdout.txt").write_text(process["stdout"], encoding="utf-8")
            (directory / "stderr.txt").write_text(process["stderr"], encoding="utf-8")
            case["process"] = {
                "returncode": process["returncode"], "timed_out": process["timed_out"],
                "sha256": file_digest(directory / "process.json"),
            }
            require(process["returncode"] == 0 and not process["timed_out"],
                    "Lean rejected actual call-return composition")
            log = process["stdout"] + process["stderr"]
            case["original_theorems"] = original.theorem_dependencies(log)
            case["generic_theorems"] = theorem_dependencies(
                log, "HiaCallReturnSafety", GENERAL_THEOREMS,
            )
            case["actual_theorems"] = theorem_dependencies(
                log, "HiaActualCallReturnComposition", ACTUAL_THEOREMS,
            )
            require(proof_path.read_text(encoding="utf-8") == proof["combined"]
                    and (directory / "original-call-borrow.lean").read_text(encoding="utf-8") == proof["original"]
                    and (directory / "return-safety-model.lean").read_bytes() == proof["model"],
                    "retained proof input changed during replay")
            case["retained_files"].update({
                name: identity((directory / name).read_bytes())
                for name in ("process.json", "stdout.txt", "stderr.txt")
            })
            case["kernel_checked"] = True
        require(source_identity() == sources, "call return source changed during replay")
        require(checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "source checkout changed during call return replay")
        require([path.read_bytes() for path in paths] == original_inputs,
                "original Core changed during call return replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during call return replay")
        require(file_digest(output / "lean-support-files.json")
                == report["lean"]["support_manifest_sha256"],
                "retained Lean support manifest changed during call return replay")
        for index, case in enumerate(report["cases"]):
            for name, retained in case["retained_files"].items():
                require(identity((output / ("case_" + str(index)) / name).read_bytes()) == retained,
                        "retained call return evidence changed during replay")
        selected_reference_checker()
        for key in (
            "generic_return_batch_construction_kernel_checked",
            "actual_caller_callee_and_expanded_checkers_replayed",
            "actual_return_contract_and_prestate_premises_kernel_checked",
            "actual_return_construction_and_poststate_safety_kernel_checked",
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
    print(json.dumps({
        "ok": result["ok"], "profile": PROFILE, "cases": len(result["cases"]),
        "expected_head": args.expected_head,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
