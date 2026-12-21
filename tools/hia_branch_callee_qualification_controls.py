"""Concrete refusal controls for original branch callee call/byte observations."""
from __future__ import annotations

import re
from copy import deepcopy

from tools.hia_capability_trace import canonical, identity, require
from tools.hia_counted_memory_events import ACTION_FOLD_APPEND_LINES
from tools import hia_counted_control_bindings as bindings
from tools import hia_branch_callee_observed_complete as complete
from tools import hia_branch_callee_observed_heap as heap
from tools import hia_branch_callee_memory_events as memory
from tools import hia_branch_callee_metered_control as metered
from tools.qualify_hia_observed_complete import _state_mutation
from tools.qualify_hia_observed_heap import negative_controls as physical_negative_controls
from tools.qualify_hia_memory_events import _declaration, negative_controls as memory_negative_controls

BASIS_THEOREMS = frozenset({"sample_0_trace_aligned", "sample_0_memory_covered",
    "sample_0_memory_coupled", "sample_0_memory_anchored", "sample_0_memory_endpoints_unique"})


def _prefix(proof, name):
    lines = proof.splitlines()
    marker = "theorem " + name + " :"
    positions = [i for i, line in enumerate(lines) if line == marker or line.startswith(marker + " ")]
    require(len(positions) == 1, "branch control does not identify one original declaration: " + name)
    start = positions[0]
    stop = next(i for i in range(start + 1, len(lines))
                if lines[i].startswith(("theorem ", "def ", "end Hia", "#print ")))
    return lines[:stop], start, stop


def complete_negatives(proof, manifest):
    """One changed boundary at a time, with all its positive premises kept."""
    sample = manifest["samples"][1]
    require(sample["actual_frames"] == 3, "branch callee refusal basis needs the two original call levels")
    states = {row["name"]: row for row in sample["states"]}
    calls = [row for row in sample["operations"] if row["call"] is not None]
    require(len(calls) == 2, "branch callee refusal basis must retain both call occurrences")
    controls = []
    for call in calls:
        frame = call["call"]["frame"]
        lines, start, stop = _prefix(proof, call["proof"])
        old = f"    {call['before']} {call['after']} {call['ticks']} := by"
        changed = f"    {call['before']} {call['after']} {call['ticks'] - 1} := by"
        require(lines.count(old) == 1, "branch callee call tick refusal site changed")
        lines = [changed if line == old else line for line in lines]
        controls.append((f"missing-call-tick-frame-{frame}", lines, start, stop,
                         {"event": call["event"], "frame": frame,
                          "original_ticks": call["ticks"], "changed_ticks": call["ticks"] - 1}))

        edge = next(row for row in sample["bindings"] if row["proof"] == call["call"]["argument_binding"])
        incoming = states[edge["after"]]
        slot = next(i for i, value in enumerate(incoming["defined"]) if value["type"] == "usize")
        values = list(incoming["values"]); values[slot] += 1
        lines, start, stop = _prefix(proof, edge["proof"])
        old = f"theorem {edge['proof']} : {edge['after']} = "
        changed = f"theorem {edge['proof']} : table {bindings.naturals(values)} {incoming['fallback']} = "
        require(lines[start].startswith(old), "branch callee argument refusal site changed")
        lines[start] = lines[start].replace(old, changed, 1)
        controls.append((f"changed-call-argument-frame-{frame}", lines, start, stop,
                         {"frame": frame, "scalar_slot": slot,
                          "original_value": incoming["values"][slot], "changed_value": values[slot]}))

        before, after = states[call["before"]], states[call["after"]]
        slot = next(i for i in range(len(before["values"]), len(after["values"]))
                    if after["defined"][i]["type"] == "u8" and after["values"][i] == 19)
        values = list(after["values"]); values[slot] = 20
        lines, start, stop = _prefix(proof, call["call"]["return_binding"])
        lines = _state_mutation(lines, after, values=values)
        footprint = "sample_1_event_" + str(call["event"]) + "_scalar"
        declaration = next(i for i, line in enumerate(lines) if line.startswith("theorem " + footprint + " : "))
        old = "(extra := " + bindings.naturals(after["values"][len(before["values"]):]) + ")"
        changed = "(extra := " + bindings.naturals(values[len(before["values"]):]) + ")"
        require(lines[declaration + 1].count(old) == 1, "branch callee scalar-return footprint changed")
        lines[declaration + 1] = lines[declaration + 1].replace(old, changed)
        controls.append((f"changed-return-scalar-frame-{frame}", lines, start, stop,
                         {"frame": frame, "scalar_slot": slot, "original_value": 19, "changed_value": 20,
                          "declared_output_footprint_retained": True}))

    header = next(row for row in sample["visits"] if row["role"] == "header")
    incoming = states[header["before"]]
    require(incoming["fallback"] != 0, "branch callee tail control lost the original source slot zero")
    lines, start, stop = _prefix(proof, header["binding"])
    old = f"theorem {header['binding']} : {header['before']} = "
    changed = f"theorem {header['binding']} : table {bindings.naturals(incoming['values'])} 0 = "
    require(lines[start].startswith(old), "branch callee tail refusal site changed")
    lines[start] = lines[start].replace(old, changed, 1)
    controls.append(("zeroed-unbound-transfer-tail", lines, start, stop,
                     {"original_fallback": incoming["fallback"], "changed_fallback": 0}))

    body = next(row for row in sample["visits"] if row["role"] == "body")
    decrement = next(row for row in sample["operations"] if not row["callee"]
                     and row["next_event"] == body["term_event"])
    after = states[decrement["after"]]
    require(after["defined"][-1]["type"] == "usize" and after["values"][-1] == 0,
            "branch callee one-cycle subtraction control changed")
    values = list(after["values"]); values[-1] = 1
    lines, start, stop = _prefix(proof, "sample_1_event_" + str(decrement["event"]) + "_scalar")
    lines = _state_mutation(lines, after, values=values)
    controls.append(("changed-observed-subtraction", lines, start, stop,
                     {"event": decrement["event"], "original_value": 0, "changed_value": 1}))

    ticks = manifest["samples"][0]["actual_ticks"]
    lines, start, stop = _prefix(proof, "sample_0_complete")
    old = f" 0 {ticks} := by"
    require(lines[start].endswith(old), "branch callee root-entry refusal site changed")
    lines[start] = lines[start][:-len(old)] + f" 0 {ticks - 1} := by"
    controls.append(("missing-root-entry-tick", lines, start, stop,
                     {"original_ticks": ticks, "changed_ticks": ticks - 1}))
    return [{"label": label, "source": "\n".join(lines) + "\nend HiaBranchCalleeObservedVmComplete\n",
             "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
             "mutation": mutation} for label, lines, start, stop, mutation in controls]


