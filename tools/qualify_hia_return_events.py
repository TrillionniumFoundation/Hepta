"""Original-kernel refusal controls for the finite returned-loan boundary."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message
from copy import deepcopy

from tools.hia_capability_trace import identity, canonical, require
from tools import hia_counted_memory_events as memory
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_return_events as returns
from tools import qualify_hia_memory_events as memory_controls
from tools.hia_lean_module_replay import original_module_refusal_lines

REPLAY_MODELS = (*memory_controls.REPLAY_MODELS, "HiaObservedReturnedLoans")

BASIS_THEOREMS = frozenset({"sample_0_returned_covered", "sample_0_returned_coupled"})


def positive_basis(source, observations, complete_manifest):
    original, memory_basis = memory_controls.positive_basis(source, observations, complete_manifest)
    sample = returns._Sample(source, observations[1], memory_basis["physical_bridge"]["samples"][0],
                             memory_basis["sample"], 0)
    record = sample.render()
    added = returns._qualified("\n".join([returns.model_source(),
        "namespace HiaActualReturnedLoans", "open HiaActualObservedHeap HiaActualMemoryEvents",
        *returns.FOLD_APPEND_LINES, *sample.lines, "end HiaActualReturnedLoans"])) + "\n"
    for namespace, names in (("HiaObservedReturnedLoans", returns.MODEL_THEOREMS),
            ("HiaActualReturnedLoans", BASIS_THEOREMS)):
        added += "\n".join("#print axioms " + namespace + "." + name for name in sorted(names)) + "\n"
    proof = original + "\n" + added
    require(len(proof.encode()) <= 2 << 20, "returned-loan refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.returned-loan-local-refusal-basis.v1", "source": source["source"],
        "sample": record, "original_memory_basis": identity(original.encode()),
        "original_memory_basis_manifest": identity(canonical(memory_basis).encode()),
        "source_complete_sample_index": 1, "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _prefix(proof, name):
    lines = proof.splitlines()
    found = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(found) == 1, "return refusal does not identify one original declaration: " + name)
    start = found[0]
    stop = next(i for i in range(start + 1, len(lines))
                if lines[i].startswith(("theorem ", "def ", "hia_memory_batch_end", "end HiaActualReturnedLoans")))
    return lines[:stop], start, stop


def _close(lines):
    opened = lines.count("hia_memory_batch") - lines.count("hia_memory_batch_end")
    require(opened in (0, 1), "return refusal command batch nesting changed")
    return "\n".join(lines + (["hia_memory_batch_end"] if opened else []) + ["end HiaActualReturnedLoans"]) + "\n"


def negative_controls(proof, basis):
    call = next(row for row in basis["sample"]["calls"] if row["forwards"])
    forwarded = call["forwards"][0]
    contract = forwarded["contract"]
    site, name = call["name"] + "_site", forwarded["name"]
    controls = []

    def changed(label, definition, offset, old, new, mutation):
        lines, start, stop = _prefix(proof, forwarded["coupled_proof"])
        declared = next(i for i, line in enumerate(lines) if line.startswith("def " + definition + " : "))
        target = declared + offset
        require(lines[target].count(old) == 1, "returned-loan mutation site changed: " + label)
        lines[target] = lines[target].replace(old, new, 1)
        controls.append({"label": label, "source": _close(lines), "declaration_start": start + 1,
            "declaration_stop_exclusive": stop + 1, "mutation": mutation})

    changed("changed-return-event", site, 1, f"⟨{call['event']}, {call['frame']},",
        f"⟨{call['event'] + 1}, {call['frame']},", {"original_event": call["event"], "changed_event": call["event"] + 1})

    old_contract = f"⟨{contract['result_slot']}, {contract['origin_slot']}, {str(contract['mutable']).lower()}⟩"
    for label, field, value in (("changed-return-slot", "result_slot", contract["result_slot"] + 1),
            ("changed-origin-slot", "origin_slot", contract["origin_slot"] + 1),
            ("changed-return-permission", "mutable", not contract["mutable"])):
        modified = {**contract, field: value}
        new_contract = f"⟨{modified['result_slot']}, {modified['origin_slot']}, {str(modified['mutable']).lower()}⟩"
        changed(label, name, 1, old_contract, new_contract,
            {"original_contract": contract, "changed_contract": modified,
             "original_accepted_contract_list_retained": True})

    changed("changed-return-effect-index", name, 1, f"⟨{forwarded['effect']},",
        f"⟨{forwarded['effect'] + 1},", {"original_effect": forwarded["effect"], "changed_effect": forwarded["effect"] + 1})
    old_parent = f"{old_contract}, {forwarded['parent']}, {forwarded['child']},"
    new_parent = f"{old_contract}, {forwarded['child']}, {forwarded['child']},"
    changed("changed-borrow-parent", name, 1, old_parent, new_parent,
        {"original_parent": forwarded["parent"], "changed_parent": forwarded["child"],
         "original_argument_values_and_physical_step_retained": True})

    after = deepcopy(forwarded["after_values"])
    other = next(i for i, value in enumerate(after) if i != contract["result_slot"]
                 and value != {"resource": forwarded["parent"]})
    after[other] = {"resource": forwarded["parent"]}
    changed("changed-unrelated-return-slot", name, 2,
        heap._data(forwarded["before_values"]) + ", " + heap._data(forwarded["after_values"]),
        heap._data(forwarded["before_values"]) + ", " + heap._data(after),
        {"original_after_values": forwarded["after_values"], "changed_after_values": after,
         "forwarded_slot": contract["result_slot"], "changed_other_slot": other})

    coverage = basis["sample"]["coverage_proof"]
    lines, start, stop = _prefix(proof, coverage)
    require(lines[start].count("sample_0_returned_calls :=") == 1, "return coverage control target changed")
    lines[start] = lines[start].replace("sample_0_returned_calls :=", "[] :=", 1)
    controls.append({"label": "omitted-returned-construction", "source": _close(lines),
        "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
        "mutation": {"omitted_effects": basis["sample"]["forwarded_effects"],
                     "all_original_events_anchors_and_actions_retained": True}})
    return controls


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "return-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "return-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "return-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused local returned-loan positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "prefix_model_theorems": dependencies(log, prefix="HiaObservedMemoryWalk", expected=returns.WALK_MODEL_THEOREMS),
        "return_model_theorems": dependencies(log, prefix="HiaObservedReturnedLoans", expected=returns.MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualReturnedLoans", expected=BASIS_THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    for control in negative_controls(proof, basis):
        require(len(control["source"].encode()) <= 2 << 20, "return refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse the changed returned-loan boundary: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "checked_local_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    return result
