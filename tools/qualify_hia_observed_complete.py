"""Additional finite Complete witnesses inside the original counted qualifier.

The original two cases and six negative controls run unchanged first. This
module reuses those fresh VM observations, adds a scalar-return control, and
requires exact original-kernel refusals at six changed boundary declarations.
"""
from __future__ import annotations

import re

from tools.hia_capability_trace import ROOT, identity, require
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_metered_control as metered
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_vm_observation as vm
from tools.hia_counted_call_cfg import capture, render
from tools.qualify_hia_capability_call_cfg_trace import theorem_dependencies as resource_dependencies
from tools.qualify_hia_capability_trace import run_lean, lean_failure_message

SCALAR_RETURN_CASE = ROOT / "tests/fixtures/hia_call_cfg/scalar_return_complete.hepta"
SOURCE_FILES = (complete.MODEL_PATH, "tools/hia_counted_observed_complete.py",
                "tools/qualify_hia_observed_complete.py", "tests/test_hia_counted_observed_complete.py",
                str(SCALAR_RETURN_CASE.relative_to(ROOT)))


def _declaration_prefix(proof, name):
    lines = proof.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(starts) == 1, "finite Complete negative declaration is not unique")
    start = starts[0]
    stop = next(i for i in range(start + 1, len(lines))
                if lines[i].startswith(("theorem ", "def ", "end HiaObservedVmComplete")))
    return lines[:stop], start, stop


def _state_mutation(lines, state, values=None, fallback=None):
    original = (f"def {state['name']} : HiaCountedControlBindings.Env := table "
                f"{bindings.naturals(state['values'])} {state['fallback']}")
    require(lines.count(original) == 1, "finite Complete state mutation does not select one original definition")
    changed = (f"def {state['name']} : HiaCountedControlBindings.Env := table "
               f"{bindings.naturals(state['values'] if values is None else values)} "
               f"{state['fallback'] if fallback is None else fallback}")
    require(changed != original, "finite Complete state mutation did not change an observed value")
    return [changed if line == original else line for line in lines]


