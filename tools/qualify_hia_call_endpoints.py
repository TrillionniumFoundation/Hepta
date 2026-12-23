"""Original-kernel refusal controls for the complete call-return endpoint."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message

from tools.hia_capability_trace import identity, require
from tools import hia_counted_call_endpoints as endpoints
from tools import qualify_hia_return_contracts as contract_controls
from tools import qualify_hia_memory_events as memory_controls
from tools.hia_lean_module_replay import original_module_refusal_lines

REPLAY_MODELS = (*contract_controls.REPLAY_MODELS, "HiaObservedCallEndpoints")

BASIS_THEOREMS = frozenset({"sample_0_endpoints", "sample_0_returns_at_prefix", "sample_0_accepted_returns_at_prefix"})


def positive_basis(source, observations, complete_manifest):
    original, accepted_basis = contract_controls.positive_basis(source, observations, complete_manifest)
    memory_proof, memory_basis = memory_controls.positive_basis(source, observations, complete_manifest)
    require(identity(memory_proof.encode()) == accepted_basis["returned_basis"]["original_memory_basis"],
            "endpoint basis lost the original memory prefix")
    physical = memory_basis["physical_bridge"]["samples"][0]
    endpoint = endpoints._Endpoints()
    sample = endpoint.sample(observations[1], physical, accepted_basis["returned_basis"]["sample"], accepted_basis["sample"])
    proof = original + "\n" + endpoints.render_lines(endpoint.lines, BASIS_THEOREMS)
    require(len(proof.encode()) <= 2 << 20, "endpoint refusal basis exceeds original proof byte budget")
    return proof, {"schema": "hepta.hia.call-return-endpoint-refusal-basis.v1", "source": source["source"],
        "sample": sample, "accepted_basis": accepted_basis, "physical_sample": physical,
        "original_accepted_basis": identity(original.encode()), "source_complete_sample_index": 1,
        "complete_program_claimed_by_local_basis": False,
        "all_twelve_positive_complete_walk_couplings_still_mandatory": True}


def _prefix(proof, name):
    lines = proof.splitlines()
    found = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(found) == 1, "endpoint refusal does not identify one original declaration")
    start = found[0]
    stop = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(
        ("theorem ", "def ", "hia_memory_batch_end", "end HiaActualCallEndpoints")))
    return lines[:stop], start, stop


def _close(lines):
    opened = lines.count("hia_memory_batch") - lines.count("hia_memory_batch_end")
    require(opened in (0, 1), "endpoint refusal command batch nesting changed")
    return "\n".join(lines + (["hia_memory_batch_end"] if opened else []) + ["end HiaActualCallEndpoints"]) + "\n"


def negative_controls(proof, basis):
    sample = basis["sample"]
    call = sample["calls"][0]
    physical = basis["physical_sample"]["effects"][call["last_effect"]]
    controls = []

    def add(label, lines, start, stop, mutation):
        controls.append({"label": label, "source": _close(lines), "declaration_start": start + 1,
            "declaration_stop_exclusive": stop + 1, "mutation": mutation})

    lines, start, stop = _prefix(proof, call["endpoint_proof"])
    site = next(i for i, line in enumerate(lines) if line.startswith("def " + call["name"] + "_site : "))
    root, data = next((root, data) for root, data in physical["after"]["heap"] if data)
    changed = list(data); changed[0] = (changed[0] + 1) % 256
    state = physical["after_name"]
    old = ", " + state + "⟩"
    replacement = (", ⟨" + state + ".caps, HiaObservedResourceHeap.put " + state + ".heap "
                   + str(root) + " (some [" + ", ".join(map(str, changed)) + "])⟩⟩")
    require(lines[site + 2].count(old) == 1, "endpoint heap-only control lost the original return State")
    lines[site + 2] = lines[site + 2].replace(old, replacement, 1)
    add("changed-caller-after-heap-only", lines, start, stop,
        {"root": root, "original_bytes": data, "changed_bytes": changed,
         "capabilities_unchanged": True, "all_original_actions_steps_and_static_contracts_unchanged": True})

    lines, start, stop = _prefix(proof, call["endpoint_proof"])
    old = " " + str(call["prefix_length"]) + " :="
    require(lines[start].count(old) == 1, "endpoint index control lost its original cut")
    lines[start] = lines[start].replace(old, " " + str(call["prefix_length"] + 1) + " :=", 1)
    add("changed-return-prefix-index", lines, start, stop,
        {"original_prefix_length": call["prefix_length"], "changed_prefix_length": call["prefix_length"] + 1,
         "last_original_forwarded_action_unchanged": True})

    lines, start, stop = _prefix(proof, sample["endpoint_proof"])
    require(stop == start + 2 and len(sample["calls"]) == 1,
            "endpoint omission control requires the unchanged one-call basis")
    lines[start + 1] = "  True.intro"
    add("omitted-original-call-endpoint", lines, start, stop,
        {"omitted_call": call["name"], "original_returned_calls_list_unchanged": True})
    return controls


def qualify_negatives(lean, directory, source, observations, complete_manifest, retained,
                      *, retain_bytes, retain_json, dependencies, overall_deadline, kernel_modules):
    require(kernel_modules.overall_deadline == overall_deadline, "refusal replay whole-gate deadline differs")
    directory.mkdir()
    proof, basis = positive_basis(source, observations, complete_manifest)
    path = directory / "endpoint-refusal-positive-basis.lean"
    proof_fact = retain_bytes(path, proof.encode(), retained)
    basis_fact = retain_json(directory / "endpoint-refusal-positive-basis.json", basis, retained)
    process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
    process_fact = retain_json(directory / "endpoint-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused endpoint positive basis"))
    log = process["stdout"] + process["stderr"]
    result = {"positive_basis": {"proof": proof_fact, "basis": basis_fact, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedCallEndpoints", expected=endpoints.MODEL_THEOREMS),
        "local_basis_theorems": dependencies(log, prefix="HiaActualCallEndpoints", expected=BASIS_THEOREMS)},
        "negative_controls": [], "complete_program_claimed_by_local_basis": False}
    for control in negative_controls(proof, basis):
        require(len(control["source"].encode()) <= 2 << 20, "endpoint refusal exceeds original proof byte budget")
        path = directory / (control["label"] + ".lean")
        fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=REPLAY_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse changed call-return endpoint: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "original_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    return result
