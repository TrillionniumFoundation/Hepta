"""Original-kernel controls for event-anchored whole-State call entry prefixes."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message

from tools.hia_capability_trace import identity, require
from tools import hia_counted_call_entries as entries
from tools import qualify_hia_call_bindings as binding_controls
from tools.hia_lean_module_replay import original_module_error_lines, original_module_refusal_lines


REPLAY_MODELS = (*binding_controls.REPLAY_MODELS, "HiaObservedCallEntries")


def positive_basis(source, observations, complete_manifest):
    original, binding_basis = binding_controls.positive_basis(source, observations, complete_manifest)
    endpoint = binding_basis["endpoint_basis"]
    physical = endpoint["physical_sample"]
    returned = endpoint["accepted_basis"]["returned_basis"]["sample"]
    sample = entries.sample(observations[1], physical, returned, binding_basis["sample"])
    proof = original + "\n" + entries.render([sample])
    require(len(proof.encode()) <= 2 << 20, "call-entry refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.call-entry-refusal-basis.v1", "source": source["source"],
        "sample": sample, "binding_basis": binding_basis, "original_binding_basis": identity(original.encode()),
        "source_complete_sample_index": 1, "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _append_control(label, proof, premises, target, mutation):
    lines = proof.splitlines() + ["", "namespace HiaActualCallEntries.EntryRefusal",
        "open HiaObservedCallEntries HiaActualObservedHeap HiaActualReturnedLoans HiaActualMemoryEvents",
        "open HiaActualReturnContracts HiaActualCallBindings"] + premises
    start = len(lines)
    lines += "\n".join(target).splitlines()
    stop = len(lines)
    lines.append("end HiaActualCallEntries.EntryRefusal")
    changed = "\n".join(lines) + "\n"
    require(changed.startswith(proof), "call-entry refusal changed its complete positive prefix")
    return {"label": label, "source": changed, "declaration_start": start + 1,
        "declaration_stop_exclusive": stop + 1, "mutation": mutation,
        "entire_positive_basis_retained_as_exact_prefix": True}


def _prefix_term(call):
    index, cut, first, prior = (call[key] for key in ("sample_index", "cut", "first_forward", "segment_start"))
    stem = "sample_" + str(index)
    definitions = " ".join(f"{stem}_actions_{i}" for i in reversed(range(cut + 1, first + 1)))
    return (f"((HiaObservedReturnedLoans.prefix_of_append_take (before := {stem}_actions_{cut}) "
            f"(suffix := r{index}s{prior}.drop {cut - prior}) (by decide +kernel) "
            f"(r{index}p{first}.trans (by unfold {definitions}; simp only [List.append_assoc]; rfl))).symm)")


def negative_controls(proof, basis):
    sample = basis["sample"]
    require(len(sample["calls"]) == 1, "call-entry controls require the original one-call basis")
    call = sample["calls"][0]
    require(proof.count(entries.entry_term(call)) == 1,
            "call-entry refusal lost its original checked declaration")
    controls = []
    for label, changed in (("changed-entry-event-index", call | {"event": call["event"] + 1}),
                           ("changed-entry-action-cut", call | {"cut": call["cut"] + 1})):
        controls.append(_append_control(label, proof, [], [entries.entry_term(changed)],
            {"original_event": call["event"], "changed_event": changed["event"],
             "original_cut": call["cut"], "changed_cut": changed["cut"],
             "original_event_anchor_action_tables_and_walk_unchanged": True}))

    bound = call["original_binding"]
    physical = basis["binding_basis"]["endpoint_basis"]["physical_sample"]
    state = next(row for row in physical["states"] if row["name"] == call["before_state"])
    root, old_bytes = next((root, data) for root, data in state["heap"] if data)
    changed_bytes = list(old_bytes); changed_bytes[0] = (changed_bytes[0] + 1) % 256
    old_binding = call["binding_proof"]
    original = bound["existing_call_binding"]
    declarations = [
        "def changed_entry_heap : HiaObservedResourceHeap.State :=",
        f"  ⟨{call['before_state']}.caps, fun root => if root = {root} then some {changed_bytes} else {call['before_state']}.heap root⟩",
        "theorem changed_heap_binding : HiaObservedCallBindings.Bound",
        f"    {bound['layout']} {original}_callee_arguments {original}_caller_results changed_entry_heap {bound['after_state']}",
        f"    {bound['input_names']} {bound['output_names']} :=",
        "  ⟨" + ", ".join(old_binding + "." + field for field in
            ("input_injective", "output_injective", "before_frame", "after_frame",
             "arguments", "results", "frame_names", "body")) + "⟩"]
    stem = "sample_" + str(sample["index"])
    group = "e" + str(sample["index"])
    target = [
        f"theorem changed_heap_entry {{rest}} : {group} rest → {group} ({call['name']} :: rest) :=",
        f"  entry_cons {call['event']} {call['cut']} (by decide +kernel)",
        f"    {call['reflection_proof']} changed_heap_binding",
        "    " + _prefix_term(call),
        f"    {call['original_walk']}"]
    controls.append(_append_control("changed-before-heap-with-valid-binding", proof, declarations, target,
        {"root": root, "original_bytes": old_bytes, "changed_bytes": changed_bytes,
         "original_capability_frame_names_and_bound_fields_retained": True,
         "changed_heap_bound_proved_before_entry_refusal": True, "original_whole_state_walk_unchanged": True}))

    controls.append(_append_control("omitted-original-call-entry", proof, [],
        [f"example : {group} {stem}_returned_calls := entry_nil"],
        {"omitted_call": call["name"], "original_returned_call_inventory_unchanged": True}))

    # The faster Located proof must still identify the complete ordered anchor
    # table. Retain every positive declaration and change only this equality;
    # a locally valid partition of a shorter/reordered table is insufficient.
    chunks = list(range((sample["original_event_count"] + 31) // 32))
    nonempty = sorted({row["event"] // 32 for row in physical["effects"]})
    require(len(nonempty) >= 2, "anchor-chunk controls require two original nonempty chunks")
    omitted = [index for index in chunks if index != nonempty[0]]
    reordered = chunks.copy()
    left, right = nonempty[:2]
    reordered[left], reordered[right] = reordered[right], reordered[left]
    for label, changed in (("omitted-original-anchor-chunk", omitted),
                           ("reordered-original-anchor-chunks", reordered)):
        values = ", ".join(f"{stem}_anchors_chunk_{index}" for index in changed)
        target = [f"example : {stem}_anchors =",
            f"    ([{values}] : List (List HiaObservedMemoryEvents.Anchor)).flatten := by decide +kernel"]
        controls.append(_append_control(label, proof, [], target,
            {"original_chunk_indices": chunks, "changed_chunk_indices": changed,
             "original_event_anchor_action_tables_and_walk_unchanged": True,
             "complete_original_anchor_equality_still_required": True}))
    return controls


def cross_call_control(proof, manifest):
    sample = manifest["samples"][2]
    require(len(sample["calls"]) == 3, "cross-call control requires the unchanged original three-call sample")
    first, second = sample["calls"][:2]
    require(first["before_state"] == second["before_state"] and first["callee_frame"] != second["callee_frame"]
            and first["cut"] < second["cut"] < second["return_prefix"],
            "cross-call control lost repeated State with distinct callee identities")
    require(proof.count(entries.entry_term(second)) == 1,
            "cross-call control lost its original checked declaration")
    changed = second | {key: first[key] for key in
        ("event", "cut", "original_walk", "first_forward", "segment_start")}
    stem = "sample_" + str(sample["index"])
    actions = stem + "_actions_" + str(sample["original_action_count"])
    declarations = [
        "theorem other_call_entry_nonidentity_premises :",
        f"    {first['cut']} ≤ {actions}.length ∧",
        f"    Located {stem}_events {stem}_anchors {first['name']} {first['event']} {first['cut']} = true ∧",
        f"    {second['name']}.forwards.all (fun f => decide ({first['cut']} ≤ f.effect)) = true := by",
        f"  rw [{stem}_actions_equal]; decide",
        "theorem other_call_entry_same_before : HiaObservedResourceHeap.Walk",
        f"    sample_0_physical_0 ({actions}.take {first['cut']}) {second['before_state']} :=",
        "  " + _prefix_term(first) + f" ▸ {first['original_walk']}"]
    return _append_control("other-call-entry-with-same-reachable-state", proof, declarations,
        [entries.entry_term(changed)],
        {"original_call": second["name"], "borrowed_entry_call": first["name"],
         "original_event": second["event"], "changed_event": first["event"],
         "original_cut": second["cut"], "changed_cut": first["cut"],
         "original_callee_frame": second["callee_frame"], "borrowed_callee_frame": first["callee_frame"],
         "same_before_state_reachable_by_borrowed_prefix_proved_before_refusal": True,
         "borrowed_event_partition_and_return_order_proved_before_refusal": True,
         "all_original_events_actions_calls_and_prior_proofs_unchanged": True})



def complete_cross_call_refusal_plan(raw, model_sources, positive_prefix):
    """Retain the full positive DAG, then one dependent original refusal unit."""
    from tools import hia_lean_module_replay as replay
    from tools.qualify_hia_observed_heap import _counted_resource_dag

    prefix = positive_prefix.encode("utf-8")
    boundary = len(prefix) + 1
    require(raw.startswith(prefix + b"\nnamespace HiaActualCallEntries.EntryRefusal\n"),
            "cross-call refusal changed its complete positive prefix or boundary")
    # The intervening original blank line belongs to the positive prefix unit.
    # No source byte, model, declaration, or original axiom query is removed.
    positive = raw[:boundary]
    with replay._case_planning():
        boundaries, dependencies = _counted_resource_dag(positive, model_sources)
        boundaries, dependencies = replay.refine_declaration_dag(
            positive, model_sources, boundaries, dependencies)
        original = replay.plan_case(positive, model_sources, boundaries=boundaries)
        boundaries = [*boundaries, len(raw)]
        dependencies = [*dependencies, [len(dependencies) - 1]]
        complete = replay.plan_case(raw, model_sources, boundaries=boundaries)
    require(complete["models"] == original["models"]
            and complete["queries"] == original["queries"]
            and len(complete["units"]) == len(original["units"]) + 1
            and b"".join(raw[a:b] for a, b in zip(boundaries, boundaries[1:])) == raw,
            "cross-call refusal changed the complete proof inventory")
    return boundaries, dependencies


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, cross_call_basis, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "entry-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "entry-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "entry-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused call-entry positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedCallEntries", expected=entries.MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualCallEntries", expected=entries.THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    controls = negative_controls(proof, basis) + [cross_call_control(*cross_call_basis)]
    for control in controls:
        require(len(control["source"].encode()) <= 2 << 20, "call-entry refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        if control["label"] == "other-call-entry-with-same-reachable-state":
            process = kernel_modules.check_dag_case(path,
                declaration_plan=lambda raw, models: complete_cross_call_refusal_plan(
                    raw, models, cross_call_basis[0]), final_refusal=True)
        else:
            process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        try:
            errors, locations = original_module_refusal_lines(process, path.read_bytes())
        except BaseException as error:
            error.add_note("call-entry refusal control: " + control["label"])
            process_path = directory / (control["label"] + "-process.json")
            try:
                retain_json(process_path, process, retained)
            except BaseException as retention_error:
                error.add_note("call-entry process evidence retention failed: " + repr(retention_error))
            else:
                error.add_note("call-entry process evidence saved: " + str(process_path))
            raise
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        rejection_log = (process["stdout"] + process["stderr"]).lower()
        semantic_refusal = ("type mismatch" in rejection_log or
            ("decide" in rejection_log and "is false" in rejection_log))
        unrelated_failure = any(marker in rejection_log for marker in (
            "unexpected token", "expected token", "unknown identifier", "unknown constant",
            "elaboration function", "maximum recursion depth", "maximum number of heartbeats",
            "expected type must not contain meta variables"))
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors)
            and semantic_refusal and not unrelated_failure,
            lean_failure_message(process, "original kernel did not refuse changed call entry: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
             "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_entry_boundary": True,
             "all_prior_positive_proofs_retained": True})
        retain_json(directory / "progress.json", result, retained)
    return result
