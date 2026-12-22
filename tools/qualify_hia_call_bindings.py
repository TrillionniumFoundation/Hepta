"""Original-kernel controls for static-name to physical-resource call slots."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message

from tools.hia_capability_trace import identity, require
from tools import hia_counted_call_bindings as bindings
from tools import qualify_hia_call_endpoints as endpoint_controls
from tools.hia_lean_module_replay import original_module_refusal_lines

REPLAY_MODELS = (*endpoint_controls.REPLAY_MODELS, "HiaObservedCallBindings")

BASIS_THEOREMS = frozenset({"sample_0_resource_bindings", "sample_0_named_effects", "sample_0_named_returns_at_prefix"})


def positive_basis(source, observations, complete_manifest):
    original, endpoint_basis = endpoint_controls.positive_basis(source, observations, complete_manifest)
    accepted_basis = endpoint_basis["accepted_basis"]
    binding = bindings._Bindings(source, accepted_basis["layouts"])
    sample = binding.sample(observations[1], endpoint_basis["physical_sample"],
        accepted_basis["returned_basis"]["sample"], accepted_basis["sample"], endpoint_basis["sample"])
    proof = original + "\n" + bindings.render_lines(binding.lines, BASIS_THEOREMS)
    require(len(proof.encode()) <= 2 << 20, "resource-binding refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.call-resource-binding-refusal-basis.v1", "source": source["source"],
        "sample": sample, "endpoint_basis": endpoint_basis, "original_endpoint_basis": identity(original.encode()),
        "source_complete_sample_index": 1, "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _prefix(proof, name):
    lines = proof.splitlines()
    found = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(found) == 1, "resource-binding refusal does not identify one original declaration")
    start = found[0]
    stop = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(
        ("theorem ", "def ", "hia_memory_batch_end", "end HiaActualCallBindings")))
    return lines[:stop], start, stop


def _close(lines):
    opened = lines.count("hia_memory_batch") - lines.count("hia_memory_batch_end")
    require(opened in (0, 1), "resource-binding refusal command batch nesting changed")
    return "\n".join(lines + (["hia_memory_batch_end"] if opened else []) + ["end HiaActualCallBindings"]) + "\n"


def negative_controls(proof, basis):
    sample = basis["sample"]
    require(len(sample["calls"]) == 1, "resource-binding controls require the unchanged original one-call basis")
    call = sample["calls"][0]
    controls = []

    def add(label, lines, start, stop, mutation):
        controls.append({"label": label, "source": _close(lines), "declaration_start": start + 1,
            "declaration_stop_exclusive": stop + 1, "mutation": mutation})

    # Two original read loans have equal permission, parent and root but occupy
    # different result slots. Their swapped names still satisfy Checkpoint.
    # The new exact result-slot binding, not that earlier premise, must fail.
    ids = [value for value in call["result_resource_ids"] if value is not None]
    require(len(ids) == 2 and ids[0] != ids[1], "renaming control lost two distinct original resource results")
    a, b = ids
    physical = basis["endpoint_basis"]["physical_sample"]
    state = next(row for row in physical["states"] if row["name"] == call["after_state"])
    caps = [next(c for c in state["caps"] if c["name"] == name) for name in ids]
    require({k: v for k, v in caps[0].items() if k != "name"}
            == {k: v for k, v in caps[1].items() if k != "name"},
            "renaming control must preserve the original physical capability multiset")
    lines, start, stop = _prefix(proof, call["binding_proof"])
    names, injective = "swapped_return_names", "swapped_return_names_injective"
    old_injective = call["after_checkpoint"]["proof"] + "_injective"
    old_permutation = call["after_checkpoint"]["proof"] + "_permutation"
    declarations = [
        f"def {names} : Nat → Nat := fun n => swapName {a} {b} ({call['output_names']} n)",
        f"theorem {injective} : HiaCapabilityRenaming.Injective {names} := by",
        "  intro left right equal",
        f"  exact {old_injective} left right (swapName_injective {a} {b} _ _ equal)",
        "theorem swapped_return_checkpoint : HiaObservedResourceHeap.Checkpoint",
        f"    {call['layout']}.accepted.callerAfter {call['after_state']}.caps :=",
        f"  ⟨{names}, {injective}, by decide⟩"]
    require(lines[start + 2].count(call["output_names"]) == 1
            and lines[start + 3].count(old_injective) == 1
            and lines[start + 4].count(old_permutation) == 1
            and lines[start + 4].count(call["output_names"]) == 1,
            "output-name control lost its binding operands")
    lines[start + 2] = lines[start + 2].replace(call["output_names"], names, 1)
    lines[start + 3] = lines[start + 3].replace(old_injective, injective, 1)
    # The changed names still permute the same physical frame. Recheck that
    # fact before refusing their incorrect result-slot alignment.
    lines[start + 4] = lines[start + 4].replace(old_permutation, "by decide", 1)
    # Recheck preserved frame identities under the changed names as well. The
    # result-slot alignment must remain the only changed failing premise.
    lines[start + 4] = lines[start + 4].replace(call["output_names"], names, 1)
    lines[start:start] = declarations
    add("swapped-output-names-with-valid-checkpoint", lines, start + len(declarations), stop + len(declarations),
        {"swapped_physical_results": ids, "original_output_names": call["output_names"],
         "original_checkpoint_still_proved_before_refusal": True,
         "accepted_source_return_slots_and_physical_results_unchanged": True})

    lines, start, stop = _prefix(proof, call["binding_proof"])
    slot = next(i for i, value in enumerate(call["parameter_resource_ids"]) if value is not None)
    old = call["existing_call_binding"] + "_callee_arguments"
    changed = next(value for value in ids if value != call["parameter_resource_ids"][slot])
    require(lines[start + 1].count(old) == 1, "parameter-ID refusal lost its original argument list")
    lines[start + 1] = lines[start + 1].replace(old, f"({old}.set {slot} (.resource {changed}))", 1)
    add("changed-parameter-resource-slot", lines, start, stop,
        {"slot": slot, "original_id": call["parameter_resource_ids"][slot], "changed_id": changed,
         "original_call_arguments_source_bindings_and_checkpoint_names_unchanged": True})

    lines, start, stop = _prefix(proof, sample["binding_proof"])
    require(stop == start + 2, "resource-binding omission control lost its original declaration")
    lines[start + 1] = "  True.intro"
    add("omitted-original-call-binding", lines, start, stop,
        {"omitted_call": call["name"], "original_returned_call_inventory_unchanged": True})
    return controls


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "binding-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "binding-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "binding-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused resource-binding positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedCallBindings", expected=bindings.MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualCallBindings", expected=BASIS_THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    for control in negative_controls(proof, basis):
        require(len(control["source"].encode()) <= 2 << 20, "resource-binding refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse changed resource binding: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "original_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    return result
