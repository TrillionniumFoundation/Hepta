"""Qualify observed counted control and resource paths with the original kernel gate."""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_counted_call_cfg import PROFILE, MODEL_PATH, THEOREMS, capture, render
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_metered_control as metered
from tools import hia_counted_vm_observation as vm_control
from tools import qualify_hia_observed_complete as observed_complete
from tools import qualify_hia_observed_heap as observed_heap
from tools.hia_capability_trace import canonical, identity, require, selected_reference_checker
from tools.qualify_hia_capability_call_cfg_trace import (
    CASES, SOURCE_FILES as RESOURCE_SOURCES, theorem_dependencies as resource_dependencies,
)
from tools.qualify_hia_capability_trace import (
    file_digest, write_json, checkout_identity, support_identity, run_lean, ALLOWED_AXIOMS, lean_failure_message,
)

SOURCE_FILES = tuple(sorted(set(RESOURCE_SOURCES) | {
    *observed_complete.SOURCE_FILES,
    *observed_heap.SOURCE_FILES,
    MODEL_PATH, "tools/hia_counted_call_cfg.py", "tools/qualify_hia_counted_call_cfg.py",
    bindings.MODEL_PATH, "tools/hia_counted_control_bindings.py",
    metered.MODEL_PATH, "tools/hia_counted_metered_control.py",
    "tests/test_hia_counted_call_cfg.py", "tools/hia_counted_vm_observation.py",
    "tests/test_hia_counted_vm_observation.py",
    *(str(path.relative_to(ROOT)) for path in (ROOT / "hepta").rglob("*.py")),
    *(str(path.relative_to(ROOT)) for path in CASES),
}))
LIMITS = [
    "Primitive v8 setup/header/body/finish CFG, public usize counter, exact positive comparison, preserved zero/unit, noncalling returned-loan leaves.",
    "Original Core admission, expanded-body checks and complete resource observer remain mandatory; no acceptance rule or syntax changes.",
    "Lean checks the reflected constants, scalar operations, declared output sets and simultaneous edges; its accepted normal control projection refines the counter model.",
    "The scalar projection allows other normally completed operations to change their declared outputs. Heap/call success and universal Python exporter/evaluator refinement remain separate obligations.",
    "Lean proves decreasing positive counters, bounded prefixes, exact complete cycle counts and absence of infinite positive cycles in the selected model.",
    "Execution describes complete normal cycles. Its existence is not allocation success or successful concrete heap/call execution.",
    "The reflected metered normal execution includes simultaneous call arguments/returns, each noncalling leaf body, the actual finish block and every entry/operation/terminator tick. With the admitted scalar bindings and original range premise, the same run refines Execution and supplies the resource Walk cycle count.",
    "Metered normal-call premises remain scalar projections of normally completed operations; resource-bearing values and heap behavior still require their independent semantics. A concrete out-of-range wrapping subtraction is refused by Step.",
    "The original four finite VM samples per case also produce metered Complete witnesses using recorded scalar states and actual event intervals, then the same witness supplies Execution, exact ticks and the static resource Walk. This is not general evaluator refinement.",
    "Complete environments retain every defined scalar, project resource slots to opaque zero and carry an explicit unbound tail from source slot zero through calls and CFG transfers. No concrete loan identity or heap refinement follows from this scalar completion.",
    "An additional original-checker-admitted case returns a nonzero scalar together with two loans. Separate kernel controls refuse changed call ticks, leaf argument, return scalar, subtraction output, unbound transfer tail and root-entry count; both original cases, all six original refusals and the 60-second kernel budget remain mandatory.",
    "Tick formulas include caller operations/terminators and all leaf entry/body/return events. Original CPython frames supply finite VM observations without replacing evaluator methods.",
    "Finite original VM observations check scalar output footprints, concrete counter operations, simultaneous CFG edges and nested call intervals. Lean checks their observed counter traces, normal Execution witnesses and exact observed tick totals against the source-derived base/period; this is not general evaluator refinement or a performance measurement.",
    "Resource Walk composition preserves Closed/Unique/Compatible and discharges the observed normal-return resources.",
    "Additional closed scalar-entry observations retain physical Owner/View identities, actual parents, mutable bits, liveness and every owned byte; constructor timing and actual counters are reconciled without filling an unobserved value.",
    "For all original 0/1/3/17 inputs in both original cases and the scalar-return case, one physical observation supplies both Complete and a selected byte/loan Walk. The kernel checks concrete byte reads/writes, pre-state access/lifetime guards, every caller checkpoint's injective identity renaming, and independent call argument/return bindings.",
    "Selected resource/heap Step and arbitrary Walk preservation are parameterized mathematical theorems. Their finite VM witnesses do not prove the Python extractor/evaluator, general heap refinement, traps, chains, external resource entries, native memory or an ABI.",
    "The same twelve original observations also bind every buffer.load/store event to its existing Complete scalar environments, actual Option-valued resource slots and exact physical Walk action index. Kernel-checked ordered coverage excludes omitted byte events; source/event extraction remains an implementation trust boundary.",
    "The complete same-run sources are checked through freshly compiled source-bound modules. Every original declaration and axiom query is retained, each finite case shares one 60-second/one-MiB allowance, and all cold-model cost counts toward the unchanged 900-second whole gate.",
    "All local refusal sources use the freshly compiled source-bound models with an explicit dependency-closed inventory. Each complete original source, unchanged declaration, mapped error location and original axiom query is retained. A refusal requires a completed and reaped kernel process and a complete axiom audit within the unchanged case and whole-gate budgets.",
    "The model permits input counts below 2^64; real evaluator policy caps can refuse a large count before normal completion.",
    "General heap-byte correspondence, traps, call-frame capacity, wall time, native ABI and whole Python/runtime refinement remain separate obligations.",
    "This receipt grants no execution, adoption, installation or deployment authority.",
]