def negative_controls(original_proof, original_manifest, scalar_proof, scalar_manifest):
    """Keep each positive prefix intact except the stated concrete boundary data."""
    sample = original_manifest["samples"][1]
    states = {row["name"]: row for row in sample["states"]}
    call = next(row for row in sample["operations"] if row["call"] is not None)
    controls = []

    lines, start, stop = _declaration_prefix(original_proof, call["proof"])
    original = f"    {call['before']} {call['after']} {call['ticks']} := by"
    changed = f"    {call['before']} {call['after']} {call['ticks'] - 1} := by"
    require(lines.count(original) == 1, "actual call-interval mutation site changed")
    lines = [changed if line == original else line for line in lines]
    controls.append(("missing-leaf-entry-or-return-tick", lines, start, stop,
                     {"original_ticks": call["ticks"], "changed_ticks": call["ticks"] - 1,
                      "original_entry_event": call["call"]["entry_event"],
                      "original_return_event": call["call"]["return_event"]}))

    edge = next(row for row in sample["bindings"] if row["proof"] == call["call"]["argument_binding"])
    incoming = states[edge["after"]]
    scalar_slot = next(i for i, value in enumerate(incoming["defined"]) if value["type"] == "usize")
    wrong = list(incoming["values"]); wrong[scalar_slot] += 1
    lines, start, stop = _declaration_prefix(original_proof, edge["proof"])
    original = f"theorem {edge['proof']} : {edge['after']} = "
    changed = f"theorem {edge['proof']} : table {bindings.naturals(wrong)} {incoming['fallback']} = "
    require(lines[start].startswith(original), "actual leaf argument mutation site changed")
    lines[start] = lines[start].replace(original, changed, 1)
    controls.append(("changed-observed-leaf-argument", lines, start, stop,
                     {"scalar_slot": scalar_slot, "original_value": incoming["values"][scalar_slot],
                      "changed_value": wrong[scalar_slot]}))

    header = next(row for row in sample["visits"] if row["role"] == "header")
    incoming = states[header["before"]]
    require(incoming["fallback"] != 0, "nonzero transfer-tail control lost its actual source slot zero")
    lines, start, stop = _declaration_prefix(original_proof, header["binding"])
    original = f"theorem {header['binding']} : {header['before']} = "
    changed = f"theorem {header['binding']} : table {bindings.naturals(incoming['values'])} 0 = "
    require(lines[start].startswith(original), "actual nonzero transfer-tail mutation site changed")
    lines[start] = lines[start].replace(original, changed, 1)
    controls.append(("zeroed-unbound-transfer-tail", lines, start, stop,
                     {"original_fallback": incoming["fallback"], "changed_fallback": 0,
                      "defined_values_unchanged": True}))

    body = next(row for row in sample["visits"] if row["role"] == "body")
    decrement = next(row for row in sample["operations"] if not row["leaf"]
                     and row["next_event"] == body["term_event"])
    after = states[decrement["after"]]
    require(after["defined"][-1]["type"] == "usize" and after["values"][-1] == 0,
            "actual one-cycle subtraction mutation site changed")
    wrong = list(after["values"]); wrong[-1] = 1
    theorem = "sample_1_event_" + str(decrement["event"]) + "_scalar"
    lines, start, stop = _declaration_prefix(original_proof, theorem)
    lines = _state_mutation(lines, after, values=wrong)
    controls.append(("changed-observed-subtraction", lines, start, stop,
                     {"event": decrement["event"], "original_value": 0, "changed_value": 1}))

    scalar_sample = scalar_manifest["samples"][1]
    scalar_states = {row["name"]: row for row in scalar_sample["states"]}
    scalar_call = next(row for row in scalar_sample["operations"] if row["call"] is not None)
    after = scalar_states[scalar_call["after"]]
    slot = next(i for i, value in enumerate(after["defined"]) if value["name"] == "b_scalar_return")
    require(after["values"][slot] == 19, "scalar-return control lost its actual nonzero byte")
    wrong = list(after["values"]); wrong[slot] = 20
    lines, start, stop = _declaration_prefix(scalar_proof, scalar_call["call"]["return_binding"])
    lines = _state_mutation(lines, after, values=wrong)
    footprint = "sample_1_event_" + str(scalar_call["event"]) + "_scalar"
    footprint_start = next(i for i, line in enumerate(lines) if line.startswith("theorem " + footprint + " : "))
    before_size = len(scalar_states[scalar_call["before"]]["values"])
    original_extra = "(extra := " + bindings.naturals(after["values"][before_size:]) + ")"
    changed_extra = "(extra := " + bindings.naturals(wrong[before_size:]) + ")"
    require(lines[footprint_start + 1].count(original_extra) == 1,
            "scalar-return footprint no longer names the same observed output values")
    lines[footprint_start + 1] = lines[footprint_start + 1].replace(original_extra, changed_extra)
    controls.append(("changed-observed-scalar-return", lines, start, stop,
                     {"scalar_slot": slot, "original_value": 19, "changed_value": 20}))

    zero_sample = original_manifest["samples"][0]
    lines, start, stop = _declaration_prefix(original_proof, "sample_0_complete")
    ticks = zero_sample["actual_ticks"]
    original = f" 0 {ticks} := by"
    require(lines[start].endswith(original), "actual root-entry mutation site changed")
    lines[start] = lines[start][:-len(original)] + f" 0 {ticks - 1} := by"
    controls.append(("missing-root-entry-tick", lines, start, stop,
                     {"original_ticks": ticks, "changed_ticks": ticks - 1}))

    result = []
    for label, lines, start, stop, details in controls:
        result.append({"label": label, "source": "\n".join(lines) + "\nend HiaObservedVmComplete\n",
                       "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
                       "mutation": details, "positive_source": "scalar_return" if
                       label == "changed-observed-scalar-return" else "case_0"})
    return result