def positive_basis(source, observations, complete_manifest, full_scalar_proof, *, sample_index=1):
    """A separately checked actual-run basis for precise refusal locations.

    This is additional diagnostic evidence. All three complete four-sample
    cases are mandatory in the qualification gate before this basis runs.
    No completed-program claim is made for this selected-declaration basis.
    """
    require(len(observations) == 4, "branch callee control basis requires all four original observations")
    scalar_fragment, regenerated = complete.export(source, [row["original_scalar_observation"] for row in observations])
    require(canonical(regenerated) == canonical(complete_manifest), "branch callee refusal Complete manifest changed")
    require(sample_index in (1, 2), "branch refusal basis must use the original one- or three-cycle run")
    observation, scalar = observations[sample_index], complete_manifest["samples"][sample_index]
    expected_cycles = (0, 1, 3, 17)[sample_index]
    require(scalar["complete_cycles"] == expected_cycles and scalar["actual_frames"] == 1 + 2 * expected_cycles,
            "branch callee refusal basis must retain its exact cycles and both call levels")
    physical = heap._Sample(source, observation, 0, {"states": {}, "steps": {}, "checkpoints": {}})
    physical_record = physical.render()
    sample = memory._Sample(source, observation, scalar, physical_record, 0)
    memory_record = sample.render()
    selected = {}
    for row in memory_record["memory"]:
        for key in ("before_complete_state", "after_complete_state"):
            selected[row[key]] = "def"
        step = row["complete_operation"]
        require(step["proof"].endswith("_step"), "branch callee memory OpRun proof differs")
        selected[step["proof"]] = "theorem"
        selected[step["proof"][:-5] + "_scalar"] = "theorem"
    declarations = []
    for name, kind in selected.items():
        lines, start, stop = _declaration(scalar_fragment, name, kind)
        declarations.append((start, name, "\n".join(lines[start:stop]) + "\n"))
    declarations.sort()
    header = scalar_fragment[:scalar_fragment.index("def sample_0_state_")]
    local_scalar = header + "\n".join(text for _, _, text in declarations) + "end HiaBranchCalleeObservedVmComplete\n"
    local_physical = "\n".join([heap.model_source(), "namespace HiaActualObservedHeap",
        "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow", *physical.lines,
        "end HiaActualObservedHeap"]) + "\n"
    local_physical = local_physical.replace("H.", "HiaObservedResourceHeap.")
    local_memory = "\n".join([memory.model_source(), memory.walk_model_source(), memory.determinism_model_source(),
        memory.endpoint_model_source(), "namespace HiaActualMemoryEvents",
        *ACTION_FOLD_APPEND_LINES, *sample.lines,
        "end HiaActualMemoryEvents"]) + "\n"
    local_memory = local_memory.replace("E.", "HiaObservedMemoryEvents.").replace(
        "W.", "HiaObservedMemoryWalk.").replace("U.", "HiaObservedMemoryEndpoints.").replace(
        "H.", "HiaObservedResourceHeap.")
    queries = [name for name in re.findall(r"^#print axioms ([A-Za-z0-9_.]+)$", full_scalar_proof, re.MULTILINE)
               if not name.startswith("HiaBranchCalleeObservedVmComplete.")]
    for prefix, names in (("HiaObservedResourceHeap", heap.MODEL_THEOREMS),
                          ("HiaObservedMemoryEvents", memory.MODEL_THEOREMS),
                          ("HiaObservedMemoryWalk", memory.WALK_MODEL_THEOREMS),
                          ("HiaObservedHeapDeterminism", memory.DETERMINISM_MODEL_THEOREMS),
                          ("HiaObservedMemoryEndpoints", memory.ENDPOINT_MODEL_THEOREMS),
                          ("HiaActualMemoryEvents", BASIS_THEOREMS)):
        queries.extend(prefix + "." + name for name in sorted(names))
    queries += ["HiaActualObservedHeap." + call["name"] + "_loans" for call in physical_record["call_bindings"]]
    models = full_scalar_proof[:full_scalar_proof.index("namespace HiaBranchCalleeObservedVmComplete\n")]
    proof = models + local_scalar + local_physical + local_memory
    proof += "\n".join("#print axioms " + name for name in queries) + "\n"
    require(len(proof.encode()) <= 2 << 20, "branch callee refusal basis exceeds original source bound")
    return proof, {"sample": memory_record, "physical_sample": physical_record,
        "original_sample_index": sample_index, "original_cycle_count": expected_cycles,
        "actual_branch_arms": [{"frame": op["call"]["frame"], "event": row["term_event"],
                               "arm": row["selected_branch"], "guard_value": row["guard_value"]}
            for op in scalar["operations"] if op["call"] is not None
            for row in op["call"]["segments"] if row["terminator"] == "branch"],
        "source": source["source"], "original_observation": identity(canonical(observation).encode()),
        "complete_program_claimed": False, "all_twelve_positive_samples_still_mandatory": True,
        "axiom_queries": queries, "original_scalar_declarations": [name for _, name, _ in declarations],
        "frame_functions": {str(frame["id"]): frame["function"]
                            for frame in observation["original_scalar_observation"]["frames"]}}


