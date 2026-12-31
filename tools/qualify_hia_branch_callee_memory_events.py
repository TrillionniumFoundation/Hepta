"""Qualify finite original branch callee call, returned-loan and memory witnesses.

This is an additional profile. The original leaf-counted qualification and
its cases, controls and limits remain a separate mandatory CI job.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta import hia_program_runtime as runtime
from tools.hia_capability_trace import canonical, identity, require, selected_reference_checker
from tools.hia_branch_callee_call_cfg import PROFILE, capture
from tools import hia_branch_callee_observed_complete as complete
from tools import hia_branch_callee_observed_heap as heap
from tools import hia_branch_callee_memory_events as memory
from tools import hia_branch_callee_qualification_controls as controls
from tools import hia_counted_resource_observation as physical
from tools import hia_lean_module_replay as modules
from tools.qualify_hia_counted_call_cfg import (
    retain_bytes, retain_json, retained_inventory,
)
from tools.qualify_hia_nested_memory_events import SOURCE_FILES as ORIGINAL_SOURCES
from tools.qualify_hia_capability_trace import (
    ALLOWED_AXIOMS, checkout_identity, file_digest, run_lean, support_identity, write_json,
)

CASES = tuple(ROOT / "tests/fixtures/hia_call_cfg" / name for name in (
    "branch_callee_shared_returned_loans.hepta", "branch_callee_mutable_returned_loans.hepta", "branch_callee_returned_loans.hepta"))
MODEL_IDENTITIES = complete.MODEL_IDENTITIES + (
    (heap.MODEL_PATH, "HiaObservedResourceHeap", heap.MODEL_SHA256),
    (memory.MODEL_PATH, "HiaObservedMemoryEvents", memory.MODEL_SHA256),
    (memory.WALK_MODEL_PATH, "HiaObservedMemoryWalk", memory.WALK_MODEL_SHA256),
    (memory.DETERMINISM_MODEL_PATH, "HiaObservedHeapDeterminism", memory.DETERMINISM_MODEL_SHA256),
    (memory.ENDPOINT_MODEL_PATH, "HiaObservedMemoryEndpoints", memory.ENDPOINT_MODEL_SHA256),
)
SOURCE_FILES = tuple(sorted(set(ORIGINAL_SOURCES) | {
    *(relative for relative, _, _ in MODEL_IDENTITIES),
    *(str(path.relative_to(ROOT)) for path in CASES),
    "tools/hia_branch_callee_shape.py", "tools/hia_branch_callee_call_cfg.py", "tools/hia_branch_callee_metered_control.py",
    "tools/hia_branch_callee_observed_complete.py", "tools/hia_branch_callee_observed_heap.py",
    "tools/hia_branch_callee_memory_events.py", "tools/hia_branch_callee_qualification_controls.py",
    "tools/qualify_hia_branch_callee_memory_events.py", "tests/test_hia_branch_callee_observation.py",
    "tests/test_hia_branch_callee_complete.py",
}))


def _queries(proof):
    names = re.findall(r"^#print axioms ([A-Za-z0-9_.]+)$", proof, re.MULTILINE)
    require(names and len(names) == len(set(names)), "branch callee theorem inventory is empty or duplicated")
    return names


def _audit(process, queries):
    require(process["returncode"] == 0 and not process["timed_out"], "kernel refused the branch callee positive witness")
    log = process["stdout"] + process["stderr"]
    found = re.findall(r"'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])", log)
    require([name for name, _ in found] == queries, "branch callee complete axiom inventory or order differs")
    result = {name: [part.strip() for part in used.split(",") if part.strip()] for name, used in found}
    require(len(result) == len(queries) and all(set(values) <= ALLOWED_AXIOMS for values in result.values()),
            "branch callee witness uses missing, duplicate or unreviewed axioms")
    require("error:" not in log and "sorryAx" not in log and len(log.encode()) <= 1 << 20,
            "branch callee witness contains an error, placeholder or excess output")
    return result


def _observations(source, case, retained):
    raw = source["raw_core_text"].encode()
    function = next(fn for fn in json.loads(source["resource_trace"]["canonical_core_text"])["functions"]
                    if fn["name"] == source["resource_trace"]["function"])
    require(all(parameter["type"] in {"usize", "u8"} for parameter in function["params"]),
            "branch callee original samples require explicit usize/u8 inputs")
    observations, facts = [], []
    for count in (0, 1, 3, 17):
        arguments = [19 if parameter["type"] == "u8" else 0 for parameter in function["params"]]
        arguments[source["control"]["counter_argument_index"]] = count
        ticks = source["ticks"]["base"] + count * source["ticks"]["period"]
        ordinary = runtime.execute_program(raw, function["name"], arguments, max_steps=ticks)
        observed = physical.observe(raw, source, arguments, max_steps=ticks)
        require(canonical(ordinary) == canonical(observed["original_scalar_observation"]["result"]),
                "branch callee physical observer changed the ordinary public result")
        require(ordinary["steps"] == ticks, "branch callee original step count differs from the source formula")
        failures = []
        for with_observer in (False, True):
            try:
                if with_observer:
                    physical.observe(raw, source, arguments, max_steps=ticks - 1)
                else:
                    runtime.execute_program(raw, function["name"], arguments, max_steps=ticks - 1)
            except runtime.HIAProgramBudgetExceeded as error:
                failures.append(error.report)
            else:
                raise ValueError("branch callee one-tick-short execution unexpectedly returned")
        require(canonical(failures[0]) == canonical(failures[1]) and failures[0]["status"] == "budget_exceeded"
                and failures[0]["error"]["code"] == "steps" and failures[0]["steps"] == ticks,
                "branch callee observation changed the ordinary exact-budget failure")
        observation = retain_json(case / ("actual-run-" + str(count) + ".json"), observed, retained)
        public = retain_json(case / ("ordinary-and-short-" + str(count) + ".json"),
            {"ordinary": ordinary, "ordinary_short": failures[0], "observed_short": failures[1]}, retained)
        observations.append(observed)
        facts.append({"input_count": count, "ticks": ticks,
            "frames": len(observed["original_scalar_observation"]["frames"]),
            "observation": observation, "public_results": public})
    return observations, facts


def qualify(lean, output_directory, *, expected_head=None):
    started = time.monotonic(); overall_deadline = started + 900
    output = Path(output_directory).absolute(); output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.branch-callee-memory-qualification.v1", "profile": PROFILE,
        "ok": False, "status": "started", "expected_head": expected_head, "cases": [], "negative_controls": [],
        "whole_gate_seconds": 900, "per_complete_case_seconds": 60,
        "source_limit_bytes": 2 << 20, "output_limit_bytes": 1 << 20,
        "original_leaf_gate_still_required": True, "original_nested_gate_still_required": True,
        "claims": {"finite_branch_callee_original_complete_kernel_checked": False,
            "finite_original_branch_callee_ticks_kernel_checked": False, "finite_branch_callee_call_loans_kernel_checked": False,
            "finite_same_complete_walk_memory_kernel_checked": False,
            "finite_same_walk_prefix_endpoints_unique": False,
            "python_checker_general_soundness_proved": False, "python_exporter_general_refinement_proved": False,
            "python_evaluator_general_refinement_proved": False, "static_linear_resource_cfg_walk_proved": False,
            "native_execution_or_abi_refinement_proved": False, "receipt_authorizes_execution": False}}
    write_json(output / "report.json", report)
    retained = {}
    try:
        selected_reference_checker()
        sources = {name: file_digest(ROOT / name) for name in SOURCE_FILES}
        checkout = checkout_identity(expected_head, required_sources=SOURCE_FILES)
        executable = Path(lean).resolve(strict=True)
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        binary = file_digest(executable)
        require(binary == lock["lean_binary_sha256"], "branch callee gate requires the original pinned Lean binary")
        support = support_identity(executable)
        retain_json(output / "lean-support-files.json", support, retained)
        report.update(source_identity=sources, source_checkout=checkout,
            lean={"path": str(executable), "binary_sha256": binary, "support_files": len(support),
                  "support_manifest_sha256": file_digest(output / "lean-support-files.json")},
            python={"executable": sys.executable, "sha256": file_digest(sys.executable), "version": sys.version})
        models = [modules.Model(name, ROOT / relative, digest) for relative, name, digest in MODEL_IDENTITIES]
        engine = modules.DagColdModules(executable, output / "kernel-modules", models,
            expected_kernel_sha256=binary, support=support, overall_deadline=overall_deadline)
        report["cold_models"] = engine.cold_compile()
        originals, prepared = [], []
        for index, path in enumerate(CASES):
            require(time.monotonic() < overall_deadline, "branch callee whole gate deadline expired")
            case = output / ("case_" + str(index)); case.mkdir()
            raw = path.read_bytes(); originals.append(raw); source = capture(raw)
            retain_bytes(case / "source.hepta", raw, retained)
            source_fact = retain_json(case / "prepared-source.json", source, retained)
            observations, facts = _observations(source, case, retained)
            scalar = [row["original_scalar_observation"] for row in observations]
            _, cm = complete.export(source, scalar)
            scalar_full, _ = complete.render(source, scalar)
            physical_proof, hm = heap.export(source, observations, complete_manifest=cm)
            memory_proof, mm = memory.export(source, observations, cm, hm)
            proof = scalar_full + "\n" + physical_proof + "\n" + memory_proof
            require(len(proof.encode()) <= 2 << 20, "full branch callee case exceeds the original two MiB bound")
            # Keep the original 228 queries plus all six reviewed memory chunk lemmas.
            queries = _queries(proof); require(len(queries) == 234, "branch callee full theorem denominator changed")
            proof_path = case / "same-run-branch-callee-chain.lean"
            proof_fact = retain_bytes(proof_path, proof.encode(), retained)
            cm_fact = retain_json(case / "complete-bridge.json", cm, retained)
            hm_fact = retain_json(case / "physical-bridge.json", hm, retained)
            mm_fact = retain_json(case / "memory-event-bridge.json", mm, retained)
            kernel_started = time.monotonic(); process = engine.check_resource_case(proof_path, control_namespace="HiaBranchCalleeObservedVmComplete")
            seconds = time.monotonic() - kernel_started
            process_fact = retain_json(case / "process.json", process, retained)
            audit = _audit(process, queries)
            require(seconds <= 60, "branch callee complete case exceeded its shared original deadline")
            report["cases"].append({"label": "case_" + str(index), "source": source["source"],
                "prepared_source": source_fact, "actual_runs": facts, "proof": proof_fact,
                "complete_bridge": cm_fact, "physical_bridge": hm_fact, "memory_bridge": mm_fact,
                "process": process_fact, "kernel_seconds": seconds, "axioms": audit, "kernel_checked": True,
                "original_frames_retained": True, "static_checker_general_refinement_proved": False})
            prepared.append((source, observations, cm, scalar_full))
            retained_inventory(output, retained); write_json(output / "report.json", report)
        require(len(report["cases"]) == 3 and sum(len(case["actual_runs"]) for case in report["cases"]) == 12,
                "all three branch callee cases and twelve original samples remain mandatory")
        source, observations, cm, scalar_full = prepared[2]
        negative = (controls.complete_negatives(scalar_full, cm)
                    + controls.edge_negatives(scalar_full, cm)
                    + controls.branch_negatives(scalar_full, cm, source))
        basis, basis_manifest = controls.positive_basis(source, observations, cm, scalar_full)
        directory = output / "refusals"; directory.mkdir()
        basis_path = directory / "positive-basis.lean"
        basis_fact = retain_bytes(basis_path, basis.encode(), retained)
        basis_manifest_fact = retain_json(directory / "positive-basis.json", basis_manifest, retained)
        basis_process = run_lean(executable, basis_path, deadline=overall_deadline)
        basis_process_fact = retain_json(directory / "positive-basis-process.json", basis_process, retained)
        report["refusal_positive_basis"] = {"proof": basis_fact, "manifest": basis_manifest_fact,
            "process": basis_process_fact, "axioms": _audit(basis_process, basis_manifest["axiom_queries"]),
            "complete_program_claimed": False}
        negative += controls.negative_controls(basis, basis_manifest, cm)
        mutable_source, mutable_observations, mutable_cm, mutable_scalar = prepared[1]
        mutable_basis, mutable_manifest = controls.positive_basis(
            mutable_source, mutable_observations, mutable_cm, mutable_scalar)
        mutable_path = directory / "mutable-positive-basis.lean"
        mutable_fact = retain_bytes(mutable_path, mutable_basis.encode(), retained)
        mutable_manifest_fact = retain_json(directory / "mutable-positive-basis.json", mutable_manifest, retained)
        mutable_process = run_lean(executable, mutable_path, deadline=overall_deadline)
        mutable_process_fact = retain_json(directory / "mutable-positive-basis-process.json", mutable_process, retained)
        report["origin_refusal_positive_basis"] = {"proof": mutable_fact, "manifest": mutable_manifest_fact,
            "process": mutable_process_fact, "axioms": _audit(mutable_process, mutable_manifest["axiom_queries"]),
            "complete_program_claimed": False, "distinct_physical_origins_required": True}
        negative += controls.origin_negatives(mutable_basis, mutable_manifest)
        else_basis, else_manifest = controls.positive_basis(
            mutable_source, mutable_observations, mutable_cm, mutable_scalar, sample_index=2)
        else_path = directory / "else-mutable-positive-basis.lean"
        else_fact = retain_bytes(else_path, else_basis.encode(), retained)
        else_manifest_fact = retain_json(directory / "else-mutable-positive-basis.json", else_manifest, retained)
        else_process = run_lean(executable, else_path, deadline=overall_deadline)
        else_process_fact = retain_json(directory / "else-mutable-positive-basis-process.json", else_process, retained)
        report["else_origin_refusal_positive_basis"] = {"proof": else_fact, "manifest": else_manifest_fact,
            "process": else_process_fact, "axioms": _audit(else_process, else_manifest["axiom_queries"]),
            "complete_program_claimed": False, "distinct_physical_origins_required": True}
        negative += controls.origin_negatives(else_basis, else_manifest, arm="else")
        require(len(negative) == 34 and len({row["label"] for row in negative}) == 34,
                "all branch callee refusal boundaries remain mandatory")
        for control in negative:
            require(len(control["source"].encode()) <= 2 << 20, "branch callee refusal exceeds original source bound")
            path = directory / (control["label"] + ".lean")
            proof_fact = retain_bytes(path, control["source"].encode(), retained)
            process = run_lean(executable, path, deadline=overall_deadline)
            process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
            errors = [int(line) for line in re.findall(r":(\d+):\d+: error:", process["stdout"] + process["stderr"])]
            require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors
                    and all(control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
                    "kernel did not refuse the exact changed branch callee boundary: " + control["label"])
            report["negative_controls"].append({key: value for key, value in control.items() if key != "source"} |
                {"proof": proof_fact, "process": process_fact, "observed_error_lines": errors,
                 "kernel_rejected_at_changed_boundary": True})
            write_json(output / "report.json", report)
        require({name: file_digest(ROOT / name) for name in SOURCE_FILES} == sources
                and checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "branch callee source/checker/model identity changed during qualification")
        require([path.read_bytes() for path in CASES] == originals, "branch callee original fixtures changed")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "branch callee pinned Lean binary or support changed")
        selected_reference_checker(); report["retained_files"] = retained_inventory(output, retained)
        require(time.monotonic() <= overall_deadline, "branch callee whole gate deadline expired")
        report["claims"].update(finite_branch_callee_original_complete_kernel_checked=True,
            finite_original_branch_callee_ticks_kernel_checked=True, finite_branch_callee_call_loans_kernel_checked=True,
            finite_same_complete_walk_memory_kernel_checked=True, finite_same_walk_prefix_endpoints_unique=True)
        report.update(ok=True, status="passed" if expected_head is not None else "development_kernel_checked",
                      elapsed_seconds=time.monotonic() - started)
    except Exception as error:
        report.update(status="failed", elapsed_seconds=time.monotonic() - started,
                      error={"type": type(error).__name__, "message": str(error)})
        write_json(output / "report.json", report)
        raise
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    report = qualify(args.lean, args.output_directory, expected_head=args.expected_head)
    print(json.dumps({"ok": report["ok"], "profile": PROFILE, "cases": len(report["cases"]),
                      "negative_controls": len(report["negative_controls"]), "expected_head": args.expected_head}))


if __name__ == "__main__":
    main()