def qualify(lean, output, sources, observed_cases, original_proofs, retained, *,
            retain_bytes, retain_json, dependencies, vm_observations, overall_deadline=None):
    require(len(sources) == len(observed_cases) == len(original_proofs) == 2,
            "both original counted qualification cases are mandatory")
    directory = output / "observed-complete"
    directory.mkdir()
    result = {"schema": "hepta.hia.observed-complete-qualification.v1", "cases": [], "negative_controls": [],
              "general_evaluator_refinement_proved": False, "heap_refinement_proved": False,
              "resource_slots_are_opaque_zero_projection": True, "receipt_authorizes_execution": False}
    all_sources, rows, proofs = list(sources), list(observed_cases), list(original_proofs)
    scalar_raw = SCALAR_RETURN_CASE.read_bytes()
    scalar_source = capture(scalar_raw)
    scalar_rows = vm_observations(scalar_raw, scalar_source)
    all_sources.append(scalar_source); rows.append(scalar_rows)
    proofs.append(render(scalar_source) + "\n" + vm.render(
        scalar_source, [row["original_frame_observation"] for row in scalar_rows]))
    manifests, complete_proofs = [], []
    for index, (source, samples, original) in enumerate(zip(all_sources, rows, proofs, strict=True)):
        label = "case_" + str(index) if index < 2 else "scalar_return"
        case = directory / label; case.mkdir()
        added, manifest = complete.export(source, [row["original_frame_observation"] for row in samples])
        proof = original + "\n" + added
        require(len(proof.encode()) <= 2 << 20, "complete witness exceeds the original two MiB proof budget")
        manifests.append(manifest); complete_proofs.append(proof)
        retain_bytes(case / "source.hepta", source["raw_core_text"].encode(), retained)
        observation = retain_json(case / "actual-vm-observations.json", samples, retained)
        bridge = retain_json(case / "bridge.json", manifest, retained)
        proof_path = case / "observed-complete.lean"
        proof_fact = retain_bytes(proof_path, proof.encode(), retained)
        process = run_lean(lean, proof_path, deadline=overall_deadline)
        process_fact = retain_json(case / "process.json", process, retained)
        require(process["returncode"] == 0 and not process["timed_out"],
                lean_failure_message(process, "original kernel refused the actual finite Complete witness: " + label))
        log = process["stdout"] + process["stderr"]
        result["cases"].append({"label": label, "source": source["source"], "bridge": bridge,
            "proof": proof_fact, "process": process_fact, "actual_vm_observations": observation,
            "original_resource_theorems": resource_dependencies(log), "original_counted_theorems": dependencies(log),
            "binding_theorems": dependencies(log, prefix="HiaCountedControlBindings", expected=bindings.MODEL_THEOREMS),
            "metered_theorems": dependencies(log, prefix="HiaCountedMeteredControl", expected=metered.MODEL_THEOREMS),
            "original_vm_theorems": dependencies(log, prefix="HiaObservedVmCountedControl", expected=vm.MODEL_THEOREMS),
            "table_theorems": dependencies(log, prefix="HiaCountedObservedComplete", expected=complete.MODEL_THEOREMS),
            "complete_theorems": dependencies(log, prefix="HiaObservedVmComplete", expected=complete.THEOREMS),
            "kernel_checked": True})
        retain_json(directory / "progress.json", result, retained)

    controls = negative_controls(complete_proofs[0], manifests[0], complete_proofs[2], manifests[2])
    for control in controls:
        require(len(control["source"].encode()) <= 2 << 20,
                "finite Complete refusal exceeds the original two MiB proof budget")
        path = directory / (control["label"] + ".lean")
        proof = retain_bytes(path, control["source"].encode(), retained)
        process = run_lean(lean, path, deadline=overall_deadline)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        error_lines = [int(line) for line in re.findall(
            r":(\d+):\d+: error:", process["stdout"] + process["stderr"])]
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and error_lines and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in error_lines),
            lean_failure_message(process, "finite Complete mutation was not rejected at the changed boundary: " + control["label"]))
        result["negative_controls"].append({key: value for key, value in control.items() if key != "source"} |
            {"proof": proof, "process": process_fact, "observed_error_lines": error_lines,
             "original_kernel_rejected_at_changed_boundary": True,
             "complete_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    result.update(finite_original_vm_to_complete_witnesses_kernel_checked=True,
                  same_observed_complete_execution_ticks_and_static_resource_walk=True,
                  scalar_call_arguments_and_nonzero_return_binding_kernel_checked=True,
                  full_environment_transfer_tail_kernel_checked=True,
                  event_inventory_includes_all_original_entries_operations_and_terminators=True)
    return result