def negative_controls(basis_proof, basis, complete_manifest):
    physical = physical_negative_controls(basis_proof, {"samples": [basis["physical_sample"]]})
    memory_controls = memory_negative_controls(basis_proof, basis, complete_manifest)
    return [{**row, "label": "branch-" + row["label"]} for row in physical + memory_controls]


def origin_negatives(proof, basis, *, arm="then"):
    """Swap each layer's two distinct mutable origins, retaining physical values."""
    require(arm in ("then", "else"), "origin refusal requires an actual branch arm")
    branch = next(row for row in basis["actual_branch_arms"] if row["frame"] == 1)
    require(branch["arm"] == arm and branch["guard_value"] == (1 if arm == "then" else 0),
            "origin refusal is not bound to the requested original branch decision")
    calls = [row for row in basis["physical_sample"]["call_bindings"] if row["callee_frame"] in (1, 2)]
    require(len(calls) == 2, "origin refusals require both original branch callee call levels")
    controls = []
    for call in calls:
        contracts = call["contracts"]
        require(len(contracts) == 2 and all(row["mutable"] for row in contracts),
                "origin refusals require two actual mutable returned-loan contracts")
        origins = [row["origin_slot"] for row in contracts]
        actual = [call["callee_arguments"][slot]["resource"] for slot in origins]
        require(origins[0] != origins[1] and actual[0] != actual[1],
                "origin refusals must distinguish physical parents, not opaque scalar zeros")
        altered = [{**row, "origin_slot": other} for row, other in zip(contracts, reversed(origins), strict=True)]
        literal = lambda rows: "[" + ", ".join(
            f"⟨{row['result_slot']}, {row['origin_slot']}, {str(row['mutable']).lower()}⟩" for row in rows) + "]"
        name = call["name"]
        lines, start, stop = _prefix(proof, name + "_loans")
        old = f"def {name}_contracts : List HiaObservedResourceHeap.ReturnContract := {literal(contracts)}"
        changed = f"def {name}_contracts : List HiaObservedResourceHeap.ReturnContract := {literal(altered)}"
        require(lines.count(old) == 1 and changed != old, "original returned-loan origin declaration changed")
        lines = [changed if line == old else line for line in lines]
        frame = call["callee_frame"]
        controls.append({"label": arm + "-swapped-physical-return-origins-frame-" + str(frame),
            "source": "\n".join(lines) + "\nend HiaActualObservedHeap\n",
            "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
            "mutation": {"frame": frame, "function": basis["frame_functions"][str(frame)],
                "original_branch": branch, "original_sample_index": basis["original_sample_index"],
                "event": call["event"], "original_origins": origins, "changed_origins": list(reversed(origins)),
                "distinct_actual_parents": actual, "original_contracts": contracts, "changed_contracts": altered,
                "original_arguments_results_caps_and_heap_retained": True,
                "resource_scalar_zero_projection_not_used_for_origin_identity": True}})
    require({row["mutation"]["frame"] for row in controls} == {1, 2},
            "origin refusals omitted one branch callee call level")
    return controls


