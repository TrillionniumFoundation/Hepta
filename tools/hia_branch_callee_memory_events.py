"""Same original branch callee Complete, physical Walk, and byte-event operands.

All source events, scalar environments, physical identities and call returns
come from one validated observation. The leaf profile stays a separate path;
no static checker correspondence is inferred from these finite instances.
"""
from __future__ import annotations

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_memory_events as memory
from tools import hia_branch_callee_observed_complete as complete
from tools import hia_branch_callee_observed_heap as heap

MODEL_PATH, MODEL_SHA256 = memory.MODEL_PATH, memory.MODEL_SHA256
WALK_MODEL_PATH, WALK_MODEL_SHA256 = memory.WALK_MODEL_PATH, memory.WALK_MODEL_SHA256
DETERMINISM_MODEL_PATH, DETERMINISM_MODEL_SHA256 = memory.DETERMINISM_MODEL_PATH, memory.DETERMINISM_MODEL_SHA256
ENDPOINT_MODEL_PATH, ENDPOINT_MODEL_SHA256 = memory.ENDPOINT_MODEL_PATH, memory.ENDPOINT_MODEL_SHA256
MODEL_THEOREMS, WALK_MODEL_THEOREMS = memory.MODEL_THEOREMS, memory.WALK_MODEL_THEOREMS
DETERMINISM_MODEL_THEOREMS, ENDPOINT_MODEL_THEOREMS = memory.DETERMINISM_MODEL_THEOREMS, memory.ENDPOINT_MODEL_THEOREMS
THEOREMS = memory.THEOREMS
SCHEMA = "hepta.hia.branch-callee-observed-memory-event-coupling.v1"
model_source, walk_model_source = memory.model_source, memory.walk_model_source
determinism_model_source, endpoint_model_source = memory.determinism_model_source, memory.endpoint_model_source
_resources, _operation, _resource_values = memory._resources, memory._operation, memory._resource_values


class _Sample(memory._Sample):
    def memory(self, row, effect_index):
        event = self.vm["events"][row["event"]]
        op = self.byte_operation(event)
        if op is None:
            return
        step = self.operations[event["index"]]
        require(step["ticks"] == 1 and step["next_event"] == event["index"] + 1,
                "selected memory instruction did not retain its single original tick")
        before, after = self.states[step["before"]], self.states[step["after"]]
        resources = [_resource_values(state, self.observation["snapshots"][row[key]], event["frame"])
                     for state, key in ((before, "before"), (after, "after"))]
        require(resources[1] == resources[0] + ([None] if op["kind"] == "load" else []),
                "memory instruction changed actual resource bindings")
        physical = self.physical["effects"][effect_index]
        name = self.stem + "_memory_" + str(len(self.records))
        source_lookup = self.event_chunks.at(event["index"])
        anchor_lookup = self.anchor_chunks.at(effect_index)
        action_lookup = self.action_chunks.at(effect_index)
        for label, state, resource_values in zip(("before", "after"), (before, after), resources, strict=True):
            self.lines += [f"def {name}_{label}_resources : E.ResourceEnv := E.resourceTable {_resources(resource_values)}",
                f"def {name}_{label} : E.State := ⟨HiaBranchCalleeObservedVmComplete.{state['name']}, {name}_{label}_resources,",
                f"  HiaActualObservedHeap.{physical[label + '_name']}⟩"]
        scalar_proof = "HiaBranchCalleeObservedVmComplete." + step["proof"]
        scalar_proof = "(HiaBranchCalleeMeteredControl.op_erases " + scalar_proof + ")"
        resource_proof = "(E.resource_table_append_none " + _resources(resources[0]) + ")" if op["kind"] == "load" else "rfl"
        signature = canonical({"op": {k: op[k] for k in ("kind", "view", "index", "value")},
            "scalar": [{k: state[k] for k in ("values", "fallback")} for state in (before, after)],
            "resources": resources, "physical": [physical["before_name"], physical["after_name"]]})
        reused = self.shared["steps"].get(signature)
        self.lines += [f"theorem {name}_step : E.Step {1 << 64} {_operation(op)} {name}_before {name}_after := by"]
        if reused is not None:
            # This proof is still checked at the current event's exact State
            # type, including its existing Complete environments. Kernel
            # definitional equality, not the Python cache key, admits reuse.
            self.lines += ["  exact " + reused]
        else:
            self.lines += [f"  exact E.Step.{op['kind']} (name := {physical['action']['source']}) rfl {resource_proof}",
                           f"    {scalar_proof} HiaActualObservedHeap.{physical['proof']}"]
            self.shared["steps"][signature] = name + "_step"
        self.lines += [
            f"def {name} : E.Occurrence := ⟨{event['index']}, {effect_index}, {event['frame']}, {op['block']}, {op['position']},",
            f"  {_operation(op)}, {name}_before, {name}_after⟩",
            f"theorem {name}_coupled : E.Occurrence.Valid {1 << 64} {self.stem}_events {self.stem}_anchors {self.actions} {name} := by",
            f"  refine ⟨{source_lookup}, {anchor_lookup}, ?_, " + name + "_step⟩",
            f"  rw [{self.stem}_actions_equal]", f"  exact {action_lookup}.trans rfl"]
        self.lines += [f"theorem {name}_anchored : W.PhysicalAnchored {self.initial} {self.actions} {name} :=",
            f"  W.anchored_of_prefix_equation {name}_coupled {self.action_prefix_proofs[effect_index]}.symm",
            f"    HiaActualObservedHeap.{self.stem}_walk_{effect_index}"]
        if op["kind"] == "load":
            bound = f"{name}_after.scalar {op['value']} < 256"
            evidence = (f"E.load_value_bound {name}_step (H.walk_safe "
                f"HiaActualObservedHeap.{self.stem}_walk_{effect_index} HiaActualObservedHeap.{self.stem}_initial_safe)")
        else:
            bound = f"{name}_before.scalar {op['value']} < 256"
            evidence = "E.store_value_bound " + name + "_step"
        self.lines += [f"theorem {name}_value_bound : {bound} :=", "  " + evidence]
        self.records.append({"name": name, "event": event["index"], "effect": effect_index,
            "frame": event["frame"], "source_byte_operation": op,
            "before_complete_state": before["name"], "after_complete_state": after["name"],
            "complete_operation": step, "before_resource_slots": resources[0], "after_resource_slots": resources[1],
            "before_snapshot": row["before"], "after_snapshot": row["after"],
            "physical_action": physical["action"], "physical_step_proof": physical["proof"],
            "step_proof": name + "_step", "coupled_proof": name + "_coupled",
            "physical_anchor_proof": name + "_anchored",
            "physical_prefix_equality": self.action_prefix_proofs[effect_index],
            "physical_prefix_walk": "HiaActualObservedHeap." + self.stem + "_walk_" + str(effect_index),
            "step_proof_reused_from": reused,
            "bound_proof": name + "_value_bound", "bound_proposition": bound})

