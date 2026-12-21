"""Bind accepted resource slots to actual IDs under original checkpoint names.

The prior physical States, renaming functions and injectivity proofs are reused.
This supplies finite kernel obligations for identities that Shape alone omits.
"""
from __future__ import annotations
from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_call_endpoints as endpoints
from tools import hia_counted_memory_events as memory
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedCallBindings.lean"
MODEL_SHA256 = "06799a3ef520b3853b71ee842afa2dd946ad7e56b0c6eddcab9be5c70501e45d"
MODEL_THEOREMS = frozenset({"aligned_slot", "bound_parameter", "bound_result", "bound_checkpoints",
    "bound_source_call", "bound_coupled_names", "all_bindings_member", "every_returned_effect_named"})
THEOREMS = frozenset({"observed_call_resource_bindings", "observed_named_returns_at_prefix"})
SCHEMA = "hepta.hia.observed-call-resource-bindings.v1"


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed call-resource binding model changed")
    source = raw.decode()
    for imported in ("import HiaObservedCallEndpoints\n", "import HiaObservedReturnContracts\n"):
        require(source.count(imported) == 1, "call-resource binding dependency import changed")
        source = source.replace(imported, "")
    return source


def _checkpoint(physical, accepted, event, snapshot):
    matches = [row for row in physical["checkpoints"] if row["accepted"] == accepted
               and {"event": event, "snapshot": snapshot} in row["observed_anchors"]]
    require(len(matches) == 1, "call resource binding does not select one original checkpoint")
    return matches[0]


def _state(physical, observation, snapshot):
    projected = witness.project(observation["snapshots"][snapshot])
    matches = [row["name"] for row in physical["states"]
               if {key: value for key, value in row.items() if key != "name"} == projected]
    require(len(matches) == 1, "call resource binding lost its original complete physical State")
    return matches[0]


