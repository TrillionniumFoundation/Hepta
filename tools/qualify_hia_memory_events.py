"""Original-kernel local refusal controls for finite memory/event coupling."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message
from copy import deepcopy

from tools.hia_capability_trace import canonical, identity, require
from tools.hia_counted_call_cfg import render
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools.hia_lean_module_replay import original_module_refusal_lines

REPLAY_MODELS = (
    "HiaCapabilityRenaming", "HiaCapabilityLifecycle", "HiaCapabilityBorrow",
    "HiaCapabilityCalls", "HiaCapabilityCallCfg", "HiaCountedLoopControl",
    "HiaCountedControlBindings", "HiaCountedMeteredControl", "HiaCountedObservedComplete",
    "HiaObservedResourceHeap", "HiaObservedMemoryEvents", "HiaObservedMemoryWalk",
    "HiaObservedHeapDeterminism", "HiaObservedMemoryEndpoints",
)

BASIS_THEOREMS = frozenset({"sample_0_trace_aligned", "sample_0_memory_covered", "sample_0_memory_coupled",
                           "sample_0_memory_anchored", "sample_0_memory_endpoints_unique"})


def _declaration(proof, name, kind="theorem"):
    lines = proof.splitlines()
    positions = [i for i, line in enumerate(lines) if line.startswith(kind + " " + name + " : ")]
    require(len(positions) == 1, "memory control does not identify one original declaration: " + name)
    start = positions[0]
    stop = next(i for i in range(start + 1, len(lines))
                if lines[i].startswith(("theorem ", "def ", "end Hia", "#print ")))
    return lines, start, stop


def positive_basis(source, observations, complete_manifest):
    """Keep exact original per-operation Env/OpRun declarations for controls.

    The mandatory twelve Complete+Walk+coupling proofs run before this basis.
    This additional basis checks the actual one-cycle physical Walk and byte
    operations; it makes no independent claim of a completed scalar program.
    """
    require(len(observations) == 4, "all original source observations are required before controls")
    scalar_proof, regenerated = complete.export(source, [r["original_scalar_observation"] for r in observations])
    require(canonical(regenerated) == canonical(complete_manifest), "memory refusal Complete manifest changed")
    observation, scalar = observations[1], complete_manifest["samples"][1]
    require(scalar["complete_cycles"] == 1, "original one-cycle memory control basis changed")
    physical_proof, physical_manifest = heap.export(source, [observation])
    sample = memory._Sample(source, observation, scalar, physical_manifest["samples"][0], 0)
    record = sample.render()
    selected = {}
    for row in record["memory"]:
        for key in ("before_complete_state", "after_complete_state"):
            selected[row[key]] = "def"
        step = row["complete_operation"]
        selected[step["proof"]] = "theorem"
        if not step["leaf"]:
            require(step["proof"].endswith("_step"), "original root scalar step name changed")
            selected[step["proof"][:-5] + "_scalar"] = "theorem"
    blocks = []
    for name, kind in selected.items():
        lines, start, stop = _declaration(scalar_proof, name, kind)
        blocks.append((start, name, "\n".join(lines[start:stop]) + "\n"))
    blocks.sort()
    head = scalar_proof[:scalar_proof.index("def sample_0_state_")]
    local_scalar = head + "\n".join(raw for _, _, raw in blocks) + "end HiaObservedVmComplete\n"
    local_memory = "\n".join([memory.model_source(), memory.walk_model_source(), memory.determinism_model_source(),
                                memory.endpoint_model_source(), "namespace HiaActualMemoryEvents",
                                *memory.ACTION_FOLD_APPEND_LINES, *sample.lines,
                                "end HiaActualMemoryEvents"]) + "\n"
    local_memory = local_memory.replace("E.", "HiaObservedMemoryEvents.").replace("W.", "HiaObservedMemoryWalk.").replace("U.", "HiaObservedMemoryEndpoints.").replace("H.", "HiaObservedResourceHeap.")
    local_memory += "\n".join("#print axioms HiaObservedMemoryEvents." + name for name in sorted(memory.MODEL_THEOREMS)) + "\n"
    local_memory += "\n".join("#print axioms HiaObservedMemoryWalk." + name for name in sorted(memory.WALK_MODEL_THEOREMS)) + "\n"
    local_memory += "\n".join("#print axioms HiaObservedHeapDeterminism." + name for name in sorted(memory.DETERMINISM_MODEL_THEOREMS)) + "\n"
    local_memory += "\n".join("#print axioms HiaObservedMemoryEndpoints." + name for name in sorted(memory.ENDPOINT_MODEL_THEOREMS)) + "\n"
    local_memory += "\n".join("#print axioms HiaActualMemoryEvents." + name for name in sorted(BASIS_THEOREMS)) + "\n"
    proof = render(source) + "\n" + local_scalar + "\n" + physical_proof + "\n" + local_memory
    require(len(proof.encode()) <= 2 << 20, "memory refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.memory-local-refusal-basis.v1", "source": source["source"],
        "sample": record, "source_complete_sample_index": 1,
        "original_complete_manifest": identity(canonical(complete_manifest).encode()),
        "original_observation": identity(canonical(observation).encode()),
        "selected_original_scalar_declarations": [{"name": name, **identity(raw.encode())} for _, name, raw in blocks],
        "physical_bridge": physical_manifest, "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _prefix(proof, name):
    lines, start, stop = _declaration(proof, name)
    return lines[:stop], start, stop


def negative_controls(proof, basis, complete_manifest):
    sample = basis["sample"]
    rows = sample["memory"]
    states = {row["name"]: row for row in complete_manifest["samples"][1]["states"]}
    store = next(row for row in rows if row["source_byte_operation"]["kind"] == "store")
    loads = [row for row in rows if row["source_byte_operation"]["kind"] == "load"]
    controls = []

    def changed_step(label, row, slot, replacement):
        lines, start, stop = _prefix(proof, row["step_proof"])
        original = row["source_byte_operation"]
        changed = {**original, slot: replacement}
        old, new = memory._operation(original), memory._operation(changed)
        require(lines[start].count(old) == 1, "memory operation mutation site changed")
        lines[start] = lines[start].replace(old, new)
        controls.append((label, lines, start, stop,
            {"event": row["event"], "effect": row["effect"], "original": original, "changed": changed,
             "original_complete_environments_and_physical_step_retained": True}))

    op = store["source_byte_operation"]
    values = states[store["before_complete_state"]]["values"]
    require(values[op["index"]] != values[op["value"]], "store slot control needs distinct actual operands")
    changed_step("changed-store-value-slot", store, "value", op["index"])

    indexed = next((row, i) for row in loads for i, value in enumerate(states[row["before_complete_state"]]["values"])
                   if states[row["before_complete_state"]]["defined"][i]["type"] == "usize"
                   and value != states[row["before_complete_state"]]["values"][row["source_byte_operation"]["index"]])
    changed_step("changed-load-index-slot", indexed[0], "index", indexed[1])

    aliased = next((row, i) for row in loads for i, value in enumerate(row["before_resource_slots"])
                  if value is not None and value != row["physical_action"]["source"]
                  and states[row["before_complete_state"]]["defined"][i]["type"] in {"readbuf", "mutbuf"})
    changed_step("changed-actual-resource-slot", aliased[0], "view", aliased[1])

    load = loads[0]
    for label, row, field, replacement in (
            ("changed-source-result-slot", load, "operation", {**load["source_byte_operation"], "value": load["source_byte_operation"]["index"]}),
            ("changed-event-effect-index", store, "effect", store["effect"] + 1)):
        lines, start, stop = _prefix(proof, row["coupled_proof"])
        definition = next(i for i, line in enumerate(lines) if line.startswith("def " + row["name"] + " : "))
        if field == "operation":
            original = memory._operation(row["source_byte_operation"])
            require(lines[definition + 1].count(original) == 1, "memory source-operation control moved")
            lines[definition + 1] = lines[definition + 1].replace(original, memory._operation(replacement))
        else:
            original = f"⟨{row['event']}, {row['effect']},"
            require(lines[definition].count(original) == 1, "memory event/effect control moved")
            lines[definition] = lines[definition].replace(original, f"⟨{row['event']}, {replacement},")
        controls.append((label, lines, start, stop,
            {"event": row["event"], "original_effect": row["effect"], "changed": replacement,
             "original_source_event_list_and_walk_actions_retained": True}))

    lines, start, stop = _prefix(proof, "sample_0_memory_covered")
    require(len(rows) > 1 and lines[start].count("sample_0_memory :=") == 1,
            "memory coverage control has no unique original coverage goal")
    # Keep every already-checked list/append lemma and the source event table.
    # Only this goal claims coverage by a list lacking the first byte event.
    changed = "[" + ", ".join(row["name"] for row in rows[1:]) + "]"
    lines[start] = lines[start].replace("sample_0_memory :=", changed + " :=", 1)
    controls.append(("omitted-original-memory-event", lines, start, stop,
        {"omitted_event": rows[0]["event"], "original_source_event_list_retained": True}))

    lines, start, stop = _prefix(proof, store["physical_anchor_proof"])
    original_walk = store["physical_prefix_walk"]
    changed_walk = original_walk.rsplit("_", 1)[0] + "_" + str(store["effect"] + 1)
    candidates = [i for i in range(start, stop) if original_walk in lines[i]]
    require(len(candidates) == 1 and lines[candidates[0]].count(original_walk) == 1,
            "physical prefix control does not identify one original Walk witness")
    lines[candidates[0]] = lines[candidates[0]].replace(original_walk, changed_walk)
    controls.append(("changed-physical-prefix-index", lines, start, stop,
        {"event": store["event"], "effect": store["effect"],
         "original_walk": original_walk, "changed_walk": changed_walk,
         "original_occurrence_and_final_walk_actions_retained": True}))
    return [{"label": label, "source": "\n".join(lines) + "\nend HiaActualMemoryEvents\n",
             "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1, "mutation": mutation}
            for label, lines, start, stop, mutation in controls]


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "memory-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "memory-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "memory-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused local memory positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedMemoryEvents", expected=memory.MODEL_THEOREMS),
        "physical_prefix_model_theorems": dependencies(log, prefix="HiaObservedMemoryWalk", expected=memory.WALK_MODEL_THEOREMS),
        "heap_determinism_model_theorems": dependencies(log, prefix="HiaObservedHeapDeterminism", expected=memory.DETERMINISM_MODEL_THEOREMS),
        "memory_endpoint_model_theorems": dependencies(log, prefix="HiaObservedMemoryEndpoints", expected=memory.ENDPOINT_MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualMemoryEvents", expected=BASIS_THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    for control in negative_controls(proof, basis, complete_manifest):
        require(len(control["source"].encode()) <= 2 << 20, "memory refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse the changed memory/event boundary: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "checked_local_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    return result