def export(source, observations, complete_manifest, heap_manifest):
    require(type(observations) is list and len(observations) == 4,
            "all four original observations remain mandatory for memory coupling")
    # The input manifests are capabilities to refer to existing Lean names,
    # not unchecked assertions. Recreate them from the original observations.
    regenerated_complete = complete.export(source, [row["original_scalar_observation"] for row in observations])[1]
    require(canonical(complete_manifest) == canonical(regenerated_complete), "Complete memory input manifest changed")
    regenerated_heap = heap.export(source, observations, complete_manifest=complete_manifest)[1]
    require(canonical(heap_manifest) == canonical(regenerated_heap), "physical memory input manifest changed")
    lines = [model_source(), walk_model_source(), determinism_model_source(), endpoint_model_source(),
             "namespace HiaActualMemoryEvents",
             "open HiaObservedMemoryEvents HiaObservedMemoryWalk HiaObservedMemoryEndpoints HiaActualObservedHeap",
             *memory.ACTION_FOLD_APPEND_LINES]
    samples, groups, shared = [], {name: [] for name in THEOREMS}, {"steps": {}}
    pending = []
    # Check every event/anchor table before elaborating the byte-state witnesses.
    # These declarations are independent of the per-event scalar/heap terms.
    # Keeping the two phases separate avoids accumulating those terms while
    # checking the longest original table. Every declaration, sample and event
    # remains present; public manifests and final conjunctions keep their order.
    for index, (observation, scalar, physical) in enumerate(zip(
            observations, complete_manifest["samples"], heap_manifest["samples"], strict=True)):
        sample = _Sample(source, observation, scalar, physical, index, shared)
        sample.event_list(); lines += sample.lines
        pending.append((sample, len(sample.lines), scalar, physical))
    for sample, prepared_lines, scalar, physical in pending:
        record = sample.render_memory(); samples.append(record); lines += sample.lines[prepared_lines:]
        stem = sample.stem
        aligned = f"E.TraceAligned {stem}_events {stem}_anchors {sample.actions}"
        coupled = (f"E.Covered {stem}_events {stem}_memory ∧ "
            f"E.AllCoupled {1 << 64} {stem}_events {stem}_anchors {sample.actions} {stem}_memory")
        anchored = f"W.AllAnchored {sample.initial} {sample.actions} {stem}_memory"
        groups["observed_memory_trace_alignment"].append((aligned, stem + "_trace_aligned"))
        groups["observed_memory_events_coupled"].append((coupled,
            f"⟨{stem}_memory_covered, {stem}_memory_coupled⟩"))
        groups["observed_memory_walk_anchors"].append((anchored, stem + "_memory_anchored"))
        unique_endpoints = (f"∀ occurrence ∈ {stem}_memory, "
            f"U.EndpointUniqueness {sample.initial} {sample.actions} occurrence")
        groups["observed_memory_unique_walk_endpoints"].append((unique_endpoints, stem + "_memory_endpoints_unique"))
        for row in sample.records:
            groups["observed_memory_operand_bounds"].append((row["bound_proposition"], row["bound_proof"]))
        completed = ("HiaBranchCalleeMeteredControl.Complete HiaBranchCalleeObservedVmComplete.observedMeteredProgram "
            f"{1 << 64} HiaBranchCalleeObservedVmComplete.{scalar['visits'][0]['before']} "
            f"HiaBranchCalleeObservedVmComplete.{scalar['visits'][-1]['after']} {scalar['complete_cycles']} {scalar['actual_ticks']}")
        walked = (f"H.Walk HiaActualObservedHeap.{physical['effects'][0]['before_name']} {sample.actions} "
                  f"HiaActualObservedHeap.{physical['effects'][-1]['after_name']}")
        proposition = (completed + " ∧ " + walked + f" ∧ {stem}_events.length = {scalar['actual_ticks']} ∧ "
                       + aligned + " ∧ " + coupled + " ∧ " + anchored)
        groups["observed_complete_walk_memory"].append((proposition,
            f"⟨HiaBranchCalleeObservedVmComplete.{stem}_complete, HiaActualObservedHeap.{physical['walk_proof']}, "
            f"{stem}_event_count, {stem}_trace_aligned, {stem}_memory_covered, {stem}_memory_coupled, {stem}_memory_anchored⟩"))
    for name, group in sorted(groups.items()):
        heap._checked_group(lines, name, group)
    lines += ["end HiaActualMemoryEvents"]
    lines += ["#print axioms HiaObservedMemoryEvents." + name for name in sorted(MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedMemoryWalk." + name for name in sorted(WALK_MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedHeapDeterminism." + name for name in sorted(DETERMINISM_MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedMemoryEndpoints." + name for name in sorted(ENDPOINT_MODEL_THEOREMS)]
    lines += ["#print axioms HiaActualMemoryEvents." + name for name in sorted(THEOREMS)]
    # Namespace resolution keeps the exact original constants while avoiding
    # repeated long qualifiers in the bounded certificate source. Public
    # manifest names and the complete axiom audit remain fully qualified.
    proof = ("\n".join(lines) + "\n").replace("E.", "").replace("W.", "").replace("U.", "").replace("H.", "HiaObservedResourceHeap.")
    start, end = proof.index("namespace HiaActualMemoryEvents\n"), proof.index("end HiaActualMemoryEvents\n")
    proof = proof[:start] + proof[start:end].replace("HiaActualObservedHeap.", "") + proof[end:]
    require(len(proof.encode()) <= 2 << 20, "memory coupling proof exceeds the original two MiB bound")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "physical_prefix_model": identity((ROOT / WALK_MODEL_PATH).read_bytes()),
        "heap_determinism_model": identity((ROOT / DETERMINISM_MODEL_PATH).read_bytes()),
        "memory_endpoint_model": identity((ROOT / ENDPOINT_MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS),
        "scalar_operands_use_existing_complete_environments": True,
        "resource_slots_are_optional_actual_identities": True, "source_events_and_physical_actions_coupled": True,
        "all_original_memory_events_covered": True, "kernel_checked": False,
        "same_walk_prefix_obligations_explicit": True,
        "same_walk_endpoint_uniqueness_obligations_explicit": True,
        "general_evaluator_or_heap_refinement_proved": False, "receipt_authorizes_execution": False,
        "static_resource_walk_kernel_checked": False,
        "all_original_call_entry_jump_and_return_ticks_retained": True}
    require(len(canonical(manifest).encode()) <= 8 << 20, "memory coupling manifest exceeds original observation bound")
    return proof, manifest