class _Bindings:
    def __init__(self, source, layouts):
        self.source = source
        self.layouts = {row["name"]: row for row in layouts}
        require(len(self.layouts) == len(layouts), "accepted resource layouts are not unique")
        self.lines = []
        self.frame_proofs = {}

    def frame_proof(self, layout, context):
        """Reduce the accepted static frame once, for arbitrary name functions."""
        name = layout["name"] + "_frame_names_equal"
        frame = tuple(cap["name"] for cap in context["frame"])
        if name not in self.frame_proofs:
            self.frame_proofs[name] = frame
            inputs = "[" + ", ".join("inputNames " + str(n) for n in frame) + "]"
            outputs = "[" + ", ".join("outputNames " + str(n) for n in frame) + "]"
            self.lines += [f"theorem {name} (inputNames outputNames : Nat → Nat)",
                f"    (same : {inputs} = {outputs}) :",
                f"    {layout['name']}.accepted.context.frame.map (fun c => inputNames c.name) =",
                f"    {layout['name']}.accepted.context.frame.map (fun c => outputNames c.name) := by",
                "  exact same"]
        require(self.frame_proofs[name] == frame, "accepted layout changed its preserved frame")
        return name

    def sample(self, observation, physical, returned, accepted, endpoint):
        index, calls = physical["index"], []
        require(index == returned["index"] == accepted["index"] == endpoint["index"],
                "resource-binding sample identities changed")
        require(len(physical["call_bindings"]) == len(returned["calls"])
                == len(accepted["calls"]) == len(endpoint["calls"]), "original resource-binding call inventory changed")
        vm = observation["original_scalar_observation"]
        for binding, call, declaration, end in zip(physical["call_bindings"], returned["calls"],
                                                  accepted["calls"], endpoint["calls"], strict=True):
            require(binding["name"] == call["existing_call_binding"] == declaration["original_call_binding"]
                    == end["existing_call_binding"] and call["name"] == declaration["name"] == end["name"],
                    "resource binding selected another original call")
            layout = self.layouts[declaration["layout"]]
            block = self.source["resource_trace"]["blocks"][layout["block_index"]]
            context = block["contexts"][layout["context_index"]]
            event = binding["event"]
            require(vm["events"][event]["frame"] == 0 and vm["events"][event]["block"] == block["id"]
                    and vm["events"][event]["operation"] == context["caller_operation"]
                    and context["callee"] == layout["callee"], "resource binding lost its accepted caller location")
            before_snapshot, after_snapshot = observation["tick_snapshots"][event], binding["caller_after"]
            label = str(layout["block_index"]) + "_" + str(context["caller_operation"])
            before = _checkpoint(physical, "HiaActualCallCfgBorrowTrace.O" + label, event, before_snapshot)
            after = _checkpoint(physical, "HiaActualCallCfgBorrowTrace.O" + str(layout["block_index"])
                                + "_" + str(context["caller_operation"] + 1), event, after_snapshot)
            input_map, output_map = dict(before["name_map"]), dict(after["name_map"])
            require(len(input_map) == len(before["name_map"]) and len(output_map) == len(after["name_map"]),
                    "original checkpoint name map has duplicate static names")
            expected_arguments = [None if slot is None else input_map[context["bindings"][slot]["actual"]["name"]]
                                  for slot in layout["parameter_slots"]]
            expected_results = [None if slot is None else output_map[context["returns"][slot]["actual_caller_result"]["name"]]
                                for slot in layout["result_slots"]]
            require(expected_arguments == [value.get("resource") for value in binding["callee_arguments"]],
                    "accepted parameter names do not match the original physical argument slots")
            require(expected_results == [value.get("resource") for value in binding["caller_results"]],
                    "accepted result names do not match the original physical result slots")
            require(all(input_map[c["name"]] == output_map[c["name"]] for c in context["frame"]),
                    "checkpoint names changed a preserved caller-frame identity")
            before_state = _state(physical, observation, before_snapshot)
            after_state = _state(physical, observation, after_snapshot)
            require(after_state == end["physical_after_name"], "resource binding lost the proved return endpoint State")
            name = binding["name"] + "_resource_bound"
            original = binding["name"]
            input_names, output_names = before["proof"] + "_names", after["proof"] + "_names"
            body = "call_" + str(layout["block_index"]) + "_" + str(layout["context_index"]) + "_body"
            frame = self.frame_proof(layout, context)
            self.lines += [f"theorem {name} : Bound {layout['name']}",
                f"    {original}_callee_arguments {original}_caller_results {before_state} {after_state}",
                f"    {input_names} {output_names} := by",
                f"  exact ⟨{before['proof']}_injective, {after['proof']}_injective,",
                f"    {before['proof']}_permutation, {after['proof']}_permutation, rfl, rfl, "
                f"{frame} {input_names} {output_names} (by decide), {body}⟩"]
            calls.append({"name": call["name"], "binding_proof": name, "layout": layout["name"],
                "reflection_proof": declaration["reflection_proof"], "source_body_proof": body,
                "event": event, "callee_frame": binding["callee_frame"], "returned_event": call["event"],
                "before_snapshot": before_snapshot, "after_snapshot": after_snapshot,
                "before_state": before_state, "after_state": after_state,
                "input_names": input_names, "output_names": output_names,
                "before_checkpoint": before, "after_checkpoint": after,
                "parameter_resource_ids": expected_arguments, "result_resource_ids": expected_results,
                "existing_call_binding": original, "existing_endpoint_proof": end["endpoint_proof"],
                "original_prefix_length": end["prefix_length"]})
        stem = "sample_" + str(index)
        bound, named, joined = stem + "_resource_bindings", stem + "_named_effects", stem + "_named_returns_at_prefix"
        bound_proposition = f"AllBindings {stem}_returned_calls"
        terms = ["⟨" + ", ".join([row["layout"], row["before_state"], row["input_names"], row["output_names"],
                                   row["reflection_proof"], row["binding_proof"]]) + "⟩" for row in calls]
        named_proposition = (f"NamedEffects {physical['effects'][0]['before_name']} {stem}_events {stem}_anchors "
                             f"{stem}_actions_{len(physical['effects'])} {stem}_returned_calls")
        endpoint_proposition = endpoint["joined_proposition"].replace("P.", "HiaObservedCallEndpoints.")
        joined_proposition = f"({named_proposition}) ∧ ({endpoint_proposition})"
        self.lines += [f"theorem {bound} : {bound_proposition} :=",
            "  " + ("⟨" + ", ".join(terms) + ", True.intro⟩" if calls else "True.intro"),
            f"theorem {named} : {named_proposition} :=",
            f"  every_returned_effect_named {stem}_returned_covered {stem}_returned_coupled {bound}",
            f"theorem {joined} : {joined_proposition} :=",
            f"  ⟨{named}, HiaActualCallEndpoints.{endpoint['joined_proof']}⟩"]
        return {"index": index, "calls": calls, "forwarded_effects": returned["forwarded_effects"],
            "resource_parameter_slots": sum(sum(value is not None for value in c["parameter_resource_ids"]) for c in calls),
            "resource_return_slots": accepted["resource_return_slots"], "binding_proof": bound,
            "binding_proposition": bound_proposition, "named_proof": named, "named_proposition": named_proposition,
            "joined_proof": joined, "joined_proposition": joined_proposition,
            "original_observation": identity(canonical(observation).encode())}