def edge_negatives(proof, manifest):
    """Refuse an omitted selected branch tick, wrong transfer, and zeroed tail."""
    sample = manifest["samples"][1]
    states = {row["name"]: row for row in sample["states"]}
    call = next(row for row in sample["operations"] if row["call"] is not None
                and len(row["call"]["segments"]) == 2)
    jump, following = call["call"]["segments"]
    require(jump["terminator"] == "branch" and following["terminator"] == "ret",
            "branch refusal basis lost its original selected edge")
    controls = []
    lines, start, stop = _prefix(proof, jump["frame_proof"])
    values = bindings.naturals(following["returns"]) + ".map " + following["after"]
    old = f"    {jump['before']} ({values}) {jump['frame_ticks']} := by"
    changed = f"    {jump['before']} ({values}) {jump['frame_ticks'] - 1} := by"
    require(lines.count(old) == 1, "branch callee jump-tick refusal site changed")
    lines = [changed if line == old else line for line in lines]
    controls.append(("missing-original-callee-branch-tick", lines, start, stop,
        {"frame": call["call"]["frame"], "event": jump["term_event"],
         "original_ticks": jump["frame_ticks"], "changed_ticks": jump["frame_ticks"] - 1}))
    edge = next(row for row in sample["bindings"] if row["proof"] == following["binding"])
    incoming = states[edge["after"]]
    require(edge["role"] == "callee_edge" and incoming["defined"][0]["type"] == "usize"
            and incoming["values"][0] == 1 and incoming["fallback"] == 1,
            "branch refusal basis requires a nonzero original source slot zero")
    for label, values, tail in (
        ("changed-original-callee-edge-argument", [2, *incoming["values"][1:]], incoming["fallback"]),
        ("zeroed-original-callee-edge-tail", incoming["values"], 0),
    ):
        lines, start, stop = _prefix(proof, edge["proof"])
        old = f"theorem {edge['proof']} : {edge['after']} = "
        changed = f"theorem {edge['proof']} : table {bindings.naturals(values)} {tail} = "
        require(lines[start].startswith(old), "branch callee jump-transfer refusal site changed")
        lines[start] = lines[start].replace(old, changed, 1)
        controls.append((label, lines, start, stop,
            {"frame": call["call"]["frame"], "jump_event": jump["term_event"],
             "original_values": incoming["values"], "changed_values": values,
             "original_fallback": incoming["fallback"], "changed_fallback": tail}))
    return [{"label": label, "source": "\n".join(lines) + "\nend HiaBranchCalleeObservedVmComplete\n",
             "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
             "mutation": mutation} for label, lines, start, stop, mutation in controls]


