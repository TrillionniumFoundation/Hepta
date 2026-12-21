"""Actual nested-frame physical Walk and original returned-loan contracts.

This profile keeps the full primitive effect order and every recorded call
boundary. It does not substitute the leaf profile's static CFG certificates
for a linear callee checker proof: that general correspondence remains unclaimed.
"""
from __future__ import annotations

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_resource_witness as witness
from tools import hia_counted_observed_heap as heap
from tools import hia_linear_callee_observed_complete as complete_module

MODEL_PATH, MODEL_SHA256 = heap.MODEL_PATH, heap.MODEL_SHA256
MODEL_THEOREMS = heap.MODEL_THEOREMS
THEOREMS = frozenset({"observed_physical_walks", "observed_heap_safety", "observed_call_boundaries"})
model_source = heap.model_source
_checked_group = heap._checked_group


class _Sample(heap._Sample):
    def render(self):
        initial = self.state(self.checked["effects"][0]["before"])
        self.lines += [f"theorem {self.stem}_initial_safe : H.Safe {initial} := H.empty_safe"]
        for index, row in enumerate(self.checked["effects"]):
            self.effect(row, index)
        previous = self.stem + "_walk_0"
        actions = self.stem + "_actions_0"
        self.lines += [f"def {actions} : List H.Action := []"]
        self.lines += [f"theorem {previous} : H.Walk {initial} [] {initial} := H.Walk.refl _"]
        for index, row in enumerate(self.steps):
            next_proof = self.stem + "_walk_" + str(index + 1)
            next_actions = self.stem + "_actions_" + str(index + 1)
            self.lines += [f"def {next_actions} : List H.Action := {actions} ++ [{row['action_lean']}]",
                           f"theorem {next_proof} : H.Walk {initial} {next_actions} {row['after_name']} :=",
                           f"  H.Walk.next {previous} {row['proof']}"]
            previous, actions = next_proof, next_actions
        self.lines += [f"theorem {self.stem}_heap_safe : H.Safe {self.steps[-1]['after_name']} :=",
            f"  H.walk_safe {previous} {self.stem}_initial_safe",
            f"theorem {self.stem}_resource_trace : HiaCapabilityBorrow.Trace {initial}.caps {self.steps[-1]['after_name']}.caps :=",
            f"  H.walk_resource_trace {previous}"]
        for index, call in enumerate(self.observation["calls"]):
            self.call_binding(call, index)
        return {"index": self.index, "actual_steps": self.checked["original_steps"],
                "physical_objects": self.checked["physical_objects"], "forwarded_returns": self.checked["forwarded_returns"],
                "states": self.states, "effects": self.steps, "checkpoints": self.checkpoints,
                "call_bindings": self.call_bindings,
                "walk_proof": previous, "original_observation": identity(canonical(self.observation).encode())}

def export(source, observations, *, complete_manifest=None):
    require(type(observations) is list and len(observations) == 4,
            "linear callee physical witness requires all four original observations")
    require(complete_manifest is not None, "linear callee physical witness requires its actual Complete manifest")
    regenerated = complete_module.export(source, [row["original_scalar_observation"] for row in observations])[1]
    require(canonical(complete_manifest) == canonical(regenerated), "linear callee Complete physical input changed")
    lines = [model_source(), "namespace HiaActualObservedHeap",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow"]
    samples, shared = [], {"states": {}, "steps": {}, "checkpoints": {}}
    for index, observation in enumerate(observations):
        sample = _Sample(source, observation, index, shared); samples.append(sample.render()); lines += sample.lines
    groups = {name: [] for name in THEOREMS}
    for sample in samples:
        stem = "sample_" + str(sample["index"])
        first, last = sample["effects"][0]["before_name"], sample["effects"][-1]["after_name"]
        walk = f"H.Walk {first} {stem}_actions_{len(sample['effects'])} {last}"
        groups["observed_physical_walks"].append((walk, sample["walk_proof"]))
        groups["observed_heap_safety"].append((f"H.Safe {last}", stem + "_heap_safe"))
        for call in sample["call_bindings"]:
            name = call["name"]
            state = next(s["name"] for s in sample["states"] if {k:v for k,v in s.items() if k != "name"}
                         == witness.project(observations[sample["index"]]["snapshots"][call["caller_after"]]))
            proposition = (f"{name}_caller_arguments = {name}_callee_arguments ∧ "
                f"{name}_callee_returns = {name}_caller_results ∧ H.CallReturns {name}_callee_arguments "
                f"{name}_caller_results {state}.caps {name}_contracts")
            groups["observed_call_boundaries"].append((proposition,
                f"⟨{name}_arguments, {name}_results, {name}_loans⟩"))
    if complete_manifest is not None:
        require(len(complete_manifest["samples"]) == len(samples), "same-run Complete sample inventory differs")
        groups["observed_same_run_complete_and_heap"] = []
        for sample, complete, observation in zip(samples, complete_manifest["samples"], observations, strict=True):
            require(complete["observation"] == identity(canonical(observation["original_scalar_observation"]).encode()),
                    "Complete and physical resource witnesses came from different actual VM runs")
            index = sample["index"]
            complete_type = ("HiaLinearCalleeMeteredControl.Complete HiaLinearCalleeObservedVmComplete.observedMeteredProgram "
                f"{1 << 64} HiaLinearCalleeObservedVmComplete.{complete['visits'][0]['before']} "
                f"HiaLinearCalleeObservedVmComplete.{complete['visits'][-1]['after']} {complete['complete_cycles']} {complete['actual_ticks']}")
            walk_type, walk_proof = groups["observed_physical_walks"][index]
            groups["observed_same_run_complete_and_heap"].append((complete_type + " ∧ " + walk_type,
                f"⟨HiaLinearCalleeObservedVmComplete.sample_{index}_complete, {walk_proof}⟩"))
    for name, group in sorted(groups.items()):
        _checked_group(lines, name, group)
    lines += ["end HiaActualObservedHeap"]
    for theorem in sorted(MODEL_THEOREMS):
        lines.append("#print axioms HiaObservedResourceHeap." + theorem)
    for theorem in sorted(groups):
        lines.append("#print axioms HiaActualObservedHeap." + theorem)
    proof = ("\n".join(lines) + "\n").replace("H.", "HiaObservedResourceHeap.")
    require(len(proof.encode()) <= 2 << 20, "physical heap proof exceeds the original two MiB bound")
    return proof, {"schema": "hepta.hia.linear-callee-observed-heap-bridge.v1", "source": source["source"],
        "model": identity((ROOT / MODEL_PATH).read_bytes()), "samples": samples,
        "finite_theorems": sorted(groups), "same_original_scalar_observations_as_complete": complete_manifest is not None,
        "general_evaluator_or_heap_refinement_proved": False,
        "closed_entry_external_origin_annotations_are_not_observed_vm_fields": True,
        "static_resource_walk_kernel_checked": False, "kernel_checked": False,
        "all_original_call_entry_jump_and_return_ticks_retained": True}