def retain_bytes(path, raw, retained):
    path.write_bytes(raw)
    retained[path] = raw
    return identity(raw)


def retain_json(path, value, retained):
    return retain_bytes(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"), retained)


def retained_inventory(output, retained):
    for path, expected in retained.items():
        require(path.read_bytes() == expected, "retained qualification evidence changed: " + path.name)
    return {str(path.relative_to(output)): identity(expected) for path, expected in retained.items()}


def kernel_process_timings(output, retained):
    """Retain process diagnostics without counting duplicate evidence copies."""
    rows, seen = [], set()
    for path, raw in retained.items():
        if path.suffix != ".json":
            continue
        value = json.loads(raw)
        if not isinstance(value, dict) or "command" not in value or "elapsed_seconds" not in value:
            continue
        command = json.dumps(value["command"], sort_keys=True)
        if command in seen:
            continue
        seen.add(command)
        rows.append({"evidence": str(path.relative_to(output)),
            "phase": value.get("phase", str(path.parent.relative_to(output))),
            "elapsed_seconds": value["elapsed_seconds"], "kernel_seconds": value.get("kernel_seconds"),
            "kernel_threads": value.get("kernel_threads"),
            "returncode": value.get("returncode"), "raw_returncode": value.get("raw_returncode"),
            "raw_returncode_recorded": "raw_returncode" in value,
            "timed_out": value.get("timed_out"), "timeout_reason": value.get("timeout_reason"),
            "whole_gate_seconds_remaining_at_start": value.get("whole_gate_seconds_remaining_at_start"),
            "deadline_constraint": value.get("deadline_constraint")})
    return rows


def dependencies(log, *, prefix="HiaActualCountedLoopControl", expected=THEOREMS):
    found = re.findall(r"^'" + prefix + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    found += [(name, "") for name in re.findall(
        r"^'" + prefix + r"\.([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(found) == len(expected) and {name for name, _ in found} == expected,
            "counted theorem dependency inventory differs")
    result = {name: [p.strip() for p in values.split(",") if p.strip()] for name, values in found}
    require(all(set(values) <= ALLOWED_AXIOMS for values in result.values()), "unexpected counted theorem axioms")
    require("error:" not in log and "sorryAx" not in log, "counted proof contains errors or placeholders")
    return result


def vm_observations(raw, observation):
    from hepta.hia_program_runtime import execute_program, HIAProgramBudgetExceeded
    document = json.loads(observation["resource_trace"]["canonical_core_text"])
    function = next(fn for fn in document["functions"] if fn["name"] == observation["resource_trace"]["function"])
    require(all(p["type"] in {"usize", "u8"} for p in function["params"]),
            "fixed VM sampling requires explicit usize/u8 parameters")
    results = []
    for count in (0, 1, 3, 17):
        arguments = [19 if p["type"] == "u8" else 0 for p in function["params"]]
        arguments[observation["control"]["counter_argument_index"]] = count
        ticks = observation["ticks"]["base"] + count * observation["ticks"]["period"]
        normal = execute_program(raw, function["name"], arguments, max_steps=ticks)
        require(normal["status"] == "returned" and normal["steps"] == ticks,
                "actual normal VM events differ from the source-derived count")
        observed = vm_control.observe(raw, observation, arguments, max_steps=ticks)
        require(canonical(observed["result"]) == canonical(normal),
                "observed original VM differs from the ordinary public execution")
        try:
            execute_program(raw, function["name"], arguments, max_steps=ticks - 1)
        except HIAProgramBudgetExceeded as error:
            short = error.report
        else:
            raise ValueError("one-tick-short original VM budget unexpectedly returned")
        require(short["status"] == "budget_exceeded" and short["error"]["code"] == "steps"
                and short["steps"] == ticks, "short-budget VM observation differs")
        results.append({"arguments": arguments, "predicted_ticks": ticks,
                        "normal": normal, "one_tick_short": short, "original_frame_observation": observed})
    return results


def qualify(lean, output_directory, *, expected_head=None):
    started = time.monotonic()
    overall_deadline = started + 900
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.counted-call-cfg-qualification.v1", "profile": PROFILE,
        "expected_head": expected_head, "ok": False, "status": "started", "cases": [], "limits": LIMITS,
        "whole_gate_seconds": 900,
        "claims": {"source_bound_counter_model_kernel_checked": False,
            "reflected_normal_control_binding_soundness_kernel_checked": False,
            "normal_control_and_resource_paths_composed": False, "actual_finite_vm_tick_observations_passed": False,
            "original_vm_scalar_operations_edges_and_calls_observed": False,
            "finite_observed_counter_traces_kernel_checked": False,
            "finite_observed_execution_ticks_kernel_checked": False,
            "normal_metered_calls_and_loops_refine_execution_kernel_checked": False,
            "same_normal_metered_run_ticks_and_resource_return_composed": False,
            "original_vm_to_metered_complete_refinement_proved": False,
            "finite_original_vm_to_complete_witnesses_kernel_checked": False,
            "same_observed_complete_execution_ticks_and_static_resource_walk": False,
            "finite_original_vm_bytes_and_loan_states_kernel_checked": False,
            "selected_resource_heap_walk_preservation_kernel_checked": False,
            "same_run_complete_and_observed_heap_kernel_checked": False,
            "actual_returned_loan_identities_kernel_checked": False,
            "all_original_buffer_load_store_events_kernel_coupled": False,
            "every_memory_event_anchored_to_same_physical_walk": False,
            "every_memory_event_has_unique_physical_prefix_endpoints": False,
            "complete_scalar_slots_and_physical_walk_indices_kernel_coupled": False,
            "python_implementation_refinement_proved": False, "heap_or_allocation_success_proved": False,
            "native_execution_or_wall_time_proved": False, "receipt_authorizes_execution": False}}
    write_json(output / "report.json", report)
    retained = {}
    try:
        selected_reference_checker()
        sources = {name: file_digest(ROOT / name) for name in SOURCE_FILES}
        checkout = checkout_identity(expected_head, required_sources=SOURCE_FILES)
        executable = Path(lean).resolve(strict=True)
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        binary = file_digest(executable)
        require(binary == lock["lean_binary_sha256"], "counted profile requires the pinned Lean binary")
        support = support_identity(executable)
        retain_json(output / "lean-support-files.json", support, retained)
        report.update(source_identity=sources, source_checkout=checkout,
            lean={"path": str(executable), "binary_sha256": binary, "support_files": len(support),
                  "support_manifest_sha256": file_digest(output / "lean-support-files.json")},
            python={"executable": sys.executable, "sha256": file_digest(sys.executable), "version": sys.version})
        originals, proofs, observed_cases = [], [], []
        for index, path in enumerate(CASES):
            raw = path.read_bytes()
            originals.append(raw)
            observation = capture(raw)
            vm_rows = vm_observations(raw, observation)
            observed_cases.append(vm_rows)
            proof = render(observation) + "\n" + vm_control.render(
                observation, [row["original_frame_observation"] for row in vm_rows])
            proofs.append(proof)
            directory = output / ("case_" + str(index))
            directory.mkdir()
            retain_bytes(directory / "source.hepta", raw, retained)
            observation_identity = retain_json(directory / "observation.json", observation, retained)
            vm_identity = retain_json(directory / "actual-vm-observations.json", vm_rows, retained)
            proof_path = directory / "counted-control.lean"
            proof_identity = retain_bytes(proof_path, proof.encode("utf-8"), retained)
            process = run_lean(executable, proof_path, deadline=overall_deadline)
            process_identity = retain_json(directory / "process.json", process, retained)
            retain_bytes(directory / "stdout.txt", process["stdout"].encode("utf-8"), retained)
            retain_bytes(directory / "stderr.txt", process["stderr"].encode("utf-8"), retained)
            require(process["returncode"] == 0 and not process["timed_out"],
                    lean_failure_message(process, "Lean rejected counted control/resource proof"))
            log = process["stdout"] + process["stderr"]
            report["cases"].append({"source": identity(raw), "function": observation["resource_trace"]["function"],
                "ticks": observation["ticks"], "resource_theorems": resource_dependencies(log),
                "counted_theorems": dependencies(log), "proof_sha256": proof_identity["sha256"],
                "binding_theorems": dependencies(log, prefix="HiaCountedControlBindings", expected=bindings.MODEL_THEOREMS),
                "metered_theorems": dependencies(log, prefix="HiaCountedMeteredControl", expected=metered.MODEL_THEOREMS),
                "observed_vm_theorems": dependencies(log, prefix="HiaObservedVmCountedControl",
                                                    expected=vm_control.MODEL_THEOREMS),
                "process_sha256": process_identity["sha256"],
                "observation_sha256": observation_identity["sha256"],
                "actual_vm_observations_sha256": vm_identity["sha256"], "kernel_checked": True})
            retained_inventory(output, retained)
            write_json(output / "report.json", report)
        original = proofs[0]
        needle = "after = (before - 1) % modulus"
        require(original.count(needle) == 1, "reviewed decrement mutation site differs")
        broken = original.replace(needle, "after = before")
        mutation = output / "broken-decrement.lean"
        mutation_identity = retain_bytes(mutation, broken.encode("utf-8"), retained)
        process = run_lean(executable, mutation, deadline=overall_deadline)
        mutation_process_identity = retain_json(output / "broken-decrement-process.json", process, retained)
        lines = broken.splitlines()
        start = next(i for i, line in enumerate(lines, 1) if line.startswith("theorem step_rank "))
        stop = next(i for i, line in enumerate(lines, 1) if line.startswith("theorem step_bounded "))
        error_lines = [int(line) for line in re.findall(r":(\d+):\d+: error:", process["stdout"] + process["stderr"])]
        require(process["returncode"] not in (None, 0) and not process["timed_out"]
                and any(start <= line < stop for line in error_lines),
                lean_failure_message(process, "broken decrement was not rejected at step_rank"))
        report["broken_decrement"] = {"proof": mutation_identity, "process": mutation_process_identity,
            "step_rank_lines": {"start_inclusive": start, "stop_exclusive": stop},
            "observed_error_lines": error_lines, "rejected_at_step_rank": True}
        first_observation = capture(originals[0])
        projection = first_observation["control_projection"]
        program = projection["program"]
        back_arguments = list(program["backArguments"])
        back_arguments[program["counter"]] = projection["ssa_slots"][first_observation["control"]["body"]][
            first_observation["control"]["body_counter"]]
        require(back_arguments != program["backArguments"], "reviewed backedge mutation did not change its value")
        original_line = "  backArguments := " + bindings.naturals(program["backArguments"])
        require(original.count(original_line) == 1, "reviewed original reflected backedge differs")
        changed_binding = original.replace(original_line, "  backArguments := " + bindings.naturals(back_arguments))
        binding_mutation = output / "broken-backedge-binding.lean"
        binding_identity = retain_bytes(binding_mutation, changed_binding.encode("utf-8"), retained)
        binding_process = run_lean(executable, binding_mutation, deadline=overall_deadline)
        binding_process_identity = retain_json(output / "broken-backedge-binding-process.json", binding_process, retained)
        binding_lines = changed_binding.splitlines()
        binding_start = next(i for i, line in enumerate(binding_lines, 1)
                             if line.startswith("theorem actual_control_bindings_checked "))
        binding_stop = next(i for i, line in enumerate(binding_lines, 1)
                            if line.startswith("theorem actual_bound_cycle_refines "))
        binding_errors = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", binding_process["stdout"] + binding_process["stderr"])]
        require(binding_process["returncode"] not in (None, 0) and not binding_process["timed_out"]
                and any(binding_start <= line < binding_stop for line in binding_errors),
                lean_failure_message(binding_process, "unchanged-counter backedge was not rejected at the reflected binding obligation"))
        report["broken_backedge_binding"] = {"proof": binding_identity, "process": binding_process_identity,
            "binding_obligation_lines": {"start_inclusive": binding_start, "stop_exclusive": binding_stop},
            "observed_error_lines": binding_errors, "rejected_at_binding_obligation": True}
        witness_lines = original.splitlines()
        witness_line = next(i for i, line in enumerate(witness_lines) if line.startswith("theorem sample_2 : "))
        step = "Step 18446744073709551616 3 2"
        require(witness_lines[witness_line].count(step) == 1, "original observed counter witness mutation differs")
        witness_lines[witness_line] = witness_lines[witness_line].replace(step, "Step 18446744073709551616 3 3")
        changed_witness = "\n".join(witness_lines) + "\n"
        witness_path = output / "broken-observed-counter.lean"
        witness_identity = retain_bytes(witness_path, changed_witness.encode("utf-8"), retained)
        witness_process = run_lean(executable, witness_path, deadline=overall_deadline)
        witness_process_identity = retain_json(output / "broken-observed-counter-process.json", witness_process, retained)
        witness_errors = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", witness_process["stdout"] + witness_process["stderr"])]
        require(witness_process["returncode"] not in (None, 0) and not witness_process["timed_out"]
                and witness_line + 1 in witness_errors,
                lean_failure_message(witness_process, "unchanged observed counter was not rejected at its actual finite witness"))
        report["broken_observed_counter"] = {"proof": witness_identity, "process": witness_process_identity,
            "witness_line": witness_line + 1, "observed_error_lines": witness_errors,
            "rejected_at_finite_witness": True}
        execution_lines = original.splitlines()
        execution_line = next(i for i, line in enumerate(execution_lines)
                              if line.startswith("theorem sample_2_execution : "))
        first_vm = observed_cases[0][2]["original_frame_observation"]
        actual_ticks = first_vm["control_summary"]["actual_ticks"]
        base, period = first_observation["ticks"]["base"], first_observation["ticks"]["period"]
        execution_type = f"Execution {1 << 64} {base} {period} 3 {actual_ticks}"
        require(execution_lines[execution_line].count(execution_type) == 1,
                "original observed execution witness mutation differs")
        execution_lines[execution_line] = execution_lines[execution_line].replace(
            execution_type, f"Execution {1 << 64} {base} {period} 3 {actual_ticks + 1}")
        changed_execution = "\n".join(execution_lines) + "\n"
        execution_path = output / "broken-observed-ticks.lean"
        execution_identity = retain_bytes(execution_path, changed_execution.encode("utf-8"), retained)
        execution_process = run_lean(executable, execution_path, deadline=overall_deadline)
        execution_process_identity = retain_json(
            output / "broken-observed-ticks-process.json", execution_process, retained)
        execution_errors = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", execution_process["stdout"] + execution_process["stderr"])]
        require(execution_process["returncode"] not in (None, 0) and not execution_process["timed_out"]
                and execution_line + 1 in execution_errors,
                lean_failure_message(execution_process, "wrong observed tick total was not rejected at its actual execution witness"))
        report["broken_observed_ticks"] = {"proof": execution_identity, "process": execution_process_identity,
            "witness_line": execution_line + 1, "observed_error_lines": execution_errors,
            "original_observed_ticks": actual_ticks, "changed_ticks": actual_ticks + 1,
            "rejected_at_finite_execution_witness": True}
        original_call = next(row for row in first_observation["metered_projection"]["program"]["body"]
                             if row["kind"] == "call")
        extra_leaf_operation = copy.deepcopy(original_call)
        extra_leaf_operation["body"].append({"kind": "other", "outputs": []})
        original_call_term = metered.operation(original_call)
        require(original.count(original_call_term) == 1, "reviewed metered call cost mutation site differs")
        changed_leaf_cost = original.replace(original_call_term, metered.operation(extra_leaf_operation))
        leaf_path = output / "broken-metered-leaf-cost.lean"
        leaf_identity = retain_bytes(leaf_path, changed_leaf_cost.encode("utf-8"), retained)
        leaf_process = run_lean(executable, leaf_path, deadline=overall_deadline)
        leaf_process_identity = retain_json(output / "broken-metered-leaf-cost-process.json", leaf_process, retained)
        leaf_lines = changed_leaf_cost.splitlines()
        leaf_start = next(i for i, line in enumerate(leaf_lines, 1)
                          if line.startswith("theorem actual_metered_costs_checked "))
        leaf_stop = next(i for i, line in enumerate(leaf_lines, 1)
                         if line.startswith("theorem actual_bound_metered_execution "))
        leaf_errors = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", leaf_process["stdout"] + leaf_process["stderr"])]
        require(leaf_process["returncode"] not in (None, 0) and not leaf_process["timed_out"]
                and any(leaf_start <= line < leaf_stop for line in leaf_errors),
                lean_failure_message(leaf_process, "changed leaf operation cost was not rejected at the actual metered cost obligation"))
        report["broken_metered_leaf_cost"] = {"proof": leaf_identity, "process": leaf_process_identity,
            "cost_obligation_lines": {"start_inclusive": leaf_start, "stop_exclusive": leaf_stop},
            "observed_error_lines": leaf_errors, "rejected_at_metered_cost_obligation": True}
        range_site = "wrapSub 2 3 1 = 0 ∧ ¬ HiaCountedLoopControl.Step 2 3 0"
        require(original.count(range_site) == 1, "reviewed missing-range counterexample site differs")
        changed_range = original.replace(range_site, range_site.replace("¬ ", ""))
        range_path = output / "broken-metered-input-range.lean"
        range_identity = retain_bytes(range_path, changed_range.encode("utf-8"), retained)
        range_process = run_lean(executable, range_path, deadline=overall_deadline)
        range_process_identity = retain_json(output / "broken-metered-input-range-process.json", range_process, retained)
        range_lines = changed_range.splitlines()
        range_start = next(i for i, line in enumerate(range_lines, 1)
                           if line.startswith("theorem missing_range_counterexample "))
        range_stop = next(i for i, line in enumerate(range_lines, 1)
                          if i > range_start and line == "end HiaCountedMeteredControl")
        range_errors = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", range_process["stdout"] + range_process["stderr"])]
        require(range_process["returncode"] not in (None, 0) and not range_process["timed_out"]
                and any(range_start <= line < range_stop for line in range_errors),
                lean_failure_message(range_process, "out-of-range wrapping subtraction was not refused at the original range counterexample"))
        report["broken_metered_input_range"] = {"proof": range_identity, "process": range_process_identity,
            "range_obligation_lines": {"start_inclusive": range_start, "stop_exclusive": range_stop},
            "observed_error_lines": range_errors, "rejected_at_range_counterexample": True}
        report["observed_complete"] = observed_complete.qualify(
            executable, output, [capture(raw) for raw in originals], observed_cases, proofs, retained,
            retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
            vm_observations=vm_observations, overall_deadline=overall_deadline)
        report["observed_heap"] = observed_heap.qualify(
            executable, output, [capture(raw) for raw in originals], retained,
            retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
            overall_deadline=overall_deadline, kernel_sha256=binary, support=support)
        require({name: file_digest(ROOT / name) for name in SOURCE_FILES} == sources
                and checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "counted checker/model/runtime source changed during replay")
        require([path.read_bytes() for path in CASES] == originals, "counted source inputs changed during replay")
        require(file_digest(executable) == binary and support_identity(executable) == support,
                "Lean executable or support changed during counted replay")
        selected_reference_checker()
        report["retained_files"] = retained_inventory(output, retained)
        require(time.monotonic() <= overall_deadline, "original whole counted gate deadline expired")
        report["claims"].update(source_bound_counter_model_kernel_checked=True,
            reflected_normal_control_binding_soundness_kernel_checked=True,
            normal_control_and_resource_paths_composed=True, actual_finite_vm_tick_observations_passed=True,
            original_vm_scalar_operations_edges_and_calls_observed=True,
            finite_observed_counter_traces_kernel_checked=True,
            finite_observed_execution_ticks_kernel_checked=True,
            normal_metered_calls_and_loops_refine_execution_kernel_checked=True,
            same_normal_metered_run_ticks_and_resource_return_composed=True,
            finite_original_vm_to_complete_witnesses_kernel_checked=True,
            same_observed_complete_execution_ticks_and_static_resource_walk=True,
            finite_original_vm_bytes_and_loan_states_kernel_checked=True,
            selected_resource_heap_walk_preservation_kernel_checked=True,
            same_run_complete_and_observed_heap_kernel_checked=True,
            actual_returned_loan_identities_kernel_checked=True,
            all_original_buffer_load_store_events_kernel_coupled=True,
            every_memory_event_anchored_to_same_physical_walk=True,
            every_memory_event_has_unique_physical_prefix_endpoints=True,
            complete_scalar_slots_and_physical_walk_indices_kernel_coupled=True)
        report.update(ok=True, status="passed" if expected_head is not None else "development_kernel_checked",
                      elapsed_seconds=time.monotonic() - started,
                      broken_decrement_rejected_at_step_rank=True,
                      broken_backedge_rejected_at_binding_obligation=True,
                      broken_observed_counter_rejected_at_finite_witness=True,
                      broken_observed_ticks_rejected_at_finite_execution_witness=True,
                      broken_metered_leaf_cost_rejected_at_cost_obligation=True,
                      broken_metered_input_range_rejected_at_counterexample=True)
    except Exception as error:
        report.update(status="failed", elapsed_seconds=time.monotonic() - started,
                      kernel_process_timings=kernel_process_timings(output, retained),
                      whole_gate_deadline_exhausted=time.monotonic() > overall_deadline,
                      error={"type": type(error).__name__, "message": str(error)})
        write_json(output / "report.json", report)
        raise
    report["kernel_process_timings"] = kernel_process_timings(output, retained)
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    result = qualify(args.lean, args.output_directory, expected_head=args.expected_head)
    print(json.dumps({"ok": result["ok"], "profile": PROFILE, "cases": len(result["cases"]),
                      "expected_head": args.expected_head}, sort_keys=True))


if __name__ == "__main__":
    main()
