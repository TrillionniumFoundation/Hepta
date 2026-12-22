"""Original-kernel controls for accepted static to physical return contracts."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message

from tools.hia_capability_trace import canonical, identity, require
from tools import hia_counted_return_contracts as contracts
from tools import qualify_hia_return_events as returned_controls
from tools import qualify_hia_memory_events as memory_controls
from tools.hia_lean_module_replay import original_module_refusal_lines

REPLAY_MODELS = (*returned_controls.REPLAY_MODELS, "HiaObservedReturnContracts")

BASIS_THEOREMS = frozenset({"sample_0_contracts_declared", "sample_0_contracts_accepted"})


def positive_basis(source, observations, complete_manifest):
    original, returned_basis = returned_controls.positive_basis(source, observations, complete_manifest)
    memory_proof, memory_basis = memory_controls.positive_basis(source, observations, complete_manifest)
    require(identity(memory_proof.encode()) == returned_basis["original_memory_basis"],
            "accepted-return basis lost the original physical prefix")
    reflection = contracts._Reflection(source)
    sample = reflection.sample(observations[1], memory_basis["physical_bridge"]["samples"][0], returned_basis["sample"])
    added = contracts.render_lines(reflection.lines, BASIS_THEOREMS)
    proof = original + "\n" + added
    require(len(proof.encode()) <= 2 << 20, "accepted-return refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.accepted-return-contract-refusal-basis.v1", "source": source["source"],
        "sample": sample, "layouts": list(reflection.layouts.values()), "returned_basis": returned_basis,
        "original_returned_basis": identity(original.encode()), "source_complete_sample_index": 1,
        "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _prefix(proof, name):
    lines = proof.splitlines()
    found = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(found) == 1, "accepted-return refusal does not identify one original declaration")
    start = found[0]
    stop = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(
        ("theorem ", "def ", "hia_memory_batch_end", "end HiaActualReturnContracts")))
    return lines[:stop], start, stop


def _close(lines):
    opened = lines.count("hia_memory_batch") - lines.count("hia_memory_batch_end")
    require(opened in (0, 1), "accepted-return refusal command batch nesting changed")
    return "\n".join(lines + (["hia_memory_batch_end"] if opened else []) + ["end HiaActualReturnContracts"]) + "\n"


def negative_controls(proof, basis):
    call = basis["sample"]["calls"][0]
    layout = next(row for row in basis["layouts"] if row["name"] == call["layout"])
    original_call = basis["returned_basis"]["sample"]["calls"][0]
    forwarded = original_call["forwards"][0]
    contract = forwarded["contract"]
    changed_contract = {**contract, "origin_slot": contract["origin_slot"] + 1}
    old, new = contracts._contract(contract), contracts._contract(changed_contract)
    controls = []

    def add(label, lines, start, stop, mutation):
        controls.append({"label": label, "source": _close(lines), "declaration_start": start + 1,
            "declaration_stop_exclusive": stop + 1, "mutation": mutation})

    # Both physical contract occurrences change together. The original alias
    # identity and Step proofs remain valid; the new static link must refuse.
    lines, start, stop = _prefix(proof, call["reflection_proof"])
    physical = next(i for i, line in enumerate(lines) if line.startswith("def " + call["original_call_binding"] + "_contracts : "))
    forward = next(i for i, line in enumerate(lines) if line.startswith("def " + forwarded["name"] + " : ")) + 1
    require(lines[physical].count(old) == 1 and lines[forward].count(old) == 1,
            "aliased double-origin refusal lost its original definitions")
    lines[physical] = lines[physical].replace(old, new, 1)
    lines[forward] = lines[forward].replace(old, new, 1)
    add("aliased-physical-and-forward-origins-changed", lines, start, stop,
        {"original_contract": contract, "changed_contract": changed_contract,
         "original_static_context_and_returns_unchanged": True,
         "both_actual_argument_resources_equal": True})

    def layout_change(label, offset, old_value, new_value, mutation):
        lines, start, stop = _prefix(proof, layout["valid_proof"])
        declared = next(i for i, line in enumerate(lines) if line.startswith("def " + layout["name"] + " : "))
        target = declared + offset
        require(lines[target].count(old_value) == 1, "accepted layout refusal target changed: " + label)
        lines[target] = lines[target].replace(old_value, new_value, 1)
        add(label, lines, start, stop, mutation)

    layout_change("changed-declared-origin-slot", 2, old, new,
        {"original_contract": contract, "changed_contract": changed_contract})
    context = layout["original_context"]
    layout_change("swapped-declared-parameter-positions", 1,
        f"[{context}.bindings[0]?, {context}.bindings[1]?, none]",
        f"[{context}.bindings[1]?, {context}.bindings[0]?, none]",
        {"parameter_positions": [0, 1], "original_formal_binding_list_unchanged": True})
    returned = layout["original_returns"]
    layout_change("omitted-declared-return-slot", 2, f"{returned}.returns[0]?", "none",
        {"omitted_return_slot": 0, "original_accepted_return_list_unchanged": True})
    permission = {**contract, "mutable": not contract["mutable"]}
    layout_change("changed-declared-return-permission", 2, old, contracts._contract(permission),
        {"original_contract": contract, "changed_contract": permission})
    return controls


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "contract-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "contract-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "contract-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused accepted-return positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedReturnContracts", expected=contracts.MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualReturnContracts", expected=BASIS_THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    for control in negative_controls(proof, basis):
        require(len(control["source"].encode()) <= 2 << 20, "accepted-return refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse changed accepted-return binding: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "original_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    return result