def render_lines(lines, theorems):
    proof = "\n".join([model_source(), "namespace HiaActualCallBindings",
        "open HiaObservedCallBindings HiaActualObservedHeap HiaActualMemoryEvents",
        "open HiaActualReturnContracts HiaActualReturnedLoans HiaActualCallCfgBorrowTrace",
        *lines, "end HiaActualCallBindings"]) + "\n"
    for namespace, names in (("HiaObservedCallBindings", MODEL_THEOREMS), ("HiaActualCallBindings", theorems)):
        proof += "\n".join("#print axioms " + namespace + "." + name for name in sorted(names)) + "\n"
    return proof


def export(source, observations, complete_manifest, heap_manifest, memory_manifest,
           returned_manifest, accepted_manifest, endpoint_manifest):
    regenerated = endpoints.export(source, observations, complete_manifest, heap_manifest, memory_manifest,
                                   returned_manifest, accepted_manifest)[1]
    require(canonical(regenerated) == canonical(endpoint_manifest), "resource binding endpoint input manifest changed")
    binding = _Bindings(source, accepted_manifest["layouts"])
    samples = [binding.sample(observation, physical, returned, accepted, endpoint) for
        observation, physical, returned, accepted, endpoint in zip(observations, heap_manifest["samples"],
            returned_manifest["samples"], accepted_manifest["samples"], endpoint_manifest["samples"], strict=True)]
    for theorem, proposition, evidence in (("observed_call_resource_bindings", "binding_proposition", "binding_proof"),
            ("observed_named_returns_at_prefix", "joined_proposition", "joined_proof")):
        binding.lines += ["theorem " + theorem + " : " + " ∧ ".join("(" + sample[proposition] + ")" for sample in samples) + " :=",
            "  ⟨" + ", ".join(sample[evidence] for sample in samples) + "⟩"]
    proof = render_lines(binding.lines, THEOREMS)
    require(len(proof.encode()) <= 2 << 20, "call-resource binding proof exceeds original proof byte budget")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS), "kernel_checked": False,
        "existing_checkpoint_names_and_injectivity_reused": True, "source_body_proofs_reused": True,
        "formal_resource_slot_ids_explicitly_bound": True, "scalar_holes_retained": True,
        "original_endpoint_states_and_call_inventory_retained": True, "preserved_caller_frame_ids_equal": True,
        "no_new_ticks_or_physical_actions": True, "general_checker_or_exporter_refinement_proved": False,
        "general_evaluator_or_abi_refinement_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "resource-binding manifest exceeds original observation bound")
    return proof, manifest