def branch_negatives(proof, manifest, source):
    """Change actual true/false guards, selected edges, or an unselected arm."""
    controls = []
    for sample_index, expected_arm in ((1, "then"), (2, "else")):
        sample = manifest["samples"][sample_index]
        call = next(row for row in sample["operations"] if row["call"] is not None
                    and any(segment["terminator"] == "branch" for segment in row["call"]["segments"]))
        branch = next(row for row in call["call"]["segments"] if row["terminator"] == "branch")
        require(branch["selected_branch"] == expected_arm,
                "branch refusal lost its actual Boolean-selected arm")
        original = branch["guard_value"]
        lines, start, stop = _prefix(proof, branch["guard_proof"])
        old, changed = f" = {original} := by decide", f" = {1 - original} := by decide"
        require(lines[start].endswith(old), "branch guard refusal declaration changed")
        lines[start] = lines[start][:-len(old)] + changed
        controls.append(("changed-callee-guard-" + expected_arm, lines, start, stop,
            {"sample_index": sample_index, "event": branch["term_event"],
             "original_guard": original, "changed_guard": 1 - original,
             "original_source_arm": expected_arm}))

        lines, start, stop = _prefix(proof, branch["frame_proof"])
        old = "HiaBranchCalleeMeteredControl.FrameRun." + ("branchTrue" if original else "branchFalse")
        changed = "HiaBranchCalleeMeteredControl.FrameRun." + ("branchFalse" if original else "branchTrue")
        sites = [i for i in range(start, stop) if old in lines[i]]
        require(len(sites) == 1, "selected branch constructor refusal site changed")
        lines[sites[0]] = lines[sites[0]].replace(old, changed)
        controls.append(("wrong-selected-callee-edge-" + expected_arm, lines, start, stop,
            {"sample_index": sample_index, "event": branch["term_event"],
             "original_guard_retained": original, "original_edge": expected_arm,
             "changed_edge": "else" if expected_arm == "then" else "then",
             "original_scalar_states_and_transfers_retained": True}))

    call = next(row for row in source["metered_projection"]["program"]["body"] if row["kind"] == "call")
    branch = call["frame"]
    require(branch["term"] == "branch", "balance refusal needs the original conditional entry")
    old_arm = branch["when_false"]; altered = deepcopy(old_arm)
    altered["body"].append({"kind": "scalar", "scalar": {"kind": "other", "outputs": []}})
    require(metered.frame_ticks(altered) == metered.frame_ticks(old_arm) + 1,
            "unselected-arm mutation did not add exactly one primitive instruction")
    lines, start, stop = _prefix(proof, "actual_metered_bindings_checked")
    definition = next(i for i, line in enumerate(lines) if line.startswith("def observedMeteredProgram :"))
    body = next(i for i in range(definition, start) if lines[i].startswith("  body := "))
    old, changed = "(" + metered.frame(old_arm) + ")", "(" + metered.frame(altered) + ")"
    require(lines[body].count(old) == 1, "unselected-arm source term is absent or ambiguous")
    lines[body] = lines[body].replace(old, changed)
    controls.append(("unbalanced-unselected-callee-arm", lines, start, stop,
        {"sample_index": 1, "selected_arm": "then", "changed_arm": "else",
         "original_selected_arm_ticks": metered.frame_ticks(branch["when_true"]),
         "original_unselected_arm_ticks": metered.frame_ticks(old_arm),
         "changed_unselected_arm_ticks": metered.frame_ticks(altered),
         "original_selected_arm_and_loop_control_retained": True,
         "expected_failure": "reflected source Aligned balance, before any finite observation"}))
    return [{"label": label, "source": "\n".join(lines) + "\nend HiaBranchCalleeObservedVmComplete\n",
             "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1,
             "mutation": mutation} for label, lines, start, stop, mutation in controls]
